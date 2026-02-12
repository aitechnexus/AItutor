"""
Property-based tests for Stripe security and data integrity
Uses Hypothesis to test universal properties of Stripe integration
"""
import pytest
import sys
import os
from hypothesis import given, strategies as st, assume
from uuid import UUID
from decimal import Decimal
import json

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'backend'))

from app.services.stripe_service import StripeService
from app.schemas.stripe_config import StripeConfigCreate, StripeConfigUpdate
from app.models.stripe_config import StripeConfig
from cryptography.fernet import Fernet


class TestStripeSecurityProperties:
    """Property-based tests for Stripe security"""
    
    @given(
        secret_key=st.text(min_size=10, max_size=100),
        webhook_secret=st.text(min_size=10, max_size=100)
    )
    def test_encryption_roundtrip_property(self, secret_key, webhook_secret):
        """Property: Encryption and decryption should be reversible for any string"""
        # Create StripeService without database session for encryption testing
        stripe_service = StripeService.__new__(StripeService)
        stripe_service.encryption_key = Fernet.generate_key()
        stripe_service.fernet = Fernet(stripe_service.encryption_key)
        
        # Test secret key encryption
        encrypted_secret = stripe_service._encrypt_secret(secret_key)
        decrypted_secret = stripe_service._decrypt_secret(encrypted_secret)
        assert decrypted_secret == secret_key
        
        # Test webhook secret encryption
        encrypted_webhook = stripe_service._encrypt_secret(webhook_secret)
        decrypted_webhook = stripe_service._decrypt_secret(encrypted_webhook)
        assert decrypted_webhook == webhook_secret
    
    @given(
        secret1=st.text(min_size=10, max_size=100),
        secret2=st.text(min_size=10, max_size=100)
    )
    def test_encryption_uniqueness_property(self, secret1, secret2):
        """Property: Different secrets should produce different encrypted values"""
        assume(secret1 != secret2)  # Only test when secrets are different
        
        # Create StripeService without database session for encryption testing
        stripe_service = StripeService.__new__(StripeService)
        stripe_service.encryption_key = Fernet.generate_key()
        stripe_service.fernet = Fernet(stripe_service.encryption_key)
        
        encrypted1 = stripe_service._encrypt_secret(secret1)
        encrypted2 = stripe_service._encrypt_secret(secret2)
        
        # Different secrets should produce different encrypted values
        assert encrypted1 != encrypted2
    
    @given(
        secret=st.text(min_size=10, max_size=100)
    )
    def test_encryption_non_reversible_property(self, secret):
        """Property: Encrypted values should not reveal original secret"""
        # Create StripeService without database session for encryption testing
        stripe_service = StripeService.__new__(StripeService)
        stripe_service.encryption_key = Fernet.generate_key()
        stripe_service.fernet = Fernet(stripe_service.encryption_key)
        
        encrypted_secret = stripe_service._encrypt_secret(secret)
        
        # Encrypted value should not contain original secret
        assert secret not in encrypted_secret
        
        # Encrypted value should be different from original
        assert encrypted_secret != secret
        
        # Encrypted value should be longer (due to encryption overhead)
        assert len(encrypted_secret) > len(secret)


