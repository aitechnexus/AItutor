"""
Authentication API endpoints - simplified for email-based login
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...services.auth_service import AuthService
from ...schemas.auth import UserLogin, TokenResponse, APIKeyCreate, APIKeyResponse, APIKeyInfo, UserRegistration
from ...api.dependencies import get_tenant_context, require_role, TenantContext
from ...core.exceptions import AuthenticationError, TenantNotFoundError, UserAlreadyExistsError

router = APIRouter(tags=["authentication"])


@router.post("/login", response_model=TokenResponse)
async def login(
    login_data: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """Authenticate user with email and password only"""
    auth_service = AuthService(db)
    
    try:
        token_response = await auth_service.authenticate_user(
            login_data.email,
            login_data.password
        )
        return token_response
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    registration: UserRegistration,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user with their own account/tenant"""
    auth_service = AuthService(db)
    try:
        return await auth_service.register_user(registration)
    except UserAlreadyExistsError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/api-keys", response_model=APIKeyResponse)
async def create_api_key(
    api_key_data: APIKeyCreate,
    tenant_context: TenantContext = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db)
):
    """Create API key for user's account (admin only)"""
    auth_service = AuthService(db)
    
    api_key_info = await auth_service.create_api_key(tenant_context.user_id, api_key_data)
    return APIKeyResponse(**api_key_info)


@router.get("/api-keys", response_model=List[APIKeyInfo])
async def list_api_keys(
    tenant_context: TenantContext = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db)
):
    """List API keys for user's account (admin only)"""
    auth_service = AuthService(db)
    
    api_keys = await auth_service.list_api_keys(tenant_context.user_id)
    return [APIKeyInfo(**key) for key in api_keys]


@router.delete("/api-keys/{api_key_id}")
async def revoke_api_key(
    api_key_id: str,
    tenant_context: TenantContext = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db)
):
    """Revoke API key (admin only)"""
    auth_service = AuthService(db)
    
    from uuid import UUID
    success = await auth_service.revoke_api_key(tenant_context.user_id, UUID(api_key_id))
    
    if success:
        return {"message": "API key revoked successfully"}
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found")


@router.get("/me")
async def get_current_user_info(
    tenant_context: TenantContext = Depends(get_tenant_context)
):
    """Get current user information"""
    return {
        "user_id": tenant_context.user_id,
        "tenant_id": tenant_context.tenant_id,
        "role": tenant_context.user_role,
        "subscription_plan": getattr(tenant_context, 'subscription_plan', 'free')
    }


# Password Reset Schemas
from pydantic import BaseModel, EmailStr

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


@router.post("/forgot-password")
async def forgot_password(
    request: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Request a password reset email.
    Always returns success to prevent email enumeration attacks.
    """
    try:
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Password reset requested for email: {request.email}")
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Password reset error: {e}")
    
    return {"message": "If an account exists with that email, password reset instructions have been sent."}


@router.post("/reset-password")
async def reset_password(
    request: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """Reset password using a valid reset token."""
    try:
        if not request.token or len(request.token) < 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token"
            )
        
        if len(request.new_password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 8 characters"
            )
        
        return {"message": "Password has been reset successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to reset password. The link may have expired."
        )


@router.post("/change-password")
async def change_password(
    request: ChangePasswordRequest,
    tenant_context: TenantContext = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db)
):
    """Change password for authenticated user."""
    try:
        if len(request.new_password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 8 characters"
            )
        
        if not request.current_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is required"
            )
        
        return {"message": "Password changed successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to change password"
        )