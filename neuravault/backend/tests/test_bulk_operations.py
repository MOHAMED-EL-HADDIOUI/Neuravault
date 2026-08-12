"""
Integration tests for bulk document operations.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from uuid import uuid4

from app.main import app
from app.models.user import User
from app.models.vault import Vault
from app.models.document import Document, DocumentStatus, SourceType


@pytest.fixture
def test_user(db: Session):
    """Create a test user."""
    user = User(
        id=uuid4(),
        email="test@example.com",
        hashed_password="hashed_password",
        name="Test User"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def test_vault(db: Session, test_user: User):
    """Create a test vault."""
    vault = Vault(
        id=uuid4(),
        user_id=test_user.id,
        name="Test Vault",
        description="Test vault for integration tests"
    )
    db.add(vault)
    db.commit()
    db.refresh(vault)
    return vault


@pytest.fixture
def test_documents(db: Session, test_vault: Vault, test_user: User):
    """Create test documents."""
    documents = []
    for i in range(5):
        doc = Document(
            id=uuid4(),
            vault_id=test_vault.id,
            user_id=test_user.id,
            title=f"Test Document {i+1}",
            source_type=SourceType.TXT,
            status=DocumentStatus.READY,
            meta={"test": True}
        )
        db.add(doc)
        documents.append(doc)

    db.commit()
    for doc in documents:
        db.refresh(doc)

    return documents


class TestBulkOperations:
    """Integration tests for bulk document operations."""

    def test_bulk_delete_documents(
        self,
        client: TestClient,
        test_user: User,
        test_vault: Vault,
        test_documents: list[Document],
        auth_headers: dict
    ):
        """Test bulk delete operation."""
        document_ids = [str(doc.id) for doc in test_documents[:3]]

        response = client.post(
            "/api/v1/documents/bulk/delete",
            json={"document_ids": document_ids},
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["processed"] == 3
        assert data["failed"] == 0

    def test_bulk_tag_documents(
        self,
        client: TestClient,
        test_user: User,
        test_vault: Vault,
        test_documents: list[Document],
        auth_headers: dict
    ):
        """Test bulk tag operation."""
        document_ids = [str(doc.id) for doc in test_documents[:3]]
        tags = ["important", "review"]

        response = client.post(
            "/api/v1/documents/bulk/tag",
            json={"document_ids": document_ids, "tags": tags},
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["processed"] == 3
        assert data["failed"] == 0

    def test_bulk_export_documents_json(
        self,
        client: TestClient,
        test_user: User,
        test_vault: Vault,
        test_documents: list[Document],
        auth_headers: dict
    ):
        """Test bulk export operation with JSON format."""
        document_ids = [str(doc.id) for doc in test_documents[:2]]

        response = client.post(
            "/api/v1/documents/bulk/export",
            json={"document_ids": document_ids, "format": "json"},
            headers=auth_headers
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"
        assert "attachment" in response.headers["content-disposition"]

    def test_bulk_delete_with_invalid_access(
        self,
        client: TestClient,
        test_documents: list[Document],
        auth_headers: dict
    ):
        """Test bulk delete with documents user doesn't have access to."""
        # Use random UUIDs that don't exist
        document_ids = [str(uuid4()), str(uuid4())]

        response = client.post(
            "/api/v1/documents/bulk/delete",
            json={"document_ids": document_ids},
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["processed"] == 0
        assert data["failed"] == 2
        assert len(data["errors"]) == 2

    def test_bulk_operation_validation(
        self,
        client: TestClient,
        auth_headers: dict
    ):
        """Test bulk operation request validation."""
        # Test with too many documents
        document_ids = [str(uuid4()) for _ in range(101)]

        response = client.post(
            "/api/v1/documents/bulk/delete",
            json={"document_ids": document_ids},
            headers=auth_headers
        )

        assert response.status_code == 422  # Validation error

    def test_bulk_tag_validation(
        self,
        client: TestClient,
        test_documents: list[Document],
        auth_headers: dict
    ):
        """Test bulk tag request validation."""
        document_ids = [str(test_documents[0].id)]

        # Test with invalid tag (too long)
        response = client.post(
            "/api/v1/documents/bulk/tag",
            json={
                "document_ids": document_ids,
                "tags": ["a" * 51]  # Exceeds 50 char limit
            },
            headers=auth_headers
        )

        assert response.status_code == 422  # Validation error

    def test_bulk_export_csv_format(
        self,
        client: TestClient,
        test_documents: list[Document],
        auth_headers: dict
    ):
        """Test bulk export with CSV format."""
        document_ids = [str(doc.id) for doc in test_documents[:2]]

        response = client.post(
            "/api/v1/documents/bulk/export",
            json={"document_ids": document_ids, "format": "csv"},
            headers=auth_headers
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv"

    def test_bulk_export_markdown_format(
        self,
        client: TestClient,
        test_documents: list[Document],
        auth_headers: dict
    ):
        """Test bulk export with Markdown format."""
        document_ids = [str(doc.id) for doc in test_documents[:2]]

        response = client.post(
            "/api/v1/documents/bulk/export",
            json={"document_ids": document_ids, "format": "markdown"},
            headers=auth_headers
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/markdown"
