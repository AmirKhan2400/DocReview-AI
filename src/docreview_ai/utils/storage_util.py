from fastapi import UploadFile
from pathlib import Path
import aiofiles
import logging

logger = logging.getLogger(__name__)

async def save_file_into_storage(file:UploadFile, file_uuid:str, file_extension:str,storage_path:str):

    if(file is None):
        return None
    
    # checking file size by loading 1 byte from actual file
    first_chunk = await file.read(1)

    if not first_chunk:
        return None

    await file.seek(0)
    
    save_folder_path = Path(storage_path)
    save_folder_path.mkdir(parents=True, exist_ok=True)

    file_path = Path(storage_path, file_uuid+file_extension)

    try:
        async with aiofiles.open(file_path, "xb") as f:
            while chunk := await file.read(1024 * 1024):
                await f.write(chunk)
    except Exception as exc:
        try:
            file_path.unlink(missing_ok=True)
        except OSError:
            logger.exception("Failed to clean up partial uploaded file(",file_uuid+file_extension,")")

        logger.exception(exc)
        return None

    return file_path


async def delete_file_from_storage(path:Path):
    if path is None:
        return False

    try:
        path.unlink(missing_ok=True)
        return True
    except OSError:
        logger.exception("Failed to delete file: %s", path)
        return False