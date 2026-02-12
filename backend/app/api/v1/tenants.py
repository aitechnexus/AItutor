"""
Tenant/Account management API endpoints - simplified for admin/superadmin roles
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from ...core.database import get_db
from ...models.tenant import Tenant
from ...models.user import User
from ...api.dependencies import get_tenant_context, get_current_user, require_admin, require_superadmin, TenantContext

router = APIRouter(tags=["tenants"])


@router.get("/me")
async def get_current_tenant(
    tenant_context: TenantContext = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db)
):
    """Get current tenant/account information"""
    # Superadmins don't have a tenant
    if tenant_context.user_role == "superadmin":
        return {
            "id": None,
            "name": "Platform Administration",
            "domain": "platform",
            "subscription_plan": "enterprise",
            "settings": {},
            "is_active": True,
            "user_count": 0,
        }
    
    if not tenant_context.tenant_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No account associated")
    
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_context.tenant_id)
    )
    tenant = result.scalar_one_or_none()
    
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    
    # Count users in tenant
    user_count_result = await db.execute(
        select(func.count(User.id)).where(
            User.tenant_id == tenant.id,
            User.is_active == True
        )
    )
    user_count = user_count_result.scalar() or 0
    
    return {
        "id": str(tenant.id),
        "name": tenant.name,
        "domain": tenant.domain,
        "subscription_plan": tenant.subscription_plan,
        "settings": tenant.settings or {},
        "is_active": tenant.is_active,
        "user_count": user_count,
        "created_at": tenant.created_at.isoformat() if tenant.created_at else None,
    }


@router.put("/me")
async def update_current_tenant(
    name: Optional[str] = None,
    settings: Optional[dict] = None,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Update current tenant/account (admin only)"""
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No account associated")
    
    result = await db.execute(
        select(Tenant).where(Tenant.id == current_user.tenant_id)
    )
    tenant = result.scalar_one_or_none()
    
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    
    if name:
        tenant.name = name
    if settings:
        tenant.settings = {**(tenant.settings or {}), **settings}
    
    await db.commit()
    await db.refresh(tenant)
    
    return {
        "id": str(tenant.id),
        "name": tenant.name,
        "domain": tenant.domain,
        "subscription_plan": tenant.subscription_plan,
        "settings": tenant.settings or {},
        "is_active": tenant.is_active,
    }


@router.get("/me/settings")
async def get_tenant_settings(
    tenant_context: TenantContext = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db)
):
    """Get current tenant settings"""
    if tenant_context.user_role == "superadmin":
        return {"settings": {}}
    
    if not tenant_context.tenant_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No account associated")
    
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_context.tenant_id)
    )
    tenant = result.scalar_one_or_none()
    
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    
    return {"settings": tenant.settings or {}}


@router.put("/me/settings")
async def update_tenant_settings(
    settings: dict,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Update current tenant settings (admin only)"""
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No account associated")
    
    result = await db.execute(
        select(Tenant).where(Tenant.id == current_user.tenant_id)
    )
    tenant = result.scalar_one_or_none()
    
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    
    tenant.settings = {**(tenant.settings or {}), **settings}
    await db.commit()
    
    return {"settings": tenant.settings}


# Superadmin endpoints for managing all tenants/accounts

@router.get("/")
async def list_all_tenants(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db)
):
    """List all tenants/accounts (superadmin only)"""
    result = await db.execute(
        select(Tenant)
        .where(Tenant.is_active == True)
        .offset(skip)
        .limit(limit)
        .order_by(Tenant.created_at.desc())
    )
    tenants = result.scalars().all()
    
    return [
        {
            "id": str(tenant.id),
            "name": tenant.name,
            "domain": tenant.domain,
            "subscription_plan": tenant.subscription_plan,
            "is_active": tenant.is_active,
            "created_at": tenant.created_at.isoformat() if tenant.created_at else None,
        }
        for tenant in tenants
    ]


@router.get("/{tenant_id}")
async def get_tenant_by_id(
    tenant_id: UUID,
    current_user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db)
):
    """Get tenant by ID (superadmin only)"""
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )
    tenant = result.scalar_one_or_none()
    
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    
    return {
        "id": str(tenant.id),
        "name": tenant.name,
        "domain": tenant.domain,
        "subscription_plan": tenant.subscription_plan,
        "settings": tenant.settings or {},
        "is_active": tenant.is_active,
        "created_at": tenant.created_at.isoformat() if tenant.created_at else None,
    }


@router.put("/{tenant_id}/subscription")
async def update_tenant_subscription(
    tenant_id: UUID,
    subscription_plan: str,
    current_user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db)
):
    """Update tenant subscription plan (superadmin only)"""
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )
    tenant = result.scalar_one_or_none()
    
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    
    valid_plans = ["free", "basic", "premium", "enterprise"]
    if subscription_plan not in valid_plans:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid subscription plan. Must be one of: {', '.join(valid_plans)}"
        )
    
    tenant.subscription_plan = subscription_plan
    await db.commit()
    
    return {
        "id": str(tenant.id),
        "name": tenant.name,
        "subscription_plan": tenant.subscription_plan,
        "message": f"Subscription updated to {subscription_plan}"
    }