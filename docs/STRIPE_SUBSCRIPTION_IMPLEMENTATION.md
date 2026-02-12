# Stripe Subscription Implementation Guide
## MomTeach AI Platform - Complete Webhook & Entitlement Flow

## Overview

This document provides the complete implementation for Stripe subscription lifecycle management, including webhook handling, entitlement enforcement, and usage-based billing.

---

## 1. Webhook Event Handling

### Idempotency Table Schema

```sql
CREATE TABLE momteach_platform.production.stripe_webhook_events (
    event_id STRING PRIMARY KEY,
    event_type STRING NOT NULL,
    tenant_id STRING,
    processed_at TIMESTAMP NOT NULL,
    payload STRING,
    processing_status STRING, -- success, failed, duplicate
    error_message STRING
) USING DELTA
PARTITIONED BY (DATE(processed_at));
```

### Webhook Endpoint Implementation

```python
from fastapi import APIRouter, Request, HTTPException
import stripe
import hmac
import hashlib

router = APIRouter(prefix="/webhooks/stripe", tags=["Stripe Webhooks"])

@router.post("/")
async def stripe_webhook(request: Request):
    """
    Handle Stripe webhook events with idempotency and proper error handling
    """
    payload = await request.body()
    sig_header = request.headers.get('stripe-signature')
    
    if not sig_header:
        raise HTTPException(status_code=400, detail="Missing signature")
    
    try:
        # Verify webhook signature
        event = stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    # Check idempotency
    existing = await check_event_processed(event['id'])
    if existing:
        return {"status": "duplicate", "event_id": event['id']}
    
    # Record event
    await record_webhook_event(event)
    
    # Route to appropriate handler
    try:
        result = await route_webhook_event(event)
        await mark_event_success(event['id'])
        return result
    except Exception as e:
        await mark_event_failed(event['id'], str(e))
        raise
```

