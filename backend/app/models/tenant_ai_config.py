"""
Tenant AI Configuration model for storing tenant-specific AI service settings
"""
from sqlalchemy import Column, String, Integer, Float, Boolean, Text, DateTime, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from uuid import uuid4

from .base import BaseModel

class TenantAIConfig(BaseModel):
    """Tenant-specific AI service configuration"""
    
    __tablename__ = "tenant_ai_configs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Gemini Configuration
    gemini_model = Column(String(100), default="gemini-2.0-flash", nullable=False)
    gemini_temperature = Column(Float, default=0.7, nullable=False)
    gemini_max_tokens = Column(Integer, default=4000, nullable=False)
    
    # Deepgram Configuration
    deepgram_model = Column(String(100), default="nova-2", nullable=False)
    deepgram_language = Column(String(10), default="en", nullable=False)
    
    # Cartesia Configuration
    cartesia_voice_id = Column(String(100), nullable=True)
    cartesia_voice_name = Column(String(100), nullable=True)
    
    # Hedra Configuration
    hedra_character_id = Column(String(100), nullable=True)
    hedra_voice_id = Column(String(100), nullable=True)
    
    # Rate Limiting Configuration
    max_ai_calls_per_hour = Column(Integer, default=100, nullable=False)
    max_course_generations_per_day = Column(Integer, default=10, nullable=False)
    max_avatar_generations_per_day = Column(Integer, default=5, nullable=False)
    max_tokens_per_month = Column(Integer, default=1000000, nullable=False)
    
    # Cost Management
    monthly_ai_budget = Column(Float, default=100.0, nullable=False)  # USD
    cost_alert_threshold = Column(Float, default=0.8, nullable=False)  # 80% of budget
    
    # Feature Flags
    enable_course_generation = Column(Boolean, default=True, nullable=False)
    enable_avatar_generation = Column(Boolean, default=True, nullable=False)
    enable_voice_cloning = Column(Boolean, default=False, nullable=False)
    enable_advanced_tutoring = Column(Boolean, default=True, nullable=False)
    
    # Custom Settings (JSON field for extensibility)
    custom_settings = Column(JSON, default=dict, nullable=False)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    def __repr__(self):
        return f"<TenantAIConfig(tenant_id={self.tenant_id}, gemini_model={self.gemini_model})>"
    
    @property
    def has_custom_voice(self) -> bool:
        """Check if tenant has custom voice configuration"""
        return bool(self.cartesia_voice_id)
    
    @property
    def has_custom_avatar(self) -> bool:
        """Check if tenant has custom avatar configuration"""
        return bool(self.hedra_character_id)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API responses"""
        return {
            "id": str(self.id),
            "tenant_id": str(self.tenant_id),
            "gemini_model": self.gemini_model,
            "gemini_temperature": self.gemini_temperature,
            "gemini_max_tokens": self.gemini_max_tokens,
            "deepgram_model": self.deepgram_model,
            "deepgram_language": self.deepgram_language,
            "cartesia_voice_id": self.cartesia_voice_id,
            "cartesia_voice_name": self.cartesia_voice_name,
            "hedra_character_id": self.hedra_character_id,
            "hedra_voice_id": self.hedra_voice_id,
            "max_ai_calls_per_hour": self.max_ai_calls_per_hour,
            "max_course_generations_per_day": self.max_course_generations_per_day,
            "max_avatar_generations_per_day": self.max_avatar_generations_per_day,
            "max_tokens_per_month": self.max_tokens_per_month,
            "monthly_ai_budget": self.monthly_ai_budget,
            "cost_alert_threshold": self.cost_alert_threshold,
            "enable_course_generation": self.enable_course_generation,
            "enable_avatar_generation": self.enable_avatar_generation,
            "enable_voice_cloning": self.enable_voice_cloning,
            "enable_advanced_tutoring": self.enable_advanced_tutoring,
            "custom_settings": self.custom_settings,
            "has_custom_voice": self.has_custom_voice,
            "has_custom_avatar": self.has_custom_avatar,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "is_active": self.is_active
        }