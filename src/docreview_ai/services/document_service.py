from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
import logging
from pathlib import Path
import uuid
from docreview_ai.utils.storage_util import save_file_into_storage,delete_file_from_storage
from docreview_ai.config import settings

from docreview_ai.repository.document_repository import create_document_metadata

logger = logging.getLogger(__name__)

async def save_document(
    document_file:UploadFile,
    file_extension:str,
    file_size:int,
    db_session:AsyncSession):

    file_uuid = str(uuid.uuid4())

    saved_file_path = await save_file_into_storage(document_file, file_uuid, file_extension, settings.upload_storage_path)

    if(saved_file_path is not None):
        try:
            created_document = await create_document_metadata(
                        session=db_session,
                        filename=document_file.filename,
                        stored_filename=str(file_uuid+file_extension),
                        file_path=str(saved_file_path),
                        file_extension=file_extension,
                        file_size=file_size)
            
            await db_session.commit()
            return created_document
        except Exception:
            logger.exception("Failed to create document metadata")
            await revert_changes(saved_file_path,db_session)
            raise 
    else:
        logger.error("Failed to save file into storage")

async def revert_changes(saved_file_path:Path,db_session:AsyncSession):
    try:
        await db_session.rollback()
    except Exception:
        logger.exception("Failed to rollback database transaction")

    delete_result = await delete_file_from_storage(saved_file_path)

    if delete_result is False:
        logger.error("Failed to delete uploaded file: %s", saved_file_path)