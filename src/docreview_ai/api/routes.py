from fastapi import APIRouter, Depends,UploadFile,HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from docreview_ai.services.document_service import save_document
from docreview_ai.database.database import get_db

import logging

router = APIRouter()
logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 10 * 1024 * 1024 # 10 MB Maximum size

ALLOWED_TYPES_MAGIC_TYPES = {
    b"%PDF-":".pdf", #PDF
    b"\xFF\xD8\xFF":".jpg", #JPG
    b"\x89PNG\r\n\x1a\n":".png" #PNG
}

@router.post("/upload/")
async def upload_document(
    uploaded_file: UploadFile,
    db_session: AsyncSession = Depends(get_db)):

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

    try:
        result = await save_document(uploaded_file,ALLOWED_TYPES_MAGIC_TYPES[matched_signature],uploaded_file_size,db_session)
    except Exception:
        raise HTTPException(status_code=500,detail="Failed to save uploaded file.")
    
    return result