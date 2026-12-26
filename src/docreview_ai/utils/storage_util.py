import logging
from pathlib import Path

import aiofiles
from fastapi import UploadFile

logger = logging.getLogger(__name__)


async def save_file_into_storage(
    file: UploadFile,
    file_uuid: str,
    file_extension: str,
    storage_path: str,
):
    file_path: Path | None = None

    if file is None:
        logger.warning(
            "Cannot store uploaded file because the input file is missing."
        )
        return None

    try:
        first_chunk = await file.read(1)

        if not first_chunk:
            logger.warning(
                "Cannot store uploaded file because it is empty: "
                "stored_filename=%s%s",
                file_uuid,
                file_extension,
            )
            return None

        await file.seek(0)

        storage_directory = Path(storage_path)
        storage_directory.mkdir(parents=True, exist_ok=True)

        file_path = storage_directory / f"{file_uuid}{file_extension}"

        async with aiofiles.open(file_path, "xb") as output_file:
            while chunk := await file.read(1024 * 1024):
                await output_file.write(chunk)

    except Exception:
        if file_path is not None:
            try:
                file_path.unlink(missing_ok=True)
            except OSError:
                logger.exception(
                    "Failed to clean up partial uploaded file: path=%s",
                    file_path,
                )

        logger.exception(
            "Failed to store uploaded file: path=%s",
            file_path or storage_path,
        )
        return None

    logger.info("Uploaded file stored successfully: path=%s", file_path)
    return file_path


async def delete_file_from_storage(path: Path):
    if path is None:
        logger.warning("Cannot delete uploaded file because the path is missing.")
        return False

    try:
        path.unlink(missing_ok=True)
    except OSError:
        logger.exception("Failed to delete uploaded file: path=%s", path)
        return False

    return True
