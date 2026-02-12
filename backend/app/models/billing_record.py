"""
Billing record model for tenant billing management
"""
from sqlalchemy import Column, String, DECIMAL, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from decimal import Decimal
from .base import BaseModel, TenantMixin

class BillingRecord(BaseModel, TenantMixin):
    """Billing record model with tenant isolation"""
    __tablename__ = "billing_records"
    
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    billing_period = Column(String(20), nullable=False)  # Format: YYYY-MM
    amount = Column(DECIMAL(10, 2), nullable=False, default=Decimal('0.00'))
    usage_breakdown = Column(JSON, default=dict)
    status = Column(String(20), nullable=False, default="pending")
    paid_at = Column(DateTime, nullable=True)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="billing_records")
    
    def __repr__(self):
        return f"<BillingRecord(id={self.id}, period='{self.billing_period}', amount={self.amount}, tenant_id={self.tenant_id})>"
    
    @property
    def is_paid(self) -> bool:
        """Check if billing record is paid"""
        return self.status == "paid"
    
    @property
    def is_overdue(self) -> bool:
        """Check if billing record is overdue"""
        return self.status == "overdue"
    
    @property
    def total_usage_cost(self) -> Decimal:
        """Get total usage-based costs"""
        breakdown = self.usage_breakdown or {}
        return Decimal(str(breakdown.get("total_usage", 0.0)))