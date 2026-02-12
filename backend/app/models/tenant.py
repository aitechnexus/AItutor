"""
Tenant model for multi-tenant architecture
"""
from sqlalchemy import Column, String, JSON
from sqlalchemy.orm import relationship
from .base import BaseModel

class Tenant(BaseModel):
    """Tenant model representing an organization using the platform"""
    __tablename__ = "tenants"
    
    name = Column(String(255), nullable=False)
    domain = Column(String(100), unique=True, nullable=False, index=True)
    subscription_plan = Column(String(50), nullable=False, default="basic")
    settings = Column(JSON, default=dict)
    
    # Relationships
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    courses = relationship("Course", back_populates="tenant", cascade="all, delete-orphan")
    tutoring_sessions = relationship("TutoringSession", back_populates="tenant", cascade="all, delete-orphan")
    usage_metrics = relationship("UsageMetric", back_populates="tenant", cascade="all, delete-orphan")
    billing_records = relationship("BillingRecord", back_populates="tenant", cascade="all, delete-orphan")
    api_keys = relationship("APIKey", back_populates="tenant", cascade="all, delete-orphan")
    rate_limits = relationship("RateLimit", back_populates="tenant", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Tenant(id={self.id}, name='{self.name}', domain='{self.domain}')>"
    
    @property
    def is_enterprise(self) -> bool:
        """Check if tenant has enterprise subscription"""
        return self.subscription_plan == "enterprise"
    
    @property
    def is_premium(self) -> bool:
        """Check if tenant has premium or enterprise subscription"""
        return self.subscription_plan in ["premium", "enterprise"]