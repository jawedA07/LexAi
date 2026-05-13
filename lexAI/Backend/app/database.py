from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


def get_engine():
    url = settings.DATABASE_URL
    if url.startswith("mysql"):
        engine = create_engine(
            url,
            pool_pre_ping=True,
            pool_recycle=3600,
            echo=False,
        )
    else:
        engine = create_engine(url, connect_args={"check_same_thread": False})
    return engine


engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    from app import models  # noqa
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created/verified")
    except Exception as e:
        logger.error(f"Database init error: {e}")
        raise
