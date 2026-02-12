"""
Stripe Configuration Model
Manages Stripe API credentials and payment settings at the super admin level
"""
from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer
from sqlalchemy.types import DECIMAL
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid

from app.models.base import Base


class StripeConfig(Base):
    """
    Stripe configuration for payment processing
    Managed at super admin level for platform-wide billing
    """
    __tablename__ = "stripe_configs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Stripe API Configuration
    stripe_publishable_key = Column(String(255), nullable=False, comment="Stripe publishable key (pk_)")
    stripe_secret_key_encrypted = Column(Text, nullable=False, comment="Encrypted Stripe secret key (sk_)")
    stripe_webhook_secret_encrypted = Column(Text, nullable=True, comment="Encrypted webhook endpoint secret")
    
    # Environment Configuration
    environment = Column(String(20), nullable=False, default="sandbox", comment="Environment: sandbox, production")
    is_active = Column(Boolean, nullable=False, default=True, comment="Whether this config is active")
    
    # Webhook Configuration
    webhook_endpoint_url = Column(String(500), nullable=True, comment="Stripe webhook endpoint URL")
    webhook_events = Column(Text, nullable=True, comment="JSON array of webhook events to listen for")
    
    # Payment Configuration
    default_currency = Column(String(3), nullable=False, default="USD", comment="Default currency code")
    payment_methods_enabled = Column(Text, nullable=True, comment="JSON array of enabled payment methods")
    
    # Subscription Configuration
    trial_period_days = Column(Integer, nullable=False, default=14, comment="Default trial period in days")
    grace_period_days = Column(Integer, nullable=False, default=3, comment="Grace period for failed payments")
    
    # Tax Configuration
    tax_calculation_enabled = Column(Boolean, nullable=False, default=False, comment="Enable automatic tax calculation")
    tax_inclusive_pricing = Column(Boolean, nullable=False, default=False, comment="Whether prices include tax")
    
    # Metadata
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(UUID(as_uuid=True), nullable=False, comment="Super admin user who created this config")
    
    def __repr__(self):
        return f"<StripeConfig(id={self.id}, environment={self.environment}, active={self.is_active})>"


class StripeProduct(Base):
    """
    Stripe products synchronized from Stripe dashboard
    Represents subscription plans and one-time products
    """
    __tablename__ = "stripe_products"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Stripe Product Information
    stripe_product_id = Column(String(255), nullable=False, unique=True, comment="Stripe product ID")
    name = Column(String(255), nullable=False, comment="Product name")
    description = Column(Text, nullable=True, comment="Product description")
    
    # Product Configuration
    product_type = Column(String(50), nullable=False, comment="Type: subscription, one_time")
    is_active = Column(Boolean, nullable=False, default=True, comment="Whether product is active")
    
    # Pricing Information (for display purposes)
    default_price_amount = Column(DECIMAL(10, 2), nullable=True, comment="Default price amount in cents")
    default_price_currency = Column(String(3), nullable=False, default="USD", comment="Default currency")
    billing_interval = Column(String(20), nullable=True, comment="Billing interval: month, year, etc.")
    
    # Feature Configuration
    features = Column(Text, nullable=True, comment="JSON array of product features")
    limits = Column(Text, nullable=True, comment="JSON object of usage limits")
    
    # Metadata
    stripe_metadata = Column(Text, nullable=True, comment="JSON metadata from Stripe")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    synced_at = Column(DateTime, nullable=True, comment="Last sync with Stripe")
    
    def __repr__(self):
        return f"<StripeProduct(id={self.id}, stripe_id={self.stripe_product_id}, name={self.name})>"


class StripePrice(Base):
    """
    Stripe prices synchronized from Stripe dashboard
    Represents pricing options for products
    """
    __tablename__ = "stripe_prices"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Stripe Price Information
    stripe_price_id = Column(String(255), nullable=False, unique=True, comment="Stripe price ID")
    stripe_product_id = Column(String(255), nullable=False, comment="Associated Stripe product ID")
    
    # Pricing Details
    amount = Column(DECIMAL(10, 2), nullable=False, comment="Price amount in cents")
    currency = Column(String(3), nullable=False, default="USD", comment="Currency code")
    
    # Billing Configuration
    billing_interval = Column(String(20), nullable=True, comment="Billing interval: month, year, week, day")
    billing_interval_count = Column(Integer, nullable=False, default=1, comment="Number of intervals between billings")
    
    # Price Type
    price_type = Column(String(20), nullable=False, comment="Type: recurring, one_time")
    usage_type = Column(String(20), nullable=True, comment="Usage type: licensed, metered")
    
    # Status
    is_active = Column(Boolean, nullable=False, default=True, comment="Whether price is active")
    
    # Metadata
    stripe_metadata = Column(Text, nullable=True, comment="JSON metadata from Stripe")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    synced_at = Column(DateTime, nullable=True, comment="Last sync with Stripe")
    
    def __repr__(self):
        return f"<StripePrice(id={self.id}, stripe_id={self.stripe_price_id}, amount={self.amount})>"


class StripeWebhookLog(Base):
    """
    Log of Stripe webhook events for debugging and audit purposes
    """
    __tablename__ = "stripe_webhook_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Webhook Event Information
    stripe_event_id = Column(String(255), nullable=False, comment="Stripe event ID")
    event_type = Column(String(100), nullable=False, comment="Stripe event type")
    
    # Processing Information
    status = Column(String(20), nullable=False, default="received", comment="Status: received, processed, failed")
    processing_attempts = Column(Integer, nullable=False, default=0, comment="Number of processing attempts")
    
    # Event Data
    event_data = Column(Text, nullable=True, comment="JSON event data from Stripe")
    error_message = Column(Text, nullable=True, comment="Error message if processing failed")
    
    # Metadata
    received_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True, comment="When event was successfully processed")
    
    def __repr__(self):
        return f"<StripeWebhookLog(id={self.id}, event_type={self.event_type}, status={self.status})>"