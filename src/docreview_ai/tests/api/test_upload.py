import pytest
from unittest.mock import AsyncMock
from fastapi.testclient import TestClient

from docreview_ai.main import app
from docreview_ai.api import routes
from docreview_ai.api.routes import MAX_FILE_SIZE

client = TestClient(app)


def test_upload_document_empty_file():
    response = client.post(
        "/upload/",
        files={
            "uploaded_file": (
                "empty.pdf",
                b"",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Empty files are not allowed."

def test_upload_document_file_too_large():
    content = b"A" * (MAX_FILE_SIZE + 1)

    response = client.post(
        "/upload/",
        files={
            "uploaded_file": (
                "large.pdf",
                content,
                "application/pdf"
            )
        }
    )

    assert response.status_code == 413
    assert response.json()["detail"] == (
        "Uploaded file exceeds the 10 MB limit."
    )

def test_upload_document_unsupported_format():
    response = client.post(
        "/upload/",
        files={
            "uploaded_file": (
                "document.txt",
                b"This is a text file",
                "text/plain"
            )
        }
    )

    assert response.status_code == 415
    assert response.json()["detail"] == (
        "Uploaded file type is not supported."
    )

def test_upload_document_without_file_extension(monkeypatch, tmp_path):
    mock_save_file = AsyncMock(return_value=tmp_path / "test-uuid.pdf")

    monkeypatch.setattr(routes, "save_file", mock_save_file)

    response = client.post(
        "/upload/",
        files={
            "uploaded_file": (
                "document",
                b"%PDF-1.7 test document",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["filename"] == "document"
    assert result["uuid"]
    assert result["file_extension"] == ".pdf"

def test_upload_document_storage_failure(monkeypatch):
    mock_save_file = AsyncMock(return_value=None)

    monkeypatch.setattr(routes, "save_file", mock_save_file)

    response = client.post(
        "/upload/",
        files={
            "uploaded_file": (
                "document.pdf",
                b"%PDF-1.7 test document",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Failed to save uploaded file."
    )

@pytest.mark.parametrize(
    "filename, content, content_type, expected_extension",
    [
        (
            "document.pdf",
            b"%PDF-1.7 test document",
            "application/pdf",
            ".pdf"
        ),
        (
            "document.jpg",
            b"\xff\xd8\xff test image",
            "image/jpeg",
            ".jpg"
        ),
        (
            "document.png",
            b"\x89PNG\r\n\x1a\n test image",
            "image/png",
            ".png"
        ),
    ]
)
def test_upload_document_supported_formats(
    filename,
    content,
    content_type,
    expected_extension,
    monkeypatch,
    tmp_path
):
    mock_save_file = AsyncMock(return_value=tmp_path / "saved-file")
    monkeypatch.setattr(routes, "save_file", mock_save_file)

    response = client.post(
        "/upload/",
        files={
            "uploaded_file": (
                filename,
                content,
                content_type
            )
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["filename"] == filename
    assert result["uuid"]
    assert result["size"] == len(content)
    assert result["file_extension"] == expected_extension
    assert result["saved_file_path"] == str(tmp_path / "saved-file")

    mock_save_file.assert_awaited_once()