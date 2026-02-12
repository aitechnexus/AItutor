"""
Tutoring session model for interactive learning sessions
"""
from sqlalchemy import Column, String, JSON, DateTime, Integer, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from .base import BaseModel, TenantMixin

class TutoringSession(BaseModel, TenantMixin):
    """Tutoring session model with tenant isolation"""
    __tablename__ = "tutoring_sessions"
    
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True)
    session_type = Column(String(50), nullable=False, default="interactive")
    session_data = Column(JSON, default=dict)
    started_at = Column(DateTime, nullable=False)
    ended_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="tutoring_sessions")
    user = relationship("User", back_populates="tutoring_sessions")
    course = relationship("Course", back_populates="tutoring_sessions")
    
    def __repr__(self):
        return f"<TutoringSession(id={self.id}, type='{self.session_type}', tenant_id={self.tenant_id})>"
    
    @property
    def is_active(self) -> bool:
        """Check if session is currently active"""
        return self.ended_at is None
    
    @property
    def duration_minutes(self) -> float:
        """Get session duration in minutes"""
        if self.duration_seconds:
            return self.duration_seconds / 60.0
        return 0.0