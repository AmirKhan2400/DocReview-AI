from docreview_ai.database.models.document import Document
from sqlalchemy.ext.asyncio import AsyncSession

async def create_document_metadata(
    session: AsyncSession,
    filename: str,
    stored_filename: str,
    file_path: str,
    file_extension: str,
    file_size: int,
) -> Document:

    document = Document(
        filename=filename,
        stored_filename=stored_filename,
        file_path=file_path,
        file_extension=file_extension,
        file_size=file_size,
    )

    session.add(document)
    await session.flush()
    return document