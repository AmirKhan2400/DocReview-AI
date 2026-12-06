from io import BytesIO
from docreview_ai.api.routes import save_file
from fastapi import UploadFile
from pathlib import Path

async def test_save_file_success(tmp_path):
    content = b"hi, this is test from pytest"

    uploaded_file = UploadFile(
        file=BytesIO(content),
        filename="something.txt",
        size=len(content))

    file_uuid = "test_123ee342s"
    file_extension = ".txt"
    
    save_file_result = await save_file(uploaded_file,file_uuid,file_extension,tmp_path)

    assert save_file_result is not None
    assert save_file_result.is_file()
    assert save_file_result.read_bytes() == content

#-----------------------------------------------------------------
class FakeFileWriter:
    def __init__(self, file_path):
        self.file_path = file_path
        self.write_count = 0

    async def __aenter__(self):
        # Create a real file so cleanup can be tested.
        self.file_path.touch()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        pass

    async def write(self, chunk):
        self.write_count += 1

        if self.write_count == 2:
            raise OSError("Simulated disk failure")

        # Simulate a successful first write.
        return len(chunk)


async def test_save_file_cleans_up_after_write_failure(
    tmp_path, monkeypatch
):
    content = b"A" * (1024 * 1024 * 2)

    uploaded_file = UploadFile(
        file=BytesIO(content),
        filename="test.pdf",
        size=len(content)
    )

    file_uuid = "test_failure_123"
    file_extension = ".pdf"

    expected_file_path = tmp_path / f"{file_uuid}{file_extension}"

    def fake_open(file_path, mode):
        return FakeFileWriter(file_path)

    monkeypatch.setattr(
        "docreview_ai.api.routes.aiofiles.open",
        fake_open
    )

    result = await save_file(
        uploaded_file,
        file_uuid,
        file_extension,
        tmp_path
    )

    assert result is None
    assert not expected_file_path.exists()

#-----------------------------------------------------------------

async def test_save_file_empty_file(tmp_path):
    uploaded_file = UploadFile(
        file=BytesIO(b""),
        filename="test.pdf",
        size=0
    )

    file_uuid = "test_failure_123"
    file_extension = ".pdf"

    expected_file_path = Path(tmp_path / f"{file_uuid}{file_extension}")

    save_file_result = await save_file(uploaded_file,file_uuid,file_extension,tmp_path)
    
    assert save_file_result is None
    assert not expected_file_path.is_file()