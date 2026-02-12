# AI Interactive Tutor - Entitlements Model

## Overview

The entitlements model defines what features and quotas are available to each tenant based on their Stripe subscription tier. This document specifies how Stripe subscriptions sync to tenant entitlements and how quotas are enforced.

## Subscription Tiers

### Free Tier
**Stripe Price ID**: `price_free_tier`
**Monthly Cost**: $0

```yaml
entitlements:
  # Avatar Limits
  max_avatars_per_user: 1
  max_photos_per_avatar: 3
  max_voices_per_avatar: 1
  
  # Session Limits
  max_sessions_per_month: 10
  max_session_duration_minutes: 30
  video_minutes_quota: 30  # Total video generation per month
  
  # Feature Access
  screen_sharing: false
  custom_content: false
  session_summaries: false
  homework_packs: false
  priority_support: false
  
  # Tool Quotas
  credits_per_month: 50
  max_practice_problems_per_session: 5
  max_quizzes_per_month: 10
  
  # Storage
  storage_gb: 1
  max_file_size_mb: 10
```

---

### Basic Tier
**Stripe Price ID**: `price_basic_monthly` / `price_basic_annual`
**Monthly Cost**: $29/month or $290/year (save 17%)

```yaml
entitlements:
  # Avatar Limits
  max_avatars_per_user: 3
  max_photos_per_avatar: 5
  max_voices_per_avatar: 2
  
  # Session Limits
  max_sessions_per_month: 50
  max_session_duration_minutes: 60
  video_minutes_quota: 100
  
  # Feature Access
  screen_sharing: true
  custom_content: false
  session_summaries: true
  homework_packs: true
  priority_support: false
  
  # Tool Quotas
  credits_per_month: 200
  max_practice_problems_per_session: 10
  max_quizzes_per_month: 50
  
  # Storage
  storage_gb: 10
  max_file_size_mb: 50
```

---

### Premium Tier
**Stripe Price ID**: `price_premium_monthly` / `price_premium_annual`
**Monthly Cost**: $99/month or $990/year (save 17%)

```yaml
entitlements:
  # Avatar Limits
  max_avatars_per_user: 10
  max_photos_per_avatar: 10
  max_voices_per_avatar: 5
  
  # Session Limits
  max_sessions_per_month: unlimited
  max_session_duration_minutes: 120
  video_minutes_quota: 500
  
  # Feature Access
  screen_sharing: true
  custom_content: true
  session_summaries: true
  homework_packs: true
  priority_support: true
  
  # Tool Quotas
  credits_per_month: 1000
  max_practice_problems_per_session: 20
  max_quizzes_per_month: unlimited
  
  # Storage
  storage_gb: 100
  max_file_size_mb: 200
```

---

### Enterprise Tier
**Stripe Price ID**: Custom (contact sales)
**Monthly Cost**: Custom pricing

```yaml
entitlements:
  # Avatar Limits
  max_avatars_per_user: unlimited
  max_photos_per_avatar: unlimited
  max_voices_per_avatar: unlimited
  
  # Session Limits
  max_sessions_per_month: unlimited
  max_session_duration_minutes: unlimited
  video_minutes_quota: unlimited
  
  # Feature Access
  screen_sharing: true
  custom_content: true
  session_summaries: true
  homework_packs: true
  priority_support: true
  dedicated_support: true
  sso: true
  custom_branding: true
  
  # Tool Quotas
  credits_per_month: unlimited
  max_practice_problems_per_session: unlimited
  max_quizzes_per_month: unlimited
  
  # Storage
  storage_gb: unlimited
  max_file_size_mb: 1000
  
  # Enterprise Features
  custom_integrations: true
  api_access: true
  white_label: true
  sla_guarantee: 99.9%
```

---

## Stripe Subscription Sync

### Webhook Events

**Subscription Created**
```python
@app.post("/webhooks/stripe")
async def handle_stripe_webhook(request: Request):
    event = stripe.Webhook.construct_event(
        payload=await request.body(),
        sig_header=request.headers.get("stripe-signature"),
        secret=STRIPE_WEBHOOK_SECRET
    )
    
    if event.type == "customer.subscription.created":
        subscription = event.data.object
        await sync_subscription_to_entitlements(subscription)
```

