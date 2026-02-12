"""
User management API endpoints - simplified for admin/superadmin roles
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ...core.database import get_db
from ...models.user import User
from ...models.tenant import Tenant
from ...api.dependencies import get_tenant_context, get_current_user, require_admin, TenantContext
from ...core.security import get_password_hash

router = APIRouter(tags=["users"])


@router.get("/me")
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user information"""
    # Get tenant info if user has one
    tenant = None
    if current_user.tenant_id:
        result = await db.execute(
            select(Tenant).where(Tenant.id == current_user.tenant_id)
        )
        tenant = result.scalar_one_or_none()
    
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "tenant_id": str(current_user.tenant_id) if current_user.tenant_id else None,
        "subscription_plan": tenant.subscription_plan if tenant else ("enterprise" if current_user.role == "superadmin" else "free"),
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        "last_login": current_user.last_login.isoformat() if current_user.last_login else None,
    }


@router.get("/")
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    tenant_context: TenantContext = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db)
):
    """List users in the tenant"""
    # Superadmins can see all users, admins see their tenant's users
    if tenant_context.user_role == "superadmin":
        query = select(User).where(User.is_active == True)
    else:
        if not tenant_context.tenant_id:
            return []
        query = select(User).where(
            User.tenant_id == tenant_context.tenant_id,
            User.is_active == True
        )
    
    query = query.offset(skip).limit(limit).order_by(User.created_at.desc())
    result = await db.execute(query)
    users = result.scalars().all()
    
    return [
        {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "tenant_id": str(user.tenant_id) if user.tenant_id else None,
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "last_login": user.last_login.isoformat() if user.last_login else None,
        }
        for user in users
    ]


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_user(
    email: str,
    password: str,
    full_name: Optional[str] = None,
    role: str = "admin",
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Create a new user (admin only - creates user in same tenant)"""
    # Check if email already exists
    existing = await db.execute(
        select(User).where(User.email == email)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists"
        )
    
    # Create new user in same tenant as admin
    new_user = User(
        email=email,
        password_hash=get_password_hash(password),
        full_name=full_name,
        role=role if current_user.role == "superadmin" else "admin",  # Only superadmin can create superadmins
        tenant_id=current_user.tenant_id
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    return {
        "id": str(new_user.id),
        "email": new_user.email,
        "full_name": new_user.full_name,
        "role": new_user.role,
        "tenant_id": str(new_user.tenant_id) if new_user.tenant_id else None,
    }


@router.get("/{user_id}")
async def get_user(
    user_id: UUID,
    tenant_context: TenantContext = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db)
):
    """Get user by ID"""
    # Build query based on role
    if tenant_context.user_role == "superadmin":
        query = select(User).where(User.id == user_id)
    else:
        query = select(User).where(
            User.id == user_id,
            User.tenant_id == tenant_context.tenant_id
        )
    
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "tenant_id": str(user.tenant_id) if user.tenant_id else None,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "last_login": user.last_login.isoformat() if user.last_login else None,
    }


@router.delete("/{user_id}")
async def delete_user(
    user_id: UUID,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Delete user (soft delete)"""
    # Build query based on role
    if current_user.role == "superadmin":
        query = select(User).where(User.id == user_id)
    else:
        query = select(User).where(
            User.id == user_id,
            User.tenant_id == current_user.tenant_id
        )
    
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    # Soft delete
    user.is_active = False
    await db.commit()
    
    return {"message": "User deleted successfully"}