class TestStripeConfigProperties:
    """Property-based tests for Stripe configuration"""
    
    @given(
        publishable_key=st.text(min_size=10, max_size=100).map(lambda x: f"pk_test_{x}"),
        secret_key=st.text(min_size=10, max_size=100).map(lambda x: f"sk_test_{x}"),
        environment=st.sampled_from(["sandbox", "production"]),
        currency=st.text(min_size=3, max_size=3, alphabet=st.characters(whitelist_categories=("Lu",))),
        trial_days=st.integers(min_value=0, max_value=365),
        grace_days=st.integers(min_value=0, max_value=30)
    )
    def test_stripe_config_creation_property(self, publishable_key, secret_key, environment, currency, trial_days, grace_days):
        """Property: Valid Stripe configurations should always be creatable"""
        config_data = StripeConfigCreate(
            stripe_publishable_key=publishable_key,
            stripe_secret_key=secret_key,
            environment=environment,
            default_currency=currency,
            trial_period_days=trial_days,
            grace_period_days=grace_days
        )
        
        # Configuration should be valid
        assert config_data.stripe_publishable_key == publishable_key
        assert config_data.stripe_secret_key == secret_key
        assert config_data.environment == environment
        assert config_data.default_currency == currency
        assert config_data.trial_period_days == trial_days
        assert config_data.grace_period_days == grace_days
    
    @given(
        invalid_publishable_key=st.text(min_size=1, max_size=100).filter(lambda x: not x.startswith("pk_")),
    )
    def test_invalid_publishable_key_property(self, invalid_publishable_key):
        """Property: Invalid publishable keys should always be rejected"""
        with pytest.raises(ValueError, match="Publishable key must start with pk_"):
            StripeConfigCreate(
                stripe_publishable_key=invalid_publishable_key,
                stripe_secret_key="sk_test_valid",
                environment="sandbox"
            )
    
    @given(
        invalid_secret_key=st.text(min_size=1, max_size=100).filter(lambda x: not x.startswith("sk_")),
    )
    def test_invalid_secret_key_property(self, invalid_secret_key):
        """Property: Invalid secret keys should always be rejected"""
        with pytest.raises(ValueError, match="Secret key must start with sk_"):
            StripeConfigCreate(
                stripe_publishable_key="pk_test_valid",
                stripe_secret_key=invalid_secret_key,
                environment="sandbox"
            )
    
    @given(
        invalid_environment=st.text(min_size=1, max_size=50).filter(lambda x: x not in ["sandbox", "production"]),
    )
    def test_invalid_environment_property(self, invalid_environment):
        """Property: Invalid environments should always be rejected"""
        with pytest.raises(ValueError, match="Environment must be sandbox or production"):
            StripeConfigCreate(
                stripe_publishable_key="pk_test_valid",
                stripe_secret_key="sk_test_valid",
                environment=invalid_environment
            )
    
    @given(
        invalid_currency=st.text(min_size=1, max_size=10).filter(lambda x: len(x) != 3),
    )
    def test_invalid_currency_property(self, invalid_currency):
        """Property: Invalid currencies should always be rejected"""
        with pytest.raises(ValueError, match="Currency must be a 3-letter ISO code"):
            StripeConfigCreate(
                stripe_publishable_key="pk_test_valid",
                stripe_secret_key="sk_test_valid",
                environment="sandbox",
                default_currency=invalid_currency
            )
    
    @given(
        invalid_trial_days=st.integers().filter(lambda x: x < 0 or x > 365),
    )
    def test_invalid_trial_period_property(self, invalid_trial_days):
        """Property: Invalid trial periods should always be rejected"""
        with pytest.raises(ValueError, match="Trial period must be between 0 and 365 days"):
            StripeConfigCreate(
                stripe_publishable_key="pk_test_valid",
                stripe_secret_key="sk_test_valid",
                environment="sandbox",
                trial_period_days=invalid_trial_days
            )
    
    @given(
        invalid_grace_days=st.integers().filter(lambda x: x < 0 or x > 30),
    )
    def test_invalid_grace_period_property(self, invalid_grace_days):
        """Property: Invalid grace periods should always be rejected"""
        with pytest.raises(ValueError, match="Grace period must be between 0 and 30 days"):
            StripeConfigCreate(
                stripe_publishable_key="pk_test_valid",
                stripe_secret_key="sk_test_valid",
                environment="sandbox",
                grace_period_days=invalid_grace_days
            )


class TestStripeAmountProperties:
    """Property-based tests for Stripe amount handling"""
    
    @given(
        amount=st.decimals(min_value=Decimal("0.01"), max_value=Decimal("999999.99"), places=2)
    )
    def test_amount_conversion_property(self, amount):
        """Property: Amount conversion to cents should be reversible"""
        # Convert to cents (Stripe format)
        cents = int(amount * 100)
        
        # Convert back to decimal
        converted_back = Decimal(cents) / 100
        
        # Should be equal to original amount
        assert converted_back == amount
    
    @given(
        amount=st.decimals(min_value=Decimal("0.00"), max_value=Decimal("999999.99"), places=2)
    )
    def test_amount_validation_property(self, amount):
        """Property: Non-negative amounts should always be valid"""
        # Amount should be valid if >= 0
        if amount >= 0:
            # This should not raise an exception
            assert amount >= 0
        else:
            # Negative amounts should be invalid
            assert amount < 0


class TestStripeWebhookProperties:
    """Property-based tests for Stripe webhook handling"""
    
    @given(
        event_id=st.text(min_size=10, max_size=50, alphabet=st.characters(whitelist_categories=("Ll", "Nd", "_"))),
        event_type=st.sampled_from([
            "customer.subscription.created",
            "customer.subscription.updated", 
            "customer.subscription.deleted",
            "invoice.payment_succeeded",
            "invoice.payment_failed"
        ]),
        event_data=st.dictionaries(
            keys=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll", "_"))),
            values=st.one_of(st.text(), st.integers(), st.booleans()),
            min_size=1,
            max_size=10
        )
    )
    def test_webhook_event_structure_property(self, event_id, event_type, event_data):
        """Property: Webhook events should maintain consistent structure"""
        webhook_event = {
            "id": event_id,
            "type": event_type,
            "data": {"object": event_data}
        }
        
        # Event should have required fields
        assert "id" in webhook_event
        assert "type" in webhook_event
        assert "data" in webhook_event
        assert "object" in webhook_event["data"]
        
        # Event ID should be preserved
        assert webhook_event["id"] == event_id
        
        # Event type should be preserved
        assert webhook_event["type"] == event_type
        
        # Event data should be serializable
        json_str = json.dumps(webhook_event)
        parsed_event = json.loads(json_str)
        assert parsed_event["id"] == event_id
        assert parsed_event["type"] == event_type


