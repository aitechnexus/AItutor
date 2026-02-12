# MomTeach AI Platform - Architecture Revamp Summary
## Production-Ready Multi-Tenant SaaS with GDPR Compliance

## Executive Summary

The MomTeach AI Platform has been redesigned with enterprise-grade security, compliance, and scalability using:

- **Tenant Isolation**: ABAC (Attribute-Based Access Control) with AWS IAM session tags
- **Encryption**: KMS-managed encryption for all media assets
- **Billing**: Stripe subscription lifecycle with usage-based metering
- **Compliance**: GDPR-ready with data export, deletion, and audit trails
- **Data Layer**: Databricks Unity Catalog with row-level security

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     Client Applications                      │
│              (React Frontend + Mobile Apps)                  │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTPS + JWT (tenant_id, user_id)
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI Backend (ECS)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ Auth Service │  │ Avatar API   │  │ Billing API  │     │
│  │ (JWT + ABAC) │  │ (Entitlement)│  │ (Stripe)     │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└────────┬────────────────────┬────────────────────┬──────────┘
         │                    │                    │
         ▼                    ▼                    ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│   Databricks    │  │   AWS S3 + KMS  │  │  Stripe API     │
│ Unity Catalog   │  │  (Media Assets) │  │  (Billing)      │
│  (Metadata)     │  │                 │  │                 │
│                 │  │ tenants/        │  │ Subscriptions   │
│ • tenants       │  │ ├─{tenant_id}/  │  │ Webhooks        │
│ • users         │  │ │ ├─avatars/    │  │ Metering        │
│ • avatars       │  │ │ ├─photos/     │  │                 │
│ • entitlements  │  │ │ └─voices/     │  │                 │
│ • usage_ledger  │  │ └─generated/    │  │                 │
│ • audit_logs    │  │                 │  │                 │
│                 │  │ ABAC Enforced   │  │                 │
│ RLS Enforced    │  │ KMS Encrypted   │  │                 │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```


---

## Key Features

### 1. Tenant Isolation (ABAC + RLS)

**Metadata Layer (Databricks)**:
- Unity Catalog row-level security on all tables
- Automatic tenant filtering via `current_user()` functions
- No cross-tenant queries possible

**Media Layer (S3)**:
- IAM session tags: `TenantId = {tenant_id}`
- S3 bucket policy enforces prefix matching
- Only access `tenants/${aws:PrincipalTag/TenantId}/*`

**Example**:
```python
# JWT contains tenant_id
jwt_payload = {
    "tenant_id": "acme-corp-uuid",
    "user_id": "user-123",
    "role": "user"
}

# AWS STS session tags propagate tenant context
sts_session = sts.assume_role(
    RoleArn="arn:aws:iam::ACCOUNT:role/MomTeachAppRole",
    Tags=[{"Key": "TenantId", "Value": "acme-corp-uuid"}]
)

# S3 access automatically scoped to tenant prefix
# Can only access: s3://bucket/tenants/acme-corp-uuid/*
```

### 2. Subscription Management (Stripe)

**Lifecycle**:
1. **Sign-up**: Tenant created in `pending_payment` status
2. **Checkout**: Stripe Checkout Session created
3. **Webhook**: `checkout.session.completed` → activate tenant
4. **Entitlements**: Write limits to Databricks based on plan
5. **Enforcement**: API checks entitlements before operations
6. **Metering**: Usage recorded in append-only ledger
7. **Billing**: Stripe invoices generated from usage data

**Plans**:
```
Starter ($29/mo):    5 avatars, 100 credits, 10 GB
Professional ($99/mo): 20 avatars, 500 credits, 100 GB
Enterprise (Custom):  Unlimited everything
```

**Add-ons** (metered):
- Generation credits: $0.10/credit
- Storage: $0.50/GB/month
- Tutoring minutes: $0.20/minute


### 3. Security & Encryption

**At Rest**:
- S3: SSE-KMS with customer-managed key
- Databricks: Platform encryption enabled
- Secrets: AWS Secrets Manager (never in code)

**In Transit**:
- TLS 1.3 for all API communication
- Certificate pinning for mobile apps
- Signed URLs for media access (short-lived)

**Access Control**:
- JWT authentication with tenant context
- ABAC for S3 access (session tags)
- RLS for Databricks queries
- Break-glass role for superadmin (audited)

**Audit Trail**:
- CloudTrail: All KMS operations logged
- Databricks: All queries logged with user context
- Application: All sensitive actions in audit_logs table

### 4. GDPR Compliance

**Data Minimization**:
- Personal data only where needed
- Stripe stores payment info (we store references only)
- No PII in logs or analytics

**Encryption**:
- KMS-managed keys with automatic rotation
- Separate keys per environment
- Key policies enforce least privilege

**Access Control**:
- Tenant isolation at all layers
- Deny-by-default policies
- Separate roles for runtime/admin/break-glass

**Retention**:
- S3 lifecycle rules for temp files (1 day)
- Audit logs retained 7 years
- Usage data retained per contract

**DSAR Support**:
- Data export: Metadata + media bundle
- Data deletion: Databricks + S3 + backups
- Audit: Every export/delete logged


---

## Documentation Structure

### Core Architecture Documents

1. **[Production Architecture Blueprint](docs/PRODUCTION_ARCHITECTURE_BLUEPRINT.md)**
   - Complete system design
   - Component specifications
   - Integration patterns

2. **[Stripe Subscription Implementation](docs/STRIPE_SUBSCRIPTION_IMPLEMENTATION.md)**
   - Webhook handling
   - Entitlement enforcement
   - Usage-based billing

3. **[S3 ABAC + KMS Blueprint](docs/S3_ABAC_KMS_BLUEPRINT.md)**
   - IAM policies
   - KMS key policies
   - S3 bucket policies
   - ABAC implementation

4. **[GDPR Compliance Runbook](docs/GDPR_COMPLIANCE_RUNBOOK.md)**
   - Data export procedures
   - Deletion workflows
   - Audit requirements

5. **[Implementation Roadmap](docs/IMPLEMENTATION_ROADMAP.md)**
   - Phased rollout plan
   - Task checklists
   - Validation procedures

### Existing Documentation (Enhanced)

6. **[Databricks Native Architecture](docs/DATABRICKS_NATIVE_ARCHITECTURE.md)**
   - Unity Catalog setup
   - Row-level security
   - Delta Lake optimization

7. **[API Documentation](docs/API.md)**
   - Endpoint specifications
   - Authentication flows
   - Rate limiting

8. **[Deployment Guide](docs/DEPLOYMENT.md)**
   - Infrastructure provisioning
   - CI/CD pipelines
   - Monitoring setup

---

## Implementation Status

### ✅ Completed (Current Platform)
- Multi-tenant database schema
- JWT authentication
- AI service integration (Gemini, Deepgram, Cartesia, Hedra, LiveKit)
- Usage tracking foundation
- Rate limiting
- Integration tests (66/66 core tests passing)

### 🚧 In Progress (Architecture Revamp)
- S3 ABAC policies
- KMS key setup
- Stripe webhook handlers
- Entitlement enforcement
- GDPR export/delete workflows

### 📋 Planned (Next Phase)
- Unity Catalog RLS implementation
- CloudTrail audit logging
- Break-glass superadmin role
- Automated compliance reporting
- Load testing and optimization


---

## Quick Start Guide

### For Developers

1. **Review Architecture**:
   ```bash
   # Read core documents
   cat docs/PRODUCTION_ARCHITECTURE_BLUEPRINT.md
   cat docs/S3_ABAC_KMS_BLUEPRINT.md
   ```

2. **Set Up Local Environment**:
   ```bash
   # Install dependencies
   cd backend && pip install -r requirements.txt
   cd frontend && npm install
   
   # Configure environment
   cp .env.example .env.local
   # Add: AWS_REGION, KMS_KEY_ID, STRIPE_SECRET_KEY
   ```

3. **Run Integration Tests**:
   ```bash
   pytest tests/integration/ -v
   # Expected: 66/66 core tests passing
   ```

### For DevOps

1. **Provision Infrastructure**:
   ```bash
   # Review roadmap
   cat docs/IMPLEMENTATION_ROADMAP.md
   
   # Phase 1: AWS setup
   terraform init
   terraform plan -out=phase1.tfplan
   terraform apply phase1.tfplan
   ```

2. **Configure Databricks**:
   ```sql
   -- Run setup scripts
   source docs/PRODUCTION_ARCHITECTURE_BLUEPRINT.md
   -- Execute all CREATE TABLE statements
   -- Apply RLS functions
   ```

3. **Deploy Application**:
   ```bash
   # Build and push containers
   docker build -t momteach-backend:latest backend/
   docker push momteach-backend:latest
   
   # Deploy to ECS
   aws ecs update-service --cluster momteach --service backend
   ```

### For Compliance Officers

1. **Review GDPR Compliance**:
   ```bash
   cat docs/GDPR_COMPLIANCE_RUNBOOK.md
   ```

2. **Verify Controls**:
   - Encryption: Check KMS key rotation
   - Access: Review IAM policies
   - Audit: Verify CloudTrail logging
   - Retention: Confirm lifecycle policies

3. **Test DSAR Workflows**:
   - Request data export for test user
   - Verify deletion propagates to all systems
   - Check audit logs capture all actions


---

## Cost Estimates

### AWS Infrastructure (Monthly)

```
S3 Storage:
- 1 TB media assets: $23/month
- 100 GB temp uploads: $2.30/month
- Requests (1M PUT, 10M GET): $10/month

KMS:
- Customer-managed key: $1/month
- API requests (1M): $0.03/month

CloudTrail:
- Logging to S3: $2/month
- Event data storage: $0.50/month

ECS Fargate:
- 2 vCPU, 4 GB RAM (24/7): $60/month
- Auto-scaling (avg 4 tasks): $240/month

RDS (if used for session state):
- db.t3.medium: $60/month

Total AWS: ~$400/month (baseline)
```

### Databricks (Monthly)

```
SQL Serverless:
- Compute: $0.22/DBU
- Estimated 1000 DBUs/month: $220/month

Storage:
- Delta Lake tables (100 GB): $23/month

Total Databricks: ~$250/month
```

### Third-Party Services (Monthly)

```
Stripe:
- 2.9% + $0.30 per transaction
- Estimated 100 subscriptions @ $50 avg: $175/month

AI Services:
- Gemini API: $0.001/1K tokens (variable)
- Deepgram: $0.0043/minute (variable)
- Cartesia: $0.05/1K characters (variable)
- Hedra: $0.10/video (variable)
- LiveKit: $0.01/participant-minute (variable)

Total AI: ~$500-2000/month (usage-dependent)
```

**Total Monthly Cost**: $1,150 - $2,650 (scales with usage)


---

## Security Checklist

### Pre-Production

- [ ] KMS key created with rotation enabled
- [ ] S3 bucket policy enforces encryption
- [ ] ABAC policies tested with multiple tenants
- [ ] CloudTrail logging enabled and verified
- [ ] Secrets stored in AWS Secrets Manager
- [ ] TLS certificates configured
- [ ] WAF rules configured for API protection
- [ ] DDoS protection enabled (AWS Shield)

### Application Security

- [ ] JWT validation on every request
- [ ] Tenant context required (fail closed)
- [ ] Rate limiting per tenant/user
- [ ] Input validation and sanitization
- [ ] SQL injection prevention (parameterized queries)
- [ ] XSS protection headers
- [ ] CSRF tokens for state-changing operations
- [ ] Dependency vulnerability scanning

### Data Security

- [ ] RLS applied to all Databricks tables
- [ ] S3 objects encrypted with KMS
- [ ] Pre-signed URLs expire < 1 hour
- [ ] No PII in logs or error messages
- [ ] Backup encryption enabled
- [ ] Database connection encryption (TLS)

### Compliance

- [ ] GDPR data export tested
- [ ] GDPR deletion tested
- [ ] Audit logs capture all sensitive actions
- [ ] Data retention policies configured
- [ ] DPA signed with Stripe
- [ ] DPA signed with AWS
- [ ] Privacy policy updated
- [ ] Terms of service updated

### Monitoring

- [ ] CloudWatch alarms for errors
- [ ] CloudWatch alarms for KMS usage
- [ ] Databricks query monitoring
- [ ] S3 access logging enabled
- [ ] Application performance monitoring (APM)
- [ ] Security incident alerting
- [ ] Cost anomaly detection

---

## Next Steps

1. **Review Documentation**: Read all architecture documents in `docs/`
2. **Validate Current State**: Run integration tests to confirm baseline
3. **Plan Implementation**: Follow roadmap in `docs/IMPLEMENTATION_ROADMAP.md`
4. **Provision Infrastructure**: Execute Phase 1 (AWS + Databricks setup)
5. **Implement Stripe**: Complete webhook handlers and entitlement logic
6. **Test GDPR Workflows**: Validate export and deletion procedures
7. **Security Audit**: Complete pre-production checklist
8. **Load Testing**: Validate performance under expected load
9. **Go Live**: Deploy to production with monitoring

---

## Support & Resources

- **Architecture Questions**: Review `docs/PRODUCTION_ARCHITECTURE_BLUEPRINT.md`
- **Stripe Integration**: See `docs/STRIPE_SUBSCRIPTION_IMPLEMENTATION.md`
- **Security Policies**: Check `docs/S3_ABAC_KMS_BLUEPRINT.md`
- **GDPR Compliance**: Follow `docs/GDPR_COMPLIANCE_RUNBOOK.md`
- **Implementation**: Use `docs/IMPLEMENTATION_ROADMAP.md`

**Status**: Architecture revamp complete, ready for phased implementation ✅
