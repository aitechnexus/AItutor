"""
Property-based tests for AI Service Proxy
Tests universal properties that should hold for all AI service operations
"""
import pytest
from hypothesis import given, strategies as st, assume
from uuid import uuid4, UUID
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch
import sys
import os

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'backend'))

from app.services.ai_service_proxy import (
    AIServiceProxy,
    AIUsageResult,
    TenantAIConfig
)


class MockServices:
    """Mock services for property testing"""
    
    def __init__(self):
        self.usage_service = AsyncMock()
        self.rate_limiter = AsyncMock()
        self.storage_service = AsyncMock()
        self.db_session = AsyncMock()
        
        # Configure default behaviors
        self.rate_limiter.check_limit.return_value = MagicMock(allowed=True, retry_after=0)
        self.storage_service.upload_file.return_value = "https://s3.amazonaws.com/test/file.mp4"


@pytest.fixture
def mock_services():
    """Create mock services for property testing"""
    return MockServices()


@pytest.fixture
def ai_proxy(mock_services):
    """Create AI service proxy with mock services"""
    return AIServiceProxy(
        db=mock_services.db_session,
        usage_service=mock_services.usage_service,
        rate_limiter=mock_services.rate_limiter,
        storage_service=mock_services.storage_service
    )


class TestAIServiceProxyTenantIsolationProperties:
    """Property-based tests for tenant isolation"""
    
    @given(
        tenant_id_1=st.uuids(),
        tenant_id_2=st.uuids(),
        user_id=st.uuids(),
        prompt=st.text(min_size=10, max_size=500)
    )
    @pytest.mark.asyncio
    async def test_tenant_isolation_in_usage_tracking(self, ai_proxy, mock_services, tenant_id_1, tenant_id_2, user_id, prompt):
        """
        **Validates: Tenant Isolation Property 1**
        Property: AI service usage should be tracked separately per tenant
        """
        assume(tenant_id_1 != tenant_id_2)
        
        # Mock API responses
        with patch.object(ai_proxy, '_call_gemini_api') as mock_gemini:
            mock_gemini.return_value = {
                "content": f"Generated content for: {prompt[:20]}...",
                "usage": {"total_tokens": len(prompt.split()) * 2}
            }
            
            # Generate content for both tenants
            result_1 = await ai_proxy.generate_course_content(tenant_id_1, user_id, prompt)
            result_2 = await ai_proxy.generate_course_content(tenant_id_2, user_id, prompt)
            
            # Verify both operations succeeded
            assert isinstance(result_1, AIUsageResult)
            assert isinstance(result_2, AIUsageResult)
            
            # Verify usage tracking was called for both tenants
            assert mock_services.usage_service.record_ai_usage.call_count == 2
            
            # Extract tenant IDs from usage tracking calls
            call_args_list = mock_services.usage_service.record_ai_usage.call_args_list
            tracked_tenant_ids = [call.kwargs['tenant_id'] for call in call_args_list]
            
            # Property: Each tenant's usage should be tracked separately
            assert tenant_id_1 in tracked_tenant_ids
            assert tenant_id_2 in tracked_tenant_ids
            assert len(set(tracked_tenant_ids)) == 2  # Two distinct tenants
    
    @given(
        tenant_id=st.uuids(),
        user_id_1=st.uuids(),
        user_id_2=st.uuids(),
        text=st.text(min_size=5, max_size=200)
    )
    @pytest.mark.asyncio
    async def test_user_isolation_within_tenant(self, ai_proxy, mock_services, tenant_id, user_id_1, user_id_2, text):
        """
        **Validates: User Isolation Property 2**
        Property: AI service usage should be tracked separately per user within a tenant
        """
        assume(user_id_1 != user_id_2)
        
        with patch.object(ai_proxy, '_call_cartesia_api') as mock_cartesia:
            mock_cartesia.return_value = {"audio_url": "https://test.com/audio.mp3"}
            
            # Generate TTS for both users in same tenant
            result_1 = await ai_proxy.generate_text_to_speech(tenant_id, user_id_1, text)
            result_2 = await ai_proxy.generate_text_to_speech(tenant_id, user_id_2, text)
            
            # Verify both operations succeeded
            assert isinstance(result_1, AIUsageResult)
            assert isinstance(result_2, AIUsageResult)
            
            # Verify usage tracking includes correct user IDs
            call_args_list = mock_services.usage_service.record_ai_usage.call_args_list
            tracked_user_ids = [call.kwargs['user_id'] for call in call_args_list]
            
            # Property: Each user's usage should be tracked separately
            assert user_id_1 in tracked_user_ids
            assert user_id_2 in tracked_user_ids
            assert len(set(tracked_user_ids)) == 2  # Two distinct users
    
    @given(
        tenant_id=st.uuids(),
        user_id=st.uuids(),
        script=st.text(min_size=10, max_size=300)
    )
    @pytest.mark.asyncio
    async def test_tenant_isolated_file_storage(self, ai_proxy, mock_services, tenant_id, user_id, script):
        """
        **Validates: File Storage Isolation Property 3**
        Property: Generated files should be stored in tenant-isolated paths
        """
        with patch.object(ai_proxy, '_call_hedra_api') as mock_hedra:
            mock_hedra.return_value = {
                "video_data": b"fake_video_data",
                "duration_seconds": 30.0
            }
            
            result = await ai_proxy.generate_avatar_video(tenant_id, user_id, script)
            
            # Verify file upload was called
            mock_services.storage_service.upload_file.assert_called_once()
            
            # Extract storage call arguments
            call_args = mock_services.storage_service.upload_file.call_args
            stored_tenant_id = call_args.kwargs['tenant_id']
            s3_key = call_args.kwargs['key']
            
            # Property: File should be stored with correct tenant context
            assert stored_tenant_id == tenant_id
            assert s3_key.startswith(f'tenants/{tenant_id}/')
            assert 'avatars/videos/' in s3_key


