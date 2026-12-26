import pytest
from fastapi.testclient import TestClient

from docreview_ai.main import app
from docreview_ai.api.routes import MAX_FILE_SIZE
from docreview_ai.config import settings



@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_upload_valid_file_integration(tmp_path, monkeypatch, client):
    # Arrange
    content = b"%PDF-1.7 This is a test PDF document"

    # Replace the application's storage directory with tmp_path.
    monkeypatch.setattr(
        settings,
        "upload_storage_path",
        str(tmp_path),
    )

    # Act
    response = client.post(
        "/upload/",
        files={
            "uploaded_file": (
                "document.pdf",
                content,
                "application/pdf"
            )
        }
    )

    # Assert
    assert response.status_code == 200

    result = response.json()

    saved_file_path = tmp_path / result["stored_filename"]

    assert saved_file_path.is_file()
    assert saved_file_path.read_bytes() == content
    assert result["file_size"] == len(content)


@pytest.mark.parametrize(
    "filename, content, content_type, expected_status",
    [
        (
            "empty.pdf",
            b"",
            "application/pdf",
            400
        ),
        (
            "large.pdf",
            b"A" * (MAX_FILE_SIZE + 1),
            "application/pdf",
            413
        ),
        (
            "document.txt",
            b"This is not a supported document",
            "text/plain",
            415
        ),
    ],
)
def test_upload_invalid_file_integration(
    tmp_path,
    monkeypatch,
    filename,
    content,
    content_type,
    expected_status,
    client,
):
    # Arrange
    monkeypatch.setattr(
        settings,
        "upload_storage_path",
        str(tmp_path),
    )

    # Act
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

    # Assert
    assert response.status_code == expected_status
    assert list(tmp_path.iterdir()) == []
