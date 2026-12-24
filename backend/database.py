from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base
from backend.config import settings
from backend.core.logging import logger

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
    echo=False
)

# Apply Pragmas strictly on every SQLite connection
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    if "sqlite" in settings.DATABASE_URL:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON;")
        cursor.execute("PRAGMA journal_mode = WAL;")
        cursor.execute("PRAGMA synchronous = NORMAL;")
        cursor.execute("PRAGMA busy_timeout = 5000;")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initializes tables and seeds core defaults."""
    import backend.models # Ensure all models are registered
    Base.metadata.create_all(bind=engine)
    try:
        from backend.migrate_phase2 import migrate_phase2_db
        migrate_phase2_db()
        from backend.migrate_phase4 import migrate_phase4_db
        migrate_phase4_db()
        from backend.migrate_phase5 import migrate_phase5_db
        migrate_phase5_db()
        from backend.migrate_v101 import migrate_v101_db
        migrate_v101_db()
        from backend.migrate_v102 import migrate_v102_db
        migrate_v102_db()
        from backend.migrate_v200 import migrate_v200_db
        migrate_v200_db()
    except Exception as e:
        logger.warning(f"Schema migration check: {e}")
    logger.info("Database schema initialized with SQLite WAL mode.")