**Subscription Updated**
```python
if event.type == "customer.subscription.updated":
    subscription = event.data.object
    
    # Check if plan changed
    if subscription.items.data[0].price.id != old_price_id:
        await update_entitlements(subscription)
        await notify_tenant_of_plan_change(subscription)
```

**Subscription Deleted/Cancelled**
```python
if event.type == "customer.subscription.deleted":
    subscription = event.data.object
    
    # Downgrade to free tier
    await downgrade_to_free_tier(subscription.metadata.tenant_id)
    await notify_tenant_of_cancellation(subscription.metadata.tenant_id)
```

---

### Sync Logic

```python
async def sync_subscription_to_entitlements(subscription: stripe.Subscription):
    """Sync Stripe subscription to tenant entitlements"""
    
    # 1. Extract tenant_id from subscription metadata
    tenant_id = UUID(subscription.metadata.get("tenant_id"))
    if not tenant_id:
        raise ValueError("Subscription missing tenant_id metadata")
    
    # 2. Determine tier from price_id
    price_id = subscription.items.data[0].price.id
    tier = get_tier_from_price_id(price_id)
    
    # 3. Load entitlements template for tier
    entitlements_template = load_entitlements_template(tier)
    
    # 4. Upsert entitlements in database
    await db.execute("""
        INSERT INTO entitlements (
            tenant_id,
            tier,
            max_avatars_per_user,
            max_photos_per_avatar,
            max_voices_per_avatar,
            max_sessions_per_month,
            max_session_duration_minutes,
            video_minutes_quota,
            screen_sharing,
            custom_content,
            session_summaries,
            homework_packs,
            priority_support,
            credits_per_month,
            max_practice_problems_per_session,
            max_quizzes_per_month,
            storage_gb,
            max_file_size_mb,
            stripe_subscription_id,
            stripe_customer_id,
            updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, current_timestamp())
        ON CONFLICT (tenant_id) DO UPDATE SET
            tier = EXCLUDED.tier,
            max_avatars_per_user = EXCLUDED.max_avatars_per_user,
            -- ... all other fields
            updated_at = current_timestamp()
    """, [
        str(tenant_id),
        tier,
        entitlements_template["max_avatars_per_user"],
        # ... all other values
    ])
    
    # 5. Reset monthly quotas if new billing period
    if is_new_billing_period(subscription):
        await reset_monthly_quotas(tenant_id)
    
    # 6. Audit log
    await audit_log({
        "event": "entitlements_synced",
        "tenant_id": str(tenant_id),
        "tier": tier,
        "subscription_id": subscription.id
    })
```

---

## Quota Enforcement

### Atomic Quota Reservation

```python
class QuotaService:
    async def reserve_quota(
        self,
        tenant_id: UUID,
        resource_type: str,
        amount: int
    ) -> Optional[UUID]:
        """Atomically reserve quota (race-safe)"""
        
        async with self.db.transaction():
            # 1. Get current usage for this billing period
            usage = await self.db.query("""
                SELECT SUM(units) as used
                FROM usage_ledger
                WHERE tenant_id = ?
                AND feature = ?
                AND recorded_at >= date_trunc('month', current_date())
                FOR UPDATE  -- Lock row to prevent race conditions
            """, [str(tenant_id), resource_type])
            
            # 2. Get entitlement limit
            entitlement = await self.db.query("""
                SELECT {resource_type} as limit
                FROM entitlements
                WHERE tenant_id = ?
                FOR UPDATE  -- Lock row
            """, [str(tenant_id)])
            
            # 3. Check if reservation possible
            current_used = usage["used"] or 0
            limit = entitlement["limit"]
            
            if limit == -1:  # Unlimited
                pass
            elif current_used + amount > limit:
                return None  # Quota exceeded
            
            # 4. Reserve by inserting pending record
            reservation_id = uuid4()
            await self.db.execute("""
                INSERT INTO usage_ledger (
                    id, tenant_id, user_id, feature, units, status, recorded_at
                ) VALUES (?, ?, ?, ?, ?, 'reserved', current_timestamp())
            """, [str(reservation_id), str(tenant_id), None, resource_type, amount])
            
            return reservation_id
    
    async def commit_reservation(self, reservation_id: UUID):
        """Commit reserved quota after successful operation"""
        await self.db.execute("""
            UPDATE usage_ledger
            SET status = 'committed'
            WHERE id = ? AND status = 'reserved'
        """, [str(reservation_id)])
    
    async def release_reservation(self, reservation_id: UUID):
        """Release reserved quota after failed operation"""
        await self.db.execute("""
            DELETE FROM usage_ledger
            WHERE id = ? AND status = 'reserved'
        """, [str(reservation_id)])
```

