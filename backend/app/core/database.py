"""Database configuration and session management for Neon PostgreSQL."""

import logging

from sqlalchemy import text
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel, Session, create_engine

from app.core.config import settings

logger = logging.getLogger(__name__)

# Create engine with NullPool for Neon serverless compatibility
# NullPool disables client-side connection pooling (Neon handles pooling server-side)
engine = create_engine(
    settings.database_url,
    poolclass=NullPool,
    echo=False,
)


def get_session():
    """Yield a database session for dependency injection.

    Creates a new session for each request and ensures proper cleanup.
    """
    with Session(engine) as session:
        yield session


def create_db_and_tables():
    """Create all database tables defined in SQLModel metadata.

    Should be called on application startup.
    Enables pgvector extension and creates HNSW index if available.
    """
    # Enable pgvector extension before creating tables
    try:
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()
    except Exception:
        logger.warning("pgvector extension not available — using float array fallback")

    SQLModel.metadata.create_all(engine)

    # Create HNSW index on embedding column for optimized similarity search
    try:
        with engine.connect() as conn:
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_message_embedding_hnsw "
                "ON message USING hnsw (embedding vector_cosine_ops) "
                "WITH (m = 16, ef_construction = 64)"
            ))
            conn.commit()
    except Exception:
        logger.warning("HNSW index creation skipped — pgvector may not be available")
