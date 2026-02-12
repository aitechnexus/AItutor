"""
User service for managing users within tenant boundaries
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_
from sqlalchemy.orm import selectinload

from ..models.user import User
from ..models.tenant import Tenant
from ..schemas.user import UserCreate, UserUpdate, UserResponse
from ..core.security import get_password_hash
from ..core.exceptions import (
    UserNotFoundError, UserAlreadyExistsError, TenantNotFoundError,
    TenantIsolationViolationError
)

class UserService:
    """Service for user management operations with tenant isolation"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_user(self, tenant_id: UUID, user_data: UserCreate) -> User:
        """Create a new user within a tenant"""
        # Verify tenant exists and is active
        tenant_result = await self.db.execute(
            select(Tenant).where(Tenant.id == tenant_id, Tenant.is_active == True)
        )
        tenant = tenant_result.scalar_one_or_none()
        
        if not tenant:
            raise TenantNotFoundError(f"Tenant {tenant_id} not found")
        
        # Check if user already exists in this tenant
        existing_user = await self.get_user_by_email(tenant_id, user_data.email)
        if existing_user:
            raise UserAlreadyExistsError(f"User with email '{user_data.email}' already exists in tenant")
        
        # Create new user
        user = User(
            tenant_id=tenant_id,
            email=user_data.email,
            password_hash=get_password_hash(user_data.password),
            role=user_data.role,
            profile=user_data.profile or {}
        )
        
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        
        return user
    
    async def get_user(self, tenant_id: UUID, user_id: UUID) -> Optional[User]:
        """Get user by ID within tenant boundary"""
        result = await self.db.execute(
            select(User).where(
                and_(
                    User.id == user_id,
                    User.tenant_id == tenant_id,
                    User.is_active == True
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def get_user_by_email(self, tenant_id: UUID, email: str) -> Optional[User]:
        """Get user by email within tenant boundary"""
        result = await self.db.execute(
            select(User).where(
                and_(
                    User.email == email,
                    User.tenant_id == tenant_id,
                    User.is_active == True
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def update_user(self, tenant_id: UUID, user_id: UUID, updates: UserUpdate) -> User:
        """Update user information within tenant boundary"""
        user = await self.get_user(tenant_id, user_id)
        if not user:
            raise UserNotFoundError(f"User {user_id} not found in tenant {tenant_id}")
        
        update_data = updates.dict(exclude_unset=True)
        
        # Hash password if provided
        if "password" in update_data:
            update_data["password_hash"] = get_password_hash(update_data.pop("password"))
        
        await self.db.execute(
            update(User)
            .where(and_(User.id == user_id, User.tenant_id == tenant_id))
            .values(**update_data)
        )
        
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    async def delete_user(self, tenant_id: UUID, user_id: UUID) -> bool:
        """Soft delete user within tenant boundary"""
        user = await self.get_user(tenant_id, user_id)
        if not user:
            raise UserNotFoundError(f"User {user_id} not found in tenant {tenant_id}")
        
        await self.db.execute(
            update(User)
            .where(and_(User.id == user_id, User.tenant_id == tenant_id))
            .values(is_active=False)
        )
        
        await self.db.commit()
        return True
    
    async def list_users(self, tenant_id: UUID, skip: int = 0, limit: int = 100, role: Optional[str] = None) -> List[User]:
        """List users within tenant boundary"""
        query = select(User).where(
            and_(
                User.tenant_id == tenant_id,
                User.is_active == True
            )
        )
        
        if role:
            query = query.where(User.role == role)
        
        query = query.offset(skip).limit(limit).order_by(User.created_at.desc())
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_user_with_stats(self, tenant_id: UUID, user_id: UUID) -> Optional[Dict[str, Any]]:
        """Get user with usage statistics within tenant boundary"""
        user = await self.get_user(tenant_id, user_id)
        if not user:
            return None
        
        # Load relationships for stats
        result = await self.db.execute(
            select(User)
            .options(
                selectinload(User.courses),
                selectinload(User.tutoring_sessions)
            )
            .where(and_(User.id == user_id, User.tenant_id == tenant_id))
        )
        user_with_relations = result.scalar_one_or_none()
        
        if not user_with_relations:
            return None
        
        return {
            "user": user_with_relations,
            "stats": {
                "total_courses": len(user_with_relations.courses),
                "total_sessions": len(user_with_relations.tutoring_sessions),
                "active_courses": len([c for c in user_with_relations.courses if c.is_published])
            }
        }
    
    async def validate_user_tenant(self, user_id: UUID, tenant_id: UUID) -> bool:
        """Validate that user belongs to the specified tenant"""
        result = await self.db.execute(
            select(User).where(
                and_(
                    User.id == user_id,
                    User.tenant_id == tenant_id,
                    User.is_active == True
                )
            )
        )
        user = result.scalar_one_or_none()
        return user is not None
    
    async def change_user_role(self, tenant_id: UUID, user_id: UUID, new_role: str) -> User:
        """Change user role within tenant (admin operation)"""
        valid_roles = {"tenant_admin", "teacher", "student", "parent"}
        if new_role not in valid_roles:
            raise ValueError(f"Invalid role. Must be one of: {valid_roles}")
        
        user = await self.get_user(tenant_id, user_id)
        if not user:
            raise UserNotFoundError(f"User {user_id} not found in tenant {tenant_id}")
        
        await self.db.execute(
            update(User)
            .where(and_(User.id == user_id, User.tenant_id == tenant_id))
            .values(role=new_role)
        )
        
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    async def get_tenant_admins(self, tenant_id: UUID) -> List[User]:
        """Get all tenant administrators for a tenant"""
        result = await self.db.execute(
            select(User).where(
                and_(
                    User.tenant_id == tenant_id,
                    User.role == "tenant_admin",
                    User.is_active == True
                )
            )
        )
        return result.scalars().all()