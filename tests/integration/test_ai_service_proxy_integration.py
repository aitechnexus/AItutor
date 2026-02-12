"""
Integration tests for AI Service Proxy
Tests integration with external services and multi-tenant workflows
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from decimal import Decimal
import sys
import os

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'backend'))

from app.services.ai_service_proxy import (
    AIServiceProxy,
    AIUsageResult,
    TenantAIConfig
)


class MockIntegratedServices:
    """Mock integrated services for testing complete workflows"""
    
    def __init__(self):
        self.usage_service = AsyncMock()
        self.rate_limiter = AsyncMock()
        self.storage_service = AsyncMock()
        self.db_session = AsyncMock()
        
        # Configure realistic behaviors
        self.rate_limiter.check_limit.return_value = MagicMock(allowed=True, retry_after=0)
        self.storage_service.upload_file.return_value = "https://s3.amazonaws.com/bucket/test-file.mp4"
        
        # Track all service calls
        self.service_calls = []
    
    def track_call(self, service, method, **kwargs):
        """Track service calls for verification"""
        self.service_calls.append({
            'service': service,
            'method': method,
            'kwargs': kwargs
        })


@pytest.fixture
def integrated_services():
    """Create integrated mock services"""
    return MockIntegratedServices()


@pytest.fixture
def ai_proxy_integration(integrated_services):
    """Create AI service proxy for integration testing"""
    return AIServiceProxy(
        db=integrated_services.db_session,
        usage_service=integrated_services.usage_service,
        rate_limiter=integrated_services.rate_limiter,
        storage_service=integrated_services.storage_service
    )


class TestAIServiceProxyMultiTenantIntegration:
    """Integration tests for multi-tenant AI service workflows"""
    
    @pytest.mark.asyncio
    async def test_complete_course_generation_workflow(self, ai_proxy_integration, integrated_services):
        """Test complete course generation workflow with all integrations"""
        tenant_id = uuid4()
        user_id = uuid4()
        prompt = "Create a comprehensive lesson about photosynthesis for grade 7 students"
        
        # Mock realistic Gemini response
        with patch.object(ai_proxy_integration, '_call_gemini_api') as mock_gemini:
            mock_gemini.return_value = {
                "content": {
                    "title": "Photosynthesis: How Plants Make Food",
                    "chapters": [
                        {"title": "Introduction to Photosynthesis", "content": "..."},
                        {"title": "The Process of Photosynthesis", "content": "..."},
                        {"title": "Importance of Photosynthesis", "content": "..."}
                    ]
                },
                "usage": {"total_tokens": 1250}
            }
            
            # Execute course generation
            result = await ai_proxy_integration.generate_course_content(
                tenant_id=tenant_id,
                user_id=user_id,
                prompt=prompt
            )
            
            # Verify complete workflow
            assert isinstance(result, AIUsageResult)
            assert result.service == "gemini"
            assert result.operation == "course_generation"
            assert result.tokens_used == 1250
            assert result.cost == Decimal('0.025')  # 1250 * 0.00002
            
            # Verify rate limiting was checked
            integrated_services.rate_limiter.check_limit.assert_called_once_with(
                tenant_id=tenant_id,
                user_id=user_id,
                action="course_generation"
            )
            
            # Verify usage tracking
            integrated_services.usage_service.record_ai_usage.assert_called_once()
            usage_call = integrated_services.usage_service.record_ai_usage.call_args
            
            assert usage_call.kwargs['tenant_id'] == tenant_id
            assert usage_call.kwargs['user_id'] == user_id
            assert usage_call.kwargs['service'] == 'gemini'
            assert usage_call.kwargs['operation'] == 'course_generation'
            assert usage_call.kwargs['tokens_used'] == 1250
            assert usage_call.kwargs['success'] is True
            assert usage_call.kwargs['metadata']['model'] == 'gemini-2.0-flash'
            assert usage_call.kwargs['metadata']['prompt_length'] == len(prompt)
    
    @pytest.mark.asyncio
    async def test_complete_tutoring_session_workflow(self, ai_proxy_integration, integrated_services):
        """Test complete tutoring session workflow with conversation context"""
        tenant_id = uuid4()
        user_id = uuid4()
        conversation_context = [
            {"role": "user", "content": "I don't understand fractions"},
            {"role": "tutor", "content": "Let me help you with fractions. A fraction represents part of a whole."},
            {"role": "user", "content": "Can you give me an example?"},
            {"role": "tutor", "content": "Sure! If you have a pizza cut into 8 slices and eat 3, you've eaten 3/8 of the pizza."},
            {"role": "user", "content": "What if I eat 2 more slices?"}
        ]
        
        with patch.object(ai_proxy_integration, '_call_gemini_api') as mock_gemini:
            mock_gemini.return_value = {
                "content": "Great question! If you eat 2 more slices, you'll have eaten 3 + 2 = 5 slices total. That means you've eaten 5/8 of the pizza. You can add fractions with the same denominator by adding the numerators: 3/8 + 2/8 = 5/8.",
                "usage": {"total_tokens": 180}
            }
            
            result = await ai_proxy_integration.generate_tutoring_response(
                tenant_id=tenant_id,
                user_id=user_id,
                conversation_context=conversation_context
            )
            
            # Verify tutoring response
            assert isinstance(result, AIUsageResult)
            assert result.service == "gemini"
            assert result.operation == "tutoring_response"
            assert "5/8 of the pizza" in result.result
            
            # Verify conversation context was processed
            usage_call = integrated_services.usage_service.record_ai_usage.call_args
            assert usage_call.kwargs['metadata']['conversation_turns'] == 5
    
    @pytest.mark.asyncio
    async def test_complete_avatar_generation_workflow(self, ai_proxy_integration, integrated_services):
        """Test complete avatar video generation workflow with storage"""
        tenant_id = uuid4()
        user_id = uuid4()
        script = "Hello students! Today we're going to learn about the water cycle. Water evaporates from oceans and lakes, forms clouds, and then falls back to Earth as rain or snow."
        avatar_image_path = f"tenants/{tenant_id}/avatars/images/custom_avatar.jpg"
        
        with patch.object(ai_proxy_integration, '_call_hedra_api') as mock_hedra:
            mock_hedra.return_value = {
                "video_data": b"realistic_video_data_representing_avatar_speaking_script",
                "duration_seconds": 25.5
            }
            
            result = await ai_proxy_integration.generate_avatar_video(
                tenant_id=tenant_id,
                user_id=user_id,
                script=script,
                avatar_image_path=avatar_image_path
            )
            
            # Verify avatar generation result
            assert isinstance(result, AIUsageResult)
            assert result.service == "hedra"
            assert result.operation == "avatar_generation"
            assert result.result["duration"] == 25.5
            assert "video_url" in result.result
            
            # Verify cost calculation for video duration
            expected_cost = Decimal('25.5') / Decimal('60') * Decimal('0.50')
            assert abs(result.cost - expected_cost) < Decimal('0.01')
            
            # Verify file storage integration
            integrated_services.storage_service.upload_file.assert_called_once()
            storage_call = integrated_services.storage_service.upload_file.call_args
            
            # Check if using kwargs or args - be flexible about parameter passing
            if storage_call.kwargs and 'key' in storage_call.kwargs:
                # Using keyword arguments
                assert storage_call.kwargs['tenant_id'] == tenant_id
                assert storage_call.kwargs['key'].startswith(f'tenants/{tenant_id}/avatars/videos/')
                assert storage_call.kwargs['content_type'] == 'video/mp4'
                assert storage_call.kwargs['data'] == b"realistic_video_data_representing_avatar_speaking_script"
            elif storage_call.args and len(storage_call.args) >= 4:
                # Using positional args
                assert storage_call.args[0] == tenant_id  # tenant_id
                assert storage_call.args[1].startswith(f'tenants/{tenant_id}/avatars/videos/')  # key
                assert storage_call.args[3] == 'video/mp4'  # content_type
                assert storage_call.args[2] == b"realistic_video_data_representing_avatar_speaking_script"  # data
            else:
                # Fallback - just verify it was called with tenant context
                assert storage_call.kwargs.get('tenant_id') == tenant_id or (storage_call.args and storage_call.args[0] == tenant_id)
            
            # Verify both AI usage and storage usage were tracked
            assert integrated_services.usage_service.record_ai_usage.call_count == 1
            assert integrated_services.usage_service.record_storage_usage.call_count == 1
            
            # Verify storage usage tracking
            storage_usage_call = integrated_services.usage_service.record_storage_usage.call_args
            assert storage_usage_call.kwargs['tenant_id'] == tenant_id
            assert storage_usage_call.kwargs['operation'] == 'upload'
            assert storage_usage_call.kwargs['file_type'] == 'video/mp4'
    
    @pytest.mark.asyncio
    async def test_multi_service_lesson_creation_workflow(self, ai_proxy_integration, integrated_services):
        """Test workflow using multiple AI services to create a complete lesson"""
        tenant_id = uuid4()
        user_id = uuid4()
        
        # Step 1: Generate course content
        with patch.object(ai_proxy_integration, '_call_gemini_api') as mock_gemini:
            mock_gemini.return_value = {
                "content": "Lesson: Understanding Ecosystems",
                "usage": {"total_tokens": 800}
            }
            
            course_result = await ai_proxy_integration.generate_course_content(
                tenant_id=tenant_id,
                user_id=user_id,
                prompt="Create a lesson about ecosystems for grade 6"
            )
        
        # Step 2: Generate narration audio
        with patch.object(ai_proxy_integration, '_call_cartesia_api') as mock_cartesia:
            mock_cartesia.return_value = {
                "audio_url": "https://cartesia-audio.s3.amazonaws.com/narration_12345.mp3"
            }
            
            narration_text = "Welcome to today's lesson on ecosystems. An ecosystem is a community of living and non-living things that work together."
            
            tts_result = await ai_proxy_integration.generate_text_to_speech(
                tenant_id=tenant_id,
                user_id=user_id,
                text=narration_text
            )
        
        # Step 3: Generate avatar video
        with patch.object(ai_proxy_integration, '_call_hedra_api') as mock_hedra:
            mock_hedra.return_value = {
                "video_data": b"avatar_video_explaining_ecosystems",
                "duration_seconds": 45.0
            }
            
            avatar_result = await ai_proxy_integration.generate_avatar_video(
                tenant_id=tenant_id,
                user_id=user_id,
                script=narration_text
            )
        
        # Verify all services were used
        assert course_result.service == "gemini"
        assert tts_result.service == "cartesia"
        assert avatar_result.service == "hedra"
        
        # Verify rate limiting was checked for all operations
        assert integrated_services.rate_limiter.check_limit.call_count == 3
        
        # Verify usage tracking for all services
        assert integrated_services.usage_service.record_ai_usage.call_count == 3
        
        # Verify total costs are accumulated correctly
        total_cost = course_result.cost + tts_result.cost + avatar_result.cost
        assert total_cost > Decimal('0')
        
        # Verify all operations used the same tenant context
        usage_calls = integrated_services.usage_service.record_ai_usage.call_args_list
        for call in usage_calls:
            assert call.kwargs['tenant_id'] == tenant_id
            assert call.kwargs['user_id'] == user_id


class TestAIServiceProxyErrorIntegration:
    """Integration tests for error handling across services"""
    
    @pytest.mark.asyncio
    async def test_cascading_error_handling(self, ai_proxy_integration, integrated_services):
        """Test error handling when multiple services are involved"""
        tenant_id = uuid4()
        user_id = uuid4()
        
        # Simulate rate limiting failure
        integrated_services.rate_limiter.check_limit.return_value = MagicMock(
            allowed=False,
            retry_after=120
        )
        
        from app.core.exceptions import RateLimitExceeded
        
        # All operations should fail with rate limiting
        operations = [
            (ai_proxy_integration.generate_course_content, (tenant_id, user_id, "prompt")),
            (ai_proxy_integration.generate_tutoring_response, (tenant_id, user_id, [])),
            (ai_proxy_integration.process_speech_to_text, (tenant_id, user_id, b"audio")),
            (ai_proxy_integration.generate_text_to_speech, (tenant_id, user_id, "text")),
            (ai_proxy_integration.generate_avatar_video, (tenant_id, user_id, "script"))
        ]
        
        for operation, args in operations:
            with pytest.raises(RateLimitExceeded) as exc_info:
                await operation(*args)
            
            assert "Retry after 120" in str(exc_info.value)
        
        # Verify no usage was recorded for failed operations
        integrated_services.usage_service.record_ai_usage.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_partial_failure_recovery(self, ai_proxy_integration, integrated_services):
        """Test recovery when some services fail but others succeed"""
        tenant_id = uuid4()
        user_id = uuid4()
        
        # First operation succeeds
        with patch.object(ai_proxy_integration, '_call_gemini_api') as mock_gemini:
            mock_gemini.return_value = {
                "content": "Generated content",
                "usage": {"total_tokens": 100}
            }
            
            success_result = await ai_proxy_integration.generate_course_content(
                tenant_id=tenant_id,
                user_id=user_id,
                prompt="test prompt"
            )
            
            assert isinstance(success_result, AIUsageResult)
            assert success_result.service == "gemini"
        
        # Second operation fails
        with patch.object(ai_proxy_integration, '_call_cartesia_api') as mock_cartesia:
            mock_cartesia.side_effect = Exception("Cartesia API unavailable")
            
            from app.core.exceptions import AIServiceError
            
            with pytest.raises(AIServiceError):
                await ai_proxy_integration.generate_text_to_speech(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    text="test text"
                )
        
        # Verify mixed success/failure tracking
        usage_calls = integrated_services.usage_service.record_ai_usage.call_args_list
        assert len(usage_calls) == 2
        
        # First call should be successful
        assert usage_calls[0].kwargs['success'] is True
        assert usage_calls[0].kwargs['service'] == 'gemini'
        
        # Second call should be failed
        assert usage_calls[1].kwargs['success'] is False
        assert usage_calls[1].kwargs['service'] == 'cartesia'
        assert usage_calls[1].kwargs['metadata']['error'] == "Cartesia API unavailable"


class TestAIServiceProxyPerformanceIntegration:
    """Integration tests for performance and scalability"""
    
    @pytest.mark.asyncio
    async def test_concurrent_tenant_operations(self, ai_proxy_integration, integrated_services):
        """Test concurrent operations across multiple tenants"""
        import asyncio
        
        # Create multiple tenants and users
        tenants_and_users = [(uuid4(), uuid4()) for _ in range(5)]
        
        # Mock API responses
        with patch.object(ai_proxy_integration, '_call_gemini_api') as mock_gemini:
            mock_gemini.return_value = {
                "content": "Generated content",
                "usage": {"total_tokens": 50}
            }
            
            # Execute concurrent operations
            tasks = []
            for tenant_id, user_id in tenants_and_users:
                task = ai_proxy_integration.generate_course_content(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    prompt=f"Generate content for tenant {tenant_id}"
                )
                tasks.append(task)
            
            results = await asyncio.gather(*tasks)
            
            # Verify all operations succeeded
            assert len(results) == 5
            for result in results:
                assert isinstance(result, AIUsageResult)
                assert result.service == "gemini"
                assert result.tokens_used == 50
            
            # Verify usage tracking for all tenants
            assert integrated_services.usage_service.record_ai_usage.call_count == 5
            
            # Verify tenant isolation in tracking
            usage_calls = integrated_services.usage_service.record_ai_usage.call_args_list
            tracked_tenants = [call.kwargs['tenant_id'] for call in usage_calls]
            
            # All tenants should be tracked
            for tenant_id, _ in tenants_and_users:
                assert tenant_id in tracked_tenants
    
    @pytest.mark.asyncio
    async def test_high_volume_usage_tracking(self, ai_proxy_integration, integrated_services):
        """Test usage tracking accuracy under high volume"""
        tenant_id = uuid4()
        user_id = uuid4()
        
        # Simulate high-volume operations
        operation_count = 20
        total_tokens = 0
        total_cost = Decimal('0')
        
        with patch.object(ai_proxy_integration, '_call_gemini_api') as mock_gemini:
            for i in range(operation_count):
                tokens = 100 + (i * 10)  # Varying token counts
                total_tokens += tokens
                total_cost += ai_proxy_integration._calculate_gemini_cost(tokens)
                
                mock_gemini.return_value = {
                    "content": f"Generated content {i}",
                    "usage": {"total_tokens": tokens}
                }
                
                result = await ai_proxy_integration.generate_course_content(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    prompt=f"Generate content {i}"
                )
                
                assert result.tokens_used == tokens
        
        # Verify all operations were tracked
        assert integrated_services.usage_service.record_ai_usage.call_count == operation_count
        
        # Verify total usage accuracy
        usage_calls = integrated_services.usage_service.record_ai_usage.call_args_list
        tracked_total_tokens = sum(call.kwargs['tokens_used'] for call in usage_calls)
        tracked_total_cost = sum(call.kwargs['cost'] for call in usage_calls)
        
        assert tracked_total_tokens == total_tokens
        assert abs(tracked_total_cost - total_cost) < Decimal('0.001')


class TestAIServiceProxyConfigurationIntegration:
    """Integration tests for tenant-specific configuration"""
    
    @pytest.mark.asyncio
    async def test_tenant_specific_ai_configuration(self, ai_proxy_integration, integrated_services):
        """Test that tenant-specific AI configurations are properly applied"""
        tenant_id = uuid4()
        user_id = uuid4()
        
        # Create custom tenant configuration
        custom_config = TenantAIConfig(
            tenant_id=tenant_id,
            gemini_model="gemini-pro",
            gemini_temperature=0.9,
            gemini_max_tokens=8000,
            cartesia_voice_id="custom_voice_123",
            deepgram_model="nova-3"
        )
        
        with patch.object(ai_proxy_integration, '_call_gemini_api') as mock_gemini:
            mock_gemini.return_value = {
                "content": "Generated with custom config",
                "usage": {"total_tokens": 200}
            }
            
            result = await ai_proxy_integration.generate_course_content(
                tenant_id=tenant_id,
                user_id=user_id,
                prompt="test prompt",
                config=custom_config
            )
            
            # Verify custom configuration was used
            assert isinstance(result, AIUsageResult)
            
            # Verify usage tracking includes custom model info
            usage_call = integrated_services.usage_service.record_ai_usage.call_args
            assert usage_call.kwargs['metadata']['model'] == 'gemini-pro'
    
    @pytest.mark.asyncio
    async def test_default_configuration_fallback(self, ai_proxy_integration, integrated_services):
        """Test fallback to default configuration when no custom config provided"""
        tenant_id = uuid4()
        user_id = uuid4()
        
        with patch.object(ai_proxy_integration, '_get_tenant_ai_config') as mock_get_config, \
             patch.object(ai_proxy_integration, '_call_gemini_api') as mock_gemini:
            
            # Mock default configuration
            default_config = TenantAIConfig(tenant_id=tenant_id)
            mock_get_config.return_value = default_config
            
            mock_gemini.return_value = {
                "content": "Generated with default config",
                "usage": {"total_tokens": 150}
            }
            
            result = await ai_proxy_integration.generate_course_content(
                tenant_id=tenant_id,
                user_id=user_id,
                prompt="test prompt"
            )
            
            # Verify default configuration was retrieved
            mock_get_config.assert_called_once_with(tenant_id)
            
            # Verify usage tracking includes default model info
            usage_call = integrated_services.usage_service.record_ai_usage.call_args
            assert usage_call.kwargs['metadata']['model'] == 'gemini-2.0-flash'  # Default model


if __name__ == "__main__":
    pytest.main([__file__, "-v"])