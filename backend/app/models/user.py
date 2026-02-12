"""
User model with simplified role-based multitenancy
"""
from sqlalchemy import Column, String, JSON, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from .base import BaseModel


class User(BaseModel):
    """User model with simplified roles: superadmin or admin"""
    __tablename__ = "users"
    
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(String(50), nullable=False, default="admin")  # 'superadmin' or 'admin'
    
    # Tenant association (null for superadmins who can access all)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Profile and metadata
    profile = Column(JSON, default=dict)
    last_login = Column(DateTime, nullable=True)
    email_verified = Column(Boolean, default=False)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="users")
    courses = relationship("Course", back_populates="created_by_user", cascade="all, delete-orphan")
    tutoring_sessions = relationship("TutoringSession", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', role='{self.role}')>"
    
    @property
    def is_superadmin(self) -> bool:
        """Check if user is a superadmin"""
        return self.role == "superadmin"
    
    @property
    def is_admin(self) -> bool:
        """Check if user is an admin (for their tenant)"""
        return self.role == "admin"
    
    @property
    def subscription_plan(self) -> str:
        """Get user's subscription plan from their tenant"""
        if self.is_superadmin:
            return "enterprise"  # Superadmins have full access
        if self.tenant:
            return self.tenant.subscription_plan
        return "free"