"""
Application configuration settings

This module handles all configuration settings for the AI Mentor Buddy application,
including database connections, AI service configurations, and security settings.
"""

from pydantic_settings import BaseSettings
from pydantic import Field, validator
from typing import List, Optional, Any, Dict
import os
from pathlib import Path

class Settings(BaseSettings):
    """Application settings"""
    
    # Application settings
    ENVIRONMENT: str = Field(default="development", description="Environment: development, staging, production")
    DEBUG: bool = Field(default=True)
    API_HOST: str = Field(default="0.0.0.0")
    API_PORT: int = Field(default=8000)
    
    # Security settings
    SECRET_KEY: str = Field(..., description="Secret key for JWT tokens")
    ALGORITHM: str = Field(default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30)
    ACCESS_TOKEN_EXPIRE_HOURS: int = Field(default=24)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7)
    
    # CORS and security
    CORS_ORIGINS: List[str] = Field(default=["http://localhost:3000", "http://127.0.0.1:3000"])
    ALLOWED_HOSTS: List[str] = Field(default=["localhost", "127.0.0.1"])
    
    # Database configuration
    DATABASE_URL: str = Field(..., description="Database connection URL")
    DATABASE_TEST_URL: Optional[str] = Field(default=None)
    DATABASE_POOL_SIZE: int = Field(default=10)
    DATABASE_MAX_OVERFLOW: int = Field(default=20)
    
    # Redis configuration
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    REDIS_EXPIRE_SECONDS: int = Field(default=3600)
    
    # MinIO/S3 configuration for document storage
    MINIO_ENDPOINT: str = Field(default="localhost:9000")
    MINIO_ACCESS_KEY: str = Field(default="minioadmin")
    MINIO_SECRET_KEY: str = Field(default="minioadmin123")
    MINIO_BUCKET_NAME: str = Field(default="ai-mentor-docs")
    MINIO_USE_SSL: bool = Field(default=False)
    
    # AI Service Configuration
    OPENAI_API_KEY: Optional[str] = Field(default=None)
    OPENAI_MODEL: str = Field(default="gpt-4")
    OPENAI_MAX_TOKENS: int = Field(default=2000)
    OPENAI_TEMPERATURE: float = Field(default=0.7)
    
    ANTHROPIC_API_KEY: Optional[str] = Field(default=None)
    ANTHROPIC_MODEL: str = Field(default="claude-3-sonnet-20240229")
    
    COHERE_API_KEY: Optional[str] = Field(default=None)
    COHERE_MODEL: str = Field(default="command")
    
    # Vector database configuration (Pinecone)
    PINECONE_API_KEY: Optional[str] = Field(default=None)
    PINECONE_ENVIRONMENT: Optional[str] = Field(default=None)
    PINECONE_INDEX_NAME: str = Field(default="ai-mentor-documents")
    
    # Alternative vector DB (ChromaDB for local development)
    CHROMA_PERSIST_DIRECTORY: str = Field(default="./chroma_db")
    
    # Rate limiting and usage controls
    DAILY_CONVERSATION_LIMIT: int = Field(default=50)
    RATE_LIMIT_PER_MINUTE: int = Field(default=60)
    MAX_MESSAGE_LENGTH: int = Field(default=2000)
    MAX_CONVERSATION_HISTORY: int = Field(default=20)  # Messages to keep in context
    
    # Document processing
    MAX_DOCUMENT_SIZE_MB: int = Field(default=10)
    ALLOWED_DOCUMENT_TYPES: List[str] = Field(
        default=["application/pdf", "text/plain", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
    )
    
    # Platform integration
    PLATFORM_API_URL: Optional[str] = Field(default=None, description="Main mentor-mentee platform API URL")
    PLATFORM_API_KEY: Optional[str] = Field(default=None)
    PLATFORM_WEBHOOK_SECRET: Optional[str] = Field(default=None)
    
    # Monitoring and logging
    LOG_LEVEL: str = Field(default="INFO")
    LOG_FILE: Optional[str] = Field(default=None)
    SENTRY_DSN: Optional[str] = Field(default=None)
    
    # Background tasks (Celery)
    CELERY_BROKER_URL: str = Field(default="redis://localhost:6379/1")
    CELERY_RESULT_BACKEND: str = Field(default="redis://localhost:6379/1")
    
    # Email configuration (for notifications)
    SMTP_HOST: Optional[str] = Field(default=None)
    SMTP_PORT: int = Field(default=587)
    SMTP_USER: Optional[str] = Field(default=None)
    SMTP_PASSWORD: Optional[str] = Field(default=None)
    SMTP_TLS: bool = Field(default=True)
    FROM_EMAIL: Optional[str] = Field(default=None)
    
    # Feature flags
    ENABLE_FEEDBACK_COLLECTION: bool = Field(default=True)
    ENABLE_MENTOR_RECOMMENDATIONS: bool = Field(default=True)
    ENABLE_DOCUMENT_SEARCH: bool = Field(default=True)
    ENABLE_ANALYTICS: bool = Field(default=True)
    
    # AI Model preferences and fallbacks
    PRIMARY_AI_PROVIDER: str = Field(default="openai")  # openai, anthropic, cohere
    FALLBACK_AI_PROVIDERS: List[str] = Field(default=["anthropic", "cohere"])
    
    @validator("ENVIRONMENT")
    def validate_environment(cls, v):
        if v not in ["development", "staging", "production"]:
            raise ValueError("ENVIRONMENT must be one of: development, staging, production")
        return v
    
    @validator("PRIMARY_AI_PROVIDER")
    def validate_ai_provider(cls, v):
        if v not in ["openai", "anthropic", "cohere"]:
            raise ValueError("PRIMARY_AI_PROVIDER must be one of: openai, anthropic, cohere")
        return v
    
    @validator("DEBUG")
    def validate_debug_in_production(cls, v, values):
        environment = values.get("ENVIRONMENT")
        if environment == "production" and v:
            raise ValueError("DEBUG must be False in production")
        return v
    
    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"
    
    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"
    
    @property
    def database_url_async(self) -> str:
        """Convert sync database URL to async"""
        return self.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
    
    def get_ai_config(self, provider: str) -> Dict[str, Any]:
        """Get configuration for a specific AI provider"""
        configs = {
            "openai": {
                "api_key": self.OPENAI_API_KEY,
                "model": self.OPENAI_MODEL,
                "max_tokens": self.OPENAI_MAX_TOKENS,
                "temperature": self.OPENAI_TEMPERATURE,
            },
            "anthropic": {
                "api_key": self.ANTHROPIC_API_KEY,
                "model": self.ANTHROPIC_MODEL,
            },
            "cohere": {
                "api_key": self.COHERE_API_KEY,
                "model": self.COHERE_MODEL,
            }
        }
        return configs.get(provider, {})
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

# Create settings instance
settings = Settings()

def get_settings() -> Settings:
    """Get settings instance for dependency injection"""
    return settings

# Validate required settings based on environment
def validate_settings():
    """Validate that required settings are present"""
    errors = []
    
    # Always required
    if not settings.SECRET_KEY:
        errors.append("SECRET_KEY is required")
    
    if not settings.DATABASE_URL:
        errors.append("DATABASE_URL is required")
    
    # Production-specific validations
    if settings.is_production:
        if not settings.SENTRY_DSN:
            errors.append("SENTRY_DSN is required in production")
        
        if settings.SECRET_KEY == "your-super-secret-jwt-key-change-this-in-production":
            errors.append("SECRET_KEY must be changed from default value in production")
    
    # AI provider validations
    primary_config = settings.get_ai_config(settings.PRIMARY_AI_PROVIDER)
    if not primary_config.get("api_key"):
        errors.append(f"API key for primary AI provider '{settings.PRIMARY_AI_PROVIDER}' is required")
    
    if errors:
        raise ValueError(f"Configuration errors: {', '.join(errors)}")

# Run validation on import
validate_settings()
