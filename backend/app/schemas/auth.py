"""
Authentication schemas for API requests and responses
"""
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, EmailStr


class UserLogin(BaseModel):
    """Schema for user login request - simplified without tenant domain"""
    email: EmailStr
    password: str = Field(..., min_length=8)


class TokenResponse(BaseModel):
    """Schema for authentication token response"""
    access_token: str
    token_type: str = "bearer"
    user_id: UUID
    tenant_id: Optional[UUID] = None
    role: str
    subscription_plan: Optional[str] = None


class APIKeyCreate(BaseModel):
    """Schema for creating API key"""
    name: str = Field(..., min_length=1, max_length=100)
    permissions: List[str] = Field(default_factory=list)
    expires_at: Optional[datetime] = None


class APIKeyResponse(BaseModel):
    """Schema for API key response"""
    api_key: str  # Only returned once during creation
    key_id: UUID
    name: str
    permissions: List[str]
    expires_at: Optional[datetime]


class APIKeyInfo(BaseModel):
    """Schema for API key information (without the actual key)"""
    id: UUID
    name: str
    permissions: List[str]
    expires_at: Optional[datetime]
    created_at: datetime
    is_expired: bool


class UserRegistration(BaseModel):
    """Schema for user registration - creates account with tenant"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    full_name: Optional[str] = Field(None, max_length=255)
    organization_name: Optional[str] = Field(None, max_length=255)


class SuperAdminCreate(BaseModel):
    """Schema for creating superadmin users (restricted)"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    full_name: Optional[str] = Field(None, max_length=255)
    secret_key: str = Field(..., description="Secret key required to create superadmin")