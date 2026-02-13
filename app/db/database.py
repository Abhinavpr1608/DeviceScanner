from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker, declarative_base
from contextlib import contextmanager
from pathlib import Path

# —— Absolute database path in your project root ——
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "specula.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

# —— SQLAlchemy setup ——
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
Base = declarative_base()

@contextmanager
def session_scope():
    """Transactional scope wrapper."""
    s = SessionLocal()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()

def init_db():
    """
    Initialize DB safely:
    - Print the DB path in use
    - Create tables ONLY if they don't already exist (avoids duplicate index errors)
    """
    from app.db import models  # ensure models are imported/registered
    print(f"[specula] Using database at: {DB_PATH}")

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    if "devices" in tables:
        print("[specula] Devices table exists -> skipping Base.metadata.create_all()")
        return

    print("[specula] Creating tables (first-time init)...")
    Base.metadata.create_all(bind=engine, checkfirst=True)
    print("[specula] Database initialization complete.")
