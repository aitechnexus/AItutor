"""
Usage metrics model for tracking tenant usage
"""
from sqlalchemy import Column, String, Integer, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from .base import BaseModel, TenantMixin

class UsageMetric(BaseModel, TenantMixin):
    """Usage metrics model with tenant isolation"""
    __tablename__ = "usage_metrics"
    
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    metric_type = Column(String(50), nullable=False, index=True)
    value = Column(Integer, nullable=False, default=0)
    meta_data = Column(JSON, default=dict)
    recorded_at = Column(DateTime, nullable=False, index=True)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="usage_metrics")
    
    def __repr__(self):
        return f"<UsageMetric(id={self.id}, type='{self.metric_type}', value={self.value}, tenant_id={self.tenant_id})>"
    
    @property
    def is_ai_usage(self) -> bool:
        """Check if this is AI service usage"""
        return self.metric_type in ["ai_tokens", "course_generation", "avatar_generation"]
    
    @property
    def is_storage_usage(self) -> bool:
        """Check if this is storage usage"""
        return self.metric_type == "storage_bytes"