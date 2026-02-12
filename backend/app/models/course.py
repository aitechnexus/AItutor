"""
Course model for AI-generated educational content
"""
from sqlalchemy import Column, String, Text, JSON, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from .base import BaseModel, TenantMixin

class Course(BaseModel, TenantMixin):
    """Course model with tenant isolation"""
    __tablename__ = "courses"
    
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    subject = Column(String(100), nullable=False)
    grade_level = Column(String(20), nullable=False)
    content = Column(JSON, default=dict, nullable=False)
    ai_metadata = Column(JSON, default=dict)
    is_published = Column(Boolean, default=False)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="courses")
    created_by_user = relationship("User", back_populates="courses")
    tutoring_sessions = relationship("TutoringSession", back_populates="course")
    
    def __repr__(self):
        return f"<Course(id={self.id}, title='{self.title}', tenant_id={self.tenant_id})>"
    
    @property
    def chapter_count(self) -> int:
        """Get number of chapters in the course"""
        return len(self.content.get("chapters", []))
    
    @property
    def total_slides(self) -> int:
        """Get total number of slides across all chapters"""
        total = 0
        for chapter in self.content.get("chapters", []):
            total += len(chapter.get("slides", []))
        return total