from contextlib import asynccontextmanager
import logging
from time import perf_counter
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from docreview_ai.api.routes import router
from docreview_ai.config import settings
from docreview_ai.database.database import engine
from docreview_ai.services.document_service import (
    DocumentPersistenceError,
    DocumentStorageError,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

logger = logging.getLogger(__name__)


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info(
        "Application startup completed: storage_path=%s database_configured=%s",
        settings.upload_storage_path,
        bool(settings.database_url),
    )
    yield
    await engine.dispose()
    logger.info("Application shutdown completed.")


app = FastAPI(title="DocReview AI", lifespan=lifespan)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    started_at = perf_counter()
    response = None

    logger.info(
        "Request started: request_id=%s method=%s path=%s",
        request_id,
        request.method,
        request.url.path,
    )

    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        duration_ms = (perf_counter() - started_at) * 1000
        logger.info(
            "Request completed: request_id=%s method=%s path=%s status_code=%s "
            "duration_ms=%.2f",
            request_id,
            request.method,
            request.url.path,
            response.status_code if response is not None else 500,
            duration_ms,
        )


@app.exception_handler(DocumentStorageError)
async def document_storage_error_handler(
    request: Request,
    _: DocumentStorageError,
):
    logger.error(
        "Document storage error: request_id=%s path=%s",
        _request_id(request),
        request.url.path,
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "document_storage_failed",
            "message": "The document could not be stored.",
        },
    )


@app.exception_handler(DocumentPersistenceError)
async def document_persistence_error_handler(
    request: Request,
    _: DocumentPersistenceError,
):
    logger.error(
        "Document persistence error: request_id=%s path=%s",
        _request_id(request),
        request.url.path,
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "document_persistence_failed",
            "message": "The document could not be saved.",
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    error_codes = {
        400: "invalid_upload",
        413: "file_too_large",
        415: "unsupported_file_type",
    }
    logger.warning(
        "HTTP error response: request_id=%s path=%s status_code=%s",
        _request_id(request),
        request.url.path,
        exc.status_code,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": error_codes.get(exc.status_code, "http_error"),
            "message": str(exc.detail),
        },
    )


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(
    request: Request,
    exc: RequestValidationError,
):
    logger.warning(
        "Request validation failed: request_id=%s path=%s errors=%s",
        _request_id(request),
        request.url.path,
        exc.errors(),
    )
    return JSONResponse(
        status_code=422,
        content={
            "error": "request_validation_failed",
            "message": "The request data is invalid.",
        },
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    logger.exception(
        "Unhandled application error: request_id=%s path=%s",
        _request_id(request),
        request.url.path,
        exc_info=exc,
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "An unexpected error occurred.",
        },
    )


app.include_router(router)
