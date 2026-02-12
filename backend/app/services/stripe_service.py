"""
Stripe Service
Handles Stripe payment processing, subscription management, and webhook processing
"""
import os
import json
import logging
from typing import Dict, Any, List, Optional
from decimal import Decimal
from datetime import datetime, timedelta
from uuid import UUID
import stripe
from cryptography.fernet import Fernet

from app.models.stripe_config import StripeConfig, StripeProduct, StripePrice, StripeWebhookLog
from app.schemas.stripe_config import (
    StripeConfigCreate, StripeConfigUpdate, StripeConnectionTest,
    StripeSetupIntent, StripePaymentIntent, StripeSubscriptionCreate,
    StripeSubscriptionResponse, StripeBillingPortalSession, StripeUsageRecord,
    StripeInvoicePreview
)
from app.core.exceptions import StripeConfigurationError, PaymentProcessingError
from app.core.database import get_db

logger = logging.getLogger(__name__)


class StripeService:
    """Service for Stripe payment processing and subscription management"""
    
    def __init__(self, db_session=None):
        self.db = db_session or next(get_db())
        self.encryption_key = os.getenv("STRIPE_ENCRYPTION_KEY")
        if not self.encryption_key:
            # Generate a key for development (in production, this should be from secure storage)
            self.encryption_key = Fernet.generate_key()
            logger.warning("Using generated encryption key for Stripe credentials. Set STRIPE_ENCRYPTION_KEY in production.")
        
        self.fernet = Fernet(self.encryption_key)
        self._stripe_config = None
    
    async def get_active_stripe_config(self) -> Optional[StripeConfig]:
        """Get the active Stripe configuration"""
        if not self._stripe_config:
            self._stripe_config = self.db.query(StripeConfig).filter(
                StripeConfig.is_active == True
            ).first()
        return self._stripe_config
    
    def _decrypt_secret(self, encrypted_secret: str) -> str:
        """Decrypt a Stripe secret"""
        try:
            return self.fernet.decrypt(encrypted_secret.encode()).decode()
        except Exception as e:
            logger.error(f"Failed to decrypt Stripe secret: {e}")
            raise StripeConfigurationError("Failed to decrypt Stripe credentials")
    
    def _encrypt_secret(self, secret: str) -> str:
        """Encrypt a Stripe secret"""
        try:
            return self.fernet.encrypt(secret.encode()).decode()
        except Exception as e:
            logger.error(f"Failed to encrypt Stripe secret: {e}")
            raise StripeConfigurationError("Failed to encrypt Stripe credentials")
    
    async def _configure_stripe_client(self) -> None:
        """Configure the Stripe client with active configuration"""
        config = await self.get_active_stripe_config()
        if not config:
            raise StripeConfigurationError("No active Stripe configuration found")
        
        secret_key = self._decrypt_secret(config.stripe_secret_key_encrypted)
        stripe.api_key = secret_key
        
        # Set API version
        stripe.api_version = "2023-10-16"
    
    # Configuration Management
    
    async def create_stripe_config(self, config_data: StripeConfigCreate, created_by: UUID) -> StripeConfig:
        """Create new Stripe configuration"""
        try:
            # Deactivate existing configurations
            existing_configs = self.db.query(StripeConfig).filter(
                StripeConfig.is_active == True
            ).all()
            
            for existing_config in existing_configs:
                existing_config.is_active = False
            
            # Encrypt sensitive data
            encrypted_secret_key = self._encrypt_secret(config_data.stripe_secret_key)
            encrypted_webhook_secret = None
            if config_data.stripe_webhook_secret:
                encrypted_webhook_secret = self._encrypt_secret(config_data.stripe_webhook_secret)
            
            # Create new configuration
            new_config = StripeConfig(
                stripe_publishable_key=config_data.stripe_publishable_key,
                stripe_secret_key_encrypted=encrypted_secret_key,
                stripe_webhook_secret_encrypted=encrypted_webhook_secret,
                environment=config_data.environment,
                webhook_endpoint_url=config_data.webhook_endpoint_url,
                webhook_events=json.dumps(config_data.webhook_events) if config_data.webhook_events else None,
                default_currency=config_data.default_currency,
                payment_methods_enabled=json.dumps(config_data.payment_methods_enabled) if config_data.payment_methods_enabled else None,
                trial_period_days=config_data.trial_period_days,
                grace_period_days=config_data.grace_period_days,
                tax_calculation_enabled=config_data.tax_calculation_enabled,
                tax_inclusive_pricing=config_data.tax_inclusive_pricing,
                created_by=created_by,
                is_active=True
            )
            
            self.db.add(new_config)
            self.db.commit()
            self.db.refresh(new_config)
            
            # Clear cached config
            self._stripe_config = None
            
            logger.info(f"Created new Stripe configuration: {new_config.id}")
            return new_config
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to create Stripe configuration: {e}")
            raise StripeConfigurationError(f"Failed to create Stripe configuration: {str(e)}")
    
    async def update_stripe_config(self, config_id: UUID, updates: StripeConfigUpdate) -> StripeConfig:
        """Update existing Stripe configuration"""
        try:
            config = self.db.query(StripeConfig).filter(StripeConfig.id == config_id).first()
            if not config:
                raise StripeConfigurationError("Stripe configuration not found")
            
            # Update fields
            update_data = updates.dict(exclude_unset=True)
            
            for field, value in update_data.items():
                if field == "stripe_secret_key" and value:
                    config.stripe_secret_key_encrypted = self._encrypt_secret(value)
                elif field == "stripe_webhook_secret" and value:
                    config.stripe_webhook_secret_encrypted = self._encrypt_secret(value)
                elif field in ["webhook_events", "payment_methods_enabled"] and value:
                    setattr(config, field, json.dumps(value))
                elif hasattr(config, field):
                    setattr(config, field, value)
            
            config.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(config)
            
            # Clear cached config
            self._stripe_config = None
            
            logger.info(f"Updated Stripe configuration: {config.id}")
            return config
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to update Stripe configuration: {e}")
            raise StripeConfigurationError(f"Failed to update Stripe configuration: {str(e)}")
    
    async def test_stripe_connection(self) -> StripeConnectionTest:
        """Test connection to Stripe API"""
        try:
            await self._configure_stripe_client()
            
            # Test API connection by retrieving account information
            account = stripe.Account.retrieve()
            
            return StripeConnectionTest(
                success=True,
                account_id=account.id,
                account_name=account.business_profile.name if account.business_profile else account.id,
                environment="production" if account.livemode else "sandbox"
            )
            
        except stripe.error.AuthenticationError as e:
            logger.error(f"Stripe authentication failed: {e}")
            return StripeConnectionTest(
                success=False,
                environment="unknown",
                error_message="Authentication failed. Please check your API keys."
            )
        except stripe.error.StripeError as e:
            logger.error(f"Stripe API error: {e}")
            return StripeConnectionTest(
                success=False,
                environment="unknown",
                error_message=f"Stripe API error: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Unexpected error testing Stripe connection: {e}")
            return StripeConnectionTest(
                success=False,
                environment="unknown",
                error_message=f"Unexpected error: {str(e)}"
            )
    
    # Product and Price Management
    
    async def sync_stripe_products(self) -> Dict[str, int]:
        """Synchronize products and prices from Stripe"""
        try:
            await self._configure_stripe_client()
            
            # Fetch products from Stripe
            products = stripe.Product.list(limit=100, active=True)
            synced_products = 0
            synced_prices = 0
            
            for stripe_product in products.data:
                # Sync product
                product = self.db.query(StripeProduct).filter(
                    StripeProduct.stripe_product_id == stripe_product.id
                ).first()
                
                if not product:
                    product = StripeProduct(
                        stripe_product_id=stripe_product.id,
                        name=stripe_product.name,
                        description=stripe_product.description,
                        product_type="subscription" if stripe_product.type == "service" else "one_time",
                        is_active=stripe_product.active,
                        stripe_metadata=json.dumps(stripe_product.metadata) if stripe_product.metadata else None
                    )
                    self.db.add(product)
                    synced_products += 1
                else:
                    product.name = stripe_product.name
                    product.description = stripe_product.description
                    product.is_active = stripe_product.active
                    product.stripe_metadata = json.dumps(stripe_product.metadata) if stripe_product.metadata else None
                
                product.synced_at = datetime.utcnow()
                
                # Sync prices for this product
                prices = stripe.Price.list(product=stripe_product.id, limit=100, active=True)
                
                for stripe_price in prices.data:
                    price = self.db.query(StripePrice).filter(
                        StripePrice.stripe_price_id == stripe_price.id
                    ).first()
                    
                    if not price:
                        price = StripePrice(
                            stripe_price_id=stripe_price.id,
                            stripe_product_id=stripe_price.product,
                            amount=Decimal(stripe_price.unit_amount) / 100 if stripe_price.unit_amount else 0,
                            currency=stripe_price.currency.upper(),
                            price_type="recurring" if stripe_price.type == "recurring" else "one_time",
                            is_active=stripe_price.active,
                            stripe_metadata=json.dumps(stripe_price.metadata) if stripe_price.metadata else None
                        )
                        
                        if stripe_price.recurring:
                            price.billing_interval = stripe_price.recurring.interval
                            price.billing_interval_count = stripe_price.recurring.interval_count
                        
                        self.db.add(price)
                        synced_prices += 1
                    else:
                        price.amount = Decimal(stripe_price.unit_amount) / 100 if stripe_price.unit_amount else 0
                        price.currency = stripe_price.currency.upper()
                        price.is_active = stripe_price.active
                        price.stripe_metadata = json.dumps(stripe_price.metadata) if stripe_price.metadata else None
                        
                        if stripe_price.recurring:
                            price.billing_interval = stripe_price.recurring.interval
                            price.billing_interval_count = stripe_price.recurring.interval_count
                    
                    price.synced_at = datetime.utcnow()
                
                # Update product default price
                if prices.data:
                    default_price = prices.data[0]  # Use first price as default
                    product.default_price_amount = Decimal(default_price.unit_amount) / 100 if default_price.unit_amount else 0
                    product.default_price_currency = default_price.currency.upper()
                    if default_price.recurring:
                        product.billing_interval = default_price.recurring.interval
            
            self.db.commit()
            
            logger.info(f"Synced {synced_products} products and {synced_prices} prices from Stripe")
            return {
                "products_synced": synced_products,
                "prices_synced": synced_prices
            }
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to sync Stripe products: {e}")
            raise StripeConfigurationError(f"Failed to sync products: {str(e)}")
    
    # Payment Processing
    
    async def create_setup_intent(self, tenant_id: UUID, customer_id: Optional[str] = None) -> StripeSetupIntent:
        """Create a setup intent for saving payment methods"""
        try:
            await self._configure_stripe_client()
            
            setup_intent_params = {
                "usage": "off_session",
                "metadata": {
                    "tenant_id": str(tenant_id)
                }
            }
            
            if customer_id:
                setup_intent_params["customer"] = customer_id
            
            setup_intent = stripe.SetupIntent.create(**setup_intent_params)
            
            return StripeSetupIntent(
                client_secret=setup_intent.client_secret,
                setup_intent_id=setup_intent.id
            )
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating setup intent: {e}")
            raise PaymentProcessingError(f"Failed to create setup intent: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error creating setup intent: {e}")
            raise PaymentProcessingError(f"Unexpected error: {str(e)}")
    
    async def create_payment_intent(
        self, 
        tenant_id: UUID, 
        amount: Decimal, 
        currency: str = "USD",
        customer_id: Optional[str] = None,
        payment_method_id: Optional[str] = None
    ) -> StripePaymentIntent:
        """Create a payment intent for one-time payments"""
        try:
            await self._configure_stripe_client()
            
            payment_intent_params = {
                "amount": int(amount * 100),  # Convert to cents
                "currency": currency.lower(),
                "metadata": {
                    "tenant_id": str(tenant_id)
                }
            }
            
            if customer_id:
                payment_intent_params["customer"] = customer_id
            
            if payment_method_id:
                payment_intent_params["payment_method"] = payment_method_id
                payment_intent_params["confirmation_method"] = "manual"
                payment_intent_params["confirm"] = True
            
            payment_intent = stripe.PaymentIntent.create(**payment_intent_params)
            
            return StripePaymentIntent(
                client_secret=payment_intent.client_secret,
                payment_intent_id=payment_intent.id,
                amount=amount,
                currency=currency
            )
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating payment intent: {e}")
            raise PaymentProcessingError(f"Failed to create payment intent: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error creating payment intent: {e}")
            raise PaymentProcessingError(f"Unexpected error: {str(e)}")
    
    # Subscription Management
    
    async def create_subscription(self, subscription_data: StripeSubscriptionCreate) -> StripeSubscriptionResponse:
        """Create a new subscription"""
        try:
            await self._configure_stripe_client()
            
            # Create or retrieve customer
            customer_id = await self._get_or_create_customer(subscription_data.tenant_id)
            
            subscription_params = {
                "customer": customer_id,
                "items": [{"price": subscription_data.price_id}],
                "metadata": {
                    "tenant_id": str(subscription_data.tenant_id),
                    **(subscription_data.metadata or {})
                }
            }
            
            if subscription_data.payment_method_id:
                subscription_params["default_payment_method"] = subscription_data.payment_method_id
            
            if subscription_data.trial_period_days:
                subscription_params["trial_period_days"] = subscription_data.trial_period_days
            
            subscription = stripe.Subscription.create(**subscription_params)
            
            return StripeSubscriptionResponse(
                subscription_id=subscription.id,
                status=subscription.status,
                current_period_start=datetime.fromtimestamp(subscription.current_period_start),
                current_period_end=datetime.fromtimestamp(subscription.current_period_end),
                trial_end=datetime.fromtimestamp(subscription.trial_end) if subscription.trial_end else None,
                amount=Decimal(subscription.items.data[0].price.unit_amount) / 100,
                currency=subscription.items.data[0].price.currency.upper(),
                client_secret=subscription.latest_invoice.payment_intent.client_secret if subscription.latest_invoice and subscription.latest_invoice.payment_intent else None
            )
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating subscription: {e}")
            raise PaymentProcessingError(f"Failed to create subscription: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error creating subscription: {e}")
            raise PaymentProcessingError(f"Unexpected error: {str(e)}")
    
    async def _get_or_create_customer(self, tenant_id: UUID) -> str:
        """Get or create a Stripe customer for a tenant"""
        # This would typically involve looking up tenant information
        # and creating/retrieving a Stripe customer
        # For now, we'll create a basic implementation
        
        try:
            # Search for existing customer by tenant_id in metadata
            customers = stripe.Customer.list(
                limit=1,
                metadata={"tenant_id": str(tenant_id)}
            )
            
            if customers.data:
                return customers.data[0].id
            
            # Create new customer
            customer = stripe.Customer.create(
                metadata={"tenant_id": str(tenant_id)}
            )
            
            return customer.id
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error managing customer: {e}")
            raise PaymentProcessingError(f"Failed to manage customer: {str(e)}")
    
    async def create_billing_portal_session(self, tenant_id: UUID, return_url: str) -> StripeBillingPortalSession:
        """Create a billing portal session for customer self-service"""
        try:
            await self._configure_stripe_client()
            
            customer_id = await self._get_or_create_customer(tenant_id)
            
            session = stripe.billing_portal.Session.create(
                customer=customer_id,
                return_url=return_url
            )
            
            return StripeBillingPortalSession(
                url=session.url,
                return_url=return_url
            )
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating billing portal session: {e}")
            raise PaymentProcessingError(f"Failed to create billing portal session: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error creating billing portal session: {e}")
            raise PaymentProcessingError(f"Unexpected error: {str(e)}")
    
    # Webhook Processing
    
    async def process_webhook(self, payload: bytes, signature: str) -> Dict[str, Any]:
        """Process Stripe webhook event"""
        try:
            config = await self.get_active_stripe_config()
            if not config or not config.stripe_webhook_secret_encrypted:
                raise StripeConfigurationError("Webhook secret not configured")
            
            webhook_secret = self._decrypt_secret(config.stripe_webhook_secret_encrypted)
            
            # Verify webhook signature
            event = stripe.Webhook.construct_event(
                payload, signature, webhook_secret
            )
            
            # Log webhook event
            webhook_log = StripeWebhookLog(
                stripe_event_id=event["id"],
                event_type=event["type"],
                event_data=json.dumps(event["data"]),
                status="received"
            )
            self.db.add(webhook_log)
            self.db.commit()
            
            # Process event based on type
            result = await self._handle_webhook_event(event, webhook_log)
            
            # Update log status
            webhook_log.status = "processed"
            webhook_log.processed_at = datetime.utcnow()
            self.db.commit()
            
            return result
            
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Webhook signature verification failed: {e}")
            raise PaymentProcessingError("Invalid webhook signature")
        except Exception as e:
            logger.error(f"Webhook processing failed: {e}")
            if 'webhook_log' in locals():
                webhook_log.status = "failed"
                webhook_log.error_message = str(e)
                webhook_log.processing_attempts += 1
                self.db.commit()
            raise PaymentProcessingError(f"Webhook processing failed: {str(e)}")
    
    async def _handle_webhook_event(self, event: Dict[str, Any], webhook_log: StripeWebhookLog) -> Dict[str, Any]:
        """Handle specific webhook event types"""
        event_type = event["type"]
        event_data = event["data"]["object"]
        
        logger.info(f"Processing webhook event: {event_type}")
        
        if event_type == "customer.subscription.created":
            return await self._handle_subscription_created(event_data)
        elif event_type == "customer.subscription.updated":
            return await self._handle_subscription_updated(event_data)
        elif event_type == "customer.subscription.deleted":
            return await self._handle_subscription_deleted(event_data)
        elif event_type == "invoice.payment_succeeded":
            return await self._handle_payment_succeeded(event_data)
        elif event_type == "invoice.payment_failed":
            return await self._handle_payment_failed(event_data)
        else:
            logger.info(f"Unhandled webhook event type: {event_type}")
            return {"status": "ignored", "event_type": event_type}
    
    async def _handle_subscription_created(self, subscription_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle subscription created event"""
        # Implementation would update tenant subscription status
        logger.info(f"Subscription created: {subscription_data['id']}")
        return {"status": "processed", "action": "subscription_created"}
    
    async def _handle_subscription_updated(self, subscription_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle subscription updated event"""
        # Implementation would update tenant subscription status
        logger.info(f"Subscription updated: {subscription_data['id']}")
        return {"status": "processed", "action": "subscription_updated"}
    
    async def _handle_subscription_deleted(self, subscription_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle subscription deleted event"""
        # Implementation would update tenant subscription status
        logger.info(f"Subscription deleted: {subscription_data['id']}")
        return {"status": "processed", "action": "subscription_deleted"}
    
    async def _handle_payment_succeeded(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle successful payment event"""
        # Implementation would update billing records
        logger.info(f"Payment succeeded for invoice: {invoice_data['id']}")
        return {"status": "processed", "action": "payment_succeeded"}
    
    async def _handle_payment_failed(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle failed payment event"""
        # Implementation would handle payment failure (notifications, grace period, etc.)
        logger.info(f"Payment failed for invoice: {invoice_data['id']}")
        return {"status": "processed", "action": "payment_failed"}