---

### Tool-Level Quota Checks

```python
class MCPToolExecutor:
    async def execute_tool(
        self,
        context: TenantContext,
        tool_name: str,
        params: dict
    ):
        """Execute MCP tool with quota enforcement"""
        
        # 1. Get tool quota cost
        tool_cost = self.get_tool_cost(tool_name)
        
        # 2. Reserve quota if tool has cost
        reservation_id = None
        if tool_cost.credits > 0:
            reservation_id = await self.quota_service.reserve_quota(
                tenant_id=context.tenant_id,
                resource_type="credits",
                amount=tool_cost.credits
            )
            
            if not reservation_id:
                raise QuotaExceededError(
                    f"Insufficient credits. Required: {tool_cost.credits}"
                )
        
        try:
            # 3. Execute tool
            result = await self.tools[tool_name].execute(context, params)
            
            # 4. Commit reservation on success
            if reservation_id:
                await self.quota_service.commit_reservation(reservation_id)
            
            return result
            
        except Exception as e:
            # 5. Release reservation on failure
            if reservation_id:
                await self.quota_service.release_reservation(reservation_id)
            raise
```

---

### Feature-Level Access Checks

```python
class TenantGuard:
    async def check_feature_access(
        self,
        tenant_id: UUID,
        feature: str
    ) -> bool:
        """Check if tenant has access to feature"""
        
        entitlements = await self.get_entitlements(tenant_id)
        
        feature_map = {
            "screen_sharing": entitlements.screen_sharing,
            "custom_content": entitlements.custom_content,
            "session_summaries": entitlements.session_summaries,
            "homework_packs": entitlements.homework_packs,
            "priority_support": entitlements.priority_support
        }
        
        has_access = feature_map.get(feature, False)
        
        if not has_access:
            await self.audit_log({
                "event": "feature_access_denied",
                "tenant_id": str(tenant_id),
                "feature": feature
            })
        
        return has_access
```

---

## Usage Tracking

### Usage Ledger Schema

```sql
CREATE TABLE usage_ledger (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    user_id UUID,
    session_id UUID,
    feature VARCHAR(100) NOT NULL,  -- 'credits', 'video_minutes', 'storage_gb'
    units INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL,  -- 'reserved', 'committed', 'refunded'
    metadata JSONB,
    recorded_at TIMESTAMP NOT NULL DEFAULT current_timestamp(),
    
    INDEX idx_tenant_feature_date (tenant_id, feature, recorded_at),
    INDEX idx_status (status)
);
```

### Recording Usage

```python
async def record_usage(
    tenant_id: UUID,
    user_id: UUID,
    session_id: UUID,
    feature: str,
    units: int,
    metadata: dict = None
):
    """Record usage in ledger"""
    
    await db.execute("""
        INSERT INTO usage_ledger (
            id, tenant_id, user_id, session_id, feature, units, status, metadata, recorded_at
        ) VALUES (?, ?, ?, ?, ?, ?, 'committed', ?, current_timestamp())
    """, [
        str(uuid4()),
        str(tenant_id),
        str(user_id),
        str(session_id),
        feature,
        units,
        json.dumps(metadata) if metadata else None
    ])
```

---

## Quota Reset

### Monthly Reset

```python
async def reset_monthly_quotas():
    """Reset monthly quotas for all tenants (runs on 1st of month)"""
    
    # This is a no-op because we use date-based queries
    # Usage is calculated as: SUM(units) WHERE recorded_at >= start_of_month
    # Old usage records are kept for billing/analytics
    
    # Just audit log the reset event
    await audit_log({
        "event": "monthly_quota_reset",
        "timestamp": datetime.utcnow()
    })
```

### Quota Rollover (Premium Feature)

