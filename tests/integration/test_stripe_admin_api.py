"""
Integration tests for Stripe Admin API endpoints
Tests the complete API workflow for Stripe configuration and management
"""
import pytest
import json
import sys
import os
from uuid import uuid4
from unittest.mock import patch, Mock
from fastapi.testclient import TestClient

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'backend'))

from app.main import app
from app.models.user import User
from app.models.stripe_config import StripeConfig
from app.core.security import create_access_token


class TestStripeAdminAPI:
    """Integration tests for Stripe Admin API"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)
    
    @pytest.fixture
    def super_admin_user(self):
        """Create super admin user for testing"""
        return User(
            id=uuid4(),
            email="admin@example.com",
            password_hash="hashed_password",
            role="super_admin",
            is_active=True,
            tenant_id=uuid4()
        )
    
    @pytest.fixture
    def super_admin_token(self, super_admin_user):
        """Create access token for super admin"""
        return create_access_token(data={"sub": str(super_admin_user.id)})
    
    @pytest.fixture
    def auth_headers(self, super_admin_token):
        """Create authorization headers"""
        return {"Authorization": f"Bearer {super_admin_token}"}
    
    @pytest.fixture
    def mock_auth(self, super_admin_user):
        """Mock authentication dependencies"""
        with patch('app.api.v1.stripe_admin.get_current_super_admin_user', return_value=super_admin_user):
            with patch('app.api.v1.stripe_admin.get_stripe_service') as mock_service:
                # Create a mock StripeService
                from app.services.stripe_service import StripeService
                mock_stripe_service = Mock(spec=StripeService)
                mock_service.return_value = mock_stripe_service
                yield mock_stripe_service
    
    @pytest.fixture
    def sample_stripe_config(self):
        """Sample Stripe configuration data"""
        return {
            "stripe_publishable_key": "pk_test_123456789",
            "stripe_secret_key": "sk_test_123456789",
            "stripe_webhook_secret": "whsec_test_123456789",
            "environment": "sandbox",
            "webhook_endpoint_url": "https://api.example.com/stripe/webhook",
            "webhook_events": ["customer.subscription.created", "invoice.payment_succeeded"],
            "default_currency": "USD",
            "payment_methods_enabled": ["card", "bank_transfer"],
            "trial_period_days": 14,
            "grace_period_days": 3,
            "tax_calculation_enabled": False,
            "tax_inclusive_pricing": False
        }
    
    def test_create_stripe_config_success(self, client, auth_headers, sample_stripe_config, mock_auth):
        """Test successful Stripe configuration creation"""
        # Mock the service response
        mock_config = Mock()
        mock_config.id = uuid4()
        mock_config.stripe_publishable_key = sample_stripe_config["stripe_publishable_key"]
        mock_config.environment = sample_stripe_config["environment"]
        mock_config.webhook_endpoint_url = sample_stripe_config["webhook_endpoint_url"]
        mock_config.webhook_events = ",".join(sample_stripe_config["webhook_events"])
        mock_config.default_currency = sample_stripe_config["default_currency"]
        mock_config.payment_methods_enabled = ",".join(sample_stripe_config["payment_methods_enabled"])
        mock_config.trial_period_days = sample_stripe_config["trial_period_days"]
        mock_config.grace_period_days = sample_stripe_config["grace_period_days"]
        mock_config.tax_calculation_enabled = sample_stripe_config["tax_calculation_enabled"]
        mock_config.tax_inclusive_pricing = sample_stripe_config["tax_inclusive_pricing"]
        mock_config.is_active = True
        mock_config.created_at = "2024-01-01T00:00:00"
        mock_config.updated_at = "2024-01-01T00:00:00"
        mock_config.created_by = uuid4()
        mock_config.stripe_secret_key_encrypted = "encrypted_secret_key_data"
        mock_config.stripe_webhook_secret_encrypted = "encrypted_webhook_secret"
        
        mock_auth.create_stripe_config = Mock(return_value=mock_config)
        
        response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        data = response.json()
        
        # Verify response structure
        assert "id" in data
        assert data["stripe_publishable_key"] == sample_stripe_config["stripe_publishable_key"]
        assert data["environment"] == sample_stripe_config["environment"]
        assert data["is_active"] is True
        
        # Verify sensitive data is masked
        assert data["stripe_secret_key_masked"].startswith("sk_****")
        assert data["webhook_secret_configured"] is True
        
        # Verify arrays are properly handled
        assert data["webhook_events"] == sample_stripe_config["webhook_events"]
        assert data["payment_methods_enabled"] == sample_stripe_config["payment_methods_enabled"]
    
    def test_create_stripe_config_invalid_data(self, client, auth_headers, mock_auth):
        """Test Stripe configuration creation with invalid data"""
        invalid_config = {
            "stripe_publishable_key": "invalid_key",  # Should start with pk_
            "stripe_secret_key": "sk_test_123456789",
            "environment": "sandbox"
        }
        
        response = client.post(
            "/api/v1/stripe-admin/config",
            json=invalid_config,
            headers=auth_headers
        )
        
        assert response.status_code == 422  # Validation error
        data = response.json()
        assert "detail" in data
        
        response = client.post(
            "/api/v1/stripe-admin/config",
            json=invalid_config,
            headers=auth_headers
        )
        
        assert response.status_code == 422  # Validation error
        data = response.json()
        assert "detail" in data
    
    def test_create_stripe_config_unauthorized(self, client, sample_stripe_config):
        """Test Stripe configuration creation without authorization"""
        response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config
        )
        
        assert response.status_code == 401
    
    def test_get_stripe_config_success(self, client, auth_headers, sample_stripe_config, super_admin_user):
        """Test successful Stripe configuration retrieval"""
        # First create a configuration
        create_response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config,
            headers=auth_headers
        )
        assert create_response.status_code == 201
        
        # Then retrieve it
        response = client.get(
            "/api/v1/stripe-admin/config",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert data["stripe_publishable_key"] == sample_stripe_config["stripe_publishable_key"]
        assert data["environment"] == sample_stripe_config["environment"]
        assert data["is_active"] is True
        
        # Verify sensitive data is masked
        assert data["stripe_secret_key_masked"].startswith("sk_****")
        assert data["webhook_secret_configured"] is True
    
    def test_get_stripe_config_not_found(self, client, auth_headers):
        """Test Stripe configuration retrieval when none exists"""
        response = client.get(
            "/api/v1/stripe-admin/config",
            headers=auth_headers
        )
        
        assert response.status_code == 404
        data = response.json()
        assert data["detail"] == "No active Stripe configuration found"
    
    def test_update_stripe_config_success(self, client, auth_headers, sample_stripe_config):
        """Test successful Stripe configuration update"""
        # First create a configuration
        create_response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config,
            headers=auth_headers
        )
        assert create_response.status_code == 201
        config_id = create_response.json()["id"]
        
        # Update configuration
        updates = {
            "environment": "production",
            "trial_period_days": 30,
            "tax_calculation_enabled": True
        }
        
        response = client.put(
            f"/api/v1/stripe-admin/config/{config_id}",
            json=updates,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify updates
        assert data["environment"] == "production"
        assert data["trial_period_days"] == 30
        assert data["tax_calculation_enabled"] is True
        
        # Verify unchanged fields
        assert data["stripe_publishable_key"] == sample_stripe_config["stripe_publishable_key"]
        assert data["default_currency"] == sample_stripe_config["default_currency"]
    
    @patch('stripe.Account.retrieve')
    def test_test_stripe_connection_success(self, mock_retrieve, client, auth_headers, sample_stripe_config):
        """Test successful Stripe connection test"""
        # Mock Stripe account response
        mock_account = Mock()
        mock_account.id = "acct_test123"
        mock_account.livemode = False
        mock_account.business_profile.name = "Test Business"
        mock_retrieve.return_value = mock_account
        
        # First create a configuration
        create_response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config,
            headers=auth_headers
        )
        assert create_response.status_code == 201
        
        # Test connection
        response = client.post(
            "/api/v1/stripe-admin/test-connection",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response
        assert data["success"] is True
        assert data["account_id"] == "acct_test123"
        assert data["account_name"] == "Test Business"
        assert data["environment"] == "sandbox"
        assert data["error_message"] is None
    
    @patch('stripe.Account.retrieve')
    def test_test_stripe_connection_failure(self, mock_retrieve, client, auth_headers, sample_stripe_config):
        """Test failed Stripe connection test"""
        # Mock Stripe authentication error
        import stripe
        mock_retrieve.side_effect = stripe.error.AuthenticationError("Invalid API key")
        
        # First create a configuration
        create_response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config,
            headers=auth_headers
        )
        assert create_response.status_code == 201
        
        # Test connection
        response = client.post(
            "/api/v1/stripe-admin/test-connection",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response
        assert data["success"] is False
        assert data["environment"] == "unknown"
        assert "Authentication failed" in data["error_message"]
    
    def test_test_stripe_connection_no_config(self, client, auth_headers):
        """Test connection test with no configuration"""
        response = client.post(
            "/api/v1/stripe-admin/test-connection",
            headers=auth_headers
        )
        
        assert response.status_code == 500  # Internal server error due to no config
    
    @patch('stripe.Product.list')
    @patch('stripe.Price.list')
    def test_sync_stripe_products_success(self, mock_price_list, mock_product_list, client, auth_headers, sample_stripe_config):
        """Test successful Stripe products sync"""
        # First create a configuration
        create_response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config,
            headers=auth_headers
        )
        assert create_response.status_code == 201
        
        # Mock Stripe responses
        mock_product = Mock()
        mock_product.id = "prod_test123"
        mock_product.name = "Test Product"
        mock_product.description = "Test Description"
        mock_product.type = "service"
        mock_product.active = True
        mock_product.metadata = {}
        
        mock_product_list.return_value.data = [mock_product]
        
        mock_price = Mock()
        mock_price.id = "price_test123"
        mock_price.product = "prod_test123"
        mock_price.unit_amount = 2000
        mock_price.currency = "usd"
        mock_price.type = "recurring"
        mock_price.active = True
        mock_price.recurring.interval = "month"
        mock_price.recurring.interval_count = 1
        mock_price.metadata = {}
        
        mock_price_list.return_value.data = [mock_price]
        
        # Sync products
        response = client.post(
            "/api/v1/stripe-admin/sync-products",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response
        assert data["products_synced"] == 1
        assert data["prices_synced"] == 1
    
    def test_get_stripe_products(self, client, auth_headers, sample_stripe_config):
        """Test getting Stripe products"""
        # First create a configuration
        create_response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config,
            headers=auth_headers
        )
        assert create_response.status_code == 201
        
        # Get products (currently returns empty list)
        response = client.get(
            "/api/v1/stripe-admin/products",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_stripe_prices(self, client, auth_headers, sample_stripe_config):
        """Test getting Stripe prices"""
        # First create a configuration
        create_response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config,
            headers=auth_headers
        )
        assert create_response.status_code == 201
        
        # Get prices (currently returns empty list)
        response = client.get(
            "/api/v1/stripe-admin/prices",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_webhook_logs(self, client, auth_headers, sample_stripe_config):
        """Test getting webhook logs"""
        # First create a configuration
        create_response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config,
            headers=auth_headers
        )
        assert create_response.status_code == 201
        
        # Get webhook logs (currently returns empty list)
        response = client.get(
            "/api/v1/stripe-admin/webhook-logs",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    @patch('app.api.dependencies.get_stripe_service')
    def test_stripe_webhook_missing_signature(self, mock_get_service, client):
        """Test webhook endpoint with missing signature"""
        # Mock the stripe service dependency
        mock_service = Mock()
        mock_get_service.return_value = mock_service
        
        webhook_payload = {"test": "data"}
        
        response = client.post(
            "/api/v1/stripe-admin/webhook",
            json=webhook_payload
        )
        
        assert response.status_code == 400
        data = response.json()
        assert data["detail"] == "Missing Stripe signature"
    
    @patch('stripe.Webhook.construct_event')
    def test_stripe_webhook_success(self, mock_construct, client, sample_stripe_config, auth_headers):
        """Test successful webhook processing"""
        # First create a configuration
        create_response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config,
            headers=auth_headers
        )
        assert create_response.status_code == 201
        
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
        
        # Send webhook
        webhook_payload = {"test": "data"}
        headers = {"stripe-signature": "test_signature"}
        
        response = client.post(
            "/api/v1/stripe-admin/webhook",
            json=webhook_payload,
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "processed"
        assert data["action"] == "subscription_created"
    
    def test_get_dashboard_stats(self, client, auth_headers, sample_stripe_config):
        """Test getting dashboard statistics"""
        # First create a configuration
        create_response = client.post(
            "/api/v1/stripe-admin/config",
            json=sample_stripe_config,
            headers=auth_headers
        )
        assert create_response.status_code == 201
        
        # Get dashboard stats
        response = client.get(
            "/api/v1/stripe-admin/dashboard-stats",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify expected fields
        expected_fields = [
            "total_customers",
            "active_subscriptions", 
            "monthly_recurring_revenue",
            "failed_payments_last_30_days",
            "successful_payments_last_30_days",
            "webhook_events_last_24_hours",
            "configuration_status",
            "last_sync"
        ]
        
        for field in expected_fields:
            assert field in data


class TestStripeAdminAPIAuthorization:
    """Test authorization for Stripe Admin API endpoints"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)
    
    @pytest.fixture
    def regular_user(self):
        """Create regular user (not super admin)"""
        return User(
            id=uuid4(),
            email="user@example.com",
            password_hash="hashed_password",
            role="user",  # Not super_admin
            is_active=True,
            tenant_id=uuid4()
        )
    
    @pytest.fixture
    def regular_user_token(self, regular_user):
        """Create access token for regular user"""
        return create_access_token(data={"sub": str(regular_user.id)})
    
    @pytest.fixture
    def regular_user_headers(self, regular_user_token):
        """Create authorization headers for regular user"""
        return {"Authorization": f"Bearer {regular_user_token}"}
    
    def test_create_config_requires_super_admin(self, client, regular_user_headers):
        """Test that creating config requires super admin role"""
        config_data = {
            "stripe_publishable_key": "pk_test_123",
            "stripe_secret_key": "sk_test_123",
            "environment": "sandbox"
        }
        
        response = client.post(
            "/api/v1/stripe-admin/config",
            json=config_data,
            headers=regular_user_headers
        )
        
        assert response.status_code == 403
        data = response.json()
        assert "Super admin access required" in data["detail"]
    
    def test_get_config_requires_super_admin(self, client, regular_user_headers):
        """Test that getting config requires super admin role"""
        response = client.get(
            "/api/v1/stripe-admin/config",
            headers=regular_user_headers
        )
        
        assert response.status_code == 403
        data = response.json()
        assert "Super admin access required" in data["detail"]
    
    def test_test_connection_requires_super_admin(self, client, regular_user_headers):
        """Test that testing connection requires super admin role"""
        response = client.post(
            "/api/v1/stripe-admin/test-connection",
            headers=regular_user_headers
        )
        
        assert response.status_code == 403
        data = response.json()
        assert "Super admin access required" in data["detail"]
    
    def test_sync_products_requires_super_admin(self, client, regular_user_headers):
        """Test that syncing products requires super admin role"""
        response = client.post(
            "/api/v1/stripe-admin/sync-products",
            headers=regular_user_headers
        )
        
        assert response.status_code == 403
        data = response.json()
        assert "Super admin access required" in data["detail"]
    
    def test_dashboard_stats_requires_super_admin(self, client, regular_user_headers):
        """Test that dashboard stats requires super admin role"""
        response = client.get(
            "/api/v1/stripe-admin/dashboard-stats",
            headers=regular_user_headers
        )
        
        assert response.status_code == 403
        data = response.json()
        assert "Super admin access required" in data["detail"]


