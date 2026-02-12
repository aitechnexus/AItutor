"""
AI Configuration schemas for tenant-specific AI service settings
"""
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from uuid import UUID

class TenantAIConfigBase(BaseModel):
    """Base schema for tenant AI configuration"""
    
    # Gemini Configuration
    gemini_model: str = Field(default="gemini-2.0-flash", description="Gemini model to use")
    gemini_temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="Gemini temperature setting")
    gemini_max_tokens: int = Field(default=4000, ge=100, le=8000, description="Maximum tokens for Gemini")
    
    # Deepgram Configuration
    deepgram_model: str = Field(default="nova-2", description="Deepgram model to use")
    deepgram_language: str = Field(default="en", description="Language code for Deepgram")
    
    # Cartesia Configuration
    cartesia_voice_id: Optional[str] = Field(None, description="Custom Cartesia voice ID")
    cartesia_voice_name: Optional[str] = Field(None, description="Custom voice name for reference")
    
    # Hedra Configuration
    hedra_character_id: Optional[str] = Field(None, description="Custom Hedra character ID")
    hedra_voice_id: Optional[str] = Field(None, description="Custom Hedra voice ID")
    
    # Rate Limiting Configuration
    max_ai_calls_per_hour: int = Field(default=100, ge=1, le=10000, description="Max AI calls per hour")
    max_course_generations_per_day: int = Field(default=10, ge=1, le=100, description="Max course generations per day")
    max_avatar_generations_per_day: int = Field(default=5, ge=1, le=50, description="Max avatar generations per day")
    max_tokens_per_month: int = Field(default=1000000, ge=1000, le=100000000, description="Max tokens per month")
    
    # Cost Management
    monthly_ai_budget: float = Field(default=100.0, ge=0.0, le=10000.0, description="Monthly AI budget in USD")
    cost_alert_threshold: float = Field(default=0.8, ge=0.1, le=1.0, description="Cost alert threshold (0.0-1.0)")
    
    # Feature Flags
    enable_course_generation: bool = Field(default=True, description="Enable course generation")
    enable_avatar_generation: bool = Field(default=True, description="Enable avatar generation")
    enable_voice_cloning: bool = Field(default=False, description="Enable voice cloning features")
    enable_advanced_tutoring: bool = Field(default=True, description="Enable advanced tutoring features")
    
    # Custom Settings
    custom_settings: Dict[str, Any] = Field(default_factory=dict, description="Custom tenant-specific settings")
    
    @validator('gemini_model')
    def validate_gemini_model(cls, v):
        allowed_models = ["gemini-2.0-flash", "gemini-1.5-pro", "gemini-1.5-flash"]
        if v not in allowed_models:
            raise ValueError(f"Gemini model must be one of: {allowed_models}")
        return v
    
    @validator('deepgram_model')
    def validate_deepgram_model(cls, v):
        allowed_models = ["nova-2", "nova", "enhanced", "base"]
        if v not in allowed_models:
            raise ValueError(f"Deepgram model must be one of: {allowed_models}")
        return v
    
    @validator('deepgram_language')
    def validate_language_code(cls, v):
        # Basic language code validation
        if len(v) < 2 or len(v) > 5:
            raise ValueError("Language code must be 2-5 characters")
        return v.lower()

class TenantAIConfigCreate(TenantAIConfigBase):
    """Schema for creating tenant AI configuration"""
    pass