```python
async def apply_quota_rollover(tenant_id: UUID):
    """Allow unused quota to roll over to next month (premium only)"""
    
    entitlements = await get_entitlements(tenant_id)
    if entitlements.tier not in ["premium", "enterprise"]:
        return
    
    # Calculate unused credits from last month
    last_month_start = datetime.utcnow().replace(day=1) - timedelta(days=1)
    last_month_start = last_month_start.replace(day=1)
    last_month_end = datetime.utcnow().replace(day=1) - timedelta(seconds=1)
    
    used_last_month = await db.query("""
        SELECT SUM(units) as used
        FROM usage_ledger
        WHERE tenant_id = ?
        AND feature = 'credits'
        AND recorded_at BETWEEN ? AND ?
        AND status = 'committed'
    """, [str(tenant_id), last_month_start, last_month_end])
    
    unused = entitlements.credits_per_month - (used_last_month["used"] or 0)
    
    if unused > 0:
        # Add rollover credits (max 50% of monthly quota)
        rollover_amount = min(unused, entitlements.credits_per_month * 0.5)
        
        await db.execute("""
            INSERT INTO usage_ledger (
                id, tenant_id, feature, units, status, metadata, recorded_at
            ) VALUES (?, ?, 'credits', ?, 'committed', ?, current_timestamp())
        """, [
            str(uuid4()),
            str(tenant_id),
            -rollover_amount,  # Negative units = credit
            json.dumps({"type": "rollover", "from_month": last_month_start.isoformat()})
        ])
```

---

## Upgrade/Downgrade Flows

### Upgrade (Immediate Effect)

```python
async def handle_subscription_upgrade(
    tenant_id: UUID,
    new_tier: str
):
    """Handle subscription upgrade"""
    
    # 1. Update entitlements immediately
    await sync_subscription_to_entitlements(subscription)
    
    # 2. Pro-rate credits for current month
    days_remaining = get_days_remaining_in_month()
    days_in_month = get_days_in_month()
    prorate_factor = days_remaining / days_in_month
    
    new_entitlements = load_entitlements_template(new_tier)
    old_entitlements = await get_entitlements(tenant_id)
    
    credit_difference = new_entitlements["credits_per_month"] - old_entitlements.credits_per_month
    prorated_credits = int(credit_difference * prorate_factor)
    
    # 3. Add prorated credits
    await record_usage(
        tenant_id=tenant_id,
        user_id=None,
        session_id=None,
        feature="credits",
        units=-prorated_credits,  # Negative = credit
        metadata={"type": "upgrade_proration", "tier": new_tier}
    )
    
    # 4. Notify tenant
    await notify_tenant({
        "type": "subscription_upgraded",
        "tenant_id": str(tenant_id),
        "new_tier": new_tier,
        "bonus_credits": prorated_credits
    })
```

### Downgrade (End of Billing Period)

```python
async def handle_subscription_downgrade(
    tenant_id: UUID,
    new_tier: str,
    effective_date: datetime
):
    """Handle subscription downgrade (effective at end of billing period)"""
    
    # 1. Schedule downgrade for end of billing period
    await db.execute("""
        INSERT INTO scheduled_entitlement_changes (
            tenant_id, new_tier, effective_date, created_at
        ) VALUES (?, ?, ?, current_timestamp())
    """, [str(tenant_id), new_tier, effective_date])
    
    # 2. Notify tenant of pending downgrade
    await notify_tenant({
        "type": "subscription_downgrade_scheduled",
        "tenant_id": str(tenant_id),
        "new_tier": new_tier,
        "effective_date": effective_date.isoformat(),
        "message": f"Your plan will change to {new_tier} on {effective_date.strftime('%B %d, %Y')}"
    })
    
    # 3. Apply downgrade on effective date (cron job)
    # This runs daily and checks for scheduled changes
```

---

## Entitlements API

### Get Current Entitlements

```python
@app.get("/api/v1/tenants/{tenant_id}/entitlements")
async def get_entitlements(
    tenant_id: UUID,
    current_user: User = Depends(get_current_user)
):
    """Get current entitlements for tenant"""
    
    # Verify user belongs to tenant
    if current_user.tenant_id != tenant_id:
        raise PermissionDenied()
    
    entitlements = await db.query("""
        SELECT * FROM entitlements WHERE tenant_id = ?
    """, [str(tenant_id)])
    
    # Calculate current usage
    usage = await get_current_usage(tenant_id)
    
    return {
        "entitlements": entitlements,
        "usage": usage,
        "remaining": calculate_remaining(entitlements, usage)
    }
```

