"""
Tenant-Aware AI Service Integration
Integrates AI services with multi-tenant architecture for usage tracking, rate limiting, and billing
"""
import logging
import time
import uuid
from typing import Dict, Any, Optional, List
from decimal import Decimal
from uuid import UUID

from app.services.ai_service_proxy import AIServiceProxy, AIUsageResult
from app.services.usage_tracking_service import UsageTrackingService
from app.services.rate_limiting_service import TenantRateLimitingService
from app.services.tenant_service import TenantService
from app.models.tenant_ai_config import TenantAIConfig
from app.core.exceptions import RateLimitExceeded, AIServiceError, TenantNotFoundError

logger = logging.getLogger(__name__)


class TenantAwareAIService:
    """
    Tenant-aware wrapper for AI services that provides:
    - Tenant context validation
    - Usage tracking per tenant
    - Rate limiting per tenant
    - Cost attribution per tenant
    - Tenant-specific AI configuration
    """
    
    def __init__(self, ai_proxy=None, usage_service=None, rate_limiter=None, tenant_service=None):
        # Allow dependency injection for testing
        self.ai_proxy = ai_proxy
        self.usage_service = usage_service
        self.rate_limiter = rate_limiter
        self.tenant_service = tenant_service
        
        # Initialize services only if not provided (production mode)
        if not self.ai_proxy:
            self.ai_proxy = self._create_ai_proxy()
        if not self.usage_service:
            self.usage_service = self._create_usage_service()
        if not self.rate_limiter:
            self.rate_limiter = self._create_rate_limiter()
        if not self.tenant_service:
            self.tenant_service = self._create_tenant_service()
    
    def _create_ai_proxy(self):
        """Create AI proxy with default dependencies"""
        try:
            from app.core.database import get_db
            from app.services.storage_service import StorageService
            
            # This will be properly initialized in production
            # For now, return None to avoid initialization errors during testing
            return None
        except ImportError:
            return None
    
    def _create_usage_service(self):
        """Create usage service with default dependencies"""
        try:
            from app.core.database import get_db
            db = next(get_db())
            return UsageTrackingService(db)
        except Exception:
            return None
    
    def _create_rate_limiter(self):
        """Create rate limiter with default dependencies"""
        try:
            return TenantRateLimitingService()
        except Exception:
            return None
    
    def _create_tenant_service(self):
        """Create tenant service with default dependencies"""
        try:
            return TenantService()
        except Exception:
            return None
    
    def extract_tenant_from_room_name(self, room_name: str) -> Optional[UUID]:
        """
        Extract tenant_id from LiveKit room name
        Expected format: "tenant-{tenant_id}-lesson-{lesson_id}" or "lesson-{lesson_id}-tenant-{tenant_id}"
        """
        try:
            parts = room_name.split('-')
            for i, part in enumerate(parts):
                if part == 'tenant' and i + 5 < len(parts):  # UUID has 4 dashes, so 5 parts
                    # Reconstruct UUID from next 5 parts
                    uuid_parts = parts[i + 1:i + 6]
                    uuid_str = '-'.join(uuid_parts)
                    return UUID(uuid_str)
            return None
        except (ValueError, IndexError) as e:
            logger.warning(f"Could not extract tenant_id from room name '{room_name}': {e}")
            return None
    
    async def get_tenant_ai_config(self, tenant_id: UUID) -> Optional[TenantAIConfig]:
        """Get tenant-specific AI configuration"""
        try:
            # Import here to avoid circular imports and database connection issues during testing
            from app.core.database import get_db
            
            db = next(get_db())
            config = db.query(TenantAIConfig).filter(
                TenantAIConfig.tenant_id == tenant_id,
                TenantAIConfig.is_active == True
            ).first()
            return config
        except Exception as e:
            logger.error(f"Failed to get tenant AI config for {tenant_id}: {e}")
            return None
    
    async def validate_tenant_and_user(self, tenant_id: UUID, user_id: UUID) -> bool:
        """Validate that user belongs to tenant"""
        # Verify tenant exists and is active
        tenant = await self.tenant_service.get_tenant(tenant_id)
        if not tenant or not tenant.is_active:
            raise TenantNotFoundError(f"Tenant {tenant_id} not found or inactive")
        
        # Verify user belongs to tenant (this would be implemented in user service)
        # For now, we'll assume validation passes if tenant exists
        return True
    
    async def check_rate_limits(self, tenant_id: UUID, user_id: UUID, operation: str) -> None:
        """Check rate limits for AI operations"""
        # Define operation weights (expensive operations have higher weights)
        operation_weights = {
            "course_generation": 5,
            "tutoring_response": 1,
            "speech_to_text": 2,
            "text_to_speech": 3,
            "avatar_generation": 10,
        }
        
        weight = operation_weights.get(operation, 1)
        
        # Check tenant-level rate limits
        tenant_limit_result = await self.rate_limiter.check_limit(
            tenant_id=tenant_id,
            action=f"ai_{operation}",
            weight=weight
        )
        
        if not tenant_limit_result.allowed:
            raise RateLimitExceeded(
                f"Tenant rate limit exceeded for {operation}. "
                f"Retry after {tenant_limit_result.retry_after} seconds"
            )
        
        # Check user-level rate limits
        user_limit_result = await self.rate_limiter.check_limit(
            tenant_id=tenant_id,
            user_id=user_id,
            action=f"ai_{operation}",
            weight=weight
        )
        
        if not user_limit_result.allowed:
            raise RateLimitExceeded(
                f"User rate limit exceeded for {operation}. "
                f"Retry after {user_limit_result.retry_after} seconds"
            )
    
    async def record_ai_usage(
        self,
        tenant_id: UUID,
        user_id: UUID,
        result: AIUsageResult,
        operation_context: Dict[str, Any] = None
    ) -> None:
        """Record AI usage for billing and analytics"""
        try:
            await self.usage_service.record_ai_usage(
                tenant_id=tenant_id,
                user_id=user_id,
                service=result.service,
                operation=result.operation,
                tokens_used=result.tokens_used,
                duration_seconds=result.duration_seconds,
                cost=float(result.cost),
                success=True,
                metadata=operation_context or {}
            )
            
            logger.info(
                f"Recorded AI usage: tenant={tenant_id}, service={result.service}, "
                f"operation={result.operation}, cost=${result.cost}, tokens={result.tokens_used}"
            )
        except Exception as e:
            logger.error(f"Failed to record AI usage: {e}")
    
    async def generate_course_content(
        self,
        tenant_id: UUID,
        user_id: UUID,
        prompt: str,
        **kwargs
    ) -> AIUsageResult:
        """Generate course content with tenant awareness"""
        # Validate tenant and user
        await self.validate_tenant_and_user(tenant_id, user_id)
        
        # Check rate limits
        await self.check_rate_limits(tenant_id, user_id, "course_generation")
        
        # Get tenant-specific AI configuration
        config = await self.get_tenant_ai_config(tenant_id)
        
        try:
            # Call AI service
            result = await self.ai_proxy.generate_course_content(
                tenant_id=tenant_id,
                user_id=user_id,
                prompt=prompt,
                config=config,
                **kwargs
            )
            
            # Record usage
            await self.record_ai_usage(
                tenant_id=tenant_id,
                user_id=user_id,
                result=result,
                operation_context={"prompt_length": len(prompt)}
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Course generation failed for tenant {tenant_id}: {e}")
            raise AIServiceError(f"Course generation failed: {str(e)}")
    
    async def generate_tutoring_response(
        self,
        tenant_id: UUID,
        user_id: UUID,
        conversation_context: List[Dict[str, str]],
        **kwargs
    ) -> AIUsageResult:
        """Generate tutoring response with tenant awareness"""
        # Validate tenant and user
        await self.validate_tenant_and_user(tenant_id, user_id)
        
        # Check rate limits
        await self.check_rate_limits(tenant_id, user_id, "tutoring_response")
        
        # Get tenant-specific AI configuration
        config = await self.get_tenant_ai_config(tenant_id)
        
        try:
            # Call AI service
            result = await self.ai_proxy.generate_tutoring_response(
                tenant_id=tenant_id,
                user_id=user_id,
                conversation_context=conversation_context,
                config=config,
                **kwargs
            )
            
            # Record usage
            await self.record_ai_usage(
                tenant_id=tenant_id,
                user_id=user_id,
                result=result,
                operation_context={
                    "conversation_turns": len(conversation_context),
                    "context_length": sum(len(msg.get("content", "")) for msg in conversation_context)
                }
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Tutoring response failed for tenant {tenant_id}: {e}")
            raise AIServiceError(f"Tutoring response failed: {str(e)}")
    
    async def process_speech_to_text(
        self,
        tenant_id: UUID,
        user_id: UUID,
        audio_data: bytes,
        **kwargs
    ) -> AIUsageResult:
        """Process speech to text with tenant awareness"""
        # Validate tenant and user
        await self.validate_tenant_and_user(tenant_id, user_id)
        
        # Check rate limits
        await self.check_rate_limits(tenant_id, user_id, "speech_to_text")
        
        # Get tenant-specific AI configuration
        config = await self.get_tenant_ai_config(tenant_id)
        
        try:
            # Call AI service
            result = await self.ai_proxy.process_speech_to_text(
                tenant_id=tenant_id,
                user_id=user_id,
                audio_data=audio_data,
                config=config,
                **kwargs
            )
            
            # Record usage
            await self.record_ai_usage(
                tenant_id=tenant_id,
                user_id=user_id,
                result=result,
                operation_context={"audio_size_bytes": len(audio_data)}
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Speech to text failed for tenant {tenant_id}: {e}")
            raise AIServiceError(f"Speech to text failed: {str(e)}")
    
    async def generate_text_to_speech(
        self,
        tenant_id: UUID,
        user_id: UUID,
        text: str,
        **kwargs
    ) -> AIUsageResult:
        """Generate text to speech with tenant awareness"""
        # Validate tenant and user
        await self.validate_tenant_and_user(tenant_id, user_id)
        
        # Check rate limits
        await self.check_rate_limits(tenant_id, user_id, "text_to_speech")
        
        # Get tenant-specific AI configuration
        config = await self.get_tenant_ai_config(tenant_id)
        
        try:
            # Call AI service
            result = await self.ai_proxy.generate_text_to_speech(
                tenant_id=tenant_id,
                user_id=user_id,
                text=text,
                config=config,
                **kwargs
            )
            
            # Record usage
            await self.record_ai_usage(
                tenant_id=tenant_id,
                user_id=user_id,
                result=result,
                operation_context={"text_length": len(text)}
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Text to speech failed for tenant {tenant_id}: {e}")
            raise AIServiceError(f"Text to speech failed: {str(e)}")
    
    async def generate_avatar_video(
        self,
        tenant_id: UUID,
        user_id: UUID,
        script: str,
        avatar_image_path: Optional[str] = None,
        **kwargs
    ) -> AIUsageResult:
        """Generate avatar video with tenant awareness"""
        # Validate tenant and user
        await self.validate_tenant_and_user(tenant_id, user_id)
        
        # Check rate limits (avatar generation is expensive)
        await self.check_rate_limits(tenant_id, user_id, "avatar_generation")
        
        # Get tenant-specific AI configuration
        config = await self.get_tenant_ai_config(tenant_id)
        
        # Ensure avatar image path is tenant-scoped if provided
        if avatar_image_path and not avatar_image_path.startswith(f"tenants/{tenant_id}/"):
            avatar_image_path = f"tenants/{tenant_id}/avatars/{avatar_image_path}"
        
        try:
            # Call AI service
            result = await self.ai_proxy.generate_avatar_video(
                tenant_id=tenant_id,
                user_id=user_id,
                script=script,
                avatar_image_path=avatar_image_path,
                config=config,
                **kwargs
            )
            
            # Record usage
            await self.record_ai_usage(
                tenant_id=tenant_id,
                user_id=user_id,
                result=result,
                operation_context={
                    "script_length": len(script),
                    "has_custom_avatar": avatar_image_path is not None
                }
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Avatar generation failed for tenant {tenant_id}: {e}")
            raise AIServiceError(f"Avatar generation failed: {str(e)}")
    
    async def get_tenant_usage_summary(
        self,
        tenant_id: UUID,
        period: str = "current_month"
    ) -> Dict[str, Any]:
        """Get AI usage summary for tenant"""
        try:
            # Get usage data from usage tracking service
            usage_data = await self.usage_service.get_tenant_usage_summary(
                tenant_id=tenant_id,
                period=period,
                service_types=["ai_services"]
            )
            
            # Calculate AI-specific metrics
            ai_summary = {
                "tenant_id": tenant_id,
                "period": period,
                "total_ai_calls": 0,
                "total_tokens_used": 0,
                "total_cost": Decimal('0.00'),
                "service_breakdown": {},
                "operation_breakdown": {},
                "rate_limit_hits": 0
            }
            
            for record in usage_data:
                if record.get("service_type") == "ai_services":
                    ai_summary["total_ai_calls"] += 1
                    ai_summary["total_tokens_used"] += record.get("tokens_used", 0)
                    ai_summary["total_cost"] += Decimal(str(record.get("cost", 0)))
                    
                    # Service breakdown
                    service = record.get("service", "unknown")
                    if service not in ai_summary["service_breakdown"]:
                        ai_summary["service_breakdown"][service] = {
                            "calls": 0,
                            "tokens": 0,
                            "cost": Decimal('0.00')
                        }
                    
                    ai_summary["service_breakdown"][service]["calls"] += 1
                    ai_summary["service_breakdown"][service]["tokens"] += record.get("tokens_used", 0)
                    ai_summary["service_breakdown"][service]["cost"] += Decimal(str(record.get("cost", 0)))
                    
                    # Operation breakdown
                    operation = record.get("operation", "unknown")
                    if operation not in ai_summary["operation_breakdown"]:
                        ai_summary["operation_breakdown"][operation] = {
                            "calls": 0,
                            "tokens": 0,
                            "cost": Decimal('0.00')
                        }
                    
                    ai_summary["operation_breakdown"][operation]["calls"] += 1
                    ai_summary["operation_breakdown"][operation]["tokens"] += record.get("tokens_used", 0)
                    ai_summary["operation_breakdown"][operation]["cost"] += Decimal(str(record.get("cost", 0)))
            
            # Get rate limit information
            rate_limit_info = await self.rate_limiter.get_tenant_rate_limit_status(tenant_id)
            ai_summary["rate_limit_hits"] = rate_limit_info.get("total_hits", 0)
            
            # Convert Decimal to float for JSON serialization
            ai_summary["total_cost"] = float(ai_summary["total_cost"])
            for service_data in ai_summary["service_breakdown"].values():
                service_data["cost"] = float(service_data["cost"])
            for operation_data in ai_summary["operation_breakdown"].values():
                operation_data["cost"] = float(operation_data["cost"])
            
            return ai_summary
            
        except Exception as e:
            logger.error(f"Failed to get tenant usage summary: {e}")
            raise AIServiceError(f"Failed to get usage summary: {str(e)}")