"""
Authentication service with simplified user-based multitenancy
"""
from typing import Optional, Dict, Any, List
from uuid import UUID
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from ..models.user import User
from ..models.tenant import Tenant
from ..models.api_key import APIKey
from ..schemas.auth import UserLogin, TokenResponse, APIKeyCreate, UserRegistration
from ..schemas.tenant import TenantCreate
from ..core.security import (
    verify_password, get_password_hash, create_access_token, 
    verify_token, generate_api_key, hash_api_key, verify_api_key
)
from ..core.exceptions import (
    AuthenticationError, TenantNotFoundError, UserNotFoundError, UserAlreadyExistsError
)


class AuthService:
    """Service for authentication and authorization operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def authenticate_user(self, email: str, password: str) -> TokenResponse:
        """Authenticate user by email and password only - no tenant domain required"""
        # Find user by email
        user_result = await self.db.execute(
            select(User).where(User.email == email, User.is_active == True)
        )
        user = user_result.scalar_one_or_none()
        
        if not user or not verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid email or password")
        
        # Update last login
        await self.db.execute(
            update(User)
            .where(User.id == user.id)
            .values(last_login=datetime.utcnow())
        )
        await self.db.commit()
        
        # Get tenant info if user has one
        tenant = None
        if user.tenant_id:
            tenant_result = await self.db.execute(
                select(Tenant).where(Tenant.id == user.tenant_id, Tenant.is_active == True)
            )
            tenant = tenant_result.scalar_one_or_none()
        
        # Create access token
        token_data = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
            "tenant_id": str(user.tenant_id) if user.tenant_id else None,
            "subscription_plan": tenant.subscription_plan if tenant else ("enterprise" if user.is_superadmin else "free")
        }
        
        access_token = create_access_token(token_data)
        
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            user_id=user.id,
            tenant_id=user.tenant_id,
            role=user.role,
            subscription_plan=tenant.subscription_plan if tenant else ("enterprise" if user.is_superadmin else "free")
        )

    async def register_user(self, registration: UserRegistration) -> TokenResponse:
        """Register a new user with their own tenant (organization)"""
        # Check if user already exists
        existing_user = await self.db.execute(
            select(User).where(User.email == registration.email)
        )
        if existing_user.scalar_one_or_none():
            raise UserAlreadyExistsError(f"User with email '{registration.email}' already exists")
        
        # Create tenant for the user (their organization/account)
        tenant = Tenant(
            name=registration.organization_name or f"{registration.email.split('@')[0]}'s Organization",
            domain=registration.email.replace('@', '-').replace('.', '-'),  # Auto-generate domain from email
            subscription_plan="free"  # Start with free plan
        )
        self.db.add(tenant)
        await self.db.flush()  # Get tenant ID
        
        # Create user as admin of their tenant
        user = User(
            email=registration.email,
            password_hash=get_password_hash(registration.password),
            full_name=registration.full_name,
            role="admin",
            tenant_id=tenant.id
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        await self.db.refresh(tenant)
        
        # Create access token
        token_data = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
            "tenant_id": str(tenant.id),
            "subscription_plan": tenant.subscription_plan
        }
        
        access_token = create_access_token(token_data)
        
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            user_id=user.id,
            tenant_id=tenant.id,
            role=user.role,
            subscription_plan=tenant.subscription_plan
        )
    
    async def validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Validate JWT token and return payload"""
        payload = verify_token(token)
        if not payload:
            return None
        
        # Verify user still exists and is active
        user_id = UUID(payload.get("sub"))
        
        user_result = await self.db.execute(
            select(User).where(
                User.id == user_id,
                User.is_active == True
            )
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            return None
        
        return payload
    
    async def authorize_action(self, user_id: UUID, action: str, resource: str) -> bool:
        """Authorize user action based on role and subscription"""
        user_result = await self.db.execute(
            select(User).where(
                User.id == user_id,
                User.is_active == True
            )
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            return False
        
        # Superadmins can do everything
        if user.role == "superadmin":
            return True
        
        # Admins can manage their own tenant
        if user.role == "admin":
            # Check subscription for premium features
            subscription = user.subscription_plan
            
            # Basic actions allowed for all admins
            basic_actions = ["view_dashboard", "manage_settings", "view_users"]
            if action in basic_actions:
                return True
            
            # Premium actions require paid subscription
            premium_actions = ["ai_generation", "bulk_operations", "advanced_analytics"]
            if action in premium_actions:
                return subscription in ["premium", "enterprise"]
            
            # Enterprise actions
            enterprise_actions = ["api_access", "custom_integrations", "white_labeling"]
            if action in enterprise_actions:
                return subscription == "enterprise"
        
        return False
    
    async def create_api_key(self, user_id: UUID, api_key_data: APIKeyCreate) -> Dict[str, Any]:
        """Create API key for user's tenant"""
        # Get user and their tenant
        user_result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_active == True)
        )
        user = user_result.scalar_one_or_none()
        
        if not user or not user.tenant_id:
            raise AuthenticationError("User or tenant not found")
        
        # Generate API key
        api_key = generate_api_key()
        key_hash = hash_api_key(api_key)
        
        # Create API key record
        api_key_record = APIKey(
            tenant_id=user.tenant_id,
            key_hash=key_hash,
            name=api_key_data.name,
            permissions=api_key_data.permissions,
            expires_at=api_key_data.expires_at
        )
        
        self.db.add(api_key_record)
        await self.db.commit()
        await self.db.refresh(api_key_record)
        
        return {
            "api_key": api_key,  # Return plain key only once
            "key_id": api_key_record.id,
            "name": api_key_record.name,
            "permissions": api_key_record.permissions,
            "expires_at": api_key_record.expires_at
        }
    
    async def validate_api_key(self, api_key: str) -> Optional[Dict[str, Any]]:
        """Validate API key and return associated tenant/permissions"""
        key_hash = hash_api_key(api_key)
        
        result = await self.db.execute(
            select(APIKey, Tenant)
            .join(Tenant, APIKey.tenant_id == Tenant.id)
            .where(
                APIKey.key_hash == key_hash,
                APIKey.is_active == True,
                Tenant.is_active == True
            )
        )
        
        row = result.first()
        if not row:
            return None
        
        api_key_record, tenant = row
        
        # Check if key is expired
        if api_key_record.is_expired:
            return None
        
        return {
            "api_key_id": api_key_record.id,
            "tenant_id": tenant.id,
            "tenant_domain": tenant.domain,
            "permissions": api_key_record.permissions,
            "subscription_plan": tenant.subscription_plan,
            "expires_at": api_key_record.expires_at
        }
    
    async def revoke_api_key(self, user_id: UUID, api_key_id: UUID) -> bool:
        """Revoke an API key"""
        # Get user's tenant
        user_result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_active == True)
        )
        user = user_result.scalar_one_or_none()
        
        if not user or not user.tenant_id:
            return False
        
        await self.db.execute(
            update(APIKey)
            .where(APIKey.id == api_key_id, APIKey.tenant_id == user.tenant_id)
            .values(is_active=False)
        )
        
        await self.db.commit()
        return True
    
    async def list_api_keys(self, user_id: UUID) -> List[Dict[str, Any]]:
        """List API keys for user's tenant (without the actual keys)"""
        # Get user's tenant
        user_result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_active == True)
        )
        user = user_result.scalar_one_or_none()
        
        if not user or not user.tenant_id:
            return []
        
        result = await self.db.execute(
            select(APIKey)
            .where(APIKey.tenant_id == user.tenant_id, APIKey.is_active == True)
            .order_by(APIKey.created_at.desc())
        )
        
        api_keys = result.scalars().all()
        
        return [
            {
                "id": key.id,
                "name": key.name,
                "permissions": key.permissions,
                "expires_at": key.expires_at,
                "created_at": key.created_at,
                "is_expired": key.is_expired
            }
            for key in api_keys
        ]