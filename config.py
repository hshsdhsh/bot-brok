import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    # Bot Settings
    BOT_TOKEN: str = Field(..., description="Telegram Bot Token from @BotFather")
    
    # Database Settings
    DATABASE_URL: str = Field(..., description="PostgreSQL Connection URL")
    
    # Redis Settings
    REDIS_URL: str = Field("redis://localhost:6379/0", description="Redis URI for FSM and caching")
    
    # Broker API Settings (Mock / Real)
    BROKER_API_URL: str = Field("https://api.broker.example.com", description="Broker REST API Endpoint")
    BROKER_API_KEY: str = Field("mock_api_key", description="Broker API Key")
    
    # CRM Settings
    CRM_WEBHOOK_URL: str = Field("https://crm.example.com/webhook", description="Bitrix24/amoCRM Webhook URL")
    
    # KYC Settings
    KYC_VERIFICATION_URL: str = Field("https://kyc.example.com/verify", description="KYC Provider URL")

    # Pydantic Configuration
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(__file__), ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
