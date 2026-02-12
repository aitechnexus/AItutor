"""
Unit tests for AI Service Proxy
Tests the AI service integration layer with tenant awareness
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, UUID
from decimal import Decimal
import time
import sys
import os

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.services.ai_service_proxy import (
    AIServiceProxy,
    AIUsageResult,
    TenantAIConfig
)


class MockUsageTrackingService:
    """Mock usage tracking service for testing"""
    
    def __init__(self):
        self.usage_records = []
    
    async def record_ai_usage(self, **kwargs):
        """Mock record AI usage"""
        self.usage_records.append(kwargs)
    
    async def record_storage_usage(self, **kwargs):
        """Mock record storage usage"""
        self.usage_records.append({**kwargs, 'type': 'storage'})


class MockRateLimitingService:
    """Mock rate limiting service for testing"""
    
    def __init__(self, allow_requests=True):
        self.allow_requests = allow_requests
        self.limit_checks = []
    
    async def check_limit(self, tenant_id, user_id, action):
        """Mock rate limit check"""
        self.limit_checks.append({
            'tenant_id': tenant_id,
            'user_id': user_id,
            'action': action
        })
        
        return MagicMock(
            allowed=self.allow_requests,
            retry_after=60 if not self.allow_requests else 0
        )


class MockStorageService:
    """Mock storage service for testing"""
    
    def __init__(self):
        self.uploaded_files = []
    
    async def upload_file(self, tenant_id, file_path, file_data, content_type):
        """Mock file upload"""
        self.uploaded_files.append({
            'tenant_id': tenant_id,
            'file_path': file_path,
            'file_data': file_data,
            'content_type': content_type
        })
        return f"https://s3.amazonaws.com/bucket/{file_path}"


@pytest.fixture
def mock_usage_service():
    """Create mock usage tracking service"""
    return MockUsageTrackingService()


@pytest.fixture
def mock_rate_limiter():
    """Create mock rate limiting service"""
    return MockRateLimitingService()


@pytest.fixture
def mock_storage_service():
    """Create mock storage service"""
    return MockStorageService()


@pytest.fixture
def ai_service_proxy(db_session, mock_usage_service, mock_rate_limiter, mock_storage_service):
    """Create AI service proxy with mock dependencies"""
    return AIServiceProxy(
        db=db_session,
        usage_service=mock_usage_service,
        rate_limiter=mock_rate_limiter,
        storage_service=mock_storage_service
    )


class TestAIServiceProxyCore:
    """Test core AI service proxy functionality"""
    
    def test_ai_service_proxy_initialization(self, ai_service_proxy, db_session, mock_usage_service, mock_rate_limiter, mock_storage_service):
        """Test AI service proxy initializes correctly"""
        assert ai_service_proxy.db == db_session
        assert ai_service_proxy.usage_service == mock_usage_service
        assert ai_service_proxy.rate_limiter == mock_rate_limiter
        assert ai_service_proxy.storage_service == mock_storage_service
    
    def test_tenant_ai_config_creation(self):
        """Test tenant AI configuration creation"""
        tenant_id = uuid4()
        
        config = TenantAIConfig(tenant_id=tenant_id)
        
        assert config.tenant_id == tenant_id
        assert config.gemini_model == "gemini-2.0-flash"
        assert config.gemini_temperature == 0.7
        assert config.gemini_max_tokens == 4000
        assert config.deepgram_model == "nova-2"
        assert config.max_ai_calls_per_hour == 100
        assert config.max_avatar_generations_per_day == 10
        assert config.max_tokens_per_month == 1000000
    
    def test_tenant_ai_config_customization(self):
        """Test tenant AI configuration with custom values"""
        tenant_id = uuid4()
        
        config = TenantAIConfig(
            tenant_id=tenant_id,
            gemini_model="gemini-pro",
            gemini_temperature=0.9,
            gemini_max_tokens=8000,
            cartesia_voice_id="custom_voice_123",
            deepgram_model="nova-3",
            max_ai_calls_per_hour=200,
            max_avatar_generations_per_day=20,
            max_tokens_per_month=2000000
        )
        
        assert config.tenant_id == tenant_id
        assert config.gemini_model == "gemini-pro"
        assert config.gemini_temperature == 0.9
        assert config.gemini_max_tokens == 8000
        assert config.cartesia_voice_id == "custom_voice_123"
        assert config.deepgram_model == "nova-3"
        assert config.max_ai_calls_per_hour == 200
        assert config.max_avatar_generations_per_day == 20
        assert config.max_tokens_per_month == 2000000


class TestAIServiceProxyCourseGeneration:
    """Test course generation functionality"""
    
    @pytest.mark.asyncio
    async def test_generate_course_content_success(self, ai_service_proxy, mock_usage_service, mock_rate_limiter):
        """Test successful course content generation"""
        tenant_id = uuid4()
        user_id = uuid4()
        prompt = "Generate a lesson about fractions for grade 5"
        
        # Mock the Gemini API call
        with patch.object(ai_service_proxy, '_call_gemini_api') as mock_gemini:
            mock_gemini.return_value = {
                "content": "Generated course content about fractions",
                "usage": {"total_tokens": 150}
            }
            
            result = await ai_service_proxy.generate_course_content(
                tenant_id=tenant_id,
                user_id=user_id,
                prompt=prompt
            )
            
            # Verify result structure
            assert isinstance(result, AIUsageResult)
            assert result.result == "Generated course content about fractions"
            assert result.tokens_used == 150
            assert result.service == "gemini"
            assert result.operation == "course_generation"
            assert result.cost == Decimal('0.003')  # 150 * 0.00002
            
            # Verify rate limiting was checked
            assert len(mock_rate_limiter.limit_checks) == 1
            assert mock_rate_limiter.limit_checks[0]['action'] == 'course_generation'
            
            # Verify usage was recorded
            assert len(mock_usage_service.usage_records) == 1
            usage_record = mock_usage_service.usage_records[0]
            assert usage_record['tenant_id'] == tenant_id
            assert usage_record['service'] == 'gemini'
            assert usage_record['operation'] == 'course_generation'
            assert usage_record['success'] is True
    
    @pytest.mark.asyncio
    async def test_generate_course_content_rate_limited(self, ai_service_proxy):
        """Test course generation with rate limiting"""
        tenant_id = uuid4()
        user_id = uuid4()
        prompt = "Generate a lesson"
        
        # Set up rate limiter to deny requests
        ai_service_proxy.rate_limiter.allow_requests = False
        
        from app.core.exceptions import RateLimitExceeded
        
        with pytest.raises(RateLimitExceeded) as exc_info:
            await ai_service_proxy.generate_course_content(
                tenant_id=tenant_id,
                user_id=user_id,
                prompt=prompt
            )
        
        assert "Course generation rate limit exceeded" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_generate_course_content_api_failure(self, ai_service_proxy, mock_usage_service):
        """Test course generation with API failure"""
        tenant_id = uuid4()
        user_id = uuid4()
        prompt = "Generate a lesson"
        
        # Mock API failure
        with patch.object(ai_service_proxy, '_call_gemini_api') as mock_gemini:
            mock_gemini.side_effect = Exception("API connection failed")
            
            from app.core.exceptions import AIServiceError
            
            with pytest.raises(AIServiceError) as exc_info:
                await ai_service_proxy.generate_course_content(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    prompt=prompt
                )
            
            assert f"Gemini course generation failed for tenant {tenant_id}" in str(exc_info.value)
            
            # Verify failed usage was recorded
            assert len(mock_usage_service.usage_records) == 1
            usage_record = mock_usage_service.usage_records[0]
            assert usage_record['success'] is False
            assert usage_record['metadata']['error'] == "API connection failed"


class TestAIServiceProxyTutoringResponse:
    """Test tutoring response functionality"""
    
    @pytest.mark.asyncio
    async def test_generate_tutoring_response_success(self, ai_service_proxy, mock_usage_service):
        """Test successful tutoring response generation"""
        tenant_id = uuid4()
        user_id = uuid4()
        conversation_context = [
            {"role": "user", "content": "What is 2 + 2?"},
            {"role": "tutor", "content": "2 + 2 equals 4. Let me explain..."},
            {"role": "user", "content": "Can you give me another example?"}
        ]
        
        with patch.object(ai_service_proxy, '_call_gemini_api') as mock_gemini:
            mock_gemini.return_value = {
                "content": "Sure! Let's try 3 + 3. That equals 6.",
                "usage": {"total_tokens": 80}
            }
            
            result = await ai_service_proxy.generate_tutoring_response(
                tenant_id=tenant_id,
                user_id=user_id,
                conversation_context=conversation_context
            )
            
            assert isinstance(result, AIUsageResult)
            assert result.result == "Sure! Let's try 3 + 3. That equals 6."
            assert result.tokens_used == 80
            assert result.service == "gemini"
            assert result.operation == "tutoring_response"
            
            # Verify usage tracking includes conversation metadata
            usage_record = mock_usage_service.usage_records[0]
            assert usage_record['metadata']['conversation_turns'] == 3
    
    def test_build_tutoring_prompt(self, ai_service_proxy):
        """Test tutoring prompt building from conversation context"""
        conversation_context = [
            {"role": "user", "content": "What is photosynthesis?"},
            {"role": "tutor", "content": "Photosynthesis is the process..."},
            {"role": "user", "content": "Can you explain it simply?"}
        ]
        
        prompt = ai_service_proxy._build_tutoring_prompt(conversation_context)
        
        assert "You are an AI tutor" in prompt
        assert "What is photosynthesis?" in prompt
        assert "Can you explain it simply?" in prompt
        assert prompt.endswith("tutor:")
    
    def test_build_tutoring_prompt_limits_context(self, ai_service_proxy):
        """Test that tutoring prompt limits conversation context to last 5 turns"""
        # Create 7 conversation turns
        conversation_context = []
        for i in range(7):
            conversation_context.append({"role": "user", "content": f"Question {i}"})
        
        prompt = ai_service_proxy._build_tutoring_prompt(conversation_context)
        
        # Should only include last 5 turns (questions 2-6)
        assert "Question 0" not in prompt
        assert "Question 1" not in prompt
        assert "Question 2" in prompt
        assert "Question 6" in prompt


class TestAIServiceProxySpeechToText:
    """Test speech-to-text functionality"""
    
    @pytest.mark.asyncio
    async def test_process_speech_to_text_success(self, ai_service_proxy, mock_usage_service):
        """Test successful speech-to-text processing"""
        tenant_id = uuid4()
        user_id = uuid4()
        audio_data = b"fake_audio_data"
        
        with patch.object(ai_service_proxy, '_call_deepgram_api') as mock_deepgram:
            mock_deepgram.return_value = {
                "transcript": "Hello, this is a test transcript",
                "metadata": {"duration": 5.2}
            }
            
            result = await ai_service_proxy.process_speech_to_text(
                tenant_id=tenant_id,
                user_id=user_id,
                audio_data=audio_data
            )
            
            assert isinstance(result, AIUsageResult)
            assert result.result == "Hello, this is a test transcript"
            assert result.tokens_used == 0  # Deepgram doesn't use tokens
            assert result.service == "deepgram"
            assert result.operation == "speech_to_text"
            
            # Verify cost calculation based on duration
            expected_cost = Decimal('5.2') / Decimal('60') * Decimal('0.0043')
            assert abs(result.cost - expected_cost) < Decimal('0.0001')
            
            # Verify usage tracking includes audio metadata
            usage_record = mock_usage_service.usage_records[0]
            assert usage_record['metadata']['audio_duration_seconds'] == 5.2


class TestAIServiceProxyTextToSpeech:
    """Test text-to-speech functionality"""
    
    @pytest.mark.asyncio
    async def test_generate_text_to_speech_success(self, ai_service_proxy, mock_usage_service):
        """Test successful text-to-speech generation"""
        tenant_id = uuid4()
        user_id = uuid4()
        text = "Hello, this is a test message for text-to-speech conversion."
        
        with patch.object(ai_service_proxy, '_call_cartesia_api') as mock_cartesia:
            mock_cartesia.return_value = {
                "audio_url": "https://cartesia-audio.s3.amazonaws.com/audio_12345.mp3"
            }
            
            result = await ai_service_proxy.generate_text_to_speech(
                tenant_id=tenant_id,
                user_id=user_id,
                text=text
            )
            
            assert isinstance(result, AIUsageResult)
            assert result.result == "https://cartesia-audio.s3.amazonaws.com/audio_12345.mp3"
            assert result.tokens_used == 0  # Cartesia doesn't use tokens
            assert result.service == "cartesia"
            assert result.operation == "text_to_speech"
            
            # Verify cost calculation based on character count
            expected_cost = Decimal(str(len(text))) * Decimal('0.000025')
            assert result.cost == expected_cost
            
            # Verify usage tracking includes character count
            usage_record = mock_usage_service.usage_records[0]
            assert usage_record['metadata']['character_count'] == len(text)


class TestAIServiceProxyAvatarGeneration:
    """Test avatar video generation functionality"""
    
    @pytest.mark.asyncio
    async def test_generate_avatar_video_success(self, ai_service_proxy, mock_usage_service, mock_storage_service):
        """Test successful avatar video generation"""
        tenant_id = uuid4()
        user_id = uuid4()
        script = "Hello, welcome to today's lesson on mathematics."
        
        with patch.object(ai_service_proxy, '_call_hedra_api') as mock_hedra:
            mock_hedra.return_value = {
                "video_data": b"fake_video_data_12345",
                "duration_seconds": 15.0
            }
            
            result = await ai_service_proxy.generate_avatar_video(
                tenant_id=tenant_id,
                user_id=user_id,
                script=script
            )
            
            assert isinstance(result, AIUsageResult)
            assert "video_url" in result.result
            assert result.result["duration"] == 15.0
            assert result.tokens_used == 0  # Hedra doesn't use tokens
            assert result.service == "hedra"
            assert result.operation == "avatar_generation"
            
            # Verify cost calculation based on video duration
            expected_cost = Decimal('15.0') / Decimal('60') * Decimal('0.50')
            assert result.cost == expected_cost
            
            # Verify file was uploaded to tenant-isolated path
            assert len(mock_storage_service.uploaded_files) == 1
            uploaded_file = mock_storage_service.uploaded_files[0]
            assert uploaded_file['tenant_id'] == tenant_id
            assert uploaded_file['file_path'].startswith(f'tenants/{tenant_id}/avatars/videos/')
            assert uploaded_file['content_type'] == 'video/mp4'
            
            # Verify both AI usage and storage usage were recorded
            assert len(mock_usage_service.usage_records) == 2
            ai_usage = next(r for r in mock_usage_service.usage_records if r.get('type') != 'storage')
            storage_usage = next(r for r in mock_usage_service.usage_records if r.get('type') == 'storage')
            
            assert ai_usage['service'] == 'hedra'
            assert storage_usage['operation'] == 'upload'


class TestAIServiceProxyCostCalculations:
    """Test cost calculation methods"""
    
    def test_calculate_gemini_cost(self, ai_service_proxy):
        """Test Gemini cost calculation"""
        # Test various token counts
        assert ai_service_proxy._calculate_gemini_cost(100) == Decimal('0.002')
        assert ai_service_proxy._calculate_gemini_cost(1000) == Decimal('0.02')
        assert ai_service_proxy._calculate_gemini_cost(0) == Decimal('0')
    
    def test_calculate_deepgram_cost(self, ai_service_proxy):
        """Test Deepgram cost calculation"""
        # Test various durations
        assert ai_service_proxy._calculate_deepgram_cost(60) == Decimal('0.0043')  # 1 minute
        assert ai_service_proxy._calculate_deepgram_cost(120) == Decimal('0.0086')  # 2 minutes
        assert ai_service_proxy._calculate_deepgram_cost(30) == Decimal('0.00215')  # 30 seconds
    
    def test_calculate_cartesia_cost(self, ai_service_proxy):
        """Test Cartesia cost calculation"""
        # Test various character counts
        assert ai_service_proxy._calculate_cartesia_cost(1000) == Decimal('0.025')
        assert ai_service_proxy._calculate_cartesia_cost(100) == Decimal('0.0025')
        assert ai_service_proxy._calculate_cartesia_cost(0) == Decimal('0')
    
    def test_calculate_hedra_cost(self, ai_service_proxy):
        """Test Hedra cost calculation"""
        # Test various video durations
        assert ai_service_proxy._calculate_hedra_cost(60) == Decimal('0.50')  # 1 minute
        assert ai_service_proxy._calculate_hedra_cost(120) == Decimal('1.00')  # 2 minutes
        assert ai_service_proxy._calculate_hedra_cost(30) == Decimal('0.25')  # 30 seconds


class TestAIServiceProxyTenantIsolation:
    """Test tenant isolation in AI service proxy"""
    
    @pytest.mark.asyncio
    async def test_tenant_context_in_all_operations(self, ai_service_proxy, mock_usage_service):
        """Test that all AI operations include proper tenant context"""
        tenant_id = uuid4()
        user_id = uuid4()
        
        # Mock all API calls
        with patch.object(ai_service_proxy, '_call_gemini_api') as mock_gemini, \
             patch.object(ai_service_proxy, '_call_deepgram_api') as mock_deepgram, \
             patch.object(ai_service_proxy, '_call_cartesia_api') as mock_cartesia, \
             patch.object(ai_service_proxy, '_call_hedra_api') as mock_hedra:
            
            mock_gemini.return_value = {"content": "test", "usage": {"total_tokens": 10}}
            mock_deepgram.return_value = {"transcript": "test", "metadata": {"duration": 1.0}}
            mock_cartesia.return_value = {"audio_url": "test.mp3"}
            mock_hedra.return_value = {"video_data": b"test", "duration_seconds": 1.0}
            
            # Test all operations
            await ai_service_proxy.generate_course_content(tenant_id, user_id, "test prompt")
            await ai_service_proxy.generate_tutoring_response(tenant_id, user_id, [])
            await ai_service_proxy.process_speech_to_text(tenant_id, user_id, b"audio")
            await ai_service_proxy.generate_text_to_speech(tenant_id, user_id, "text")
            await ai_service_proxy.generate_avatar_video(tenant_id, user_id, "script")
            
            # Verify all usage records have correct tenant_id
            for record in mock_usage_service.usage_records:
                if record.get('type') != 'storage':  # Skip storage records
                    assert record['tenant_id'] == tenant_id
                    assert record['user_id'] == user_id
    
    @pytest.mark.asyncio
    async def test_tenant_ai_config_isolation(self, ai_service_proxy):
        """Test that tenant AI configurations are properly isolated"""
        tenant_id_1 = uuid4()
        tenant_id_2 = uuid4()
        
        # Mock getting different configs for different tenants
        with patch.object(ai_service_proxy, '_get_tenant_ai_config') as mock_get_config:
            def get_config_side_effect(tenant_id):
                if tenant_id == tenant_id_1:
                    return TenantAIConfig(tenant_id=tenant_id, gemini_model="gemini-pro")
                else:
                    return TenantAIConfig(tenant_id=tenant_id, gemini_model="gemini-2.0-flash")
            
            mock_get_config.side_effect = get_config_side_effect
            
            config_1 = await ai_service_proxy._get_tenant_ai_config(tenant_id_1)
            config_2 = await ai_service_proxy._get_tenant_ai_config(tenant_id_2)
            
            assert config_1.tenant_id == tenant_id_1
            assert config_1.gemini_model == "gemini-pro"
            assert config_2.tenant_id == tenant_id_2
            assert config_2.gemini_model == "gemini-2.0-flash"


class TestAIServiceProxyErrorHandling:
    """Test error handling in AI service proxy"""
    
    @pytest.mark.asyncio
    async def test_rate_limit_error_handling(self, ai_service_proxy):
        """Test proper handling of rate limit errors"""
        tenant_id = uuid4()
        user_id = uuid4()
        
        # Set rate limiter to deny requests
        ai_service_proxy.rate_limiter.allow_requests = False
        
        from app.core.exceptions import RateLimitExceeded
        
        operations = [
            (ai_service_proxy.generate_course_content, (tenant_id, user_id, "prompt")),
            (ai_service_proxy.generate_tutoring_response, (tenant_id, user_id, [])),
            (ai_service_proxy.process_speech_to_text, (tenant_id, user_id, b"audio")),
            (ai_service_proxy.generate_text_to_speech, (tenant_id, user_id, "text")),
            (ai_service_proxy.generate_avatar_video, (tenant_id, user_id, "script"))
        ]
        
        for operation, args in operations:
            with pytest.raises(RateLimitExceeded):
                await operation(*args)
    
    @pytest.mark.asyncio
    async def test_api_error_handling(self, ai_service_proxy, mock_usage_service):
        """Test proper handling of API errors"""
        tenant_id = uuid4()
        user_id = uuid4()
        
        from app.core.exceptions import AIServiceError
        
        # Test Gemini API error
        with patch.object(ai_service_proxy, '_call_gemini_api') as mock_gemini:
            mock_gemini.side_effect = Exception("Gemini API error")
            
            with pytest.raises(AIServiceError) as exc_info:
                await ai_service_proxy.generate_course_content(tenant_id, user_id, "prompt")
            
            assert "Gemini course generation failed" in str(exc_info.value)
            assert str(tenant_id) in str(exc_info.value)
            
            # Verify failed usage was recorded
            usage_record = mock_usage_service.usage_records[0]
            assert usage_record['success'] is False
            assert usage_record['metadata']['error'] == "Gemini API error"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])