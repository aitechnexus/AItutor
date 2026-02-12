"""
API dependencies for authentication and authorization
Simplified for superadmin and admin roles
"""
from typing import Optional
from uuid import UUID
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import jwt
from datetime import datetime

from ..core.database import get_db
from ..models.user import User
from ..models.tenant import Tenant
from ..services.stripe_service import StripeService
from ..core.security import verify_token
from ..core.exceptions import AuthenticationError, AuthorizationError

security = HTTPBearer()


class TenantContext:
    """Tenant context for request processing"""
    def __init__(
        self,
        tenant_id: Optional[UUID],
        tenant: Optional[Tenant] = None,
        user_id: Optional[UUID] = None,
        user_role: Optional[str] = None,
        tenant_domain: Optional[str] = None,
        subscription_plan: Optional[str] = None
    ):
        self.tenant_id = tenant_id
        self.tenant = tenant
        self.user_id = user_id
        self.user_role = user_role
        self.tenant_domain = tenant_domain
        self.subscription_plan = subscription_plan


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current authenticated user"""
    try:
        token = credentials.credentials
        payload = verify_token(token)
        user_id = payload.get("sub")
        
        if not user_id:
            raise AuthenticationError("Invalid token")
        
        result = await db.execute(
            select(User).where(User.id == UUID(user_id))
        )
        user = result.scalar_one_or_none()
        
        if not user or not user.is_active:
            raise AuthenticationError("User not found or inactive")
        
        return user
        
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_tenant_context(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> TenantContext:
    """Get tenant context from current user"""
    # Superadmins don't need a tenant
    if current_user.role == "superadmin":
        return TenantContext(
            tenant_id=None,
            tenant=None,
            user_id=current_user.id,
            user_role=current_user.role,
            tenant_domain=None,
            subscription_plan="enterprise"  # Superadmins have full access
        )
    
    # Regular admins must have a tenant
    if not current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User not associated with any account"
        )
    
    # Get tenant information
    result = await db.execute(
        select(Tenant).where(Tenant.id == current_user.tenant_id)
    )
    tenant = result.scalar_one_or_none()
    
    if not tenant or not tenant.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account not found or inactive"
        )
    
    return TenantContext(
        tenant_id=current_user.tenant_id,
        tenant=tenant,
        user_id=current_user.id,
        user_role=current_user.role,
        tenant_domain=tenant.domain,
        subscription_plan=tenant.subscription_plan
    )


def require_role(*required_roles: str):
    """Dependency factory for role-based access control - accepts multiple roles"""
    async def role_checker(
        tenant_context: TenantContext = Depends(get_tenant_context)
    ) -> TenantContext:
        if tenant_context.user_role not in required_roles and tenant_context.user_role != "superadmin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {', '.join(required_roles)}"
            )
        return tenant_context
    
    return role_checker


def require_subscription(*required_plans: str):
    """Dependency factory for subscription-based access control"""
    async def subscription_checker(
        tenant_context: TenantContext = Depends(get_tenant_context)
    ) -> TenantContext:
        # Superadmins always have access
        if tenant_context.user_role == "superadmin":
            return tenant_context
        
        if tenant_context.subscription_plan not in required_plans:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This feature requires one of: {', '.join(required_plans)} subscription"
            )
        return tenant_context
    
    return subscription_checker


def require_permission(permission: str):
    """Dependency factory for permission-based access control (simplified for admin/superadmin)"""
    async def permission_checker(
        tenant_context: TenantContext = Depends(get_tenant_context)
    ) -> TenantContext:
        # Superadmins have all permissions
        if tenant_context.user_role == "superadmin":
            return tenant_context
        
        # Admins have all permissions for their tenant
        if tenant_context.user_role == "admin":
            return tenant_context
        
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    return permission_checker


async def require_superadmin(
    current_user: User = Depends(get_current_user)
) -> User:
    """Require superadmin role"""
    if current_user.role != "superadmin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super admin access required"
        )
    return current_user


async def require_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """Require admin role (or superadmin)"""
    if current_user.role not in ["superadmin", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user


# Service dependencies
async def get_stripe_service(db: AsyncSession = Depends(get_db)) -> StripeService:
    """Get StripeService instance"""
    return StripeService(db_session=db)


# Backward compatibility aliases
require_super_admin = require_superadmin
require_tenant_admin = require_admin


async def get_current_super_admin_user(
    current_user: User = Depends(require_superadmin)
) -> User:
    """Get current super admin user (alias for require_superadmin)"""
    return current_user