class TestStripeAdminAPIErrorHandling:
    """Test error handling for Stripe Admin API"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)
    
    @pytest.fixture
    def super_admin_user(self):
        """Create super admin user for testing"""
        return User(
            id=uuid4(),
            email="admin@example.com",
            password_hash="hashed_password",
            role="super_admin",
            is_active=True,
            tenant_id=uuid4()
        )
    
    @pytest.fixture
    def auth_headers(self, super_admin_user):
        """Create authorization headers"""
        token = create_access_token(data={"sub": str(super_admin_user.id)})
        return {"Authorization": f"Bearer {token}"}
    
    def test_update_nonexistent_config(self, client, auth_headers):
        """Test updating non-existent configuration"""
        fake_id = str(uuid4())
        updates = {"environment": "production"}
        
        response = client.put(
            f"/api/v1/stripe-admin/config/{fake_id}",
            json=updates,
            headers=auth_headers
        )
        
        assert response.status_code == 400  # StripeConfigurationError
    
    def test_invalid_uuid_in_path(self, client, auth_headers):
        """Test invalid UUID in path parameter"""
        updates = {"environment": "production"}
        
        response = client.put(
            "/api/v1/stripe-admin/config/invalid-uuid",
            json=updates,
            headers=auth_headers
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_malformed_json(self, client, auth_headers):
        """Test malformed JSON in request body"""
        response = client.post(
            "/api/v1/stripe-admin/config",
            data="invalid json",
            headers={**auth_headers, "Content-Type": "application/json"}
        )
        
        assert response.status_code == 422  # Validation error