import os
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

RAW_DB_URL = os.getenv("DATABASE_URL", "")
SQLITE_FALLBACK = "sqlite:///./visual_sentinel_preview.db"


def _create_resilient_engine():
    if RAW_DB_URL and not RAW_DB_URL.startswith("sqlite"):
        try:
            pg_engine = create_engine(RAW_DB_URL, pool_pre_ping=True, connect_args={"connect_timeout": 3})
            with pg_engine.begin() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Connected to PostgreSQL database.")
            return pg_engine, False
        except Exception as exc:
            logger.warning("PostgreSQL unreachable (%s). Falling back to SQLite for preview.", exc)

    sq_engine = create_engine(
        SQLITE_FALLBACK,
        connect_args={"check_same_thread": False},
        pool_pre_ping=True,
    )
    return sq_engine, True


engine, IS_SQLITE = _create_resilient_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def init_db() -> None:
    if not IS_SQLITE:
        try:
            with engine.begin() as conn:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        except Exception as exc:
            logger.warning("pgvector extension check skipped: %s", exc)
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
