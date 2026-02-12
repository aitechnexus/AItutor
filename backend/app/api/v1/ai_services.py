"""
AI Services API endpoints with multi-tenant isolation
"""
from typing import List, Dict, Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...core.exceptions import AIServiceError, RateLimitExceeded, TenantNotFoundError
from ...api.dependencies import get_current_user, get_tenant_context, TenantContext
from ...models.user import User
from ...models.tenant_ai_config import TenantAIConfig
from ...schemas.ai_config import (
    TenantAIConfigCreate, TenantAIConfigUpdate, TenantAIConfigResponse,
    AIUsageRequest, AIUsageResponse, AIServiceHealthCheck, TenantAIUsageSummary
)
from ...services.ai_service_proxy import AIServiceProxy, TenantAIConfig as AIConfig
from ...services.usage_tracking_service import UsageTrackingService
from ...services.rate_limiting_service import TenantRateLimitingService
from ...services.storage_service import TenantStorageService as StorageService
from sqlalchemy import select, update

router = APIRouter(prefix="/ai", tags=["AI Services"])

def validate_user_tenant(user_tenant_id: UUID, context_tenant_id: UUID):
    """Validate user belongs to the tenant context"""
    if user_tenant_id != context_tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: User does not belong to this tenant"
        )

@router.post("/generate-course", response_model=AIUsageResponse)
async def generate_course_content(
    request: AIUsageRequest,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate course content using AI services with tenant isolation"""
    
    # ✅ CORRECT - Validate tenant context
    validate_user_tenant(current_user.tenant_id, tenant_context.tenant_id)
    
    # Validate request
    if request.service != "gemini" or request.operation != "course_generation":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid service or operation for course generation"
        )
    
    prompt = request.input_data.get("prompt")
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Prompt is required for course generation"
        )
    
    try:
        # Initialize services with tenant context
        usage_service = UsageTrackingService(db)
        rate_limiter = TenantRateLimitingService(db)
        storage_service = StorageService()
        
        ai_proxy = AIServiceProxy(db, usage_service, rate_limiter, storage_service)
        
        # ✅ CORRECT - Always pass tenant_id for isolation
        result = await ai_proxy.generate_course_content(
            tenant_id=tenant_context.tenant_id,
            user_id=current_user.id,
            prompt=prompt,
            config=await _get_tenant_ai_config(db, tenant_context.tenant_id)
        )
        
        return AIUsageResponse(
            result=result.result,
            tokens_used=result.tokens_used,
            duration_seconds=result.duration_seconds,
            cost=float(result.cost),
            service=result.service,
            operation=result.operation
        )
        
    except RateLimitExceeded as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )
    except AIServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI service error: {str(e)}"
        )

@router.post("/tutoring-response", response_model=AIUsageResponse)
async def generate_tutoring_response(
    request: AIUsageRequest,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate tutoring response using AI services with tenant isolation"""
    
    # ✅ CORRECT - Validate tenant context
    validate_user_tenant(current_user.tenant_id, tenant_context.tenant_id)
    
    # Validate request
    if request.service != "gemini" or request.operation != "tutoring_response":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid service or operation for tutoring response"
        )
    
    conversation_context = request.input_data.get("conversation_context", [])
    if not conversation_context:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Conversation context is required for tutoring response"
        )
    
    try:
        # Initialize services with tenant context
        usage_service = UsageTrackingService(db)
        rate_limiter = TenantRateLimitingService(db)
        storage_service = StorageService()
        
        ai_proxy = AIServiceProxy(db, usage_service, rate_limiter, storage_service)
        
        # ✅ CORRECT - Always pass tenant_id for isolation
        result = await ai_proxy.generate_tutoring_response(
            tenant_id=tenant_context.tenant_id,
            user_id=current_user.id,
            conversation_context=conversation_context,
            config=await _get_tenant_ai_config(db, tenant_context.tenant_id)
        )
        
        return AIUsageResponse(
            result=result.result,
            tokens_used=result.tokens_used,
            duration_seconds=result.duration_seconds,
            cost=float(result.cost),
            service=result.service,
            operation=result.operation
        )
        
    except RateLimitExceeded as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )
    except AIServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI service error: {str(e)}"
        )

