"""
Tenant schemas for API requests and responses
"""
from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, validator

class TenantBase(BaseModel):
    """Base tenant schema"""
    name: str = Field(..., min_length=1, max_length=255)
    domain: str = Field(..., min_length=3, max_length=100, pattern=r'^[a-zA-Z0-9-]+$')
    subscription_plan: str = Field(default="basic", pattern=r'^(basic|premium|enterprise)$')

class TenantCreate(TenantBase):
    """Schema for creating a new tenant"""
    settings: Optional[Dict[str, Any]] = None

class TenantUpdate(BaseModel):
    """Schema for updating tenant information"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    subscription_plan: Optional[str] = Field(None, pattern=r'^(basic|premium|enterprise)$')
    settings: Optional[Dict[str, Any]] = None

class TenantSettings(BaseModel):
    """Tenant settings schema"""
    max_users: int = Field(default=100, ge=1)
    max_courses: int = Field(default=50, ge=1)
    ai_services_enabled: list = Field(default_factory=lambda: ["gemini", "deepgram", "cartesia"])
    custom_branding: Dict[str, Any] = Field(default_factory=dict)
    data_retention_days: int = Field(default=365, ge=30)
    api_access_enabled: bool = Field(default=True)
    
    @validator('ai_services_enabled')
    def validate_ai_services(cls, v):
        valid_services = {"gemini", "deepgram", "cartesia", "hedra", "livekit"}
        if not all(service in valid_services for service in v):
            raise ValueError(f"Invalid AI service. Must be one of: {valid_services}")
        return v

class TenantResponse(TenantBase):
    """Schema for tenant API responses"""
    id: UUID
    created_at: datetime
    updated_at: datetime
    is_active: bool
    settings: Dict[str, Any]
    
    class Config:
        from_attributes = True

class TenantWithStats(TenantResponse):
    """Schema for tenant with usage statistics"""
    stats: Dict[str, Any]