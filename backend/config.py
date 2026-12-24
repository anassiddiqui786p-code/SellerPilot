from pathlib import Path
from typing import List, Optional
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    APP_NAME: str = "SellerPilot AI"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = "production"
    DEBUG: bool = False
    
    # Server Binding
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
    
    # Security: Managed dynamically via salted PBKDF2 in owner_auth table.
    # No hardcoded or default PIN fallback.
    
    # Database
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'data' / 'sellerpilot.db'}"
    
    # Directories
    DATA_DIR: Path = BASE_DIR / "data"
    IMAGES_DIR: Path = BASE_DIR / "data" / "images"
    BACKUPS_DIR: Path = BASE_DIR / "data" / "backups"
    EXPORTS_DIR: Path = BASE_DIR / "data" / "exports"
    
    # AI Configuration (Model-Agnostic & Configurable via GEMINI_MODEL or GEMINI_MODEL_ID)
    DEFAULT_AI_PROVIDER: str = "gemini" # gemini | ollama | mock
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: Optional[str] = None
    GEMINI_MODEL_ID: Optional[str] = None
    
    def __init__(self, **values):
        super().__init__(**values)
        if "GEMINI_MODEL" in values and "GEMINI_MODEL_ID" not in values:
            self.GEMINI_MODEL_ID = values["GEMINI_MODEL"]
            self.GEMINI_MODEL = values["GEMINI_MODEL"]
        elif "GEMINI_MODEL_ID" in values and "GEMINI_MODEL" not in values:
            self.GEMINI_MODEL = values["GEMINI_MODEL_ID"]
            self.GEMINI_MODEL_ID = values["GEMINI_MODEL_ID"]

    @model_validator(mode="after")
    def sync_gemini_model_names(self):
        val = self.GEMINI_MODEL or self.GEMINI_MODEL_ID or "gemini-2.5-flash"
        self.GEMINI_MODEL = val
        self.GEMINI_MODEL_ID = val
        return self

    @property
    def active_gemini_model(self) -> str:
        return self.GEMINI_MODEL or self.GEMINI_MODEL_ID or "gemini-2.5-flash"
    
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_TEXT_MODEL: str = "llama3.2:3b"
    OLLAMA_VISION_MODEL: str = "qwen2-vl:7b"
    
    AI_TIMEOUT_SECONDS: int = 30
    MAX_OUTPUT_TOKENS: int = 1200
    
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

# Ensure directories exist
for folder in [settings.DATA_DIR, settings.IMAGES_DIR, settings.BACKUPS_DIR, settings.EXPORTS_DIR]:
    folder.mkdir(parents=True, exist_ok=True)
