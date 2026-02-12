"""
AI Service Proxy with Multi-Tenant Integration
Handles all AI service calls with tenant context, usage tracking, and rate limiting
"""
import time
import json
from typing import Dict, Any, Optional, List
from uuid import UUID
from decimal import Decimal
from dataclasses import dataclass
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.exceptions import AIServiceError, RateLimitExceeded
from ..services.usage_tracking_service import UsageTrackingService
from ..services.rate_limiting_service import TenantRateLimitingService
from ..services.storage_service import TenantStorageService

@dataclass
class AIUsageResult:
    """Result of AI service usage with tracking data"""
    result: Any
    tokens_used: int
    duration_seconds: float
    cost: Decimal
    service: str
    operation: str

@dataclass
class TenantAIConfig:
    """Tenant-specific AI configuration"""
    tenant_id: UUID
    gemini_model: str = "gemini-2.0-flash"
    gemini_temperature: float = 0.7
    gemini_max_tokens: int = 4000
    cartesia_voice_id: Optional[str] = None
    deepgram_model: str = "nova-2"
    
    # Rate limiting configuration
    max_ai_calls_per_hour: int = 100
    max_avatar_generations_per_day: int = 10
    max_tokens_per_month: int = 1000000

class AIServiceProxy:
    """Proxy for all AI services with tenant awareness"""
    
    def __init__(
        self, 
        db: AsyncSession,
        usage_service: UsageTrackingService,
        rate_limiter: TenantRateLimitingService,
        storage_service: TenantStorageService
    ):
        self.db = db
        self.usage_service = usage_service
        self.rate_limiter = rate_limiter
        self.storage_service = storage_service
    
    async def generate_course_content(
        self, 
        tenant_id: UUID, 
        user_id: UUID,
        prompt: str,
        config: Optional[TenantAIConfig] = None
    ) -> AIUsageResult:
        """Generate course content using Gemini AI with tenant tracking"""
        
        # Check rate limits
        rate_check = await self.rate_limiter.check_limit(
            tenant_id=tenant_id,
            user_id=user_id,
            action="course_generation"
        )
        
        if not rate_check.allowed:
            raise RateLimitExceeded(
                f"Course generation rate limit exceeded. Retry after {rate_check.retry_after} seconds"
            )
        
        # Get tenant AI configuration
        ai_config = config or await self._get_tenant_ai_config(tenant_id)
        
        start_time = time.time()
        
        try:
            # Simulate Gemini API call (replace with actual implementation)
            response = await self._call_gemini_api(prompt, ai_config)
            
            duration = time.time() - start_time
            tokens_used = response.get("usage", {}).get("total_tokens", 0)
            cost = self._calculate_gemini_cost(tokens_used)
            
            # Record successful usage
            await self.usage_service.record_ai_usage(
                tenant_id=tenant_id,
                service="gemini",
                operation="course_generation",
                tokens_used=tokens_used,
                duration_seconds=duration,
                cost=cost,
                success=True,
                user_id=user_id,
                metadata={
                    "model": ai_config.gemini_model,
                    "prompt_length": len(prompt)
                }
            )
            
            return AIUsageResult(
                result=response.get("content"),
                tokens_used=tokens_used,
                duration_seconds=duration,
                cost=cost,
                service="gemini",
                operation="course_generation"
            )
            
        except Exception as e:
            # Record failed usage
            duration = time.time() - start_time
            await self.usage_service.record_ai_usage(
                tenant_id=tenant_id,
                service="gemini",
                operation="course_generation",
                tokens_used=0,
                duration_seconds=duration,
                cost=Decimal('0'),
                success=False,
                user_id=user_id,
                metadata={"error": str(e)}
            )
            
            raise AIServiceError(
                f"Gemini course generation failed for tenant {tenant_id}: {str(e)}"
            )
    
    async def generate_tutoring_response(
        self,
        tenant_id: UUID,
        user_id: UUID,
        conversation_context: List[Dict[str, str]],
        config: Optional[TenantAIConfig] = None
    ) -> AIUsageResult:
        """Generate tutoring response using Gemini AI"""
        
        # Check rate limits
        rate_check = await self.rate_limiter.check_limit(
            tenant_id=tenant_id,
            user_id=user_id,
            action="ai_tutoring"
        )
        
        if not rate_check.allowed:
            raise RateLimitExceeded(
                f"AI tutoring rate limit exceeded. Retry after {rate_check.retry_after} seconds"
            )
        
        ai_config = config or await self._get_tenant_ai_config(tenant_id)
        start_time = time.time()
        
        try:
            # Build prompt from conversation context
            prompt = self._build_tutoring_prompt(conversation_context)
            response = await self._call_gemini_api(prompt, ai_config)
            
            duration = time.time() - start_time
            tokens_used = response.get("usage", {}).get("total_tokens", 0)
            cost = self._calculate_gemini_cost(tokens_used)
            
            # Record usage
            await self.usage_service.record_ai_usage(
                tenant_id=tenant_id,
                service="gemini",
                operation="tutoring_response",
                tokens_used=tokens_used,
                duration_seconds=duration,
                cost=cost,
                success=True,
                user_id=user_id,
                metadata={
                    "conversation_turns": len(conversation_context),
                    "model": ai_config.gemini_model
                }
            )
            
            return AIUsageResult(
                result=response.get("content"),
                tokens_used=tokens_used,
                duration_seconds=duration,
                cost=cost,
                service="gemini",
                operation="tutoring_response"
            )
            
        except Exception as e:
            duration = time.time() - start_time
            await self.usage_service.record_ai_usage(
                tenant_id=tenant_id,
                service="gemini",
                operation="tutoring_response",
                tokens_used=0,
                duration_seconds=duration,
                cost=Decimal('0'),
                success=False,
                user_id=user_id,
                metadata={"error": str(e)}
            )
            
            raise AIServiceError(
                f"Gemini tutoring response failed for tenant {tenant_id}: {str(e)}"
            )
    
    async def process_speech_to_text(
        self,
        tenant_id: UUID,
        user_id: UUID,
        audio_data: bytes,
        config: Optional[TenantAIConfig] = None
    ) -> AIUsageResult:
        """Process speech to text using Deepgram"""
        
        # Check rate limits
        rate_check = await self.rate_limiter.check_limit(
            tenant_id=tenant_id,
            user_id=user_id,
            action="speech_to_text"
        )
        
        if not rate_check.allowed:
            raise RateLimitExceeded(
                f"Speech-to-text rate limit exceeded. Retry after {rate_check.retry_after} seconds"
            )
        
        ai_config = config or await self._get_tenant_ai_config(tenant_id)
        start_time = time.time()
        
        try:
            # Simulate Deepgram API call
            response = await self._call_deepgram_api(audio_data, ai_config)
            
            duration = time.time() - start_time
            audio_duration = response.get("metadata", {}).get("duration", 0)
            cost = self._calculate_deepgram_cost(audio_duration)
            
            # Record usage
            await self.usage_service.record_ai_usage(
                tenant_id=tenant_id,
                service="deepgram",
                operation="speech_to_text",
                duration_seconds=duration,
                cost=cost,
                success=True,
                user_id=user_id,
                metadata={
                    "audio_duration_seconds": audio_duration,
                    "model": ai_config.deepgram_model
                }
            )
            
            return AIUsageResult(
                result=response.get("transcript"),
                tokens_used=0,  # Deepgram doesn't use tokens
                duration_seconds=duration,
                cost=cost,
                service="deepgram",
                operation="speech_to_text"
            )
            
        except Exception as e:
            duration = time.time() - start_time
            await self.usage_service.record_ai_usage(
                tenant_id=tenant_id,
                service="deepgram",
                operation="speech_to_text",
                tokens_used=0,
                duration_seconds=duration,
                cost=Decimal('0'),
                success=False,
                user_id=user_id,
                metadata={"error": str(e)}
            )
            
            raise AIServiceError(
                f"Deepgram speech-to-text failed for tenant {tenant_id}: {str(e)}"
            )
    
    async def generate_text_to_speech(
        self,
        tenant_id: UUID,
        user_id: UUID,
        text: str,
        config: Optional[TenantAIConfig] = None
    ) -> AIUsageResult:
        """Generate speech from text using Cartesia"""
        
        # Check rate limits
        rate_check = await self.rate_limiter.check_limit(
            tenant_id=tenant_id,
            user_id=user_id,
            action="text_to_speech"
        )
        
        if not rate_check.allowed:
            raise RateLimitExceeded(
                f"Text-to-speech rate limit exceeded. Retry after {rate_check.retry_after} seconds"
            )
        
        ai_config = config or await self._get_tenant_ai_config(tenant_id)
        start_time = time.time()
        
        try:
            # Simulate Cartesia API call
            response = await self._call_cartesia_api(text, ai_config)
            
            duration = time.time() - start_time
            character_count = len(text)
            cost = self._calculate_cartesia_cost(character_count)
            
            # Record usage
            await self.usage_service.record_ai_usage(
                tenant_id=tenant_id,
                service="cartesia",
                operation="text_to_speech",
                duration_seconds=duration,
                cost=cost,
                success=True,
                user_id=user_id,
                metadata={
                    "character_count": character_count,
                    "voice_id": ai_config.cartesia_voice_id
                }
            )
            
            return AIUsageResult(
                result=response.get("audio_url"),
                tokens_used=0,  # Cartesia doesn't use tokens
                duration_seconds=duration,
                cost=cost,
                service="cartesia",
                operation="text_to_speech"
            )
            
        except Exception as e:
            duration = time.time() - start_time
            await self.usage_service.record_ai_usage(
                tenant_id=tenant_id,
                service="cartesia",
                operation="text_to_speech",
                tokens_used=0,
                duration_seconds=duration,
                cost=Decimal('0'),
                success=False,
                user_id=user_id,
                metadata={"error": str(e)}
            )
            
            raise AIServiceError(
                f"Cartesia text-to-speech failed for tenant {tenant_id}: {str(e)}"
            )
    
    async def generate_avatar_video(
        self,
        tenant_id: UUID,
        user_id: UUID,
        script: str,
        avatar_image_path: Optional[str] = None,
        config: Optional[TenantAIConfig] = None
    ) -> AIUsageResult:
        """Generate avatar video using Hedra and store in S3"""
        
        # Check rate limits (avatar generation is expensive)
        rate_check = await self.rate_limiter.check_limit(
            tenant_id=tenant_id,
            user_id=user_id,
            action="avatar_generation"
        )
        
        if not rate_check.allowed:
            raise RateLimitExceeded(
                f"Avatar generation rate limit exceeded. Retry after {rate_check.retry_after} seconds"
            )
        
        start_time = time.time()
        
        try:
            # Simulate Hedra API call
            response = await self._call_hedra_api(script, avatar_image_path)
            
            # Store video in tenant-isolated S3 path
            video_data = response.get("video_data")
            s3_key = f"tenants/{tenant_id}/avatars/videos/{user_id}_{int(time.time())}.mp4"
            
            video_url = await self.storage_service.upload_file(
                tenant_id=tenant_id,
                file_path=s3_key,
                file_data=video_data,
                content_type="video/mp4"
            )
            
            duration = time.time() - start_time
            video_duration = response.get("duration_seconds", 0)
            cost = self._calculate_hedra_cost(video_duration)
            
            # Record usage
            await self.usage_service.record_ai_usage(
                tenant_id=tenant_id,
                service="hedra",
                operation="avatar_generation",
                duration_seconds=duration,
                cost=cost,
                success=True,
                user_id=user_id,
                metadata={
                    "video_duration_seconds": video_duration,
                    "video_url": video_url,
                    "s3_key": s3_key,
                    "script_length": len(script)
                }
            )
            
            # Also record storage usage
            await self.usage_service.record_storage_usage(
                tenant_id=tenant_id,
                operation="upload",
                bytes_used=len(video_data),
                file_type="video/mp4",
                user_id=user_id,
                metadata={"s3_key": s3_key}
            )
            
            return AIUsageResult(
                result={"video_url": video_url, "duration": video_duration},
                tokens_used=0,  # Hedra doesn't use tokens
                duration_seconds=duration,
                cost=cost,
                service="hedra",
                operation="avatar_generation"
            )
            
        except Exception as e:
            duration = time.time() - start_time
            await self.usage_service.record_ai_usage(
                tenant_id=tenant_id,
                service="hedra",
                operation="avatar_generation",
                tokens_used=0,
                duration_seconds=duration,
                cost=Decimal('0'),
                success=False,
                user_id=user_id,
                metadata={"error": str(e)}
            )
            
            raise AIServiceError(
                f"Hedra avatar generation failed for tenant {tenant_id}: {str(e)}"
            )
    
    # Private helper methods
    
    async def _get_tenant_ai_config(self, tenant_id: UUID) -> TenantAIConfig:
        """Get tenant-specific AI configuration"""
        # This would fetch from database in real implementation
        return TenantAIConfig(tenant_id=tenant_id)
    
    async def _call_gemini_api(self, prompt: str, config: TenantAIConfig) -> Dict[str, Any]:
        """Simulate Gemini API call"""
        # Replace with actual Gemini API implementation
        return {
            "content": f"Generated content for: {prompt[:50]}...",
            "usage": {"total_tokens": len(prompt.split()) * 2}
        }
    
    async def _call_deepgram_api(self, audio_data: bytes, config: TenantAIConfig) -> Dict[str, Any]:
        """Simulate Deepgram API call"""
        # Replace with actual Deepgram API implementation
        return {
            "transcript": "Transcribed audio content",
            "metadata": {"duration": 10.5}
        }
    
    async def _call_cartesia_api(self, text: str, config: TenantAIConfig) -> Dict[str, Any]:
        """Simulate Cartesia API call"""
        # Replace with actual Cartesia API implementation
        return {
            "audio_url": f"https://cartesia-audio.s3.amazonaws.com/audio_{int(time.time())}.mp3"
        }
    
    async def _call_hedra_api(self, script: str, avatar_image_path: Optional[str]) -> Dict[str, Any]:
        """Simulate Hedra API call"""
        # Replace with actual Hedra API implementation
        return {
            "video_data": b"fake_video_data",
            "duration_seconds": 30.0
        }
    
    def _build_tutoring_prompt(self, conversation_context: List[Dict[str, str]]) -> str:
        """Build tutoring prompt from conversation context"""
        prompt = "You are an AI tutor. Continue this conversation:\n\n"
        for turn in conversation_context[-5:]:  # Last 5 turns
            role = turn.get("role", "user")
            content = turn.get("content", "")
            prompt += f"{role}: {content}\n"
        prompt += "\ntutor:"
        return prompt
    
    def _calculate_gemini_cost(self, tokens: int) -> Decimal:
        """Calculate Gemini API cost based on tokens"""
        # Gemini 2.0 Flash pricing: ~$0.00002 per token
        return Decimal(str(tokens)) * Decimal('0.00002')
    
    def _calculate_deepgram_cost(self, duration_seconds: float) -> Decimal:
        """Calculate Deepgram cost based on audio duration"""
        # Deepgram pricing: ~$0.0043 per minute
        minutes = Decimal(str(duration_seconds)) / Decimal('60')
        return minutes * Decimal('0.0043')
    
    def _calculate_cartesia_cost(self, character_count: int) -> Decimal:
        """Calculate Cartesia cost based on character count"""
        # Cartesia pricing: ~$0.000025 per character
        return Decimal(str(character_count)) * Decimal('0.000025')
    
    def _calculate_hedra_cost(self, duration_seconds: float) -> Decimal:
        """Calculate Hedra cost based on video duration"""
        # Hedra pricing: ~$0.50 per minute of video
        minutes = Decimal(str(duration_seconds)) / Decimal('60')
        return minutes * Decimal('0.50')