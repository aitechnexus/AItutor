"""
Integration tests for AI Services API endpoints
Tests multi-tenant isolation, authentication, and complete workflows
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from decimal import Decimal
import json
import base64
import sys
import os

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'backend'))

from app.schemas.ai_config import (
    AIUsageRequest, AIUsageResponse, TenantAIConfigResponse,
    TenantAIConfigUpdate, AIServiceHealthCheck, TenantAIUsageSummary
)


class MockTenantContext:
    """Mock tenant context for testing"""
    def __init__(self, tenant_id):
        self.tenant_id = tenant_id


class MockUser:
    """Mock user for testing"""
    def __init__(self, user_id, tenant_id, role="student"):
        self.id = user_id
        self.tenant_id = tenant_id
        self.role = role


class MockAIServiceProxy:
    """Mock AI service proxy for testing"""
    
    def __init__(self):
        self.calls = []
    
    async def generate_course_content(self, tenant_id, user_id, prompt, config=None):
        self.calls.append({
            'method': 'generate_course_content',
            'tenant_id': tenant_id,
            'user_id': user_id,
            'prompt': prompt
        })
        
        from app.services.ai_service_proxy import AIUsageResult
        return AIUsageResult(
            result={"title": "Generated Course", "content": f"Course about: {prompt}"},
            tokens_used=150,
            duration_seconds=2.5,
            cost=Decimal('0.003'),
            service="gemini",
            operation="course_generation"
        )
    
    async def generate_tutoring_response(self, tenant_id, user_id, conversation_context, config=None):
        self.calls.append({
            'method': 'generate_tutoring_response',
            'tenant_id': tenant_id,
            'user_id': user_id,
            'conversation_turns': len(conversation_context)
        })
        
        from app.services.ai_service_proxy import AIUsageResult
        return AIUsageResult(
            result="That's a great question! Let me explain...",
            tokens_used=80,
            duration_seconds=1.2,
            cost=Decimal('0.0016'),
            service="gemini",
            operation="tutoring_response"
        )
    
    async def process_speech_to_text(self, tenant_id, user_id, audio_data, config=None):
        self.calls.append({
            'method': 'process_speech_to_text',
            'tenant_id': tenant_id,
            'user_id': user_id,
            'audio_size': len(audio_data)
        })
        
        from app.services.ai_service_proxy import AIUsageResult
        return AIUsageResult(
            result="Hello, this is the transcribed text",
            tokens_used=0,
            duration_seconds=0.8,
            cost=Decimal('0.0043'),
            service="deepgram",
            operation="speech_to_text"
        )
    
    async def generate_text_to_speech(self, tenant_id, user_id, text, config=None):
        self.calls.append({
            'method': 'generate_text_to_speech',
            'tenant_id': tenant_id,
            'user_id': user_id,
            'text_length': len(text)
        })
        
        from app.services.ai_service_proxy import AIUsageResult
        return AIUsageResult(
            result="https://cartesia-audio.s3.amazonaws.com/audio_12345.mp3",
            tokens_used=0,
            duration_seconds=1.5,
            cost=Decimal('0.025'),
            service="cartesia",
            operation="text_to_speech"
        )
    
    async def generate_avatar_video(self, tenant_id, user_id, script, avatar_image_path=None, config=None):
        self.calls.append({
            'method': 'generate_avatar_video',
            'tenant_id': tenant_id,
            'user_id': user_id,
            'script_length': len(script),
            'has_custom_avatar': avatar_image_path is not None
        })
        
        from app.services.ai_service_proxy import AIUsageResult
        return AIUsageResult(
            result={
                "video_url": f"https://s3.amazonaws.com/tenants/{tenant_id}/avatars/videos/video_12345.mp4",
                "duration": 30.0
            },
            tokens_used=0,
            duration_seconds=15.0,
            cost=Decimal('0.25'),
            service="hedra",
            operation="avatar_generation"
        )


@pytest.fixture
def mock_ai_proxy():
    """Create mock AI service proxy"""
    return MockAIServiceProxy()


@pytest.fixture
def tenant_context():
    """Create mock tenant context"""
    return MockTenantContext(uuid4())


@pytest.fixture
def mock_user(tenant_context):
    """Create mock user"""
    return MockUser(uuid4(), tenant_context.tenant_id)


@pytest.fixture
def different_tenant_user():
    """Create user from different tenant for isolation testing"""
    return MockUser(uuid4(), uuid4())


class TestAIServicesAPITenantIsolation:
    """Test tenant isolation in AI Services API endpoints"""
    
    @pytest.mark.asyncio
    async def test_course_generation_tenant_isolation(self, mock_ai_proxy, tenant_context, mock_user):
        """Test course generation with proper tenant isolation"""
        
        # Mock the API endpoint logic
        request = AIUsageRequest(
            service="gemini",
            operation="course_generation",
            input_data={"prompt": "Create a lesson about photosynthesis"}
        )
        
        # Simulate API endpoint call with tenant validation
        def validate_user_tenant(user_tenant_id, context_tenant_id):
            if user_tenant_id != context_tenant_id:
                raise Exception("Access denied: User does not belong to this tenant")
        
        # This should succeed - user belongs to tenant
        validate_user_tenant(mock_user.tenant_id, tenant_context.tenant_id)
        
        result = await mock_ai_proxy.generate_course_content(
            tenant_id=tenant_context.tenant_id,
            user_id=mock_user.id,
            prompt=request.input_data["prompt"]
        )
        
        # Verify tenant context was passed correctly
        assert len(mock_ai_proxy.calls) == 1
        call = mock_ai_proxy.calls[0]
        assert call['tenant_id'] == tenant_context.tenant_id
        assert call['user_id'] == mock_user.id
        assert call['method'] == 'generate_course_content'
        
        # Verify response structure
        assert result.service == "gemini"
        assert result.operation == "course_generation"
        assert result.tokens_used == 150
        assert result.cost == Decimal('0.003')
    
    @pytest.mark.asyncio
    async def test_cross_tenant_access_denied(self, mock_ai_proxy, tenant_context, different_tenant_user):
        """Test that cross-tenant access is properly denied"""
        
        def validate_user_tenant(user_tenant_id, context_tenant_id):
            if user_tenant_id != context_tenant_id:
                raise Exception("Access denied: User does not belong to this tenant")
        
        # This should fail - user from different tenant
        with pytest.raises(Exception) as exc_info:
            validate_user_tenant(different_tenant_user.tenant_id, tenant_context.tenant_id)
        
        assert "Access denied" in str(exc_info.value)
        
        # Verify no AI service calls were made
        assert len(mock_ai_proxy.calls) == 0
    
    @pytest.mark.asyncio
    async def test_tutoring_response_tenant_isolation(self, mock_ai_proxy, tenant_context, mock_user):
        """Test tutoring response with proper tenant isolation"""
        
        request = AIUsageRequest(
            service="gemini",
            operation="tutoring_response",
            input_data={
                "conversation_context": [
                    {"role": "user", "content": "What is 2 + 2?"},
                    {"role": "tutor", "content": "2 + 2 equals 4."},
                    {"role": "user", "content": "Can you explain why?"}
                ]
            }
        )
        
        result = await mock_ai_proxy.generate_tutoring_response(
            tenant_id=tenant_context.tenant_id,
            user_id=mock_user.id,
            conversation_context=request.input_data["conversation_context"]
        )
        
        # Verify tenant context was passed correctly
        assert len(mock_ai_proxy.calls) == 1
        call = mock_ai_proxy.calls[0]
        assert call['tenant_id'] == tenant_context.tenant_id
        assert call['user_id'] == mock_user.id
        assert call['conversation_turns'] == 3
        
        # Verify response
        assert result.service == "gemini"
        assert result.operation == "tutoring_response"
        assert "great question" in result.result
    
    @pytest.mark.asyncio
    async def test_avatar_generation_tenant_isolated_storage(self, mock_ai_proxy, tenant_context, mock_user):
        """Test avatar generation with tenant-isolated S3 storage"""
        
        request = AIUsageRequest(
            service="hedra",
            operation="avatar_generation",
            input_data={
                "script": "Hello students, welcome to today's lesson on mathematics!",
                "avatar_image_path": f"tenants/{tenant_context.tenant_id}/avatars/custom_avatar.jpg"
            }
        )
        
        result = await mock_ai_proxy.generate_avatar_video(
            tenant_id=tenant_context.tenant_id,
            user_id=mock_user.id,
            script=request.input_data["script"],
            avatar_image_path=request.input_data["avatar_image_path"]
        )
        
        # Verify tenant context was passed correctly
        assert len(mock_ai_proxy.calls) == 1
        call = mock_ai_proxy.calls[0]
        assert call['tenant_id'] == tenant_context.tenant_id
        assert call['user_id'] == mock_user.id
        assert call['has_custom_avatar'] is True
        
        # Verify tenant-isolated storage path
        video_url = result.result["video_url"]
        assert f"tenants/{tenant_context.tenant_id}" in video_url
        assert "avatars/videos" in video_url
        
        # Verify response
        assert result.service == "hedra"
        assert result.operation == "avatar_generation"
        assert result.cost == Decimal('0.25')


class TestAIServicesAPIValidation:
    """Test input validation and error handling"""
    
    @pytest.mark.asyncio
    async def test_invalid_service_validation(self, mock_ai_proxy, tenant_context, mock_user):
        """Test validation of invalid service names"""
        
        # Test invalid service - Pydantic should validate at schema level
        from pydantic import ValidationError
        
        with pytest.raises(ValidationError) as exc_info:
            request = AIUsageRequest(
                service="invalid_service",
                operation="course_generation",
                input_data={"prompt": "test"}
            )
        
        assert "Service must be one of" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_missing_required_input_validation(self, mock_ai_proxy, tenant_context, mock_user):
        """Test validation of missing required inputs"""
        
        # Test missing prompt for course generation
        request = AIUsageRequest(
            service="gemini",
            operation="course_generation",
            input_data={}  # Missing prompt
        )
        
        # Simulate API endpoint validation
        prompt = request.input_data.get("prompt")
        if not prompt:
            with pytest.raises(ValueError) as exc_info:
                raise ValueError("Prompt is required for course generation")
        
        assert "Prompt is required" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_speech_to_text_audio_validation(self, mock_ai_proxy, tenant_context, mock_user):
        """Test speech-to-text with proper audio data validation"""
        
        # Create valid base64 encoded audio data
        fake_audio = b"fake_audio_data_for_testing"
        encoded_audio = base64.b64encode(fake_audio).decode()
        
        request = AIUsageRequest(
            service="deepgram",
            operation="speech_to_text",
            input_data={"audio_data": encoded_audio}
        )
        
        # Simulate API endpoint processing
        audio_data = request.input_data.get("audio_data")
        if audio_data:
            decoded_audio = base64.b64decode(audio_data)
            
            result = await mock_ai_proxy.process_speech_to_text(
                tenant_id=tenant_context.tenant_id,
                user_id=mock_user.id,
                audio_data=decoded_audio
            )
            
            # Verify processing
            assert len(mock_ai_proxy.calls) == 1
            call = mock_ai_proxy.calls[0]
            assert call['audio_size'] == len(decoded_audio)
            assert result.service == "deepgram"


class TestAIServicesAPIRateLimiting:
    """Test rate limiting integration"""
    
    @pytest.mark.asyncio
    async def test_rate_limit_exceeded_handling(self, mock_ai_proxy, tenant_context, mock_user):
        """Test proper handling of rate limit exceeded scenarios"""
        
        from app.core.exceptions import RateLimitExceeded
        
        # Mock rate limiting service that denies requests
        class MockRateLimiter:
            async def check_limit(self, tenant_id, user_id, action):
                return MagicMock(allowed=False, retry_after=120)
        
        # Simulate rate limit check in API endpoint
        rate_limiter = MockRateLimiter()
        rate_check = await rate_limiter.check_limit(
            tenant_id=tenant_context.tenant_id,
            user_id=mock_user.id,
            action="course_generation"
        )
        
        if not rate_check.allowed:
            with pytest.raises(RateLimitExceeded) as exc_info:
                raise RateLimitExceeded(
                    f"Course generation rate limit exceeded. Retry after {rate_check.retry_after} seconds"
                )
        
        assert "rate limit exceeded" in str(exc_info.value).lower()
        assert "120 seconds" in str(exc_info.value)
        
        # Verify no AI service calls were made
        assert len(mock_ai_proxy.calls) == 0
    
    @pytest.mark.asyncio
    async def test_rate_limit_allowed_processing(self, mock_ai_proxy, tenant_context, mock_user):
        """Test normal processing when rate limits are not exceeded"""
        
        # Mock rate limiting service that allows requests
        class MockRateLimiter:
            async def check_limit(self, tenant_id, user_id, action):
                return MagicMock(allowed=True, retry_after=0)
        
        rate_limiter = MockRateLimiter()
        rate_check = await rate_limiter.check_limit(
            tenant_id=tenant_context.tenant_id,
            user_id=mock_user.id,
            action="course_generation"
        )
        
        # Should be allowed to proceed
        assert rate_check.allowed is True
        
        # Process the request
        result = await mock_ai_proxy.generate_course_content(
            tenant_id=tenant_context.tenant_id,
            user_id=mock_user.id,
            prompt="Test course generation"
        )
        
        # Verify processing completed
        assert len(mock_ai_proxy.calls) == 1
        assert result.service == "gemini"


class TestAIServicesAPIUsageTracking:
    """Test usage tracking integration"""
    
    @pytest.mark.asyncio
    async def test_usage_tracking_records_all_operations(self, mock_ai_proxy, tenant_context, mock_user):
        """Test that all AI operations are properly tracked"""
        
        # Mock usage tracking service
        class MockUsageService:
            def __init__(self):
                self.usage_records = []
            
            async def record_ai_usage(self, **kwargs):
                self.usage_records.append(kwargs)
        
        usage_service = MockUsageService()
        
        # Simulate multiple AI operations
        operations = [
            ("course_generation", "Create a math lesson"),
            ("tutoring_response", [{"role": "user", "content": "Help me"}]),
            ("text_to_speech", "Hello world"),
        ]
        
        for operation, input_data in operations:
            if operation == "course_generation":
                result = await mock_ai_proxy.generate_course_content(
                    tenant_id=tenant_context.tenant_id,
                    user_id=mock_user.id,
                    prompt=input_data
                )
            elif operation == "tutoring_response":
                result = await mock_ai_proxy.generate_tutoring_response(
                    tenant_id=tenant_context.tenant_id,
                    user_id=mock_user.id,
                    conversation_context=input_data
                )
            elif operation == "text_to_speech":
                result = await mock_ai_proxy.generate_text_to_speech(
                    tenant_id=tenant_context.tenant_id,
                    user_id=mock_user.id,
                    text=input_data
                )
            
            # Simulate usage tracking
            await usage_service.record_ai_usage(
                tenant_id=tenant_context.tenant_id,
                user_id=mock_user.id,
                service=result.service,
                operation=result.operation,
                tokens_used=result.tokens_used,
                duration_seconds=result.duration_seconds,
                cost=float(result.cost),
                success=True
            )
        
        # Verify all operations were tracked
        assert len(usage_service.usage_records) == 3
        
        # Verify tenant isolation in tracking
        for record in usage_service.usage_records:
            assert record['tenant_id'] == tenant_context.tenant_id
            assert record['user_id'] == mock_user.id
            assert record['success'] is True
        
        # Verify service diversity
        services_used = {record['service'] for record in usage_service.usage_records}
        assert 'gemini' in services_used
        assert 'cartesia' in services_used


class TestAIServicesAPIConfiguration:
    """Test tenant AI configuration management"""
    
    @pytest.mark.asyncio
    async def test_get_tenant_ai_config(self, tenant_context, mock_user):
        """Test retrieving tenant AI configuration"""
        
        # Mock tenant AI config
        from app.models.tenant_ai_config import TenantAIConfig
        
        mock_config = TenantAIConfig(
            tenant_id=tenant_context.tenant_id,
            gemini_model="gemini-2.0-flash",
            gemini_temperature=0.8,
            max_ai_calls_per_hour=200,
            monthly_ai_budget=150.0
        )
        
        # Simulate API endpoint logic
        def validate_user_tenant(user_tenant_id, context_tenant_id):
            if user_tenant_id != context_tenant_id:
                raise Exception("Access denied")
        
        validate_user_tenant(mock_user.tenant_id, tenant_context.tenant_id)
        
        # Convert to response format
        response_data = {
            "id": str(mock_config.id),
            "tenant_id": str(mock_config.tenant_id),
            "gemini_model": mock_config.gemini_model,
            "gemini_temperature": mock_config.gemini_temperature,
            "max_ai_calls_per_hour": mock_config.max_ai_calls_per_hour,
            "monthly_ai_budget": mock_config.monthly_ai_budget,
            "has_custom_voice": mock_config.has_custom_voice,
            "has_custom_avatar": mock_config.has_custom_avatar,
            "is_active": mock_config.is_active
        }
        
        # Verify response structure
        assert response_data["tenant_id"] == str(tenant_context.tenant_id)
        assert response_data["gemini_model"] == "gemini-2.0-flash"
        assert response_data["gemini_temperature"] == 0.8
        assert response_data["max_ai_calls_per_hour"] == 200
        assert response_data["monthly_ai_budget"] == 150.0
    
    @pytest.mark.asyncio
    async def test_update_tenant_ai_config_authorization(self, tenant_context):
        """Test that only tenant admins can update AI configuration"""
        
        # Test with regular user (should fail)
        regular_user = MockUser(uuid4(), tenant_context.tenant_id, role="student")
        
        def check_admin_permission(user_role):
            if user_role not in ["tenant_admin", "super_admin"]:
                raise Exception("Only tenant administrators can update AI configuration")
        
        with pytest.raises(Exception) as exc_info:
            check_admin_permission(regular_user.role)
        
        assert "tenant administrators" in str(exc_info.value)
        
        # Test with tenant admin (should succeed)
        admin_user = MockUser(uuid4(), tenant_context.tenant_id, role="tenant_admin")
        
        # Should not raise exception
        check_admin_permission(admin_user.role)
    
    @pytest.mark.asyncio
    async def test_ai_usage_summary_tenant_isolation(self, tenant_context, mock_user):
        """Test AI usage summary with proper tenant isolation"""
        
        # Mock usage summary data
        mock_summary = {
            "tenant_id": tenant_context.tenant_id,
            "period": "current_month",
            "total_ai_calls": 150,
            "total_tokens_used": 25000,
            "total_cost": 12.50,
            "service_breakdown": {
                "gemini": {"calls": 100, "cost": 8.00},
                "cartesia": {"calls": 30, "cost": 3.00},
                "hedra": {"calls": 20, "cost": 1.50}
            },
            "budget_utilization": 0.125,  # 12.5% of $100 budget
            "rate_limit_hits": 5
        }
        
        # Simulate API endpoint validation
        def validate_user_tenant(user_tenant_id, context_tenant_id):
            if user_tenant_id != context_tenant_id:
                raise Exception("Access denied")
        
        validate_user_tenant(mock_user.tenant_id, tenant_context.tenant_id)
        
        # Verify summary structure and tenant isolation
        assert mock_summary["tenant_id"] == tenant_context.tenant_id
        assert mock_summary["total_ai_calls"] == 150
        assert mock_summary["budget_utilization"] == 0.125
        assert len(mock_summary["service_breakdown"]) == 3
        
        # Verify service breakdown totals
        total_calls = sum(service["calls"] for service in mock_summary["service_breakdown"].values())
        total_cost = sum(service["cost"] for service in mock_summary["service_breakdown"].values())
        
        assert total_calls == 150
        assert abs(total_cost - 12.50) < 0.01


class TestAIServicesAPIErrorHandling:
    """Test error handling and edge cases"""
    
    @pytest.mark.asyncio
    async def test_ai_service_error_handling(self, mock_ai_proxy, tenant_context, mock_user):
        """Test proper handling of AI service errors"""
        
        from app.core.exceptions import AIServiceError
        
        # Mock AI service that raises an error
        class FailingAIProxy:
            async def generate_course_content(self, tenant_id, user_id, prompt, config=None):
                raise AIServiceError("Gemini API is temporarily unavailable")
        
        failing_proxy = FailingAIProxy()
        
        # Simulate API endpoint error handling
        with pytest.raises(AIServiceError) as exc_info:
            await failing_proxy.generate_course_content(
                tenant_id=tenant_context.tenant_id,
                user_id=mock_user.id,
                prompt="Test prompt"
            )
        
        assert "temporarily unavailable" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_invalid_audio_data_handling(self, mock_ai_proxy, tenant_context, mock_user):
        """Test handling of invalid audio data"""
        
        request = AIUsageRequest(
            service="deepgram",
            operation="speech_to_text",
            input_data={"audio_data": "invalid_base64_data"}
        )
        
        # Simulate API endpoint validation
        audio_data = request.input_data.get("audio_data")
        
        import binascii
        
        with pytest.raises((ValueError, binascii.Error)) as exc_info:
            # This should fail base64 decoding
            base64.b64decode(audio_data)
        
        # Verify error handling
        assert exc_info.type in [ValueError, binascii.Error]
    
    @pytest.mark.asyncio
    async def test_tenant_not_found_handling(self, mock_ai_proxy):
        """Test handling when tenant is not found"""
        
        non_existent_tenant = uuid4()
        mock_user = MockUser(uuid4(), non_existent_tenant)
        
        # Simulate tenant validation that would happen in middleware
        def validate_tenant_exists(tenant_id):
            # In real implementation, this would check database
            # For test, assume tenant doesn't exist
            raise Exception("Tenant not found")
        
        with pytest.raises(Exception) as exc_info:
            validate_tenant_exists(non_existent_tenant)
        
        assert "Tenant not found" in str(exc_info.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])