### Get Usage Summary

```python
@app.get("/api/v1/tenants/{tenant_id}/usage")
async def get_usage_summary(
    tenant_id: UUID,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(get_current_user)
):
    """Get usage summary for tenant"""
    
    if not start_date:
        start_date = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)
    if not end_date:
        end_date = datetime.utcnow()
    
    usage = await db.query("""
        SELECT
            feature,
            SUM(units) as total_units,
            COUNT(*) as transaction_count
        FROM usage_ledger
        WHERE tenant_id = ?
        AND recorded_at BETWEEN ? AND ?
        AND status = 'committed'
        GROUP BY feature
    """, [str(tenant_id), start_date, end_date])
    
    return {
        "tenant_id": str(tenant_id),
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat()
        },
        "usage": usage
    }
```

---

## Testing

### Unit Tests

```python
@pytest.mark.asyncio
async def test_quota_reservation_atomic():
    """Test that quota reservation is atomic"""
    tenant_id = UUID("test-tenant")
    
    # Reserve quota
    reservation_id = await quota_service.reserve_quota(
        tenant_id, "credits", 50
    )
    assert reservation_id is not None
    
    # Verify usage recorded
    usage = await get_current_usage(tenant_id, "credits")
    assert usage == 50
    
    # Release reservation
    await quota_service.release_reservation(reservation_id)
    
    # Verify usage released
    usage = await get_current_usage(tenant_id, "credits")
    assert usage == 0

@pytest.mark.asyncio
async def test_quota_exceeded():
    """Test that quota exceeded is detected"""
    tenant_id = UUID("test-tenant")
    
    # Set entitlement to 100 credits
    await set_entitlement(tenant_id, "credits_per_month", 100)
    
    # Use 90 credits
    await record_usage(tenant_id, None, None, "credits", 90)
    
    # Try to reserve 20 credits (should fail)
    reservation_id = await quota_service.reserve_quota(
        tenant_id, "credits", 20
    )
    assert reservation_id is None
```

### Integration Tests

```python
@pytest.mark.asyncio
async def test_stripe_subscription_sync():
    """Test Stripe subscription syncs to entitlements"""
    
    # Create Stripe subscription
    subscription = stripe.Subscription.create(
        customer="cus_test",
        items=[{"price": "price_basic_monthly"}],
        metadata={"tenant_id": str(test_tenant_id)}
    )
    
    # Trigger webhook
    await handle_stripe_webhook(subscription_created_event)
    
    # Verify entitlements updated
    entitlements = await get_entitlements(test_tenant_id)
    assert entitlements.tier == "basic"
    assert entitlements.credits_per_month == 200
```

---

## Monitoring

### Metrics

```yaml
quota_usage:
  metric: tenant_quota_usage_ratio
  labels: [tenant_id, feature]
  type: gauge
  description: Current usage as ratio of limit (0.0-1.0)

quota_exceeded_events:
  metric: tenant_quota_exceeded_total
  labels: [tenant_id, feature]
  type: counter
  description: Number of times quota was exceeded

entitlement_sync_duration:
  metric: entitlement_sync_duration_seconds
  labels: [tier]
  type: histogram
  description: Time to sync Stripe subscription to entitlements
```

### Alerts

```yaml
high_quota_usage:
  condition: tenant_quota_usage_ratio > 0.9
  severity: warning
  message: "Tenant approaching quota limit"
  action: Send upgrade prompt to tenant

quota_sync_failure:
  condition: rate(entitlement_sync_errors_total) > 0
  severity: critical
  message: "Stripe subscription sync failing"
  action: Page on-call engineer
```

---

## Future Enhancements

1. **Usage-Based Pricing**: Charge per-credit instead of fixed tiers
2. **Add-On Packs**: Purchase additional credits/storage
3. **Team Plans**: Shared quotas across multiple users
4. **Quota Alerts**: Notify tenants at 80%, 90%, 100% usage
5. **Quota Forecasting**: Predict when tenant will hit limits
6. **Custom Entitlements**: Per-tenant overrides for enterprise
