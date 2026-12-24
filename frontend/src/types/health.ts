export interface HealthResponse {
  status: "healthy" | "degraded";
  app_name: string;
  version: string;
  environment: string;
  timestamp: string;
  uptime_seconds: number;
  database: {
    status: string;
    engine: string;
    journal_mode: string;
    foreign_keys: string;
    wal_active: boolean;
    table_count: number;
    path: string;
  };
  system_resources: {
    process_ram_mb: number;
    system_ram_percent: number;
    system_ram_available_gb: number;
    cpu_percent: number;
  };
  ai_status: {
    configured_provider: string;
    gemini_api_key_set: boolean;
    gemini_model: string;
    ollama_url: string;
    ollama_text_model: string;
  };
}
