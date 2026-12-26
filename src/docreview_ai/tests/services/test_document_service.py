from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from docreview_ai.services import document_service


class TestDocumentService:
    @pytest.fixture
    def uploaded_file(self):
        return MagicMock(filename="document.pdf")

    @pytest.fixture
    def db_session(self):
        session = MagicMock()
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_save_document_success(
        self,
        monkeypatch,
        tmp_path,
        uploaded_file,
        db_session,
    ):
        saved_file_path = tmp_path / "document.pdf"
        created_document = SimpleNamespace(id=1, filename="document.pdf")

        save_file_mock = AsyncMock(return_value=saved_file_path)
        create_metadata_mock = AsyncMock(return_value=created_document)

        monkeypatch.setattr(
            document_service,
            "save_file_into_storage",
            save_file_mock,
        )
        monkeypatch.setattr(
            document_service,
            "create_document_metadata",
            create_metadata_mock,
        )

        result = await document_service.save_document(
            document_file=uploaded_file,
            file_extension=".pdf",
            file_size=1024,
            db_session=db_session,
        )

        assert result is created_document
        save_file_mock.assert_awaited_once()
        create_metadata_mock.assert_awaited_once()
        db_session.commit.assert_awaited_once()
        db_session.rollback.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_save_document_storage_failure_does_not_call_repository(
        self,
        monkeypatch,
        uploaded_file,
        db_session,
    ):
        save_file_mock = AsyncMock(return_value=None)
        create_metadata_mock = AsyncMock()

        monkeypatch.setattr(
            document_service,
            "save_file_into_storage",
            save_file_mock,
        )
        monkeypatch.setattr(
            document_service,
            "create_document_metadata",
            create_metadata_mock,
        )

        with pytest.raises(document_service.DocumentStorageError):
            await document_service.save_document(
                document_file=uploaded_file,
                file_extension=".pdf",
                file_size=1024,
                db_session=db_session,
            )

        create_metadata_mock.assert_not_awaited()
        db_session.commit.assert_not_awaited()
        db_session.rollback.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_save_document_metadata_failure_rolls_back_and_deletes_file(
        self,
        monkeypatch,
        tmp_path,
        uploaded_file,
        db_session,
    ):
        saved_file_path = tmp_path / "document.pdf"
        persistence_error = RuntimeError("metadata insert failed")

        monkeypatch.setattr(
            document_service,
            "save_file_into_storage",
            AsyncMock(return_value=saved_file_path),
        )
        monkeypatch.setattr(
            document_service,
            "create_document_metadata",
            AsyncMock(side_effect=persistence_error),
        )
        delete_file_mock = AsyncMock(return_value=True)
        monkeypatch.setattr(
            document_service,
            "delete_file_from_storage",
            delete_file_mock,
        )

        with pytest.raises(
            document_service.DocumentPersistenceError,
            match="Failed to persist the uploaded document.",
        ) as exc_info:
            await document_service.save_document(
                document_file=uploaded_file,
                file_extension=".pdf",
                file_size=1024,
                db_session=db_session,
            )

        assert exc_info.value.__cause__ is persistence_error
        db_session.rollback.assert_awaited_once()
        delete_file_mock.assert_awaited_once_with(saved_file_path)

    @pytest.mark.asyncio
    async def test_save_document_commit_failure_rolls_back_and_deletes_file(
        self,
        monkeypatch,
        tmp_path,
        uploaded_file,
        db_session,
    ):
        saved_file_path = tmp_path / "document.pdf"
        commit_error = RuntimeError("commit failed")

        monkeypatch.setattr(
            document_service,
            "save_file_into_storage",
            AsyncMock(return_value=saved_file_path),
        )
        monkeypatch.setattr(
            document_service,
            "create_document_metadata",
            AsyncMock(return_value=SimpleNamespace(id=1)),
        )
        db_session.commit.side_effect = commit_error
        delete_file_mock = AsyncMock(return_value=True)
        monkeypatch.setattr(
            document_service,
            "delete_file_from_storage",
            delete_file_mock,
        )

        with pytest.raises(
            document_service.DocumentPersistenceError,
            match="Failed to persist the uploaded document.",
        ) as exc_info:
            await document_service.save_document(
                document_file=uploaded_file,
                file_extension=".pdf",
                file_size=1024,
                db_session=db_session,
            )

        assert exc_info.value.__cause__ is commit_error
        db_session.rollback.assert_awaited_once()
        delete_file_mock.assert_awaited_once_with(saved_file_path)

    @pytest.mark.asyncio
    async def test_save_document_preserves_database_error_when_cleanup_fails(
        self,
        monkeypatch,
        tmp_path,
        uploaded_file,
        db_session,
    ):
        saved_file_path = tmp_path / "document.pdf"
        commit_error = RuntimeError("commit failed")

        monkeypatch.setattr(
            document_service,
            "save_file_into_storage",
            AsyncMock(return_value=saved_file_path),
        )
        monkeypatch.setattr(
            document_service,
            "create_document_metadata",
            AsyncMock(return_value=SimpleNamespace(id=1)),
        )
        db_session.commit.side_effect = commit_error
        monkeypatch.setattr(
            document_service,
            "delete_file_from_storage",
            AsyncMock(return_value=False),
        )

        with pytest.raises(
            document_service.DocumentPersistenceError,
            match="Failed to persist the uploaded document.",
        ) as exc_info:
            await document_service.save_document(
                document_file=uploaded_file,
                file_extension=".pdf",
                file_size=1024,
                db_session=db_session,
            )

        assert exc_info.value.__cause__ is commit_error
        db_session.rollback.assert_awaited_once()