class TenantAIConfigUpdate(BaseModel):
    """Schema for updating tenant AI configuration"""
    
    # All fields are optional for updates
    gemini_model: Optional[str] = None
    gemini_temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    gemini_max_tokens: Optional[int] = Field(None, ge=100, le=8000)
    
    deepgram_model: Optional[str] = None
    deepgram_language: Optional[str] = None
    
    cartesia_voice_id: Optional[str] = None
    cartesia_voice_name: Optional[str] = None
    
    hedra_character_id: Optional[str] = None
    hedra_voice_id: Optional[str] = None
    
    max_ai_calls_per_hour: Optional[int] = Field(None, ge=1, le=10000)
    max_course_generations_per_day: Optional[int] = Field(None, ge=1, le=100)
    max_avatar_generations_per_day: Optional[int] = Field(None, ge=1, le=50)
    max_tokens_per_month: Optional[int] = Field(None, ge=1000, le=100000000)
    
    monthly_ai_budget: Optional[float] = Field(None, ge=0.0, le=10000.0)
    cost_alert_threshold: Optional[float] = Field(None, ge=0.1, le=1.0)
    
    enable_course_generation: Optional[bool] = None
    enable_avatar_generation: Optional[bool] = None
    enable_voice_cloning: Optional[bool] = None
    enable_advanced_tutoring: Optional[bool] = None
    
    custom_settings: Optional[Dict[str, Any]] = None
    
    @validator('gemini_model')
    def validate_gemini_model(cls, v):
        if v is not None:
            allowed_models = ["gemini-2.0-flash", "gemini-1.5-pro", "gemini-1.5-flash"]
            if v not in allowed_models:
                raise ValueError(f"Gemini model must be one of: {allowed_models}")
        return v
    
    @validator('deepgram_model')
    def validate_deepgram_model(cls, v):
        if v is not None:
            allowed_models = ["nova-2", "nova", "enhanced", "base"]
            if v not in allowed_models:
                raise ValueError(f"Deepgram model must be one of: {allowed_models}")
        return v

class TenantAIConfigResponse(BaseModel):
    """Schema for tenant AI configuration response"""
    
    tenant_id: str
    gemini_model: str = "gemini-2.0-flash"
    gemini_temperature: float = 0.7
    gemini_max_tokens: int = 4000
    deepgram_model: str = "nova-2"
    deepgram_language: Optional[str] = "en"
    cartesia_voice_id: Optional[str] = None
    cartesia_voice_name: Optional[str] = None
    hedra_character_id: Optional[str] = None
    hedra_voice_id: Optional[str] = None
    max_ai_calls_per_hour: int = 100
    max_tokens_per_month: int = 1000000
    max_avatar_generations_per_day: int = 5
    monthly_ai_budget: float = 100.0
    fallback_enabled: bool = True
    fallback_config: Optional[Dict[str, Any]] = None
    has_custom_voice: bool = False
    has_custom_avatar: bool = False
    
    class Config:
        from_attributes = True

class AIUsageRequest(BaseModel):
    """Schema for AI service usage requests"""
    
    service: str = Field(..., description="AI service name (gemini, deepgram, cartesia, hedra)")
    operation: str = Field(..., description="Operation type (course_generation, tutoring, etc.)")
    input_data: Dict[str, Any] = Field(..., description="Input data for the AI service")
    
    @validator('service')
    def validate_service(cls, v):
        allowed_services = ["gemini", "deepgram", "cartesia", "hedra"]
        if v not in allowed_services:
            raise ValueError(f"Service must be one of: {allowed_services}")
        return v

class AIUsageResponse(BaseModel):
    """Schema for AI service usage response"""
    
    result: Any = Field(..., description="AI service result")
    tokens_used: int = Field(default=0, description="Tokens used (if applicable)")
    duration_seconds: float = Field(..., description="Processing duration")
    cost: float = Field(..., description="Estimated cost in USD")
    service: str = Field(..., description="AI service used")
    operation: str = Field(..., description="Operation performed")
    
class AIServiceHealthCheck(BaseModel):
    """Schema for AI service health check response"""
    
    service: str
    status: str  # "healthy", "unhealthy", "unknown"
    response_time_ms: Optional[float] = None
    error_message: Optional[str] = None
    last_checked: str

class TenantAIUsageSummary(BaseModel):
    """Schema for tenant AI usage summary"""
    
    tenant_id: str
    period: str
    total_ai_calls: int
    total_tokens_used: int
    total_cost: float
    avatar_generations: Optional[int] = 0
    service_breakdown: Dict[str, Dict[str, Any]]
    budget_utilization: float  # Percentage of monthly budget used
    rate_limit_hits: int
    trends: Optional[Dict[str, str]] = None  # 'increasing', 'decreasing', 'stable'
    
    class Config:
        from_attributes = True