@router.post("/speech-to-text", response_model=AIUsageResponse)
async def process_speech_to_text(
    request: AIUsageRequest,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Process speech to text using Deepgram with tenant isolation"""
    
    # ✅ CORRECT - Validate tenant context
    validate_user_tenant(current_user.tenant_id, tenant_context.tenant_id)
    
    # Validate request
    if request.service != "deepgram" or request.operation != "speech_to_text":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid service or operation for speech to text"
        )
    
    audio_data = request.input_data.get("audio_data")
    if not audio_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Audio data is required for speech to text"
        )
    
    try:
        # Initialize services with tenant context
        usage_service = UsageTrackingService(db)
        rate_limiter = TenantRateLimitingService(db)
        storage_service = StorageService()
        
        ai_proxy = AIServiceProxy(db, usage_service, rate_limiter, storage_service)
        
        # Convert audio data (assuming base64 encoded)
        import base64
        audio_bytes = base64.b64decode(audio_data)
        
        # ✅ CORRECT - Always pass tenant_id for isolation
        result = await ai_proxy.process_speech_to_text(
            tenant_id=tenant_context.tenant_id,
            user_id=current_user.id,
            audio_data=audio_bytes,
            config=await _get_tenant_ai_config(db, tenant_context.tenant_id)
        )
        
        return AIUsageResponse(
            result=result.result,
            tokens_used=result.tokens_used,
            duration_seconds=result.duration_seconds,
            cost=float(result.cost),
            service=result.service,
            operation=result.operation
        )
        
    except RateLimitExceeded as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )
    except AIServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI service error: {str(e)}"
        )

@router.post("/text-to-speech", response_model=AIUsageResponse)
async def generate_text_to_speech(
    request: AIUsageRequest,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate speech from text using Cartesia with tenant isolation"""
    
    # ✅ CORRECT - Validate tenant context
    validate_user_tenant(current_user.tenant_id, tenant_context.tenant_id)
    
    # Validate request
    if request.service != "cartesia" or request.operation != "text_to_speech":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid service or operation for text to speech"
        )
    
    text = request.input_data.get("text")
    if not text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text is required for text to speech"
        )
    
    try:
        # Initialize services with tenant context
        usage_service = UsageTrackingService(db)
        rate_limiter = TenantRateLimitingService(db)
        storage_service = StorageService()
        
        ai_proxy = AIServiceProxy(db, usage_service, rate_limiter, storage_service)
        
        # ✅ CORRECT - Always pass tenant_id for isolation
        result = await ai_proxy.generate_text_to_speech(
            tenant_id=tenant_context.tenant_id,
            user_id=current_user.id,
            text=text,
            config=await _get_tenant_ai_config(db, tenant_context.tenant_id)
        )
        
        return AIUsageResponse(
            result=result.result,
            tokens_used=result.tokens_used,
            duration_seconds=result.duration_seconds,
            cost=float(result.cost),
            service=result.service,
            operation=result.operation
        )
        
    except RateLimitExceeded as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )
    except AIServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI service error: {str(e)}"
        )

