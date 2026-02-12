# Stripe Power Setup Complete ✓

## Configuration Summary

Your Stripe power has been configured successfully! Here's what was set up:

### 1. MCP Configuration
- **Location**: `.kiro/settings/mcp.json`
- **Server**: `mcp-server-stripe@latest`
- **API Key**: Configured with your test key (sk_test_51SB84Q...)
- **Auto-approved tools**: 
  - create_checkout_session
  - create_customer
  - list_customers
  - retrieve_customer
  - create_payment_intent
  - list_payment_intents

### 2. Next Steps

#### Restart MCP Server
The Stripe MCP server needs to connect. You can:
1. Open the Command Palette (Cmd+Shift+P)
2. Search for "MCP Server"
3. Click "Reconnect" on the Stripe server

Or simply restart Kiro to reload all MCP servers.

#### Test the Integration

Once the server is connected, try these commands:

**Create a Customer:**
```
Create a Stripe customer with email "teacher@example.com" and name "Jane Teacher"
```

**Create a Checkout Session:**
```
Create a Stripe checkout session for a $49.99 course payment
```

**List Customers:**
```
List my Stripe customers
```

### 3. Example Use Cases for Your Platform

#### Use Case 1: Subscription Management
When a teacher signs up for a premium plan:
1. Create Stripe customer with their email
2. Create checkout session with subscription mode
3. Handle webhook to activate their subscription
4. Store `stripe_customer_id` in your database

#### Use Case 2: Course Purchases
When a student buys a course:
1. Create checkout session with payment mode
2. Include course details in line_items
3. Handle webhook to grant course access
4. Record transaction in your database

#### Use Case 3: Credit Purchases
For your AI credit system:
1. Create checkout session for credit packages
2. Use metadata to track credit amount
3. Handle webhook to add credits to user account
4. Update usage_metrics table

### 4. Integration with Your Backend

Add Stripe service to your backend:

```python
# backend/app/services/stripe_service.py
from typing import Optional
import stripe
from uuid import UUID

class StripeService:
    def __init__(self, api_key: str):
        stripe.api_key = api_key
    
    async def create_customer(
        self, 
        tenant_id: UUID, 
        user_id: UUID,
        email: str,
        name: str
    ) -> dict:
        """Create Stripe customer with tenant metadata"""
        customer = stripe.Customer.create(
            email=email,
            name=name,
            metadata={
                "tenant_id": str(tenant_id),
                "user_id": str(user_id),
                "platform": "momteach-ai"
            }
        )
        return customer
    
    async def create_checkout_session(
        self,
        tenant_id: UUID,
        amount: int,
        description: str,
        success_url: str,
        cancel_url: str,
        customer_id: Optional[str] = None
    ) -> dict:
        """Create checkout session for one-time payment"""
        session = stripe.checkout.Session.create(
            mode="payment",
            customer=customer_id,
            line_items=[{
                "price_data": {
                    "currency": "usd",
                    "product_data": {
                        "name": description
                    },
                    "unit_amount": amount
                },
                "quantity": 1
            }],
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "tenant_id": str(tenant_id)
            }
        )
        return session
    
    async def create_subscription_session(
        self,
        tenant_id: UUID,
        price_id: str,
        customer_id: str,
        success_url: str,
        cancel_url: str
    ) -> dict:
        """Create checkout session for subscription"""
        session = stripe.checkout.Session.create(
            mode="subscription",
            customer=customer_id,
            line_items=[{
                "price": price_id,
                "quantity": 1
            }],
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "tenant_id": str(tenant_id)
            }
        )
        return session
```

### 5. Webhook Handler

Add webhook endpoint to handle Stripe events:

```python
# backend/app/api/v1/stripe_webhooks.py
from fastapi import APIRouter, Request, HTTPException
import stripe
from app.core.config import settings

router = APIRouter()

@router.post("/webhooks/stripe")
async def stripe_webhook(request: Request):
    """Handle Stripe webhook events"""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    # Handle the event
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        tenant_id = session["metadata"]["tenant_id"]
        
        # Grant access or add credits
        await handle_successful_payment(tenant_id, session)
    
    elif event["type"] == "customer.subscription.created":
        subscription = event["data"]["object"]
        tenant_id = subscription["metadata"]["tenant_id"]
        
        # Activate subscription
        await activate_subscription(tenant_id, subscription)
    
    elif event["type"] == "invoice.payment_failed":
        invoice = event["data"]["object"]
        
        # Handle failed payment
        await handle_failed_payment(invoice)
    
    return {"status": "success"}
```

### 6. Database Schema Updates

Add Stripe fields to your tenants table:

```sql
ALTER TABLE tenants ADD COLUMN stripe_customer_id VARCHAR(255);
ALTER TABLE tenants ADD COLUMN subscription_status VARCHAR(50);
ALTER TABLE tenants ADD COLUMN subscription_id VARCHAR(255);
ALTER TABLE tenants ADD COLUMN plan_tier VARCHAR(50);
```

### 7. Test Cards

Use these test cards in Stripe test mode:

- **Success**: 4242 4242 4242 4242
- **Decline**: 4000 0000 0000 0002
- **Requires Authentication**: 4000 0025 0000 3155
- **Insufficient Funds**: 4000 0000 0000 9995

Any future expiry date and any 3-digit CVC will work.

### 8. Resources

- **Stripe Dashboard**: https://dashboard.stripe.com/test
- **API Keys**: https://dashboard.stripe.com/test/apikeys
- **Webhooks**: https://dashboard.stripe.com/test/webhooks
- **Test Cards**: https://docs.stripe.com/testing
- **Checkout Docs**: https://docs.stripe.com/payments/checkout
- **Subscription Docs**: https://docs.stripe.com/billing/subscriptions/overview

### 9. Production Checklist

Before going live:
- [ ] Switch to live API keys (sk_live_...)
- [ ] Set up webhook endpoint in production
- [ ] Configure webhook secret
- [ ] Test all payment flows
- [ ] Set up proper error handling
- [ ] Implement retry logic for failed webhooks
- [ ] Add logging for all Stripe operations
- [ ] Review Stripe Dashboard settings
- [ ] Enable fraud detection (Radar)
- [ ] Set up email receipts

## Summary

Your Stripe integration is ready! Once you restart the MCP server, you can start accepting payments through Stripe's secure checkout system. The power provides a clean interface to Stripe's APIs while maintaining your platform's multi-tenant architecture and security requirements.