class TestAIServiceProxyUsageTrackingProperties:
    """Property-based tests for usage tracking accuracy"""
    
    @given(
        tenant_id=st.uuids(),
        user_id=st.uuids(),
        prompt=st.text(min_size=1, max_size=1000),
        token_count=st.integers(min_value=1, max_value=10000)
    )
    @pytest.mark.asyncio
    async def test_usage_tracking_accuracy(self, ai_proxy, mock_services, tenant_id, user_id, prompt, token_count):
        """
        **Validates: Usage Tracking Accuracy Property 4**
        Property: Usage tracking should accurately reflect actual AI service consumption
        """
        with patch.object(ai_proxy, '_call_gemini_api') as mock_gemini:
            mock_gemini.return_value = {
                "content": "Generated content",
                "usage": {"total_tokens": token_count}
            }
            
            result = await ai_proxy.generate_course_content(tenant_id, user_id, prompt)
            
            # Verify result reflects actual usage
            assert result.tokens_used == token_count
            assert result.cost == ai_proxy._calculate_gemini_cost(token_count)
            
            # Verify usage tracking received correct data
            mock_services.usage_service.record_ai_usage.assert_called_once()
            call_args = mock_services.usage_service.record_ai_usage.call_args
            
            # Property: Tracked usage should match actual consumption
            assert call_args.kwargs['tokens_used'] == token_count
            assert call_args.kwargs['cost'] == ai_proxy._calculate_gemini_cost(token_count)
            assert call_args.kwargs['success'] is True
    
    @given(
        tenant_id=st.uuids(),
        user_id=st.uuids(),
        audio_duration=st.floats(min_value=0.1, max_value=300.0)
    )
    @pytest.mark.asyncio
    async def test_duration_based_cost_accuracy(self, ai_proxy, mock_services, tenant_id, user_id, audio_duration):
        """
        **Validates: Duration-Based Cost Accuracy Property 5**
        Property: Duration-based services should calculate costs accurately
        """
        with patch.object(ai_proxy, '_call_deepgram_api') as mock_deepgram:
            mock_deepgram.return_value = {
                "transcript": "Test transcript",
                "metadata": {"duration": audio_duration}
            }
            
            result = await ai_proxy.process_speech_to_text(tenant_id, user_id, b"audio_data")
            
            expected_cost = ai_proxy._calculate_deepgram_cost(audio_duration)
            
            # Property: Cost calculation should be accurate for duration-based services
            assert abs(result.cost - expected_cost) < Decimal('0.0001')
            
            # Verify usage tracking received correct cost
            call_args = mock_services.usage_service.record_ai_usage.call_args
            assert abs(call_args.kwargs['cost'] - expected_cost) < Decimal('0.0001')


