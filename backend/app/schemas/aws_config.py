"""
AWS Configuration schemas for super admin management
"""
from typing import Optional
from pydantic import BaseModel, Field, validator
from datetime import datetime

class AWSCredentialsCreate(BaseModel):
    """Schema for creating AWS credentials"""
    access_key_id: str = Field(..., min_length=16, max_length=32, description="AWS Access Key ID")
    secret_access_key: str = Field(..., min_length=16, description="AWS Secret Access Key")
    region: str = Field(default="us-east-1", description="Default AWS region")
    description: Optional[str] = Field(None, max_length=255, description="Description of credential usage")
    
    @validator('access_key_id')
    def validate_access_key_format(cls, v):
        if not v.startswith('AKIA'):
            raise ValueError('Access Key ID must start with AKIA')
        return v

class AWSCredentialsUpdate(BaseModel):
    """Schema for updating AWS credentials"""
    access_key_id: Optional[str] = Field(None, min_length=16, max_length=32)
    secret_access_key: Optional[str] = Field(None, min_length=16)
    region: Optional[str] = None
    description: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = None

class AWSCredentialsResponse(BaseModel):
    """Schema for AWS credentials response (without secret)"""
    id: str
    access_key_id: str
    region: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_used_at: Optional[datetime]
    
    # Never expose the secret access key in responses
    class Config:
        from_attributes = True

class AWSCredentialsTest(BaseModel):
    """Schema for testing AWS credentials"""
    access_key_id: str
    secret_access_key: str
    region: str = "us-east-1"

class AWSCredentialsTestResult(BaseModel):
    """Schema for AWS credentials test result"""
    is_valid: bool
    error_message: Optional[str] = None
    permissions: Optional[list] = None
    account_id: Optional[str] = None