"""
Course Service - Business Logic for Course Management

Handles all course-related operations with tenant isolation and quota enforcement.
"""

from uuid import UUID, uuid4
from typing import List, Optional, Dict, Any
from datetime import datetime

from ..core.exceptions import NotFoundError, PermissionDeniedError, QuotaExceededError
from ..services.mcp_tools.databricks_tool import DatabricksTool
from ..schemas.auth import TenantContext


class CourseService:
    """Service for managing courses with tenant isolation"""
    
    def __init__(self, databricks_tool: DatabricksTool, audit_service=None):
        self.db = databricks_tool
        self.audit_service = audit_service
    
    async def create_course(
        self,
        context: TenantContext,
        title: str,
        description: str,
        grade_level: str,
        subject: str,
        status: str = "draft"
    ) -> Dict[str, Any]:
        """Create a new course"""
        course_id = uuid4()
        
        # Insert course
        await self.db.execute(
            context=context,
            params={
                "sql": """
                    INSERT INTO courses (
                        id, tenant_id, user_id, title, description,
                        grade_level, subject, status, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, current_timestamp(), current_timestamp())
                """,
                "params": [
                    str(course_id),
                    str(context.tenant_id),
                    str(context.user_id),
                    title,
                    description,
                    grade_level,
                    subject,
                    status
                ]
            }
        )
        
        # Audit log
        if self.audit_service:
            await self.audit_service.log(
                context=context,
                action="course_created",
                resource_type="course",
                resource_id=str(course_id),
                details={"title": title, "grade_level": grade_level}
            )
        
        return {
            "id": str(course_id),
            "tenant_id": str(context.tenant_id),
            "user_id": str(context.user_id),
            "title": title,
            "description": description,
            "grade_level": grade_level,
            "subject": subject,
            "status": status,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
    
    async def get_course(
        self,
        context: TenantContext,
        course_id: UUID
    ) -> Optional[Dict[str, Any]]:
        """Get a course by ID with tenant isolation"""
        result = await self.db.execute(
            context=context,
            params={
                "sql": """
                    SELECT id, tenant_id, user_id, title, description,
                           grade_level, subject, status, content, outline,
                           created_at, updated_at
                    FROM courses
                    WHERE id = ? AND tenant_id = ?
                """,
                "params": [str(course_id), str(context.tenant_id)]
            }
        )
        
        if not result or len(result) == 0:
            return None
        
        return result[0]
    
    async def list_courses(
        self,
        context: TenantContext,
        status: Optional[str] = None,
        grade_level: Optional[str] = None,
        subject: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """List courses with optional filters"""
        # Build query with filters
        where_clauses = ["tenant_id = ?"]
        params = [str(context.tenant_id)]
        
        if status:
            where_clauses.append("status = ?")
            params.append(status)
        
        if grade_level:
            where_clauses.append("grade_level = ?")
            params.append(grade_level)
        
        if subject:
            where_clauses.append("subject = ?")
            params.append(subject)
        
        where_sql = " AND ".join(where_clauses)
        
        # Add pagination
        params.extend([limit, skip])
        
        result = await self.db.execute(
            context=context,
            params={
                "sql": f"""
                    SELECT id, tenant_id, user_id, title, description,
                           grade_level, subject, status, created_at, updated_at
                    FROM courses
                    WHERE {where_sql}
                    ORDER BY created_at DESC
                    LIMIT ? OFFSET ?
                """,
                "params": params
            }
        )
        
        return result or []
    
    async def update_course(
        self,
        context: TenantContext,
        course_id: UUID,
        updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update a course"""
        # Verify ownership
        course = await self.get_course(context, course_id)
        if not course:
            raise NotFoundError(f"Course {course_id} not found")
        
        # Build update query
        update_fields = []
        params = []
        
        allowed_fields = ["title", "description", "grade_level", "subject", "status", "content", "outline"]
        for field in allowed_fields:
            if field in updates:
                update_fields.append(f"{field} = ?")
                params.append(updates[field])
        
        if not update_fields:
            return course
        
        # Add updated_at
        update_fields.append("updated_at = current_timestamp()")
        
        # Add WHERE clause params
        params.extend([str(course_id), str(context.tenant_id)])
        
        await self.db.execute(
            context=context,
            params={
                "sql": f"""
                    UPDATE courses
                    SET {", ".join(update_fields)}
                    WHERE id = ? AND tenant_id = ?
                """,
                "params": params
            }
        )
        
        # Audit log
        if self.audit_service:
            await self.audit_service.log(
                context=context,
                action="course_updated",
                resource_type="course",
                resource_id=str(course_id),
                details={"fields": list(updates.keys())}
            )
        
        # Return updated course
        return await self.get_course(context, course_id)
    
    async def delete_course(
        self,
        context: TenantContext,
        course_id: UUID
    ) -> bool:
        """Soft delete a course"""
        # Verify ownership
        course = await self.get_course(context, course_id)
        if not course:
            raise NotFoundError(f"Course {course_id} not found")
        
        # Soft delete
        await self.db.execute(
            context=context,
            params={
                "sql": """
                    UPDATE courses
                    SET status = 'deleted', updated_at = current_timestamp()
                    WHERE id = ? AND tenant_id = ?
                """,
                "params": [str(course_id), str(context.tenant_id)]
            }
        )
        
        # Audit log
        if self.audit_service:
            await self.audit_service.log(
                context=context,
                action="course_deleted",
                resource_type="course",
                resource_id=str(course_id),
                details={"title": course.get("title")}
            )
        
        return True
    
    async def create_version(
        self,
        context: TenantContext,
        course_id: UUID,
        version_number: int,
        content: str,
        changes: str
    ) -> Dict[str, Any]:
        """Create a version history entry"""
        version_id = uuid4()
        
        await self.db.execute(
            context=context,
            params={
                "sql": """
                    INSERT INTO course_versions (
                        id, course_id, tenant_id, version_number,
                        content, changes, created_by, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, current_timestamp())
                """,
                "params": [
                    str(version_id),
                    str(course_id),
                    str(context.tenant_id),
                    version_number,
                    content,
                    changes,
                    str(context.user_id)
                ]
            }
        )
        
        return {
            "id": str(version_id),
            "course_id": str(course_id),
            "version_number": version_number,
            "content": content,
            "changes": changes,
            "created_by": str(context.user_id),
            "created_at": datetime.utcnow().isoformat()
        }
    
    async def get_versions(
        self,
        context: TenantContext,
        course_id: UUID
    ) -> List[Dict[str, Any]]:
        """Get version history for a course"""
        result = await self.db.execute(
            context=context,
            params={
                "sql": """
                    SELECT id, course_id, version_number, changes,
                           created_by, created_at
                    FROM course_versions
                    WHERE course_id = ? AND tenant_id = ?
                    ORDER BY version_number DESC
                """,
                "params": [str(course_id), str(context.tenant_id)]
            }
        )
        
        return result or []