@router.post("/generate-avatar", response_model=AIUsageResponse)
async def generate_avatar_video(
    request: AIUsageRequest,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate avatar video using Hedra with tenant-isolated S3 storage"""
    
    # ✅ CORRECT - Validate tenant context
    validate_user_tenant(current_user.tenant_id, tenant_context.tenant_id)
    
    # Validate request
    if request.service != "hedra" or request.operation != "avatar_generation":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid service or operation for avatar generation"
        )
    
    script = request.input_data.get("script")
    if not script:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Script is required for avatar generation"
        )
    
    avatar_image_path = request.input_data.get("avatar_image_path")
    
    try:
        # Initialize services with tenant context
        usage_service = UsageTrackingService(db)
        rate_limiter = TenantRateLimitingService(db)
        storage_service = StorageService()
        
        ai_proxy = AIServiceProxy(db, usage_service, rate_limiter, storage_service)
        
        # ✅ CORRECT - Always pass tenant_id for isolation
        # Video will be stored in tenant-prefixed S3 path
        result = await ai_proxy.generate_avatar_video(
            tenant_id=tenant_context.tenant_id,
            user_id=current_user.id,
            script=script,
            avatar_image_path=avatar_image_path,
            config=await _get_tenant_ai_config(db, tenant_context.tenant_id)
        )
        
        return AIUsageResponse(
            result=result.result,
            tokens_used=result.tokens_used,
            duration_seconds=result.duration_seconds,
            cost=float(result.cost),
            service=result.service,
            operation=result.operation
        )
        
    except RateLimitExceeded as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )
    except AIServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI service error: {str(e)}"
        )

@router.get("/config", response_model=TenantAIConfigResponse)
async def get_tenant_ai_config(
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get tenant AI configuration with proper isolation"""
    
    # ✅ CORRECT - Validate tenant context
    validate_user_tenant(current_user.tenant_id, tenant_context.tenant_id)
    
    # ✅ CORRECT - Query with tenant_id filtering
    result = await db.execute(
        select(TenantAIConfig).where(
            TenantAIConfig.tenant_id == tenant_context.tenant_id,
            TenantAIConfig.is_active == True
        )
    )
    
    config = result.scalar_one_or_none()
    if not config:
        # Create default configuration for tenant
        config = await _create_default_ai_config(db, tenant_context.tenant_id)
    
    return TenantAIConfigResponse(
        tenant_id=str(config.tenant_id),
        gemini_model=config.gemini_model,
        gemini_temperature=config.gemini_temperature,
        gemini_max_tokens=config.gemini_max_tokens,
        deepgram_model=config.deepgram_model,
        cartesia_voice_id=config.cartesia_voice_id,
        hedra_character_id=getattr(config, 'hedra_character_id', None),
        max_ai_calls_per_hour=config.max_ai_calls_per_hour,
        max_tokens_per_month=config.max_tokens_per_month,
        max_avatar_generations_per_day=config.max_avatar_generations_per_day,
        monthly_ai_budget=getattr(config, 'monthly_ai_budget', 100.0) or 100.0,
        fallback_enabled=True,
        fallback_config=None
    )

@router.put("/config", response_model=TenantAIConfigResponse)
async def update_tenant_ai_config(
    config_update: TenantAIConfigUpdate,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update tenant AI configuration with proper isolation"""
    
    # ✅ CORRECT - Validate tenant context
    validate_user_tenant(current_user.tenant_id, tenant_context.tenant_id)
    
    # Check if user has admin permissions
    if current_user.role not in ["tenant_admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only tenant administrators can update AI configuration"
        )
    
    # ✅ CORRECT - Query with tenant_id filtering
    result = await db.execute(
        select(TenantAIConfig).where(
            TenantAIConfig.tenant_id == tenant_context.tenant_id,
            TenantAIConfig.is_active == True
        )
    )
    
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AI configuration not found for tenant"
        )
    
    # Update configuration
    update_data = config_update.dict(exclude_unset=True)
    
    # ✅ CORRECT - Update with tenant_id filtering
    await db.execute(
        update(TenantAIConfig)
        .where(
            TenantAIConfig.tenant_id == tenant_context.tenant_id,
            TenantAIConfig.id == config.id
        )
        .values(**update_data)
    )
    
    await db.commit()
    await db.refresh(config)
    
    return TenantAIConfigResponse.from_orm(config)

@router.get("/usage-summary", response_model=TenantAIUsageSummary)
async def get_ai_usage_summary(
    period: str = "current_month",
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get AI usage summary for tenant with proper isolation"""
    
    # ✅ CORRECT - Validate tenant context
    validate_user_tenant(current_user.tenant_id, tenant_context.tenant_id)
    
    # Mock usage data - in production, this would query real usage metrics
    service_breakdown = {
        "gemini": {"calls": 450, "cost": 4.50, "tokens": 45000},
        "deepgram": {"calls": 120, "cost": 1.80, "tokens": 0},
        "cartesia": {"calls": 85, "cost": 2.55, "tokens": 0},
        "hedra": {"calls": 12, "cost": 6.00, "tokens": 0}
    }
    
    total_calls = sum(s["calls"] for s in service_breakdown.values())
    total_cost = sum(s["cost"] for s in service_breakdown.values())
    total_tokens = sum(s.get("tokens", 0) or 0 for s in service_breakdown.values())
    
    # Calculate budget utilization (assume 100 USD monthly budget)
    monthly_budget = 100.0
    budget_utilization = (total_cost / monthly_budget) * 100 if monthly_budget > 0 else 0
    
    return TenantAIUsageSummary(
        tenant_id=str(tenant_context.tenant_id),
        period=period,
        total_ai_calls=total_calls,
        total_tokens_used=total_tokens,
        total_cost=total_cost,
        avatar_generations=12,
        service_breakdown=service_breakdown,
        budget_utilization=budget_utilization,
        rate_limit_hits=3,
        trends={
            "calls": "stable",
            "tokens": "increasing",
            "cost": "stable"
        }
    )

@router.get("/health", response_model=List[AIServiceHealthCheck])
async def check_ai_services_health(
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Check health of AI services for tenant"""
    
    # ✅ CORRECT - Validate tenant context
    validate_user_tenant(current_user.tenant_id, tenant_context.tenant_id)
    
    # This would implement actual health checks for each service
    # For now, return mock health status
    from datetime import datetime
    
    services = ["gemini", "deepgram", "cartesia", "hedra"]
    health_checks = []
    
    for service in services:
        health_checks.append(AIServiceHealthCheck(
            service=service,
            status="healthy",  # Would be actual health check result
            response_time_ms=150.0,
            error_message=None,
            last_checked=datetime.utcnow().isoformat()
        ))
    
    return health_checks


# Helper functions

async def _get_tenant_ai_config(db: AsyncSession, tenant_id: UUID) -> AIConfig:
    """Get tenant AI configuration, create default if not exists"""
    
    # ✅ CORRECT - Query with tenant_id filtering
    result = await db.execute(
        select(TenantAIConfig).where(
            TenantAIConfig.tenant_id == tenant_id,
            TenantAIConfig.is_active == True
        )
    )
    
    config = result.scalar_one_or_none()
    if not config:
        config = await _create_default_ai_config(db, tenant_id)
    
    return AIConfig(
        tenant_id=config.tenant_id,
        gemini_model=config.gemini_model,
        gemini_temperature=config.gemini_temperature,
        gemini_max_tokens=config.gemini_max_tokens,
        cartesia_voice_id=config.cartesia_voice_id,
        deepgram_model=config.deepgram_model,
        max_ai_calls_per_hour=config.max_ai_calls_per_hour,
        max_avatar_generations_per_day=config.max_avatar_generations_per_day,
        max_tokens_per_month=config.max_tokens_per_month
    )

async def _create_default_ai_config(db: AsyncSession, tenant_id: UUID) -> TenantAIConfig:
    """Create default AI configuration for tenant"""
    
    config = TenantAIConfig(tenant_id=tenant_id)
    db.add(config)
    await db.commit()
    await db.refresh(config)
    
    return config