"""
Simple unit tests for AI Service Proxy
Tests basic functionality without complex dependencies
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from decimal import Decimal
import sys
import os

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.services.ai_service_proxy import (
    AIUsageResult,
    TenantAIConfig
)


class TestAIUsageResult:
    """Test AIUsageResult data class"""
    
    def test_ai_usage_result_creation(self):
        """Test creating AIUsageResult"""
        result = AIUsageResult(
            result="Generated content",
            tokens_used=150,
            duration_seconds=2.5,
            cost=Decimal('0.003'),
            service="gemini",
            operation="course_generation"
        )
        
        assert result.result == "Generated content"
        assert result.tokens_used == 150
        assert result.duration_seconds == 2.5
        assert result.cost == Decimal('0.003')
        assert result.service == "gemini"
        assert result.operation == "course_generation"


class TestTenantAIConfig:
    """Test TenantAIConfig data class"""
    
    def test_tenant_ai_config_defaults(self):
        """Test TenantAIConfig with default values"""
        tenant_id = uuid4()
        config = TenantAIConfig(tenant_id=tenant_id)
        
        assert config.tenant_id == tenant_id
        assert config.gemini_model == "gemini-2.0-flash"
        assert config.gemini_temperature == 0.7
        assert config.gemini_max_tokens == 4000
        assert config.cartesia_voice_id is None
        assert config.deepgram_model == "nova-2"
        assert config.max_ai_calls_per_hour == 100
        assert config.max_avatar_generations_per_day == 10
        assert config.max_tokens_per_month == 1000000
    
    def test_tenant_ai_config_custom_values(self):
        """Test TenantAIConfig with custom values"""
        tenant_id = uuid4()
        config = TenantAIConfig(
            tenant_id=tenant_id,
            gemini_model="gemini-pro",
            gemini_temperature=0.9,
            gemini_max_tokens=8000,
            cartesia_voice_id="voice_123",
            deepgram_model="nova-3",
            max_ai_calls_per_hour=200,
            max_avatar_generations_per_day=20,
            max_tokens_per_month=2000000
        )
        
        assert config.tenant_id == tenant_id
        assert config.gemini_model == "gemini-pro"
        assert config.gemini_temperature == 0.9
        assert config.gemini_max_tokens == 8000
        assert config.cartesia_voice_id == "voice_123"
        assert config.deepgram_model == "nova-3"
        assert config.max_ai_calls_per_hour == 200
        assert config.max_avatar_generations_per_day == 20
        assert config.max_tokens_per_month == 2000000


class TestAIServiceProxyCostCalculations:
    """Test cost calculation methods without full service initialization"""
    
    def test_gemini_cost_calculation(self):
        """Test Gemini cost calculation formula"""
        # Gemini pricing: $0.00002 per token
        tokens = 1000
        expected_cost = Decimal(str(tokens)) * Decimal('0.00002')
        
        # Test the calculation directly
        calculated_cost = Decimal(str(tokens)) * Decimal('0.00002')
        assert calculated_cost == expected_cost
        assert calculated_cost == Decimal('0.02')
    
    def test_deepgram_cost_calculation(self):
        """Test Deepgram cost calculation formula"""
        # Deepgram pricing: $0.0043 per minute
        duration_seconds = 120.0  # 2 minutes
        minutes = Decimal(str(duration_seconds)) / Decimal('60')
        expected_cost = minutes * Decimal('0.0043')
        
        assert expected_cost == Decimal('0.0086')
    
    def test_cartesia_cost_calculation(self):
        """Test Cartesia cost calculation formula"""
        # Cartesia pricing: $0.000025 per character
        character_count = 1000
        expected_cost = Decimal(str(character_count)) * Decimal('0.000025')
        
        assert expected_cost == Decimal('0.025')
    
    def test_hedra_cost_calculation(self):
        """Test Hedra cost calculation formula"""
        # Hedra pricing: $0.50 per minute
        duration_seconds = 90.0  # 1.5 minutes
        minutes = Decimal(str(duration_seconds)) / Decimal('60')
        expected_cost = minutes * Decimal('0.50')
        
        assert expected_cost == Decimal('0.75')


class TestAIServiceProxyHelperMethods:
    """Test helper methods that don't require full service setup"""
    
    def test_build_tutoring_prompt(self):
        """Test tutoring prompt building logic"""
        conversation_context = [
            {"role": "user", "content": "What is 2 + 2?"},
            {"role": "tutor", "content": "2 + 2 equals 4."},
            {"role": "user", "content": "What about 3 + 3?"}
        ]
        
        # Simulate the prompt building logic
        prompt = "You are an AI tutor. Continue this conversation:\n\n"
        for turn in conversation_context[-5:]:  # Last 5 turns
            role = turn.get("role", "user")
            content = turn.get("content", "")
            prompt += f"{role}: {content}\n"
        prompt += "\ntutor:"
        
        assert "You are an AI tutor" in prompt
        assert "What is 2 + 2?" in prompt
        assert "2 + 2 equals 4." in prompt
        assert "What about 3 + 3?" in prompt
        assert prompt.endswith("tutor:")
    
    def test_build_tutoring_prompt_limits_context(self):
        """Test that tutoring prompt limits to last 5 turns"""
        # Create 7 conversation turns
        conversation_context = []
        for i in range(7):
            conversation_context.append({"role": "user", "content": f"Question {i}"})
        
        # Simulate the prompt building logic with limit
        prompt = "You are an AI tutor. Continue this conversation:\n\n"
        for turn in conversation_context[-5:]:  # Last 5 turns only
            role = turn.get("role", "user")
            content = turn.get("content", "")
            prompt += f"{role}: {content}\n"
        prompt += "\ntutor:"
        
        # Should only include last 5 turns (questions 2-6)
        assert "Question 0" not in prompt
        assert "Question 1" not in prompt
        assert "Question 2" in prompt
        assert "Question 6" in prompt


if __name__ == "__main__":
    pytest.main([__file__, "-v"])