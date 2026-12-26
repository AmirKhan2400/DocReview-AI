from io import BytesIO

import pytest
from fastapi import UploadFile

from docreview_ai.utils.storage_util import save_file_into_storage


@pytest.mark.asyncio
async def test_save_file_success(tmp_path):
    content = b"hi, this is test from pytest"
    uploaded_file = UploadFile(
        file=BytesIO(content),
        filename="something.txt",
        size=len(content),
    )

    result = await save_file_into_storage(
        uploaded_file,
        "test_123ee342s",
        ".txt",
        str(tmp_path),
    )

    assert result is not None
    assert result.is_file()
    assert result.read_bytes() == content


@pytest.mark.asyncio
async def test_save_file_empty_file(tmp_path):
    uploaded_file = UploadFile(
        file=BytesIO(b""),
        filename="test.pdf",
        size=0,
    )

    result = await save_file_into_storage(
        uploaded_file,
        "test_failure_123",
        ".pdf",
        str(tmp_path),
    )

    assert result is None
    assert list(tmp_path.iterdir()) == []
