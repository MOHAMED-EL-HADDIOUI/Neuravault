import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from typing import Generator
import os

from app.main import app
from app.core.database import Base, get_db
from app.models.user import User
from app.models.vault import Vault
from app.models.document import Document, DocumentStatus, SourceType
from app.services.auth import hash_password, create_access_token

pytestmark = pytest.mark.asyncio(scope="function")

# Use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite:///:memory:"

# Create test engine with StaticPool to share connection across threads
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    """
    Provide a transactional database session that rolls back after each test.
    This ensures test isolation and prevents test data pollution.
    """
    # Create all tables
    Base.metadata.create_all(bind=test_engine)

    # Create a new session for the test
    session = TestSessionLocal()

    try:
        yield session
    finally:
        session.rollback()
        session.close()
        # Drop all tables after test
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """
    Provide a test client with database session override.
    """
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_user(db_session: Session) -> User:
    """
    Create a test user with hashed password.

    Returns:
        User object with credentials:
        - email: test@example.com
        - password: TestPassword123!
    """
    user = User(
        email="test@example.com",
        hashed_password=hash_password("TestPassword123!"),
        name="Test User",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture(scope="function")
def test_user_token(test_user: User) -> str:
    """
    Generate JWT token for test user.
    """
    return create_access_token({
        "sub": str(test_user.id),
        "email": test_user.email,
        "plan": test_user.plan.value
    })


@pytest.fixture(scope="function")
def authenticated_client(client: TestClient, test_user_token: str) -> TestClient:
    """
    Provide a test client with authentication headers.
    """
    client.headers.update({"Authorization": f"Bearer {test_user_token}"})
    return client


@pytest.fixture(scope="function")
def test_vault(db_session: Session, test_user: User) -> Vault:
    """
    Create a test vault owned by test_user.
    """
    vault = Vault(
        name="Test Vault",
        description="A test vault for testing",
        user_id=test_user.id,
    )
    db_session.add(vault)
    db_session.commit()
    db_session.refresh(vault)
    return vault


@pytest.fixture(scope="function")
def test_document(db_session: Session, test_user: User, test_vault: Vault) -> Document:
    """
    Create a test document in test_vault.
    """
    document = Document(
        title="Test Document",
        source_type=SourceType.NOTE,
        status=DocumentStatus.READY,
        user_id=test_user.id,
        vault_id=test_vault.id,
        raw_text="This is a test document with some content for testing.",
        word_count=10,
    )
    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)
    return document


@pytest.fixture(scope="function")
def test_documents(db_session: Session, test_user: User, test_vault: Vault) -> list[Document]:
    """
    Create multiple test documents for list/pagination testing.
    """
    documents = []
    for i in range(5):
        doc = Document(
            title=f"Test Document {i+1}",
            source_type=SourceType.NOTE,
            status=DocumentStatus.READY,
            user_id=test_user.id,
            vault_id=test_vault.id,
            raw_text=f"This is test document number {i+1}.",
            word_count=6,
        )
        db_session.add(doc)
        documents.append(doc)

    db_session.commit()
    for doc in documents:
        db_session.refresh(doc)

    return documents


@pytest.fixture(scope="function")
def second_test_user(db_session: Session) -> User:
    """
    Create a second test user for collaboration/permission testing.
    """
    user = User(
        email="test2@example.com",
        hashed_password=hash_password("TestPassword123!"),
        name="Test User 2",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user
