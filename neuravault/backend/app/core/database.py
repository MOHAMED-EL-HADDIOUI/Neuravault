from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from .config import settings

SQLALCHEMY_DATABASE_URL = settings.DATABASE_URL

# Create engine with pgvector support
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_pre_ping=True,
    pool_size=20,
    max_overflow=40,
    # SECURITY: NEVER echo SQL — can leak secrets in logs in any environment
    echo=False,
    pool_timeout=30,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Session:
    """
    Dependency for getting database session.
    Yields a session and ensures it's closed after use.
    """
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
