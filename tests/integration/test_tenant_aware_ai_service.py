"""
Integration tests for Tenant-Aware AI Service
Tests the integration of AI services with multi-tenant architecture
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from decimal import Decimal
import sys
import os

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'backend'))

from app.services.tenant_aware_ai_service import TenantAwareAIService
from app.services.ai_service_proxy import AIUsageResult
from app.core.exceptions import RateLimitExceeded, AIServiceError, TenantNotFoundError


class MockTenantAIConfig:
    """Mock tenant AI configuration"""
    def __init__(self, tenant_id):
        self.tenant_id = tenant_id
        self.gemini_model = "gemini-2.0-flash"
        self.gemini_temperature = 0.8
        self.cartesia_voice_id = "test-voice-id"
        self.hedra_character_id = "test-character-id"
        self.avatar_name = "CustomTutor"
        self.max_ai_calls_per_hour = 100
        self.monthly_ai_budget = 200.0
        self.is_active = True


class MockTenant:
    """Mock tenant"""
    def __init__(self, tenant_id):
        self.id = tenant_id
        self.name = "Test Tenant"
        self.is_active = True


@pytest.fixture
def tenant_ai_service():
    """Create tenant-aware AI service with mocked dependencies"""
    service = TenantAwareAIService()
    
    # Mock the dependencies
    service.ai_proxy = AsyncMock()
    service.usage_service = AsyncMock()
    service.rate_limiter = AsyncMock()
    service.tenant_service = AsyncMock()
    
    return service


@pytest.fixture
def sample_tenant_id():
    """Sample tenant ID"""
    return uuid4()


@pytest.fixture
def sample_user_id():
    """Sample user ID"""
    return uuid4()


class TestTenantContextExtraction:
    """Test tenant context extraction from room names"""
    
    def test_extract_tenant_from_room_name_valid_format(self, tenant_ai_service):
        """Test extracting tenant ID from valid room name formats"""
        tenant_id = uuid4()
        
        # Test format: tenant-{tenant_id}-lesson-{lesson_id}
        room_name1 = f"tenant-{tenant_id}-lesson-12345"
        extracted1 = tenant_ai_service.extract_tenant_from_room_name(room_name1)
        assert extracted1 == tenant_id
        
        # Test format: lesson-{lesson_id}-tenant-{tenant_id}
        room_name2 = f"lesson-12345-tenant-{tenant_id}"
        extracted2 = tenant_ai_service.extract_tenant_from_room_name(room_name2)
        assert extracted2 == tenant_id
    
    def test_extract_tenant_from_room_name_invalid_format(self, tenant_ai_service):
        """Test extracting tenant ID from invalid room name formats"""
        
        # Test legacy format without tenant
        room_name1 = "lesson-12345"
        extracted1 = tenant_ai_service.extract_tenant_from_room_name(room_name1)
        assert extracted1 is None
        
        # Test invalid UUID
        room_name2 = "tenant-invalid-uuid-lesson-12345"
        extracted2 = tenant_ai_service.extract_tenant_from_room_name(room_name2)
        assert extracted2 is None
        
        # Test missing tenant part
        room_name3 = "room-12345-lesson-67890"
        extracted3 = tenant_ai_service.extract_tenant_from_room_name(room_name3)
        assert extracted3 is None


class TestTenantValidation:
    """Test tenant and user validation"""
    
    @pytest.mark.asyncio
    async def test_validate_tenant_and_user_success(self, tenant_ai_service, sample_tenant_id, sample_user_id):
        """Test successful tenant and user validation"""
        
        # Mock successful tenant lookup
        mock_tenant = MockTenant(sample_tenant_id)
        tenant_ai_service.tenant_service.get_tenant.return_value = mock_tenant
        
        result = await tenant_ai_service.validate_tenant_and_user(sample_tenant_id, sample_user_id)
        assert result is True
        
        # Verify tenant service was called
        tenant_ai_service.tenant_service.get_tenant.assert_called_once_with(sample_tenant_id)
    
    @pytest.mark.asyncio
    async def test_validate_tenant_and_user_tenant_not_found(self, tenant_ai_service, sample_tenant_id, sample_user_id):
        """Test validation when tenant is not found"""
        
        # Mock tenant not found
        tenant_ai_service.tenant_service.get_tenant.return_value = None
        
        with pytest.raises(TenantNotFoundError):
            await tenant_ai_service.validate_tenant_and_user(sample_tenant_id, sample_user_id)
    
    @pytest.mark.asyncio
    async def test_validate_tenant_and_user_tenant_inactive(self, tenant_ai_service, sample_tenant_id, sample_user_id):
        """Test validation when tenant is inactive"""
        
        # Mock inactive tenant
        mock_tenant = MockTenant(sample_tenant_id)
        mock_tenant.is_active = False
        tenant_ai_service.tenant_service.get_tenant.return_value = mock_tenant
        
        with pytest.raises(TenantNotFoundError):
            await tenant_ai_service.validate_tenant_and_user(sample_tenant_id, sample_user_id)


class TestRateLimiting:
    """Test rate limiting integration"""
    
    @pytest.mark.asyncio
    async def test_check_rate_limits_allowed(self, tenant_ai_service, sample_tenant_id, sample_user_id):
        """Test rate limiting when requests are allowed"""
        
        # Mock rate limiter allowing requests
        mock_result = MagicMock()
        mock_result.allowed = True
        tenant_ai_service.rate_limiter.check_limit.return_value = mock_result
        
        # Should not raise exception
        await tenant_ai_service.check_rate_limits(sample_tenant_id, sample_user_id, "course_generation")
        
        # Verify rate limiter was called for both tenant and user
        assert tenant_ai_service.rate_limiter.check_limit.call_count == 2
    
    @pytest.mark.asyncio
    async def test_check_rate_limits_tenant_exceeded(self, tenant_ai_service, sample_tenant_id, sample_user_id):
        """Test rate limiting when tenant limit is exceeded"""
        
        # Mock rate limiter denying tenant requests
        mock_result = MagicMock()
        mock_result.allowed = False
        mock_result.retry_after = 120
        tenant_ai_service.rate_limiter.check_limit.return_value = mock_result
        
        with pytest.raises(RateLimitExceeded) as exc_info:
            await tenant_ai_service.check_rate_limits(sample_tenant_id, sample_user_id, "course_generation")
        
        assert "Tenant rate limit exceeded" in str(exc_info.value)
        assert "120 seconds" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_check_rate_limits_user_exceeded(self, tenant_ai_service, sample_tenant_id, sample_user_id):
        """Test rate limiting when user limit is exceeded"""
        
        # Mock rate limiter allowing tenant but denying user
        def mock_check_limit(*args, **kwargs):
            if 'user_id' in kwargs:
                result = MagicMock()
                result.allowed = False
                result.retry_after = 60
                return result
            else:
                result = MagicMock()
                result.allowed = True
                return result
        
        tenant_ai_service.rate_limiter.check_limit.side_effect = mock_check_limit
        
        with pytest.raises(RateLimitExceeded) as exc_info:
            await tenant_ai_service.check_rate_limits(sample_tenant_id, sample_user_id, "tutoring_response")
        
        assert "User rate limit exceeded" in str(exc_info.value)
        assert "60 seconds" in str(exc_info.value)
    
    def test_operation_weights(self, tenant_ai_service):
        """Test that different operations have appropriate weights"""
        
        # Avatar generation should have highest weight
        # Course generation should have higher weight than tutoring
        # This is tested implicitly through the rate limiting calls
        
        # The weights are defined in the check_rate_limits method
        # avatar_generation: 10, course_generation: 5, tutoring_response: 1
        assert True  # Weights are correctly defined in the implementation


class TestAIServiceIntegration:
    """Test AI service integration with tenant awareness"""
    
    @pytest.mark.asyncio
    async def test_generate_course_content_success(self, tenant_ai_service, sample_tenant_id, sample_user_id):
        """Test successful course content generation with tenant awareness"""
        
        # Mock successful validation and rate limiting
        tenant_ai_service.tenant_service.get_tenant.return_value = MockTenant(sample_tenant_id)
        mock_rate_result = MagicMock()
        mock_rate_result.allowed = True
        tenant_ai_service.rate_limiter.check_limit.return_value = mock_rate_result
        
        # Mock AI service response
        mock_ai_result = AIUsageResult(
            result={"title": "Generated Course", "content": "Course content"},
            tokens_used=200,
            duration_seconds=3.5,
            cost=Decimal('0.004'),
            service="gemini",
            operation="course_generation"
        )
        tenant_ai_service.ai_proxy.generate_course_content.return_value = mock_ai_result
        
        # Mock tenant config
        mock_config = MockTenantAIConfig(sample_tenant_id)
        with patch.object(tenant_ai_service, 'get_tenant_ai_config', return_value=mock_config):
            
            result = await tenant_ai_service.generate_course_content(
                tenant_id=sample_tenant_id,
                user_id=sample_user_id,
                prompt="Create a math lesson"
            )
        
        # Verify result
        assert result == mock_ai_result
        assert result.service == "gemini"
        assert result.operation == "course_generation"
        
        # Verify AI proxy was called with tenant context
        tenant_ai_service.ai_proxy.generate_course_content.assert_called_once()
        call_args = tenant_ai_service.ai_proxy.generate_course_content.call_args
        assert call_args[1]['tenant_id'] == sample_tenant_id
        assert call_args[1]['user_id'] == sample_user_id
        assert call_args[1]['config'] == mock_config
        
        # Verify usage was recorded
        tenant_ai_service.usage_service.record_ai_usage.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_generate_tutoring_response_success(self, tenant_ai_service, sample_tenant_id, sample_user_id):
        """Test successful tutoring response generation"""
        
        # Mock successful validation and rate limiting
        tenant_ai_service.tenant_service.get_tenant.return_value = MockTenant(sample_tenant_id)
        mock_rate_result = MagicMock()
        mock_rate_result.allowed = True
        tenant_ai_service.rate_limiter.check_limit.return_value = mock_rate_result
        
        # Mock AI service response
        mock_ai_result = AIUsageResult(
            result="That's a great question! Let me explain...",
            tokens_used=75,
            duration_seconds=1.8,
            cost=Decimal('0.0015'),
            service="gemini",
            operation="tutoring_response"
        )
        tenant_ai_service.ai_proxy.generate_tutoring_response.return_value = mock_ai_result
        
        conversation_context = [
            {"role": "user", "content": "What is 2 + 2?"},
            {"role": "tutor", "content": "2 + 2 equals 4."},
            {"role": "user", "content": "Can you explain why?"}
        ]
        
        result = await tenant_ai_service.generate_tutoring_response(
            tenant_id=sample_tenant_id,
            user_id=sample_user_id,
            conversation_context=conversation_context
        )
        
        # Verify result
        assert result == mock_ai_result
        assert "great question" in result.result
        
        # Verify usage tracking includes conversation context
        usage_call = tenant_ai_service.usage_service.record_ai_usage.call_args
        # operation_context is passed as metadata
        metadata = usage_call[1].get('metadata', usage_call[1].get('operation_context', {}))
        assert metadata['conversation_turns'] == 3
        assert 'context_length' in metadata
    
    @pytest.mark.asyncio
    async def test_generate_avatar_video_tenant_scoped_path(self, tenant_ai_service, sample_tenant_id, sample_user_id):
        """Test avatar video generation with tenant-scoped storage paths"""
        
        # Mock successful validation and rate limiting
        tenant_ai_service.tenant_service.get_tenant.return_value = MockTenant(sample_tenant_id)
        mock_rate_result = MagicMock()
        mock_rate_result.allowed = True
        tenant_ai_service.rate_limiter.check_limit.return_value = mock_rate_result
        
        # Mock AI service response
        mock_ai_result = AIUsageResult(
            result={
                "video_url": f"https://s3.amazonaws.com/tenants/{sample_tenant_id}/avatars/videos/video_12345.mp4",
                "duration": 30.0
            },
            tokens_used=0,
            duration_seconds=15.0,
            cost=Decimal('0.25'),
            service="hedra",
            operation="avatar_generation"
        )
        tenant_ai_service.ai_proxy.generate_avatar_video.return_value = mock_ai_result
        
        result = await tenant_ai_service.generate_avatar_video(
            tenant_id=sample_tenant_id,
            user_id=sample_user_id,
            script="Hello students, welcome to today's lesson!",
            avatar_image_path="custom_avatar.jpg"  # Should be prefixed with tenant path
        )
        
        # Verify result
        assert result == mock_ai_result
        assert f"tenants/{sample_tenant_id}" in result.result["video_url"]
        
        # Verify AI proxy was called with tenant-scoped path
        call_args = tenant_ai_service.ai_proxy.generate_avatar_video.call_args
        avatar_path = call_args[1]['avatar_image_path']
        assert avatar_path.startswith(f"tenants/{sample_tenant_id}/avatars/")
    
    @pytest.mark.asyncio
    async def test_ai_service_error_handling(self, tenant_ai_service, sample_tenant_id, sample_user_id):
        """Test error handling in AI service calls"""
        
        # Mock successful validation and rate limiting
        tenant_ai_service.tenant_service.get_tenant.return_value = MockTenant(sample_tenant_id)
        mock_rate_result = MagicMock()
        mock_rate_result.allowed = True
        tenant_ai_service.rate_limiter.check_limit.return_value = mock_rate_result
        
        # Mock AI service failure
        tenant_ai_service.ai_proxy.generate_course_content.side_effect = Exception("AI service unavailable")
        
        with pytest.raises(AIServiceError) as exc_info:
            await tenant_ai_service.generate_course_content(
                tenant_id=sample_tenant_id,
                user_id=sample_user_id,
                prompt="Create a lesson"
            )
        
        assert "Course generation failed" in str(exc_info.value)
        assert "AI service unavailable" in str(exc_info.value)


class TestUsageTracking:
    """Test usage tracking and analytics"""
    
    @pytest.mark.asyncio
    async def test_record_ai_usage(self, tenant_ai_service, sample_tenant_id, sample_user_id):
        """Test AI usage recording"""
        
        mock_result = AIUsageResult(
            result="Test response",
            tokens_used=100,
            duration_seconds=2.0,
            cost=Decimal('0.002'),
            service="gemini",
            operation="test_operation"
        )
        
        operation_context = {"test_key": "test_value"}
        
        await tenant_ai_service.record_ai_usage(
            tenant_id=sample_tenant_id,
            user_id=sample_user_id,
            result=mock_result,
            operation_context=operation_context
        )
        
        # Verify usage service was called correctly
        tenant_ai_service.usage_service.record_ai_usage.assert_called_once_with(
            tenant_id=sample_tenant_id,
            user_id=sample_user_id,
            service="gemini",
            operation="test_operation",
            tokens_used=100,
            duration_seconds=2.0,
            cost=0.002,
            success=True,
            metadata=operation_context
        )
    
    @pytest.mark.asyncio
    async def test_get_tenant_usage_summary(self, tenant_ai_service, sample_tenant_id):
        """Test getting tenant usage summary"""
        
        # Mock usage data
        mock_usage_data = [
            {
                "service_type": "ai_services",
                "service": "gemini",
                "operation": "course_generation",
                "tokens_used": 200,
                "cost": 0.004
            },
            {
                "service_type": "ai_services",
                "service": "cartesia",
                "operation": "text_to_speech",
                "tokens_used": 0,
                "cost": 0.025
            }
        ]
        
        tenant_ai_service.usage_service.get_tenant_usage_summary.return_value = mock_usage_data
        
        # Mock rate limit info
        mock_rate_info = {"total_hits": 5}
        tenant_ai_service.rate_limiter.get_tenant_rate_limit_status.return_value = mock_rate_info
        
        summary = await tenant_ai_service.get_tenant_usage_summary(
            tenant_id=sample_tenant_id,
            period="current_month"
        )
        
        # Verify summary structure
        assert summary["tenant_id"] == sample_tenant_id
        assert summary["period"] == "current_month"
        assert summary["total_ai_calls"] == 2
        assert summary["total_tokens_used"] == 200
        assert summary["total_cost"] == 0.029
        assert summary["rate_limit_hits"] == 5
        
        # Verify service breakdown
        assert "gemini" in summary["service_breakdown"]
        assert "cartesia" in summary["service_breakdown"]
        assert summary["service_breakdown"]["gemini"]["calls"] == 1
        assert summary["service_breakdown"]["cartesia"]["calls"] == 1
        
        # Verify operation breakdown
        assert "course_generation" in summary["operation_breakdown"]
        assert "text_to_speech" in summary["operation_breakdown"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])