from datetime import datetime

from pydantic import BaseModel, ConfigDict

from docreview_ai.database.models.document import DocumentStatus


class DocumentResponse(BaseModel):
    id: int
    filename: str
    stored_filename: str
    file_extension: str
    file_size: int
    status: DocumentStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ErrorResponse(BaseModel):
    error: str
    message: str
