"""
User schemas for API requests and responses
"""
from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, EmailStr, validator

class UserBase(BaseModel):
    """Base user schema"""
    email: EmailStr
    role: str = Field(default="student", pattern=r'^(tenant_admin|teacher|student|parent)$')

class UserCreate(UserBase):
    """Schema for creating a new user"""
    password: str = Field(..., min_length=8, max_length=100)
    profile: Optional[Dict[str, Any]] = None

class UserUpdate(BaseModel):
    """Schema for updating user information"""
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=8, max_length=100)
    role: Optional[str] = Field(None, pattern=r'^(tenant_admin|teacher|student|parent)$')
    profile: Optional[Dict[str, Any]] = None

class UserResponse(UserBase):
    """Schema for user API responses"""
    id: UUID
    tenant_id: UUID
    created_at: datetime
    updated_at: datetime
    is_active: bool
    profile: Dict[str, Any]
    last_login: Optional[datetime]
    
    class Config:
        from_attributes = True

class UserWithStats(UserResponse):
    """Schema for user with usage statistics"""
    stats: Dict[str, Any]

class UserProfile(BaseModel):
    """Schema for user profile information"""
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    grade_level: Optional[str] = None
    subjects_of_interest: Optional[list] = None
    learning_preferences: Optional[Dict[str, Any]] = None
    avatar_settings: Optional[Dict[str, Any]] = None
    
    @validator('subjects_of_interest')
    def validate_subjects(cls, v):
        if v is None:
            return v
        valid_subjects = {
            "Mathematics", "Science", "Language Arts", "Social Studies", 
            "Arts", "Music", "Physical Education", "Computer Science"
        }
        if not all(subject in valid_subjects for subject in v):
            raise ValueError(f"Invalid subject. Must be one of: {valid_subjects}")
        return v