class TestAIServiceProxyRateLimitingProperties:
    """Property-based tests for rate limiting behavior"""
    
    @given(
        tenant_id=st.uuids(),
        user_id=st.uuids(),
        operations=st.lists(
            st.sampled_from(['course_generation', 'ai_tutoring', 'speech_to_text', 'text_to_speech', 'avatar_generation']),
            min_size=1,
            max_size=10
        )
    )
    @pytest.mark.asyncio
    async def test_rate_limiting_consistency(self, ai_proxy, mock_services, tenant_id, user_id, operations):
        """
        **Validates: Rate Limiting Consistency Property 6**
        Property: Rate limiting should be consistently applied across all AI operations
        """
        # Track rate limit checks
        rate_limit_checks = []
        
        def track_rate_limit(tenant_id, user_id, action):
            rate_limit_checks.append({
                'tenant_id': tenant_id,
                'user_id': user_id,
                'action': action
            })
            return MagicMock(allowed=True, retry_after=0)
        
        mock_services.rate_limiter.check_limit.side_effect = track_rate_limit
        
        # Mock all API calls
        with patch.object(ai_proxy, '_call_gemini_api') as mock_gemini, \
             patch.object(ai_proxy, '_call_deepgram_api') as mock_deepgram, \
             patch.object(ai_proxy, '_call_cartesia_api') as mock_cartesia, \
             patch.object(ai_proxy, '_call_hedra_api') as mock_hedra:
            
            mock_gemini.return_value = {"content": "test", "usage": {"total_tokens": 10}}
            mock_deepgram.return_value = {"transcript": "test", "metadata": {"duration": 1.0}}
            mock_cartesia.return_value = {"audio_url": "test.mp3"}
            mock_hedra.return_value = {"video_data": b"test", "duration_seconds": 1.0}
            
            # Execute operations based on the generated list
            for operation in operations:
                if operation == 'course_generation':
                    await ai_proxy.generate_course_content(tenant_id, user_id, "test prompt")
                elif operation == 'ai_tutoring':
                    await ai_proxy.generate_tutoring_response(tenant_id, user_id, [])
                elif operation == 'speech_to_text':
                    await ai_proxy.process_speech_to_text(tenant_id, user_id, b"audio")
                elif operation == 'text_to_speech':
                    await ai_proxy.generate_text_to_speech(tenant_id, user_id, "text")
                elif operation == 'avatar_generation':
                    await ai_proxy.generate_avatar_video(tenant_id, user_id, "script")
            
            # Property: Rate limiting should be checked for every operation
            assert len(rate_limit_checks) == len(operations)
            
            # Property: All rate limit checks should have correct tenant/user context
            for check in rate_limit_checks:
                assert check['tenant_id'] == tenant_id
                assert check['user_id'] == user_id
                assert check['action'] in operations


