"""
Comprehensive tests for Stripe integration
Tests Stripe configuration, payment processing, and webhook handling
"""
import pytest
import json
import sys
import os
from uuid import uuid4, UUID
from decimal import Decimal
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.services.stripe_service import StripeService
from app.models.stripe_config import StripeConfig, StripeProduct, StripePrice, StripeWebhookLog
from app.schemas.stripe_config import (
    StripeConfigCreate, StripeConfigUpdate, StripeConnectionTest,
    StripeSubscriptionCreate
)
from app.core.exceptions import StripeConfigurationError, PaymentProcessingError


class TestStripeService:
    """Test Stripe service functionality"""
    
    @pytest.fixture
    def stripe_service(self, db_session):
        """Create StripeService instance for testing"""
        return StripeService(db_session=db_session)
    
    @pytest.fixture
    def sample_stripe_config_data(self):
        """Sample Stripe configuration data"""
        return StripeConfigCreate(
            stripe_publishable_key="pk_test_123456789",
            stripe_secret_key="sk_test_123456789",
            stripe_webhook_secret="whsec_test_123456789",
            environment="sandbox",
            webhook_endpoint_url="https://api.example.com/stripe/webhook",
            webhook_events=["customer.subscription.created", "invoice.payment_succeeded"],
            default_currency="USD",
            payment_methods_enabled=["card", "bank_transfer"],
            trial_period_days=14,
            grace_period_days=3,
            tax_calculation_enabled=False,
            tax_inclusive_pricing=False
        )
    
    @pytest.fixture
    def sample_user_id(self):
        """Sample user ID for testing"""
        return uuid4()
    
    async def test_create_stripe_config(self, stripe_service, sample_stripe_config_data, sample_user_id, db_session):
        """Test creating Stripe configuration"""
        # Create configuration
        config = await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        
        # Verify configuration was created
        assert config.id is not None
        assert config.stripe_publishable_key == sample_stripe_config_data.stripe_publishable_key
        assert config.environment == sample_stripe_config_data.environment
        assert config.is_active is True
        assert config.created_by == sample_user_id
        
        # Verify sensitive data is encrypted
        assert config.stripe_secret_key_encrypted != sample_stripe_config_data.stripe_secret_key
        assert config.stripe_webhook_secret_encrypted != sample_stripe_config_data.stripe_webhook_secret
        
        # Verify configuration is in database
        db_config = db_session.query(StripeConfig).filter(StripeConfig.id == config.id).first()
        assert db_config is not None
        assert db_config.is_active is True
    
    async def test_create_stripe_config_deactivates_existing(self, stripe_service, sample_stripe_config_data, sample_user_id, db_session):
        """Test that creating new config deactivates existing ones"""
        # Create first configuration
        config1 = await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        assert config1.is_active is True
        
        # Create second configuration
        config2_data = sample_stripe_config_data.copy()
        config2_data.stripe_publishable_key = "pk_test_different"
        config2_data.stripe_secret_key = "sk_test_different"
        
        config2 = await stripe_service.create_stripe_config(config2_data, sample_user_id)
        
        # Verify second config is active
        assert config2.is_active is True
        
        # Verify first config is deactivated
        db_session.refresh(config1)
        assert config1.is_active is False
    
    async def test_get_active_stripe_config(self, stripe_service, sample_stripe_config_data, sample_user_id):
        """Test retrieving active Stripe configuration"""
        # Initially no config
        config = await stripe_service.get_active_stripe_config()
        assert config is None
        
        # Create configuration
        created_config = await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        
        # Retrieve active config
        active_config = await stripe_service.get_active_stripe_config()
        assert active_config is not None
        assert active_config.id == created_config.id
        assert active_config.is_active is True
    
    async def test_update_stripe_config(self, stripe_service, sample_stripe_config_data, sample_user_id):
        """Test updating Stripe configuration"""
        # Create configuration
        config = await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        
        # Update configuration
        updates = StripeConfigUpdate(
            environment="production",
            trial_period_days=30,
            tax_calculation_enabled=True
        )
        
        updated_config = await stripe_service.update_stripe_config(config.id, updates)
        
        # Verify updates
        assert updated_config.environment == "production"
        assert updated_config.trial_period_days == 30
        assert updated_config.tax_calculation_enabled is True
        
        # Verify unchanged fields
        assert updated_config.stripe_publishable_key == sample_stripe_config_data.stripe_publishable_key
        assert updated_config.default_currency == sample_stripe_config_data.default_currency
    
    @patch('stripe.Account.retrieve')
    async def test_test_stripe_connection_success(self, mock_retrieve, stripe_service, sample_stripe_config_data, sample_user_id):
        """Test successful Stripe connection test"""
        # Mock Stripe account response
        mock_account = Mock()
        mock_account.id = "acct_test123"
        mock_account.livemode = False
        mock_account.business_profile.name = "Test Business"
        mock_retrieve.return_value = mock_account
        
        # Create configuration
        await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        
        # Test connection
        result = await stripe_service.test_stripe_connection()
        
        # Verify result
        assert result.success is True
        assert result.account_id == "acct_test123"
        assert result.account_name == "Test Business"
        assert result.environment == "sandbox"
        assert result.error_message is None
    
    @patch('stripe.Account.retrieve')
    async def test_test_stripe_connection_failure(self, mock_retrieve, stripe_service, sample_stripe_config_data, sample_user_id):
        """Test failed Stripe connection test"""
        # Mock Stripe authentication error
        import stripe
        mock_retrieve.side_effect = stripe.error.AuthenticationError("Invalid API key")
        
        # Create configuration
        await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        
        # Test connection
        result = await stripe_service.test_stripe_connection()
        
        # Verify result
        assert result.success is False
        assert result.environment == "unknown"
        assert "Authentication failed" in result.error_message
    
    async def test_test_stripe_connection_no_config(self, stripe_service):
        """Test connection test with no configuration"""
        with pytest.raises(StripeConfigurationError, match="No active Stripe configuration found"):
            await stripe_service.test_stripe_connection()
    
    @patch('stripe.Product.list')
    @patch('stripe.Price.list')
    async def test_sync_stripe_products(self, mock_price_list, mock_product_list, stripe_service, sample_stripe_config_data, sample_user_id, db_session):
        """Test syncing products from Stripe"""
        # Create configuration
        await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        
        # Mock Stripe product response
        mock_product = Mock()
        mock_product.id = "prod_test123"
        mock_product.name = "Test Product"
        mock_product.description = "Test Description"
        mock_product.type = "service"
        mock_product.active = True
        mock_product.metadata = {"key": "value"}
        
        mock_product_list.return_value.data = [mock_product]
        
        # Mock Stripe price response
        mock_price = Mock()
        mock_price.id = "price_test123"
        mock_price.product = "prod_test123"
        mock_price.unit_amount = 2000  # $20.00
        mock_price.currency = "usd"
        mock_price.type = "recurring"
        mock_price.active = True
        mock_price.recurring.interval = "month"
        mock_price.recurring.interval_count = 1
        mock_price.metadata = {"key": "value"}
        
        mock_price_list.return_value.data = [mock_price]
        
        # Sync products
        result = await stripe_service.sync_stripe_products()
        
        # Verify result
        assert result["products_synced"] == 1
        assert result["prices_synced"] == 1
        
        # Verify product in database
        product = db_session.query(StripeProduct).filter(
            StripeProduct.stripe_product_id == "prod_test123"
        ).first()
        assert product is not None
        assert product.name == "Test Product"
        assert product.product_type == "subscription"
        
        # Verify price in database
        price = db_session.query(StripePrice).filter(
            StripePrice.stripe_price_id == "price_test123"
        ).first()
        assert price is not None
        assert price.amount == Decimal("20.00")
        assert price.currency == "USD"
        assert price.billing_interval == "month"
    
    @patch('stripe.SetupIntent.create')
    async def test_create_setup_intent(self, mock_create, stripe_service, sample_stripe_config_data, sample_user_id):
        """Test creating setup intent"""
        # Create configuration
        await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        
        # Mock Stripe setup intent response
        mock_setup_intent = Mock()
        mock_setup_intent.id = "seti_test123"
        mock_setup_intent.client_secret = "seti_test123_secret"
        mock_create.return_value = mock_setup_intent
        
        # Create setup intent
        tenant_id = uuid4()
        result = await stripe_service.create_setup_intent(tenant_id)
        
        # Verify result
        assert result.setup_intent_id == "seti_test123"
        assert result.client_secret == "seti_test123_secret"
        
        # Verify Stripe API call
        mock_create.assert_called_once()
        call_args = mock_create.call_args[1]
        assert call_args["usage"] == "off_session"
        assert call_args["metadata"]["tenant_id"] == str(tenant_id)
    
    @patch('stripe.PaymentIntent.create')
    async def test_create_payment_intent(self, mock_create, stripe_service, sample_stripe_config_data, sample_user_id):
        """Test creating payment intent"""
        # Create configuration
        await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        
        # Mock Stripe payment intent response
        mock_payment_intent = Mock()
        mock_payment_intent.id = "pi_test123"
        mock_payment_intent.client_secret = "pi_test123_secret"
        mock_create.return_value = mock_payment_intent
        
        # Create payment intent
        tenant_id = uuid4()
        amount = Decimal("50.00")
        result = await stripe_service.create_payment_intent(tenant_id, amount)
        
        # Verify result
        assert result.payment_intent_id == "pi_test123"
        assert result.client_secret == "pi_test123_secret"
        assert result.amount == amount
        assert result.currency == "USD"
        
        # Verify Stripe API call
        mock_create.assert_called_once()
        call_args = mock_create.call_args[1]
        assert call_args["amount"] == 5000  # $50.00 in cents
        assert call_args["currency"] == "usd"
        assert call_args["metadata"]["tenant_id"] == str(tenant_id)
    
    @patch('stripe.Customer.list')
    @patch('stripe.Customer.create')
    @patch('stripe.Subscription.create')
    async def test_create_subscription(self, mock_sub_create, mock_cust_create, mock_cust_list, stripe_service, sample_stripe_config_data, sample_user_id):
        """Test creating subscription"""
        # Create configuration
        await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        
        # Mock customer lookup (no existing customer)
        mock_cust_list.return_value.data = []
        
        # Mock customer creation
        mock_customer = Mock()
        mock_customer.id = "cus_test123"
        mock_cust_create.return_value = mock_customer
        
        # Mock subscription creation
        mock_subscription = Mock()
        mock_subscription.id = "sub_test123"
        mock_subscription.status = "active"
        mock_subscription.current_period_start = 1640995200  # 2022-01-01
        mock_subscription.current_period_end = 1643673600    # 2022-02-01
        mock_subscription.trial_end = None
        mock_subscription.items.data = [Mock()]
        mock_subscription.items.data[0].price.unit_amount = 2000
        mock_subscription.items.data[0].price.currency = "usd"
        mock_subscription.latest_invoice = None
        mock_sub_create.return_value = mock_subscription
        
        # Create subscription
        tenant_id = uuid4()
        subscription_data = StripeSubscriptionCreate(
            tenant_id=tenant_id,
            price_id="price_test123"
        )
        
        result = await stripe_service.create_subscription(subscription_data)
        
        # Verify result
        assert result.subscription_id == "sub_test123"
        assert result.status == "active"
        assert result.amount == Decimal("20.00")
        assert result.currency == "USD"
        
        # Verify Stripe API calls
        mock_cust_create.assert_called_once()
        mock_sub_create.assert_called_once()
    
    async def test_process_webhook_invalid_signature(self, stripe_service, sample_stripe_config_data, sample_user_id):
        """Test webhook processing with invalid signature"""
        # Create configuration
        await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        
        # Test with invalid signature
        payload = b'{"test": "data"}'
        signature = "invalid_signature"
        
        with pytest.raises(PaymentProcessingError, match="Invalid webhook signature"):
            await stripe_service.process_webhook(payload, signature)
    
    async def test_process_webhook_no_config(self, stripe_service):
        """Test webhook processing with no configuration"""
        payload = b'{"test": "data"}'
        signature = "test_signature"
        
        with pytest.raises(StripeConfigurationError, match="Webhook secret not configured"):
            await stripe_service.process_webhook(payload, signature)
    
    @patch('stripe.Webhook.construct_event')
    async def test_process_webhook_success(self, mock_construct, stripe_service, sample_stripe_config_data, sample_user_id, db_session):
        """Test successful webhook processing"""
        # Create configuration
        await stripe_service.create_stripe_config(sample_stripe_config_data, sample_user_id)
        
        # Mock webhook event
        mock_event = {
            "id": "evt_test123",
            "type": "customer.subscription.created",
            "data": {
                "object": {
                    "id": "sub_test123",
                    "status": "active"
                }
            }
        }
        mock_construct.return_value = mock_event
        
        # Process webhook
        payload = b'{"test": "data"}'
        signature = "test_signature"
        
        result = await stripe_service.process_webhook(payload, signature)
        
        # Verify result
        assert result["status"] == "processed"
        assert result["action"] == "subscription_created"
        
        # Verify webhook log was created
        log = db_session.query(StripeWebhookLog).filter(
            StripeWebhookLog.stripe_event_id == "evt_test123"
        ).first()
        assert log is not None
        assert log.event_type == "customer.subscription.created"
        assert log.status == "processed"
        assert log.processed_at is not None