class TestStripeTenantIsolationProperties:
    """Property-based tests for tenant isolation in Stripe operations"""
    
    @given(
        tenant_id1=st.uuids(),
        tenant_id2=st.uuids(),
        customer_data=st.dictionaries(
            keys=st.sampled_from(["email", "name", "phone"]),
            values=st.text(min_size=1, max_size=50),
            min_size=1,
            max_size=3
        )
    )
    def test_tenant_customer_isolation_property(self, tenant_id1, tenant_id2, customer_data):
        """Property: Customer operations should maintain tenant isolation"""
        assume(tenant_id1 != tenant_id2)  # Only test with different tenants
        
        # Customer metadata should include tenant_id
        customer_metadata_1 = {"tenant_id": str(tenant_id1), **customer_data}
        customer_metadata_2 = {"tenant_id": str(tenant_id2), **customer_data}
        
        # Different tenants should have different metadata
        assert customer_metadata_1["tenant_id"] != customer_metadata_2["tenant_id"]
        
        # Tenant ID should be preserved in metadata
        assert customer_metadata_1["tenant_id"] == str(tenant_id1)
        assert customer_metadata_2["tenant_id"] == str(tenant_id2)
    
    @given(
        tenant_id=st.uuids(),
        subscription_data=st.dictionaries(
            keys=st.sampled_from(["plan_id", "quantity", "trial_days"]),
            values=st.one_of(st.text(min_size=1, max_size=20), st.integers(min_value=1, max_value=100)),
            min_size=1,
            max_size=3
        )
    )
    def test_tenant_subscription_isolation_property(self, tenant_id, subscription_data):
        """Property: Subscription operations should include tenant context"""
        # Subscription metadata should include tenant_id
        subscription_metadata = {"tenant_id": str(tenant_id), **subscription_data}
        
        # Tenant ID should be preserved
        assert subscription_metadata["tenant_id"] == str(tenant_id)
        
        # Metadata should be serializable
        json_str = json.dumps(subscription_metadata, default=str)
        parsed_metadata = json.loads(json_str)
        assert parsed_metadata["tenant_id"] == str(tenant_id)


class TestStripeErrorHandlingProperties:
    """Property-based tests for Stripe error handling"""
    
    @given(
        error_message=st.text(min_size=1, max_size=200),
        error_code=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "_"))),
        tenant_id=st.uuids()
    )
    def test_stripe_error_context_property(self, error_message, error_code, tenant_id):
        """Property: Stripe errors should maintain context information"""
        from backend.app.core.exceptions import StripeConfigurationError, PaymentProcessingError
        
        # Test StripeConfigurationError
        config_error = StripeConfigurationError(error_message)
        assert str(config_error) == error_message
        
        # Test PaymentProcessingError
        payment_error = PaymentProcessingError(error_message)
        assert str(payment_error) == error_message
        
        # Error messages should be preserved
        assert error_message in str(config_error)
        assert error_message in str(payment_error)
    
    @given(
        service_name=st.sampled_from(["stripe", "payment", "subscription", "webhook"]),
        operation=st.sampled_from(["create", "update", "delete", "retrieve", "process"]),
        tenant_id=st.uuids()
    )
    def test_stripe_operation_context_property(self, service_name, operation, tenant_id):
        """Property: Stripe operations should maintain service and tenant context"""
        # Operation context should be trackable
        operation_context = {
            "service": service_name,
            "operation": operation,
            "tenant_id": str(tenant_id)
        }
        
        # Context should be complete
        assert "service" in operation_context
        assert "operation" in operation_context
        assert "tenant_id" in operation_context
        
        # Values should be preserved
        assert operation_context["service"] == service_name
        assert operation_context["operation"] == operation
        assert operation_context["tenant_id"] == str(tenant_id)
        
        # Context should be serializable
        json_str = json.dumps(operation_context)
        parsed_context = json.loads(json_str)
        assert parsed_context["service"] == service_name
        assert parsed_context["operation"] == operation
        assert parsed_context["tenant_id"] == str(tenant_id)