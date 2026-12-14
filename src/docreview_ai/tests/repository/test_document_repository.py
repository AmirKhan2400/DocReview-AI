import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select

from docreview_ai.database.models import Document, DocumentStatus
from docreview_ai.repository.document_repository import create_document_metadata


@pytest.mark.asyncio
async def test_create_document_success(db_session):

    document = await create_document_metadata(
        session=db_session,
        filename="invoice.pdf",
        stored_filename="550e8400.pdf",
        file_path="uploads/550e8400.pdf",
        file_extension=".pdf",
        file_size=1024,
    )

    assert document.id is not None
    assert document.filename == "invoice.pdf"
    assert document.stored_filename == "550e8400.pdf"
    assert document.file_path == "uploads/550e8400.pdf"
    assert document.file_extension == ".pdf"
    assert document.file_size == 1024
    assert document.status == DocumentStatus.UPLOADED
    assert document.created_at is not None

    result = await db_session.execute(
        select(Document).where(Document.id == document.id)
    )
    saved_document = result.scalar_one()

    assert saved_document.id == document.id


@pytest.mark.asyncio
async def test_create_document_missing_required_field(db_session):

    with pytest.raises(IntegrityError):
        await create_document_metadata(
            session=db_session,
            filename="invoice.pdf",
            stored_filename="550e8400.pdf",
            file_path=None,
            file_extension=".pdf",
            file_size=1024,
        )