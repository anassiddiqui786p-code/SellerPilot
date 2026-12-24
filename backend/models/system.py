from datetime import date
from sqlalchemy import Column, String, Integer, Float, Boolean, JSON, Date, DateTime, Text
from backend.database import Base
from backend.models.base import generate_uuid, utc_now

class AIProviderConfig(Base):
    __tablename__ = "ai_provider_configs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    provider_name = Column(String(32), nullable=False) # GEMINI, OLLAMA, OPENAI
    model_identifier = Column(String(64), nullable=False)
    api_key_ref = Column(String(128), nullable=True)
    is_active = Column(Boolean, default=False, nullable=False)
    temperature = Column(Float, default=0.2, nullable=False)
    max_tokens = Column(Integer, default=1000, nullable=False)
    updated_at = Column(DateTime, default=utc_now, nullable=False)

class AIUsageLog(Base):
    __tablename__ = "ai_usage_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    agent_name = Column(String(64), nullable=False, index=True)
    provider = Column(String(32), nullable=False)
    model_name = Column(String(64), nullable=False)
    prompt_hash = Column(String(64), nullable=False, index=True)
    tokens_input = Column(Integer, default=0, nullable=False)
    tokens_output = Column(Integer, default=0, nullable=False)
    estimated_cost_usd = Column(Float, default=0.0, nullable=False)
    execution_time_ms = Column(Integer, nullable=False)
    status = Column(String(32), default="SUCCESS", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), nullable=False, index=True)
    experiment_type = Column(String(32), nullable=False) # PRICE_CHANGE, TITLE_CHANGE, IMAGE_CHANGE
    start_date = Column(Date, default=date.today, nullable=False)
    end_date = Column(Date, nullable=True)
    pre_metrics = Column(JSON, nullable=False)
    post_metrics = Column(JSON, nullable=True)
    conclusion = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

class SystemSetting(Base):
    __tablename__ = "system_settings"

    key = Column(String(64), primary_key=True)
    value = Column(JSON, nullable=False)
    description = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=utc_now, nullable=False)

class OwnerAuth(Base):
    __tablename__ = "owner_auth"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    pin_hash = Column(String(128), nullable=False)
    pin_salt = Column(String(64), nullable=False)
    algorithm = Column(String(32), default="pbkdf2-sha256", nullable=False)
    iterations = Column(Integer, default=600000, nullable=False)
    failed_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, nullable=False)

class AIProviderCredential(Base):
    """
    Bring Your Own Key (BYOK) credential store:
    Securely encrypts user API keys at rest with local machine-derived Fernet keys.
    Tracks live probe status, preferred/fallback priority, and multi-model routing.
    """
    __tablename__ = "ai_provider_credentials"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    provider_name = Column(String(32), unique=True, nullable=False) # GEMINI, OPENAI, CLAUDE, DEEPSEEK, GROQ, OLLAMA, MOCK
    encrypted_api_key = Column(Text, nullable=True) # Encrypted at rest; None for local Ollama / Mock
    api_base_url = Column(String(255), nullable=True) # Custom endpoint if needed (Ollama default http://localhost:11434)
    active_model = Column(String(64), nullable=False) # e.g. gemini-2.5-flash, gpt-4o, claude-3-7-sonnet
    is_preferred = Column(Boolean, default=False, nullable=False)
    is_fallback = Column(Boolean, default=False, nullable=False)
    connection_status = Column(String(32), default="NOT_CONFIGURED", nullable=False) # 10 honest states
    last_tested_at = Column(DateTime, nullable=True)
    last_error = Column(Text, nullable=True)
    capabilities = Column(JSON, default=list) # ["TEXT", "VISION", "JSON_SCHEMA", "FAST_INFERENCE"]
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, nullable=False)


