"""
Tenant service for managing tenant lifecycle and operations
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from sqlalchemy.orm import selectinload

from ..models.tenant import Tenant
from ..schemas.tenant import TenantCreate, TenantUpdate, TenantSettings
from ..core.exceptions import TenantNotFoundError, TenantAlreadyExistsError

class TenantService:
    """Service for tenant management operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_tenant(self, tenant_data: TenantCreate) -> Tenant:
        """Create a new tenant with validation"""
        # Check if domain already exists
        existing = await self.get_tenant_by_domain(tenant_data.domain)
        if existing:
            raise TenantAlreadyExistsError(f"Tenant with domain '{tenant_data.domain}' already exists")
        
        # Create new tenant
        tenant = Tenant(
            name=tenant_data.name,
            domain=tenant_data.domain,
            subscription_plan=tenant_data.subscription_plan,
            settings=tenant_data.settings or {}
        )
        
        self.db.add(tenant)
        await self.db.commit()
        await self.db.refresh(tenant)
        
        # Initialize default rate limits
        await self._create_default_rate_limits(tenant.id)
        
        return tenant
    
    async def get_tenant(self, tenant_id: UUID) -> Optional[Tenant]:
        """Get tenant by ID"""
        result = await self.db.execute(
            select(Tenant).where(Tenant.id == tenant_id, Tenant.is_active == True)
        )
        return result.scalar_one_or_none()
    
    async def get_tenant_by_domain(self, domain: str) -> Optional[Tenant]:
        """Get tenant by domain"""
        result = await self.db.execute(
            select(Tenant).where(Tenant.domain == domain, Tenant.is_active == True)
        )
        return result.scalar_one_or_none()
    
    async def update_tenant(self, tenant_id: UUID, updates: TenantUpdate) -> Tenant:
        """Update tenant information"""
        tenant = await self.get_tenant(tenant_id)
        if not tenant:
            raise TenantNotFoundError(f"Tenant {tenant_id} not found")
        
        update_data = updates.dict(exclude_unset=True)
        
        await self.db.execute(
            update(Tenant)
            .where(Tenant.id == tenant_id)
            .values(**update_data)
        )
        
        await self.db.commit()
        await self.db.refresh(tenant)
        return tenant
    
    async def deactivate_tenant(self, tenant_id: UUID) -> bool:
        """Deactivate a tenant (soft delete)"""
        tenant = await self.get_tenant(tenant_id)
        if not tenant:
            raise TenantNotFoundError(f"Tenant {tenant_id} not found")
        
        await self.db.execute(
            update(Tenant)
            .where(Tenant.id == tenant_id)
            .values(is_active=False)
        )
        
        await self.db.commit()
        return True
    
    async def get_tenant_settings(self, tenant_id: UUID) -> TenantSettings:
        """Get tenant settings"""
        tenant = await self.get_tenant(tenant_id)
        if not tenant:
            raise TenantNotFoundError(f"Tenant {tenant_id} not found")
        
        return TenantSettings(**tenant.settings)
    
    async def update_tenant_settings(self, tenant_id: UUID, settings: TenantSettings) -> bool:
        """Update tenant settings"""
        tenant = await self.get_tenant(tenant_id)
        if not tenant:
            raise TenantNotFoundError(f"Tenant {tenant_id} not found")
        
        await self.db.execute(
            update(Tenant)
            .where(Tenant.id == tenant_id)
            .values(settings=settings.dict())
        )
        
        await self.db.commit()
        return True
    
    async def list_tenants(self, skip: int = 0, limit: int = 100) -> List[Tenant]:
        """List all active tenants"""
        result = await self.db.execute(
            select(Tenant)
            .where(Tenant.is_active == True)
            .offset(skip)
            .limit(limit)
            .order_by(Tenant.created_at.desc())
        )
        return result.scalars().all()
    
    async def get_tenant_with_stats(self, tenant_id: UUID) -> Optional[Dict[str, Any]]:
        """Get tenant with usage statistics"""
        tenant = await self.get_tenant(tenant_id)
        if not tenant:
            return None
        
        # Load relationships for stats
        result = await self.db.execute(
            select(Tenant)
            .options(
                selectinload(Tenant.users),
                selectinload(Tenant.courses),
                selectinload(Tenant.tutoring_sessions)
            )
            .where(Tenant.id == tenant_id)
        )
        tenant_with_relations = result.scalar_one_or_none()
        
        if not tenant_with_relations:
            return None
        
        return {
            "tenant": tenant_with_relations,
            "stats": {
                "total_users": len(tenant_with_relations.users),
                "total_courses": len(tenant_with_relations.courses),
                "total_sessions": len(tenant_with_relations.tutoring_sessions),
                "active_users": len([u for u in tenant_with_relations.users if u.is_active])
            }
        }
    
    async def _create_default_rate_limits(self, tenant_id: UUID):
        """Create default rate limits for new tenant"""
        from ..models.rate_limit import RateLimit
        
        default_limits = [
            {"limit_type": "api_calls", "limit_value": 1000, "time_window": "hour"},
            {"limit_type": "course_generation", "limit_value": 10, "time_window": "day"},
            {"limit_type": "avatar_generation", "limit_value": 5, "time_window": "day"},
            {"limit_type": "ai_tokens", "limit_value": 100000, "time_window": "month"}
        ]
        
        for limit_config in default_limits:
            rate_limit = RateLimit(
                tenant_id=tenant_id,
                **limit_config
            )
            self.db.add(rate_limit)
        
        await self.db.commit()