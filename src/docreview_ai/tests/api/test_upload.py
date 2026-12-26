from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from docreview_ai.api import routes
from docreview_ai.api.routes import MAX_FILE_SIZE
from docreview_ai.database.models import DocumentStatus
from docreview_ai.main import app
from docreview_ai.services.document_service import (
    DocumentPersistenceError,
    DocumentStorageError,
)



@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def make_document(filename: str, file_extension: str, file_size: int):
    return SimpleNamespace(
        id=1,
        filename=filename,
        stored_filename=f"stored-document{file_extension}",
        file_extension=file_extension,
        file_size=file_size,
        status=DocumentStatus.UPLOADED,
        created_at=datetime.now(timezone.utc),
        file_path="internal/path/document.pdf",
    )


def test_upload_document_empty_file(client):
    response = client.post(
        "/upload/",
        files={"uploaded_file": ("empty.pdf", b"", "application/pdf")},
    )

    assert response.status_code == 400
    assert response.json() == {
        "error": "invalid_upload",
        "message": "Empty files are not allowed.",
    }


def test_upload_document_file_too_large(client):
    content = b"A" * (MAX_FILE_SIZE + 1)

    response = client.post(
        "/upload/",
        files={"uploaded_file": ("large.pdf", content, "application/pdf")},
    )

    assert response.status_code == 413
    assert response.json() == {
        "error": "file_too_large",
        "message": "Uploaded file exceeds the 10 MB limit.",
    }


def test_upload_document_unsupported_format(client):
    response = client.post(
        "/upload/",
        files={
            "uploaded_file": (
                "document.txt",
                b"This is a text file",
                "text/plain",
            )
        },
    )

    assert response.status_code == 415
    assert response.json() == {
        "error": "unsupported_file_type",
        "message": "Uploaded file type is not supported.",
    }


@pytest.mark.parametrize(
    "filename, content, expected_extension",
    [
        ("document.pdf", b"%PDF-1.7 test document", ".pdf"),
        ("document.jpg", b"\xff\xd8\xff test image", ".jpg"),
        ("document.png", b"\x89PNG\r\n\x1a\n test image", ".png"),
    ],
)
def test_upload_document_supported_formats(
    filename,
    content,
    expected_extension,
    monkeypatch,
    client,
):
    save_document_mock = AsyncMock(
        return_value=make_document(filename, expected_extension, len(content))
    )
    monkeypatch.setattr(routes, "save_document", save_document_mock)

    response = client.post(
        "/upload/",
        files={"uploaded_file": (filename, content, "application/octet-stream")},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["filename"] == filename
    assert result["file_extension"] == expected_extension
    assert result["file_size"] == len(content)
    assert "file_path" not in result
    save_document_mock.assert_awaited_once()


def test_upload_document_storage_failure(monkeypatch, client):
    monkeypatch.setattr(
        routes,
        "save_document",
        AsyncMock(side_effect=DocumentStorageError()),
    )

    response = client.post(
        "/upload/",
        files={
            "uploaded_file": (
                "document.pdf",
                b"%PDF-1.7 test document",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 500
    assert response.json() == {
        "error": "document_storage_failed",
        "message": "The document could not be stored.",
    }


def test_upload_document_persistence_failure(monkeypatch, client):
    monkeypatch.setattr(
        routes,
        "save_document",
        AsyncMock(side_effect=DocumentPersistenceError()),
    )

    response = client.post(
        "/upload/",
        files={
            "uploaded_file": (
                "document.pdf",
                b"%PDF-1.7 test document",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 500
    assert response.json() == {
        "error": "document_persistence_failed",
        "message": "The document could not be saved.",
    }