class TestStripeConfigValidation:
    """Test Stripe configuration validation"""
    
    def test_stripe_config_create_validation(self):
        """Test StripeConfigCreate validation"""
        # Valid configuration
        valid_config = StripeConfigCreate(
            stripe_publishable_key="pk_test_123",
            stripe_secret_key="sk_test_123",
            environment="sandbox"
        )
        assert valid_config.stripe_publishable_key == "pk_test_123"
        
        # Invalid publishable key
        with pytest.raises(ValueError, match="Publishable key must start with pk_"):
            StripeConfigCreate(
                stripe_publishable_key="invalid_key",
                stripe_secret_key="sk_test_123",
                environment="sandbox"
            )
        
        # Invalid secret key
        with pytest.raises(ValueError, match="Secret key must start with sk_"):
            StripeConfigCreate(
                stripe_publishable_key="pk_test_123",
                stripe_secret_key="invalid_key",
                environment="sandbox"
            )
        
        # Invalid environment
        with pytest.raises(ValueError, match="Environment must be sandbox or production"):
            StripeConfigCreate(
                stripe_publishable_key="pk_test_123",
                stripe_secret_key="sk_test_123",
                environment="invalid"
            )
        
        # Invalid currency
        with pytest.raises(ValueError, match="Currency must be a 3-letter ISO code"):
            StripeConfigCreate(
                stripe_publishable_key="pk_test_123",
                stripe_secret_key="sk_test_123",
                environment="sandbox",
                default_currency="INVALID"
            )
        
        # Invalid trial period
        with pytest.raises(ValueError, match="Trial period must be between 0 and 365 days"):
            StripeConfigCreate(
                stripe_publishable_key="pk_test_123",
                stripe_secret_key="sk_test_123",
                environment="sandbox",
                trial_period_days=400
            )
        
        # Invalid grace period
        with pytest.raises(ValueError, match="Grace period must be between 0 and 30 days"):
            StripeConfigCreate(
                stripe_publishable_key="pk_test_123",
                stripe_secret_key="sk_test_123",
                environment="sandbox",
                grace_period_days=50
            )


