from io import BytesIO

import pytest
from fastapi import UploadFile

from docreview_ai.utils import storage_util


class TestStorageUtil:
    @pytest.mark.asyncio
    async def test_save_file_into_storage_success(self, tmp_path):
        content = b"This is a test document."
        uploaded_file = UploadFile(
            file=BytesIO(content),
            filename="document.pdf",
            size=len(content),
        )

        result = await storage_util.save_file_into_storage(
            file=uploaded_file,
            file_uuid="test-uuid",
            file_extension=".pdf",
            storage_path=str(tmp_path),
        )

        expected_path = tmp_path / "test-uuid.pdf"

        assert result == expected_path
        assert expected_path.is_file()
        assert expected_path.read_bytes() == content

    @pytest.mark.asyncio
    async def test_save_file_into_storage_invalid_storage_path(self, tmp_path):
        invalid_storage_path = tmp_path / "not-a-directory"
        invalid_storage_path.write_text("This is a file, not a directory.")
        uploaded_file = UploadFile(
            file=BytesIO(b"document content"),
            filename="document.pdf",
            size=len(b"document content"),
        )

        with pytest.raises(OSError):
            await storage_util.save_file_into_storage(
                file=uploaded_file,
                file_uuid="test-uuid",
                file_extension=".pdf",
                storage_path=str(invalid_storage_path),
            )

    @pytest.mark.asyncio
    async def test_save_file_into_storage_invalid_input_file(self, tmp_path):
        result = await storage_util.save_file_into_storage(
            file=None,
            file_uuid="test-uuid",
            file_extension=".pdf",
            storage_path=str(tmp_path),
        )

        assert result is None
        assert list(tmp_path.iterdir()) == []

    @pytest.mark.asyncio
    async def test_save_file_into_storage_chunk_write_failure(
        self,
        tmp_path,
        monkeypatch,
    ):
        content = b"A" * (1024 * 1024 * 2)
        uploaded_file = UploadFile(
            file=BytesIO(content),
            filename="document.pdf",
            size=len(content),
        )
        expected_path = tmp_path / "test-uuid.pdf"

        class FailingFileWriter:
            def __init__(self, path):
                self.path = path
                self.write_count = 0

            async def __aenter__(self):
                self.path.touch()
                return self

            async def __aexit__(self, exc_type, exc_value, traceback):
                return None

            async def write(self, chunk):
                self.write_count += 1
                if self.write_count == 2:
                    raise OSError("simulated chunk write failure")
                return len(chunk)

        monkeypatch.setattr(
            storage_util.aiofiles,
            "open",
            lambda path, mode: FailingFileWriter(path),
        )

        result = await storage_util.save_file_into_storage(
            file=uploaded_file,
            file_uuid="test-uuid",
            file_extension=".pdf",
            storage_path=str(tmp_path),
        )

        assert result is None
        assert not expected_path.exists()

    @pytest.mark.asyncio
    async def test_delete_file_from_storage_success(self, tmp_path):
        file_path = tmp_path / "document.pdf"
        file_path.write_bytes(b"document content")

        result = await storage_util.delete_file_from_storage(file_path)

        assert result is True
        assert not file_path.exists()

    @pytest.mark.asyncio
    async def test_delete_file_from_storage_invalid_path(self, tmp_path):
        assert await storage_util.delete_file_from_storage(None) is False

        directory_path = tmp_path / "directory"
        directory_path.mkdir()

        assert await storage_util.delete_file_from_storage(directory_path) is False
        assert directory_path.is_dir()