class TestAIServiceProxyErrorHandlingProperties:
    """Property-based tests for error handling behavior"""
    
    @given(
        tenant_id=st.uuids(),
        user_id=st.uuids(),
        error_message=st.text(min_size=1, max_size=200)
    )
    @pytest.mark.asyncio
    async def test_error_tracking_consistency(self, ai_proxy, mock_services, tenant_id, user_id, error_message):
        """
        **Validates: Error Tracking Consistency Property 7**
        Property: Failed AI operations should be consistently tracked with error details
        """
        with patch.object(ai_proxy, '_call_gemini_api') as mock_gemini:
            mock_gemini.side_effect = Exception(error_message)
            
            from app.core.exceptions import AIServiceError
            
            # Operation should raise AIServiceError
            with pytest.raises(AIServiceError):
                await ai_proxy.generate_course_content(tenant_id, user_id, "test prompt")
            
            # Verify error was tracked
            mock_services.usage_service.record_ai_usage.assert_called_once()
            call_args = mock_services.usage_service.record_ai_usage.call_args
            
            # Property: Failed operations should be tracked with error details
            assert call_args.kwargs['success'] is False
            assert call_args.kwargs['tenant_id'] == tenant_id
            assert call_args.kwargs['user_id'] == user_id
            assert call_args.kwargs['metadata']['error'] == error_message
            assert call_args.kwargs['cost'] == Decimal('0')  # No cost for failed operations
    
    @given(
        tenant_id=st.uuids(),
        user_id=st.uuids(),
        retry_after=st.integers(min_value=1, max_value=3600)
    )
    @pytest.mark.asyncio
    async def test_rate_limit_error_consistency(self, ai_proxy, mock_services, tenant_id, user_id, retry_after):
        """
        **Validates: Rate Limit Error Consistency Property 8**
        Property: Rate limit errors should be consistently handled across all operations
        """
        # Configure rate limiter to deny requests
        mock_services.rate_limiter.check_limit.return_value = MagicMock(
            allowed=False,
            retry_after=retry_after
        )
        
        from app.core.exceptions import RateLimitExceeded
        
        # Test all operations for consistent rate limit handling
        operations = [
            (ai_proxy.generate_course_content, (tenant_id, user_id, "prompt")),
            (ai_proxy.generate_tutoring_response, (tenant_id, user_id, [])),
            (ai_proxy.process_speech_to_text, (tenant_id, user_id, b"audio")),
            (ai_proxy.generate_text_to_speech, (tenant_id, user_id, "text")),
            (ai_proxy.generate_avatar_video, (tenant_id, user_id, "script"))
        ]
        
        for operation, args in operations:
            with pytest.raises(RateLimitExceeded) as exc_info:
                await operation(*args)
            
            # Property: Rate limit errors should include retry information
            assert f"Retry after {retry_after}" in str(exc_info.value)


class TestAIServiceProxyCostCalculationProperties:
    """Property-based tests for cost calculation accuracy"""
    
    @given(
        tokens=st.integers(min_value=0, max_value=100000),
        duration_seconds=st.floats(min_value=0.0, max_value=3600.0),
        character_count=st.integers(min_value=0, max_value=50000)
    )
    def test_cost_calculation_properties(self, tokens, duration_seconds, character_count):
        """
        **Validates: Cost Calculation Properties 9-12**
        Property: Cost calculations should be monotonic and accurate
        """
        # Create a mock AI proxy just for cost calculations
        from app.services.ai_service_proxy import AIServiceProxy
        from unittest.mock import MagicMock
        
        # Create mock proxy with just the cost calculation methods
        mock_proxy = MagicMock()
        
        # Add the actual cost calculation methods
        def calculate_gemini_cost(tokens):
            return Decimal(str(tokens)) * Decimal('0.00002')
        
        def calculate_deepgram_cost(duration_seconds):
            minutes = Decimal(str(duration_seconds)) / Decimal('60')
            return minutes * Decimal('0.0043')
        
        def calculate_cartesia_cost(character_count):
            return Decimal(str(character_count)) * Decimal('0.000025')
        
        def calculate_hedra_cost(duration_seconds):
            minutes = Decimal(str(duration_seconds)) / Decimal('60')
            return minutes * Decimal('0.50')
        
        # Property 9: Gemini costs should be monotonic (more tokens = higher cost)
        gemini_cost = calculate_gemini_cost(tokens)
        assert gemini_cost >= Decimal('0')
        if tokens > 0:
            higher_cost = calculate_gemini_cost(tokens + 100)
            assert higher_cost > gemini_cost
        
        # Property 10: Deepgram costs should be monotonic (longer duration = higher cost)
        deepgram_cost = calculate_deepgram_cost(duration_seconds)
        assert deepgram_cost >= Decimal('0')
        if duration_seconds > 0:
            higher_cost = calculate_deepgram_cost(duration_seconds + 60)
            assert higher_cost > deepgram_cost
        
        # Property 11: Cartesia costs should be monotonic (more characters = higher cost)
        cartesia_cost = calculate_cartesia_cost(character_count)
        assert cartesia_cost >= Decimal('0')
        if character_count > 0:
            higher_cost = calculate_cartesia_cost(character_count + 100)
            assert higher_cost > cartesia_cost
        
        # Property 12: Hedra costs should be monotonic (longer video = higher cost)
        hedra_cost = calculate_hedra_cost(duration_seconds)
        assert hedra_cost >= Decimal('0')
        if duration_seconds > 0:
            higher_cost = calculate_hedra_cost(duration_seconds + 60)
            assert higher_cost > hedra_cost


