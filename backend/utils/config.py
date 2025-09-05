import os
from typing import Optional
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    database_url: str = "sqlite:///./trip_planner.db"
    postgres_user: Optional[str] = None
    postgres_password: Optional[str] = None
    postgres_db: Optional[str] = None
    postgres_host: Optional[str] = None
    postgres_port: Optional[str] = None
    vector_db_path: str = "./chroma_db"
    chroma_persist_directory: str = "./data/chroma"
    chroma_collection_name: str = "user_preferences"
    
    # OpenAI
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4"
    openai_embedding_model: str = "text-embedding-3-small"
    
    # External APIs
    amadeus_client_id: Optional[str] = None
    amadeus_client_secret: Optional[str] = None
    amadeus_api_key: Optional[str] = None
    amadeus_api_secret: Optional[str] = None
    amadeus_base_url: Optional[str] = None
    aviationstack_api_key: Optional[str] = None
    aviationstack_base_url: Optional[str] = None
    openweather_api_key: Optional[str] = None
    openweather_base_url: Optional[str] = None
    openroute_api_key: Optional[str] = None
    openroute_base_url: Optional[str] = None
    openrouteservice_api_key: Optional[str] = None
    openrouteservice_base_url: Optional[str] = None
    mapbox_api_key: Optional[str] = None
    mapbox_access_token: Optional[str] = None
    getyourguide_api_key: Optional[str] = None
    getyourguide_base_url: Optional[str] = None
    stripe_api_key: Optional[str] = None
    stripe_publishable_key: Optional[str] = None
    stripe_secret_key: Optional[str] = None
    stripe_webhook_secret: Optional[str] = None
    twilio_account_sid: Optional[str] = None
    twilio_auth_token: Optional[str] = None
    twilio_phone_number: Optional[str] = None
    
    # JWT
    jwt_secret_key: str = "your-secret-key-here"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    
    # Application
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    default_budget: float = 1000.0
    default_currency: str = "USD"
    max_budget_limit: float = 50000.0
    
    # Agent Settings
    agent_max_retries: int = 3
    max_agent_retries: int = 3
    agent_timeout_seconds: int = 300
    human_in_loop: bool = False
    enable_human_in_loop: bool = True
    hitl_enabled: bool = True
    auto_confirm_bookings: bool = False
    auto_confirm_low_risk: bool = False
    
    # Redis
    redis_url: Optional[str] = None
    
    # Monitoring
    prometheus_port: Optional[str] = None
    grafana_port: Optional[str] = None
    
    # File Storage
    upload_directory: str = "./uploads"
    max_file_size_mb: int = 10
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Global settings instance
_settings: Optional[Settings] = None

def get_settings() -> Settings:
    """Get application settings"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings