import pytest
from fastapi.testclient import TestClient

from docreview_ai.main import app
from docreview_ai.api.routes import MAX_FILE_SIZE

client = TestClient(app)


def test_upload_valid_file_integration(tmp_path, monkeypatch):
    # Arrange
    content = b"%PDF-1.7 This is a test PDF document"

    # Replace the application's storage directory with tmp_path.
    monkeypatch.setattr(
        "docreview_ai.api.routes.upload_storage_path",
        tmp_path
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

    saved_file_path = tmp_path / (
        result["uuid"] + result["file_extension"]
    )

    assert saved_file_path.is_file()
    assert saved_file_path.read_bytes() == content
    assert result["size"] == len(content)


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
    expected_status
):
    # Arrange
    monkeypatch.setattr(
        "docreview_ai.api.routes.upload_storage_path",
        tmp_path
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