"""
Stripe Configuration Schemas
Pydantic models for Stripe API configuration and payment processing
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal
from uuid import UUID


class StripeConfigBase(BaseModel):
    """Base schema for Stripe configuration"""
    stripe_publishable_key: str = Field(..., description="Stripe publishable key (pk_)")
    environment: str = Field(default="sandbox", description="Environment: sandbox, production")
    webhook_endpoint_url: Optional[str] = Field(None, description="Stripe webhook endpoint URL")
    webhook_events: Optional[List[str]] = Field(None, description="Webhook events to listen for")
    default_currency: str = Field(default="USD", description="Default currency code")
    payment_methods_enabled: Optional[List[str]] = Field(None, description="Enabled payment methods")
    trial_period_days: int = Field(default=14, description="Default trial period in days")
    grace_period_days: int = Field(default=3, description="Grace period for failed payments")
    tax_calculation_enabled: bool = Field(default=False, description="Enable automatic tax calculation")
    tax_inclusive_pricing: bool = Field(default=False, description="Whether prices include tax")
    
    @validator('stripe_publishable_key')
    def validate_publishable_key(cls, v):
        if not v.startswith('pk_'):
            raise ValueError('Publishable key must start with pk_')
        return v
    
    @validator('environment')
    def validate_environment(cls, v):
        if v not in ['sandbox', 'production']:
            raise ValueError('Environment must be sandbox or production')
        return v
    
    @validator('default_currency')
    def validate_currency(cls, v):
        if len(v) != 3:
            raise ValueError('Currency must be a 3-letter ISO code')
        return v.upper()
    
    @validator('trial_period_days')
    def validate_trial_period(cls, v):
        if v < 0 or v > 365:
            raise ValueError('Trial period must be between 0 and 365 days')
        return v
    
    @validator('grace_period_days')
    def validate_grace_period(cls, v):
        if v < 0 or v > 30:
            raise ValueError('Grace period must be between 0 and 30 days')
        return v


class StripeConfigCreate(StripeConfigBase):
    """Schema for creating Stripe configuration"""
    stripe_secret_key: str = Field(..., description="Stripe secret key (sk_)")
    stripe_webhook_secret: Optional[str] = Field(None, description="Webhook endpoint secret")
    
    @validator('stripe_secret_key')
    def validate_secret_key(cls, v):
        if not v.startswith('sk_'):
            raise ValueError('Secret key must start with sk_')
        return v


class StripeConfigUpdate(BaseModel):
    """Schema for updating Stripe configuration"""
    stripe_publishable_key: Optional[str] = Field(None, description="Stripe publishable key (pk_)")
    stripe_secret_key: Optional[str] = Field(None, description="Stripe secret key (sk_)")
    stripe_webhook_secret: Optional[str] = Field(None, description="Webhook endpoint secret")
    environment: Optional[str] = Field(None, description="Environment: sandbox, production")
    webhook_endpoint_url: Optional[str] = Field(None, description="Stripe webhook endpoint URL")
    webhook_events: Optional[List[str]] = Field(None, description="Webhook events to listen for")
    default_currency: Optional[str] = Field(None, description="Default currency code")
    payment_methods_enabled: Optional[List[str]] = Field(None, description="Enabled payment methods")
    trial_period_days: Optional[int] = Field(None, description="Default trial period in days")
    grace_period_days: Optional[int] = Field(None, description="Grace period for failed payments")
    tax_calculation_enabled: Optional[bool] = Field(None, description="Enable automatic tax calculation")
    tax_inclusive_pricing: Optional[bool] = Field(None, description="Whether prices include tax")
    is_active: Optional[bool] = Field(None, description="Whether configuration is active")
    
    @validator('stripe_publishable_key')
    def validate_publishable_key(cls, v):
        if v and not v.startswith('pk_'):
            raise ValueError('Publishable key must start with pk_')
        return v
    
    @validator('stripe_secret_key')
    def validate_secret_key(cls, v):
        if v and not v.startswith('sk_'):
            raise ValueError('Secret key must start with sk_')
        return v


class StripeConfigResponse(StripeConfigBase):
    """Schema for Stripe configuration response"""
    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    created_by: UUID
    
    # Sensitive fields are excluded from response
    stripe_secret_key_masked: str = Field(..., description="Masked secret key for display")
    webhook_secret_configured: bool = Field(..., description="Whether webhook secret is configured")
    
    class Config:
        from_attributes = True


class StripeProductBase(BaseModel):
    """Base schema for Stripe products"""
    name: str = Field(..., description="Product name")
    description: Optional[str] = Field(None, description="Product description")
    product_type: str = Field(..., description="Type: subscription, one_time")
    features: Optional[List[str]] = Field(None, description="Product features")
    limits: Optional[Dict[str, Any]] = Field(None, description="Usage limits")
    
    @validator('product_type')
    def validate_product_type(cls, v):
        if v not in ['subscription', 'one_time']:
            raise ValueError('Product type must be subscription or one_time')
        return v


class StripeProductResponse(StripeProductBase):
    """Schema for Stripe product response"""
    id: UUID
    stripe_product_id: str
    is_active: bool
    default_price_amount: Optional[Decimal]
    default_price_currency: str
    billing_interval: Optional[str]
    created_at: datetime
    updated_at: datetime
    synced_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class StripePriceBase(BaseModel):
    """Base schema for Stripe prices"""
    amount: Decimal = Field(..., description="Price amount in cents")
    currency: str = Field(default="USD", description="Currency code")
    billing_interval: Optional[str] = Field(None, description="Billing interval")
    billing_interval_count: int = Field(default=1, description="Number of intervals between billings")
    price_type: str = Field(..., description="Type: recurring, one_time")
    usage_type: Optional[str] = Field(None, description="Usage type: licensed, metered")
    
    @validator('amount')
    def validate_amount(cls, v):
        if v < 0:
            raise ValueError('Amount must be non-negative')
        return v
    
    @validator('currency')
    def validate_currency(cls, v):
        if len(v) != 3:
            raise ValueError('Currency must be a 3-letter ISO code')
        return v.upper()
    
    @validator('price_type')
    def validate_price_type(cls, v):
        if v not in ['recurring', 'one_time']:
            raise ValueError('Price type must be recurring or one_time')
        return v


class StripePriceResponse(StripePriceBase):
    """Schema for Stripe price response"""
    id: UUID
    stripe_price_id: str
    stripe_product_id: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    synced_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class StripeWebhookEvent(BaseModel):
    """Schema for Stripe webhook events"""
    id: str = Field(..., description="Stripe event ID")
    type: str = Field(..., description="Event type")
    data: Dict[str, Any] = Field(..., description="Event data")
    created: int = Field(..., description="Event creation timestamp")
    livemode: bool = Field(..., description="Whether event is from live mode")


class StripeWebhookLogResponse(BaseModel):
    """Schema for Stripe webhook log response"""
    id: UUID
    stripe_event_id: str
    event_type: str
    status: str
    processing_attempts: int
    error_message: Optional[str]
    received_at: datetime
    processed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class StripeConnectionTest(BaseModel):
    """Schema for testing Stripe connection"""
    success: bool = Field(..., description="Whether connection test succeeded")
    account_id: Optional[str] = Field(None, description="Stripe account ID if successful")
    account_name: Optional[str] = Field(None, description="Stripe account name if successful")
    environment: str = Field(..., description="Detected environment")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class StripeSetupIntent(BaseModel):
    """Schema for Stripe setup intent creation"""
    client_secret: str = Field(..., description="Client secret for frontend")
    setup_intent_id: str = Field(..., description="Setup intent ID")


class StripePaymentIntent(BaseModel):
    """Schema for Stripe payment intent creation"""
    client_secret: str = Field(..., description="Client secret for frontend")
    payment_intent_id: str = Field(..., description="Payment intent ID")
    amount: Decimal = Field(..., description="Payment amount")
    currency: str = Field(..., description="Payment currency")


class StripeSubscriptionCreate(BaseModel):
    """Schema for creating Stripe subscription"""
    tenant_id: UUID = Field(..., description="Tenant ID")
    price_id: str = Field(..., description="Stripe price ID")
    payment_method_id: Optional[str] = Field(None, description="Payment method ID")
    trial_period_days: Optional[int] = Field(None, description="Trial period override")
    metadata: Optional[Dict[str, str]] = Field(None, description="Additional metadata")


class StripeSubscriptionResponse(BaseModel):
    """Schema for Stripe subscription response"""
    subscription_id: str = Field(..., description="Stripe subscription ID")
    status: str = Field(..., description="Subscription status")
    current_period_start: datetime = Field(..., description="Current period start")
    current_period_end: datetime = Field(..., description="Current period end")
    trial_end: Optional[datetime] = Field(None, description="Trial end date")
    amount: Decimal = Field(..., description="Subscription amount")
    currency: str = Field(..., description="Subscription currency")
    client_secret: Optional[str] = Field(None, description="Client secret if payment required")


class StripeBillingPortalSession(BaseModel):
    """Schema for Stripe billing portal session"""
    url: str = Field(..., description="Billing portal URL")
    return_url: str = Field(..., description="Return URL after portal session")


class StripeUsageRecord(BaseModel):
    """Schema for Stripe usage record (metered billing)"""
    subscription_item_id: str = Field(..., description="Subscription item ID")
    quantity: int = Field(..., description="Usage quantity")
    timestamp: Optional[datetime] = Field(None, description="Usage timestamp")
    action: str = Field(default="increment", description="Action: increment, set")
    
    @validator('action')
    def validate_action(cls, v):
        if v not in ['increment', 'set']:
            raise ValueError('Action must be increment or set')
        return v


class StripeInvoicePreview(BaseModel):
    """Schema for Stripe invoice preview"""
    amount_due: Decimal = Field(..., description="Amount due")
    currency: str = Field(..., description="Currency")
    period_start: datetime = Field(..., description="Billing period start")
    period_end: datetime = Field(..., description="Billing period end")
    line_items: List[Dict[str, Any]] = Field(..., description="Invoice line items")
    tax_amount: Optional[Decimal] = Field(None, description="Tax amount")
    total: Decimal = Field(..., description="Total amount including tax")