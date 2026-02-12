# MomTeach AI Platform - Production Architecture Blueprint
## Option A: Shared Bucket + Tenant Prefixes + ABAC + KMS + GDPR Compliance

**Cloud Target**: AWS (S3/KMS) + Databricks Unity Catalog  
**Compliance**: GDPR-ready with encryption, access control, logging, retention, DSAR support  
**Billing**: Stripe subscription lifecycle with usage-based metering

---

## Table of Contents

1. [Core Components](#1-core-components)
2. [Subscription Lifecycle (Stripe → Entitlements)](#2-subscription-lifecycle)
3. [Media Isolation (ABAC + KMS)](#3-media-isolation)
4. [Superadmin Access (Break-Glass)](#4-superadmin-access)
5. [GDPR Compliance](#5-gdpr-compliance)
6. [Infrastructure Blueprints](#6-infrastructure-blueprints)
7. [Implementation Roadmap](#7-implementation-roadmap)

---

## 1. Core Components

### A. Identity & Authorization (App Layer)

**JWT Token Structure**:
```json
{
  "tenant_id": "uuid",
  "user_id": "uuid",
  "role": "user|tenant_admin|superadmin",
  "session_tags": {
    "TenantId": "uuid"
  }
}
```

**Security Rules**:
- Every request MUST carry tenant context
- Fail closed if tenant context missing
- Session tags propagate to AWS STS for ABAC enforcement


### B. Metadata (Data Layer - Databricks Delta)

**Core Tables**:

```sql
-- Tenants table with subscription status
CREATE TABLE momteach_platform.production.tenants (
    id STRING PRIMARY KEY,
    name STRING NOT NULL,
    domain STRING UNIQUE NOT NULL,
    status STRING NOT NULL, -- pending_payment, active, suspended, cancelled
    stripe_customer_id STRING,
    stripe_subscription_id STRING,
    subscription_plan STRING,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
) USING DELTA
PARTITIONED BY (status);

-- Users table with tenant isolation
CREATE TABLE momteach_platform.production.users (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    email STRING NOT NULL,
    role STRING NOT NULL,
    is_active BOOLEAN,
    created_at TIMESTAMP
) USING DELTA
PARTITIONED BY (tenant_id);

-- Avatars registry
CREATE TABLE momteach_platform.production.avatars (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    name STRING,
    is_active BOOLEAN,
    created_at TIMESTAMP
) USING DELTA
PARTITIONED BY (tenant_id);

-- Assets registry (photos, voices, videos)
CREATE TABLE momteach_platform.production.assets (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    avatar_id STRING NOT NULL,
    asset_type STRING NOT NULL, -- photo, voice, video
    s3_key STRING NOT NULL,
    s3_bucket STRING NOT NULL,
    file_size_bytes BIGINT,
    created_at TIMESTAMP
) USING DELTA
PARTITIONED BY (tenant_id, asset_type);

-- Entitlements (subscription limits)
CREATE TABLE momteach_platform.production.entitlements (
    tenant_id STRING PRIMARY KEY,
    max_avatars_per_user INT,
    max_photos_per_avatar INT,
    max_voices_per_avatar INT,
    monthly_generation_credits INT,
    max_concurrent_tutoring_sessions INT,
    max_storage_gb INT,
    updated_at TIMESTAMP
) USING DELTA;

-- Usage ledger (append-only for billing)
CREATE TABLE momteach_platform.production.usage_ledger (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    feature STRING NOT NULL, -- avatar_generation, tutoring_minutes, storage_gb
    units DOUBLE NOT NULL,
    request_id STRING,
    cost_basis DECIMAL(10,4),
    recorded_at TIMESTAMP NOT NULL
) USING DELTA
PARTITIONED BY (tenant_id, DATE(recorded_at));

-- Audit logs (GDPR compliance)
CREATE TABLE momteach_platform.production.audit_logs (
    id STRING PRIMARY KEY,
    tenant_id STRING,
    user_id STRING,
    action STRING NOT NULL,
    resource_type STRING,
    resource_id STRING,
    ip_address STRING,
    user_agent STRING,
    success BOOLEAN,
    error_message STRING,
    recorded_at TIMESTAMP NOT NULL
) USING DELTA
PARTITIONED BY (tenant_id, DATE(recorded_at));
```

**Unity Catalog Row-Level Security (RLS)**:

```sql
-- Create row filter function for tenant isolation
CREATE OR REPLACE FUNCTION tenant_filter(tenant_id STRING)
RETURNS BOOLEAN
RETURN current_user() = 'superadmin' OR 
       session_user_tenant_id() = tenant_id;

-- Apply to all tenant-scoped tables
ALTER TABLE momteach_platform.production.users 
SET ROW FILTER tenant_filter(tenant_id);

ALTER TABLE momteach_platform.production.avatars 
SET ROW FILTER tenant_filter(tenant_id);

ALTER TABLE momteach_platform.production.assets 
SET ROW FILTER tenant_filter(tenant_id);
```


### C. Media Storage (S3 + KMS)

**S3 Bucket Structure**:
```
momteach-platform-media/
├── tenants/{tenant_id}/
│   ├── users/{user_id}/
│   │   ├── avatars/{avatar_id}/
│   │   │   ├── photos/{photo_id}.jpg
│   │   │   ├── voices/{voice_id}.mp3
│   │   │   └── metadata.json
│   │   └── profile/
│   │       └── avatar.jpg
│   └── generated/{job_id}/
│       ├── video.mp4
│       ├── thumbnail.jpg
│       └── metadata.json
└── temp-uploads/{upload_id}/
    └── {filename}
```

**Encryption**:
- SSE-KMS with customer-managed key
- Key rotation enabled (automatic annual rotation)
- Separate keys for production/staging environments

**Lifecycle Policies**:
```json
{
  "Rules": [
    {
      "Id": "ExpireTempUploads",
      "Status": "Enabled",
      "Prefix": "temp-uploads/",
      "Expiration": {
        "Days": 1
      }
    },
    {
      "Id": "TransitionOldGeneratedVideos",
      "Status": "Enabled",
      "Prefix": "tenants/",
      "Transitions": [
        {
          "Days": 90,
          "StorageClass": "INTELLIGENT_TIERING"
        }
      ]
    }
  ]
}
```


---

## 2. Subscription Lifecycle (Stripe → Entitlements)

### Step 0: Define Pricing Model in Stripe

**Base Plans**:
```
Starter Plan ($29/month):
- 5 avatars per user
- 10 photos per avatar
- 5 voices per avatar
- 100 generation credits/month
- 2 concurrent tutoring sessions
- 10 GB storage

Professional Plan ($99/month):
- 20 avatars per user
- 50 photos per avatar
- 20 voices per avatar
- 500 generation credits/month
- 10 concurrent tutoring sessions
- 100 GB storage

Enterprise Plan (Custom):
- Unlimited avatars
- Unlimited photos/voices
- Custom generation credits
- Unlimited tutoring sessions
- Custom storage
```

**Add-ons** (metered billing):
- Extra generation credits: $0.10 per credit
- Extra storage: $0.50 per GB/month
- Extra tutoring minutes: $0.20 per minute


### Step 1: Tenant Sign-Up (Pending State)

```python
async def create_pending_tenant(tenant_data: TenantCreate):
    """Create tenant in pending_payment state"""
    
    # Create tenant in Databricks
    tenant = await databricks_service.execute_query("""
        INSERT INTO momteach_platform.production.tenants
        (id, name, domain, status, created_at)
        VALUES (?, ?, ?, 'pending_payment', current_timestamp())
    """, [str(uuid4()), tenant_data.name, tenant_data.domain])
    
    # Create admin user
    admin_user = await databricks_service.execute_query("""
        INSERT INTO momteach_platform.production.users
        (id, tenant_id, email, role, is_active, created_at)
        VALUES (?, ?, ?, 'tenant_admin', false, current_timestamp())
    """, [str(uuid4()), tenant.id, tenant_data.admin_email])
    
    # No media access yet (enforced by IAM policy)
    return tenant, admin_user
```

### Step 2: Stripe Checkout Session

```python
async def create_checkout_session(tenant_id: UUID, plan: str):
    """Create Stripe checkout session"""
    
    # Create or retrieve Stripe customer
    customer = stripe.Customer.create(
        metadata={"tenant_id": str(tenant_id)}
    )
    
    # Create checkout session
    session = stripe.checkout.Session.create(
        customer=customer.id,
        mode='subscription',
        line_items=[{
            'price': PLAN_PRICE_IDS[plan],
            'quantity': 1
        }],
        success_url=f"{FRONTEND_URL}/onboarding/success?session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{FRONTEND_URL}/onboarding/cancelled",
        metadata={"tenant_id": str(tenant_id)}
    )
    
    # Store references in Databricks
    await databricks_service.execute_query("""
        UPDATE momteach_platform.production.tenants
        SET stripe_customer_id = ?,
            stripe_checkout_session_id = ?
        WHERE id = ?
    """, [customer.id, session.id, str(tenant_id)])
    
    return session.url
```

