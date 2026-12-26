import logging

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from docreview_ai.api.schemas import DocumentResponse
from docreview_ai.database.database import get_db
from docreview_ai.services.document_service import save_document

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_TYPES_MAGIC_TYPES = {
    b"%PDF-": ".pdf",
    b"\xFF\xD8\xFF": ".jpg",
    b"\x89PNG\r\n\x1a\n": ".png",
}


@router.post("/upload/", response_model=DocumentResponse)
async def upload_document(
    uploaded_file: UploadFile,
    db_session: AsyncSession = Depends(get_db),
):
    uploaded_file_size = uploaded_file.size

    try:
        if uploaded_file_size is None:
            file_bytes = await uploaded_file.read(MAX_FILE_SIZE + 1)
            await uploaded_file.seek(0)
            uploaded_file_size = len(file_bytes)

        if uploaded_file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Empty files are not allowed.",
            )

        if uploaded_file_size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Uploaded file exceeds the 10 MB limit.",
            )

        magic_bytes = await uploaded_file.read(8)
        await uploaded_file.seek(0)
    except HTTPException:
        raise
    except (OSError, ValueError) as exc:
        logger.exception("Failed to read uploaded file during validation.")
        raise HTTPException(
            status_code=400,
            detail="Uploaded file could not be read.",
        ) from exc

    matched_signature = next(
        (
            signature
            for signature in ALLOWED_TYPES_MAGIC_TYPES
            if magic_bytes.startswith(signature)
        ),
        None,
    )

    if matched_signature is None:
        raise HTTPException(
            status_code=415,
            detail="Uploaded file type is not supported.",
        )

    logger.info(
        "Upload validation succeeded: file_size=%s file_extension=%s",
        uploaded_file_size,
        ALLOWED_TYPES_MAGIC_TYPES[matched_signature],
    )

    return await save_document(
        uploaded_file,
        ALLOWED_TYPES_MAGIC_TYPES[matched_signature],
        uploaded_file_size,
        db_session,
    )
