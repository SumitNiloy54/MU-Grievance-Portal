import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

RAW_DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

if RAW_DATABASE_URL:
    if RAW_DATABASE_URL.startswith("mysql://"):
        DATABASE_URL = RAW_DATABASE_URL.replace("mysql://", "mysql+pymysql://", 1)
    else:
        DATABASE_URL = RAW_DATABASE_URL

    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=280,
    )
else:
    DATABASE_URL = "sqlite:///./grievance.db"
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_safe_migrations():
    """Ensure newer columns exist on pre-existing Render databases without dropping data."""
    try:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN admin_comment TEXT NULL"))
    except Exception:
        # Column already exists
        pass
