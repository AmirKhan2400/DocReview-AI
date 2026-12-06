from fastapi import APIRouter,UploadFile,HTTPException
import logging
import uuid
from pathlib import Path
import aiofiles
from datetime import datetime

router = APIRouter()
logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 10 * 1024 * 1024 # 10 MB Maximum size

ALLOWED_TYPES_MAGIC_TYPES = {
    b"%PDF-":".pdf", #PDF
    b"\xFF\xD8\xFF":".jpg", #JPG
    b"\x89PNG\r\n\x1a\n":".png" #PNG
}
upload_storage_path = r"D:\\Ai_Workspace\\DocReview AI\\"

@router.post("/upload/")
async def upload_document(uploaded_file: UploadFile):

    uploaded_file_size = uploaded_file.size

    if(uploaded_file_size is None):
        file_bytes = await uploaded_file.read(MAX_FILE_SIZE + 1)
        await uploaded_file.seek(0) #reseting pointer after read is complete
        uploaded_file_size = len(file_bytes)

    if(uploaded_file_size == 0):
        raise HTTPException(status_code=400,detail="Empty files are not allowed.")
    
    if(uploaded_file_size > MAX_FILE_SIZE):
        raise HTTPException(status_code=413,detail="Uploaded file exceeds the 10 MB limit.")

    magic_bytes = await uploaded_file.read(8)
    await uploaded_file.seek(0) #reseting pointer after read is complete
    matched_signature = next((signature for signature in ALLOWED_TYPES_MAGIC_TYPES if magic_bytes.startswith(signature)),None)

    if(matched_signature is None):
        raise HTTPException(status_code=415,detail="Uploaded file type is not supported.")

    file_uuid = str(uuid.uuid4())

    saved_file_path = await save_file(uploaded_file,file_uuid,ALLOWED_TYPES_MAGIC_TYPES[matched_signature],upload_storage_path)

    if(saved_file_path is None):
        raise HTTPException(status_code=500,detail="Failed to save uploaded file.")
    
    return {
        "filename": uploaded_file.filename,
        "uuid": file_uuid,
        "size": uploaded_file_size,
        "file_extension": ALLOWED_TYPES_MAGIC_TYPES[matched_signature],
        "saved_file_path":saved_file_path,
        "created_at":datetime.now().timestamp()
    }

async def save_file(file:UploadFile, file_uuid:str, file_extension:str,storage_path:str):

    # checking file size by loading 1 byte from actual file
    first_chunk = await file.read(1)

    if not first_chunk:
        return None

    await file.seek(0)
    
    if(file is None):
        return None
    
    save_folder_path = Path(storage_path)
    save_folder_path.mkdir(parents=True, exist_ok=True)

    file_path = Path(storage_path, file_uuid+file_extension)

    async with aiofiles.open(file_path, "xb") as f:
        try:
            while chunk := await file.read(1024 * 1024):
                await f.write(chunk)
        except BaseException as exc:
            try:
                file_path.unlink(missing_ok=True)
            except OSError:
                logger.exception("Failed to clean up partial uploaded file(",file_uuid+file_extension,")")

            logger.exception(exc)
            return None

    return file_path