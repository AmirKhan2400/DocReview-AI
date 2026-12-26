import logging
from pathlib import Path
import uuid

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from docreview_ai.config import settings
from docreview_ai.repository.document_repository import create_document_metadata
from docreview_ai.utils.storage_util import (
    delete_file_from_storage,
    save_file_into_storage,
)

logger = logging.getLogger(__name__)


class DocumentStorageError(Exception):
    """Raised when an uploaded document cannot be stored."""


class DocumentPersistenceError(Exception):
    """Raised when document metadata cannot be persisted."""


async def save_document(
    document_file: UploadFile,
    file_extension: str,
    file_size: int,
    db_session: AsyncSession,
):
    file_uuid = str(uuid.uuid4())
    stored_filename = file_uuid + file_extension

    logger.info(
        "Document upload started: stored_filename=%s file_size=%s",
        stored_filename,
        file_size,
    )

    saved_file_path = await save_file_into_storage(
        document_file,
        file_uuid,
        file_extension,
        settings.upload_storage_path,
    )

    if saved_file_path is None:
        logger.error(
            "Document storage failed: stored_filename=%s file_size=%s",
            stored_filename,
            file_size,
        )
        raise DocumentStorageError("Failed to store the uploaded document.")

    try:
        created_document = await create_document_metadata(
            session=db_session,
            filename=document_file.filename,
            stored_filename=stored_filename,
            file_path=str(saved_file_path),
            file_extension=file_extension,
            file_size=file_size,
        )

        logger.info(
            "Document metadata flushed: document_id=%s stored_filename=%s",
            created_document.id,
            stored_filename,
        )

        await db_session.commit()

        logger.info(
            "Document upload completed: document_id=%s stored_filename=%s",
            created_document.id,
            stored_filename,
        )
        return created_document
    except Exception as exc:
        logger.exception(
            "Document persistence failed: stored_filename=%s file_path=%s",
            stored_filename,
            saved_file_path,
        )
        await revert_changes(saved_file_path, db_session)
        raise DocumentPersistenceError(
            "Failed to persist the uploaded document."
        ) from exc


async def revert_changes(
    saved_file_path: Path,
    db_session: AsyncSession,
):
    try:
        await db_session.rollback()
        logger.info(
            "Document transaction rolled back: file_path=%s",
            saved_file_path,
        )
    except Exception:
        logger.exception(
            "Failed to roll back document transaction: file_path=%s",
            saved_file_path,
        )

    try:
        delete_result = await delete_file_from_storage(saved_file_path)
    except Exception:
        logger.exception(
            "Unexpected error while deleting compensating file: file_path=%s",
            saved_file_path,
        )
        return

    if delete_result:
        logger.info(
            "Compensating file deleted: file_path=%s",
            saved_file_path,
        )
    else:
        logger.error(
            "Failed to delete compensating file: file_path=%s",
            saved_file_path,
        )