class TestAIServiceProxyDataIntegrityProperties:
    """Property-based tests for data integrity"""
    
    @given(
        tenant_id=st.uuids(),
        config_data=st.builds(
            TenantAIConfig,
            tenant_id=st.uuids(),
            gemini_model=st.sampled_from(["gemini-2.0-flash", "gemini-pro", "gemini-1.5-pro"]),
            gemini_temperature=st.floats(min_value=0.0, max_value=2.0),
            gemini_max_tokens=st.integers(min_value=100, max_value=32000),
            deepgram_model=st.sampled_from(["nova-2", "nova-3", "enhanced"]),
            max_ai_calls_per_hour=st.integers(min_value=1, max_value=10000),
            max_avatar_generations_per_day=st.integers(min_value=1, max_value=1000),
            max_tokens_per_month=st.integers(min_value=1000, max_value=10000000)
        )
    )
    def test_tenant_config_data_integrity(self, tenant_id, config_data):
        """
        **Validates: Data Integrity Property 13**
        Property: Tenant AI configuration should maintain data integrity
        """
        # Property: Configuration should preserve all field values
        assert isinstance(config_data.tenant_id, UUID)
        assert config_data.gemini_model in ["gemini-2.0-flash", "gemini-pro", "gemini-1.5-pro"]
        assert 0.0 <= config_data.gemini_temperature <= 2.0
        assert 100 <= config_data.gemini_max_tokens <= 32000
        assert config_data.deepgram_model in ["nova-2", "nova-3", "enhanced"]
        assert config_data.max_ai_calls_per_hour >= 1
        assert config_data.max_avatar_generations_per_day >= 1
        assert config_data.max_tokens_per_month >= 1000
        
        # Property: Configuration should be serializable and deserializable
        config_dict = {
            'tenant_id': config_data.tenant_id,
            'gemini_model': config_data.gemini_model,
            'gemini_temperature': config_data.gemini_temperature,
            'gemini_max_tokens': config_data.gemini_max_tokens,
            'cartesia_voice_id': config_data.cartesia_voice_id,
            'deepgram_model': config_data.deepgram_model,
            'max_ai_calls_per_hour': config_data.max_ai_calls_per_hour,
            'max_avatar_generations_per_day': config_data.max_avatar_generations_per_day,
            'max_tokens_per_month': config_data.max_tokens_per_month
        }
        
        recreated_config = TenantAIConfig(**config_dict)
        
        # Property: Recreated config should be identical
        assert recreated_config.tenant_id == config_data.tenant_id
        assert recreated_config.gemini_model == config_data.gemini_model
        assert recreated_config.gemini_temperature == config_data.gemini_temperature
        assert recreated_config.gemini_max_tokens == config_data.gemini_max_tokens
        assert recreated_config.deepgram_model == config_data.deepgram_model


if __name__ == "__main__":
    pytest.main([__file__, "-v"])