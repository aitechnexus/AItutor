"""
Stripe Admin API Endpoints
Super admin endpoints for managing Stripe configuration and payment processing
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from typing import List, Dict, Any
from uuid import UUID

from app.schemas.stripe_config import (
    StripeConfigCreate, StripeConfigUpdate, StripeConfigResponse,
    StripeConnectionTest, StripeProductResponse, StripePriceResponse,
    StripeWebhookLogResponse
)
from app.services.stripe_service import StripeService
from app.api.dependencies import get_current_super_admin_user, get_tenant_context, get_stripe_service
from app.models.user import User
from app.core.exceptions import StripeConfigurationError, PaymentProcessingError

router = APIRouter(prefix="/stripe-admin", tags=["Stripe Administration"])


@router.post("/config", response_model=StripeConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_stripe_config(
    config_data: StripeConfigCreate,
    current_user: User = Depends(get_current_super_admin_user),
    stripe_service: StripeService = Depends(get_stripe_service)
):
    """
    Create Stripe configuration (Super Admin Only)
    
    Creates a new Stripe configuration with API keys and settings.
    Only one configuration can be active at a time.
    """
    try:
        config = await stripe_service.create_stripe_config(config_data, current_user.id)
        
        # Mask sensitive data for response
        response_data = StripeConfigResponse(
            id=config.id,
            stripe_publishable_key=config.stripe_publishable_key,
            environment=config.environment,
            webhook_endpoint_url=config.webhook_endpoint_url,
            webhook_events=config.webhook_events.split(',') if config.webhook_events else [],
            default_currency=config.default_currency,
            payment_methods_enabled=config.payment_methods_enabled.split(',') if config.payment_methods_enabled else [],
            trial_period_days=config.trial_period_days,
            grace_period_days=config.grace_period_days,
            tax_calculation_enabled=config.tax_calculation_enabled,
            tax_inclusive_pricing=config.tax_inclusive_pricing,
            is_active=config.is_active,
            created_at=config.created_at,
            updated_at=config.updated_at,
            created_by=config.created_by,
            stripe_secret_key_masked="sk_****" + config.stripe_secret_key_encrypted[-8:] if len(config.stripe_secret_key_encrypted) > 8 else "sk_****",
            webhook_secret_configured=bool(config.stripe_webhook_secret_encrypted)
        )
        
        return response_data
        
    except StripeConfigurationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create Stripe configuration"
        )


@router.get("/config", response_model=StripeConfigResponse)
async def get_stripe_config(
    current_user: User = Depends(get_current_super_admin_user),
    stripe_service: StripeService = Depends(get_stripe_service)
):
    """
    Get active Stripe configuration (Super Admin Only)
    
    Returns the currently active Stripe configuration with masked sensitive data.
    """
    try:
        config = await stripe_service.get_active_stripe_config()
        
        if not config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active Stripe configuration found"
            )
        
        # Mask sensitive data for response
        response_data = StripeConfigResponse(
            id=config.id,
            stripe_publishable_key=config.stripe_publishable_key,
            environment=config.environment,
            webhook_endpoint_url=config.webhook_endpoint_url,
            webhook_events=config.webhook_events.split(',') if config.webhook_events else [],
            default_currency=config.default_currency,
            payment_methods_enabled=config.payment_methods_enabled.split(',') if config.payment_methods_enabled else [],
            trial_period_days=config.trial_period_days,
            grace_period_days=config.grace_period_days,
            tax_calculation_enabled=config.tax_calculation_enabled,
            tax_inclusive_pricing=config.tax_inclusive_pricing,
            is_active=config.is_active,
            created_at=config.created_at,
            updated_at=config.updated_at,
            created_by=config.created_by,
            stripe_secret_key_masked="sk_****" + config.stripe_secret_key_encrypted[-8:] if len(config.stripe_secret_key_encrypted) > 8 else "sk_****",
            webhook_secret_configured=bool(config.stripe_webhook_secret_encrypted)
        )
        
        return response_data
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve Stripe configuration"
        )


@router.put("/config/{config_id}", response_model=StripeConfigResponse)
async def update_stripe_config(
    config_id: UUID,
    updates: StripeConfigUpdate,
    current_user: User = Depends(get_current_super_admin_user),
    stripe_service: StripeService = Depends(get_stripe_service)
):
    """
    Update Stripe configuration (Super Admin Only)
    
    Updates an existing Stripe configuration. Sensitive fields are encrypted.
    """
    try:
        config = await stripe_service.update_stripe_config(config_id, updates)
        
        # Mask sensitive data for response
        response_data = StripeConfigResponse(
            id=config.id,
            stripe_publishable_key=config.stripe_publishable_key,
            environment=config.environment,
            webhook_endpoint_url=config.webhook_endpoint_url,
            webhook_events=config.webhook_events.split(',') if config.webhook_events else [],
            default_currency=config.default_currency,
            payment_methods_enabled=config.payment_methods_enabled.split(',') if config.payment_methods_enabled else [],
            trial_period_days=config.trial_period_days,
            grace_period_days=config.grace_period_days,
            tax_calculation_enabled=config.tax_calculation_enabled,
            tax_inclusive_pricing=config.tax_inclusive_pricing,
            is_active=config.is_active,
            created_at=config.created_at,
            updated_at=config.updated_at,
            created_by=config.created_by,
            stripe_secret_key_masked="sk_****" + config.stripe_secret_key_encrypted[-8:] if len(config.stripe_secret_key_encrypted) > 8 else "sk_****",
            webhook_secret_configured=bool(config.stripe_webhook_secret_encrypted)
        )
        
        return response_data
        
    except StripeConfigurationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update Stripe configuration"
        )


@router.post("/test-connection", response_model=StripeConnectionTest)
async def test_stripe_connection(
    current_user: User = Depends(get_current_super_admin_user),
    stripe_service: StripeService = Depends(get_stripe_service)
):
    """
    Test Stripe API connection (Super Admin Only)
    
    Tests the connection to Stripe API using the active configuration.
    Returns account information if successful.
    """
    try:
        result = await stripe_service.test_stripe_connection()
        return result
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to test Stripe connection"
        )


@router.post("/sync-products", response_model=Dict[str, int])
async def sync_stripe_products(
    current_user: User = Depends(get_current_super_admin_user),
    stripe_service: StripeService = Depends(get_stripe_service)
):
    """
    Sync products and prices from Stripe (Super Admin Only)
    
    Synchronizes products and prices from Stripe dashboard to local database.
    This should be run after creating or updating products in Stripe.
    """
    try:
        result = await stripe_service.sync_stripe_products()
        return result
        
    except StripeConfigurationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to sync Stripe products"
        )


@router.get("/products", response_model=List[StripeProductResponse])
async def get_stripe_products(
    current_user: User = Depends(get_current_super_admin_user),
    stripe_service: StripeService = Depends(get_stripe_service)
):
    """
    Get synchronized Stripe products (Super Admin Only)
    
    Returns all products that have been synchronized from Stripe.
    """
    try:
        # This would be implemented to query the database for products
        # For now, return empty list as placeholder
        return []
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve Stripe products"
        )


@router.get("/prices", response_model=List[StripePriceResponse])
async def get_stripe_prices(
    product_id: str = None,
    current_user: User = Depends(get_current_super_admin_user),
    stripe_service: StripeService = Depends(get_stripe_service)
):
    """
    Get synchronized Stripe prices (Super Admin Only)
    
    Returns all prices, optionally filtered by product ID.
    """
    try:
        # This would be implemented to query the database for prices
        # For now, return empty list as placeholder
        return []
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve Stripe prices"
        )


@router.get("/webhook-logs", response_model=List[StripeWebhookLogResponse])
async def get_webhook_logs(
    limit: int = 50,
    event_type: str = None,
    status: str = None,
    current_user: User = Depends(get_current_super_admin_user),
    stripe_service: StripeService = Depends(get_stripe_service)
):
    """
    Get Stripe webhook logs (Super Admin Only)
    
    Returns recent webhook events for debugging and monitoring.
    """
    try:
        # This would be implemented to query webhook logs
        # For now, return empty list as placeholder
        return []
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve webhook logs"
        )


@router.post("/webhook", status_code=status.HTTP_200_OK)
async def stripe_webhook(
    request: Request,
    stripe_service: StripeService = Depends(get_stripe_service)
):
    """
    Stripe webhook endpoint
    
    Processes incoming webhook events from Stripe.
    This endpoint should be configured in your Stripe dashboard.
    """
    try:
        payload = await request.body()
        signature = request.headers.get("stripe-signature")
        
        if not signature:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing Stripe signature"
            )
        
        result = await stripe_service.process_webhook(payload, signature)
        return result
        
    except PaymentProcessingError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Webhook processing failed"
        )


@router.get("/dashboard-stats", response_model=Dict[str, Any])
async def get_stripe_dashboard_stats(
    current_user: User = Depends(get_current_super_admin_user),
    stripe_service: StripeService = Depends(get_stripe_service)
):
    """
    Get Stripe dashboard statistics (Super Admin Only)
    
    Returns key metrics and statistics for the Stripe integration.
    """
    try:
        # This would be implemented to gather various statistics
        # For now, return placeholder data
        stats = {
            "total_customers": 0,
            "active_subscriptions": 0,
            "monthly_recurring_revenue": 0,
            "failed_payments_last_30_days": 0,
            "successful_payments_last_30_days": 0,
            "webhook_events_last_24_hours": 0,
            "configuration_status": "active",
            "last_sync": None
        }
        
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve dashboard statistics"
        )