class TestStripeEncryption:
    """Test Stripe credential encryption"""
    
    def test_encrypt_decrypt_secret(self):
        """Test encryption and decryption of secrets"""
        stripe_service = StripeService()
        
        # Test secret
        original_secret = "sk_test_very_secret_key_123456789"
        
        # Encrypt secret
        encrypted_secret = stripe_service._encrypt_secret(original_secret)
        assert encrypted_secret != original_secret
        assert len(encrypted_secret) > len(original_secret)
        
        # Decrypt secret
        decrypted_secret = stripe_service._decrypt_secret(encrypted_secret)
        assert decrypted_secret == original_secret
    
    def test_encrypt_decrypt_different_secrets(self):
        """Test that different secrets produce different encrypted values"""
        stripe_service = StripeService()
        
        secret1 = "sk_test_secret_1"
        secret2 = "sk_test_secret_2"
        
        encrypted1 = stripe_service._encrypt_secret(secret1)
        encrypted2 = stripe_service._encrypt_secret(secret2)
        
        # Different secrets should produce different encrypted values
        assert encrypted1 != encrypted2
        
        # But should decrypt to original values
        assert stripe_service._decrypt_secret(encrypted1) == secret1
        assert stripe_service._decrypt_secret(encrypted2) == secret2


@pytest.mark.integration
class TestStripeIntegration:
    """Integration tests for Stripe functionality"""
    
    async def test_full_stripe_workflow(self, stripe_service, sample_user_id, db_session):
        """Test complete Stripe integration workflow"""
        # 1. Create Stripe configuration
        config_data = StripeConfigCreate(
            stripe_publishable_key="pk_test_integration",
            stripe_secret_key="sk_test_integration",
            environment="sandbox"
        )
        
        config = await stripe_service.create_stripe_config(config_data, sample_user_id)
        assert config.is_active is True
        
        # 2. Test connection (would fail with real API, but tests structure)
        try:
            await stripe_service.test_stripe_connection()
        except StripeConfigurationError:
            pass  # Expected with test keys
        
        # 3. Update configuration
        updates = StripeConfigUpdate(trial_period_days=30)
        updated_config = await stripe_service.update_stripe_config(config.id, updates)
        assert updated_config.trial_period_days == 30
        
        # 4. Verify configuration persistence
        retrieved_config = await stripe_service.get_active_stripe_config()
        assert retrieved_config.id == config.id
        assert retrieved_config.trial_period_days == 30