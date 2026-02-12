"""
Rate limit model for tenant-specific rate limiting configuration
"""
from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from .base import BaseModel, TenantMixin

class RateLimit(BaseModel, TenantMixin):
    """Rate limit model with tenant isolation"""
    __tablename__ = "rate_limits"
    
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    limit_type = Column(String(50), nullable=False)
    limit_value = Column(Integer, nullable=False)
    time_window = Column(String(20), nullable=False)  # 'minute', 'hour', 'day', 'month'
    
    # Relationships
    tenant = relationship("Tenant", back_populates="rate_limits")
    
    def __repr__(self):
        return f"<RateLimit(id={self.id}, type='{self.limit_type}', value={self.limit_value}, tenant_id={self.tenant_id})>"
    
    @property
    def window_seconds(self) -> int:
        """Get time window in seconds"""
        windows = {
            "minute": 60,
            "hour": 3600,
            "day": 86400,
            "month": 2592000  # 30 days
        }
        return windows.get(self.time_window, 3600)