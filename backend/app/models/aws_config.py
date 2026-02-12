"""
AWS Configuration model for secure credential storage
"""
from sqlalchemy import Column, String, Boolean, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid

from ..models.base import Base

class AWSCredentials(Base):
    """AWS credentials storage with encryption"""
    __tablename__ = "aws_credentials"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    access_key_id = Column(String(32), nullable=False, unique=True)
    # Store encrypted secret access key
    encrypted_secret_key = Column(Text, nullable=False)
    region = Column(String(20), nullable=False, default="us-east-1")
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Audit fields
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Security fields
    created_by = Column(UUID(as_uuid=True), nullable=False)  # Super admin user ID
    
    def __repr__(self):
        return f"<AWSCredentials(id={self.id}, access_key_id={self.access_key_id[:8]}...)>"