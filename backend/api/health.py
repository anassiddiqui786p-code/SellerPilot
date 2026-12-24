import time
import psutil
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.config import settings
from backend.database import get_db
from backend.schemas.health import HealthResponse

router = APIRouter(prefix="/health", tags=["Health"])
SERVER_START_TIME = time.time()

@router.get("", response_model=HealthResponse)
def get_health(db: Session = Depends(get_db)):
    uptime = time.time() - SERVER_START_TIME
    
    # Database integrity check
    db_status = "connected"
    journal_mode = "unknown"
    foreign_keys = "unknown"
    table_count = 0
    
    try:
        journal_res = db.execute(text("PRAGMA journal_mode;")).scalar()
        journal_mode = str(journal_res).upper()
        
        fk_res = db.execute(text("PRAGMA foreign_keys;")).scalar()
        foreign_keys = "ON" if fk_res == 1 else "OFF"
        
        tables_res = db.execute(text("SELECT count(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")).scalar()
        table_count = tables_res or 0
    except Exception as e:
        db_status = f"error: {str(e)}"
        
    # Resource metrics
    process = psutil.Process()
    memory_info = process.memory_info()
    ram_mb = round(memory_info.rss / (1024 * 1024), 2)
    system_ram = psutil.virtual_memory()
    
    # AI provider configuration status
    ai_status = {
        "configured_provider": settings.DEFAULT_AI_PROVIDER,
        "gemini_api_key_set": bool(settings.GEMINI_API_KEY),
        "gemini_model": settings.active_gemini_model,
        "ollama_url": settings.OLLAMA_BASE_URL,
        "ollama_text_model": settings.OLLAMA_TEXT_MODEL
    }

    return HealthResponse(
        status="healthy" if db_status == "connected" and journal_mode == "WAL" else "degraded",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        timestamp=datetime.now(timezone.utc),
        uptime_seconds=round(uptime, 2),
        database={
            "status": db_status,
            "engine": "SQLite",
            "journal_mode": journal_mode,
            "foreign_keys": foreign_keys,
            "wal_active": journal_mode == "WAL",
            "table_count": table_count,
            "path": settings.DATABASE_URL.replace("sqlite:///", "")
        },
        system_resources={
            "process_ram_mb": ram_mb,
            "system_ram_percent": system_ram.percent,
            "system_ram_available_gb": round(system_ram.available / (1024**3), 2),
            "cpu_percent": process.cpu_percent(interval=None)
        },
        ai_status=ai_status
    )
