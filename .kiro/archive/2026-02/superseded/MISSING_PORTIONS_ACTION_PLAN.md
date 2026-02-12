# Missing Portions - Action Plan
## MomTeach AI Platform - Using Solo Entrepreneur Tech Stack Power

**Date**: February 12, 2026  
**Current Status**: 65% Complete (Foundation Strong, Implementation Incomplete)  
**Target**: Production-Ready in 10 weeks

---

## Executive Summary

Based on the Production Readiness Assessment and guided by the Solo Entrepreneur Tech Stack power, here are the critical missing portions prioritized by impact:

### 🚨 Critical Blockers (Must Complete for Production)

1. **Database Operations** - All API endpoints have TODO placeholders (2-3 weeks)
2. **MCP Workflow Implementations** - AI features non-functional (1-2 weeks)
3. **Stripe Subscription Lifecycle** - No billing functionality (2 weeks)
4. **Frontend UI** - Minimal implementation (3-4 weeks)
5. **Infrastructure Provisioning** - Cannot deploy (2-3 weeks)

### 📊 Current State

```
✅ Architecture & Design: 100%
✅ Security Patterns: 100%
✅ Test Infrastructure: 100%
✅ MCP Tool Adapters: 100%
✅ API Endpoints Structure: 100%

⚠️ Database Operations: 0%
⚠️ MCP Workflows: 30%
⚠️ Stripe Integration: 40%
⚠️ Frontend UI: 20%
⚠️ Infrastructure: 10%
⚠️ GDPR Workflows: 30%
```

---

## Phase 1: Database Operations (HIGHEST PRIORITY)
**Duration**: 2-3 weeks  
**Impact**: Unblocks all API functionality

### Current Problem
All API endpoints return mock data or 404 errors due to TODO placeholders:

```python
# Example from courses.py
# TODO: Insert into database
# TODO: Query from database with tenant_id filter
# TODO: Update in database
# TODO: Soft delete
```

### What Needs to Be Done

#### Week 1: Courses API Implementation
- [ ] Replace all TODO comments in `backend/app/api/v1/courses.py`
- [ ] Implement database queries using DatabricksTool
- [ ] Add proper error handling and validation
- [ ] Test tenant isolation with multiple tenants
- [ ] Add transaction management for complex operations

**Files to Modify**:
- `backend/app/api/v1/courses.py` (10 endpoints)
- Create: `backend/app/services/course_service.py` (business logic)

**Key Implementation Pattern**:
```python
# Instead of TODO, implement:
async def create_course(course_data: CourseCreate, context: TenantContext):
    # Use DatabricksTool for RLS-enforced query
    result = await databricks_tool.execute(
        context=context,
        params={
            "sql": """
                INSERT INTO courses (id, tenant_id, user_id, title, description, created_at)
                VALUES (?, ?, ?, ?, ?, current_timestamp())
            """,
            "params": [
                str(uuid4()),
                str(context.tenant_id),
                str(context.user_id),
                course_data.title,
                course_data.description
            ]
        }
    )
    return result
```

#### Week 2: Avatars API Implementation
- [ ] Replace all TODO comments in `backend/app/api/v1/avatars.py`
- [ ] Implement S3 upload/download operations
- [ ] Add quota enforcement for avatar creation
- [ ] Test with multiple avatars per tenant
- [ ] Implement photo and voice sample management

**Files to Modify**:
- `backend/app/api/v1/avatars.py` (11 endpoints)
- Create: `backend/app/services/avatar_service.py`

#### Week 3: Tutoring API Implementation
- [ ] Replace all TODO comments in `backend/app/api/v1/tutoring.py`
- [ ] Implement LiveKit token generation
- [ ] Add session state management
- [ ] Implement recording storage to S3
- [ ] Add usage tracking for tutoring minutes

**Files to Modify**:
- `backend/app/api/v1/tutoring.py` (8 endpoints)
- Create: `backend/app/services/tutoring_service.py`

### Testing Checklist
- [ ] All database queries include tenant_id filter
- [ ] RLS enforcement verified with cross-tenant tests
- [ ] Error handling covers all edge cases
- [ ] Transaction rollback works correctly
- [ ] Performance acceptable (<200ms p95)

---

## Phase 2: MCP Workflow Implementation
**Duration**: 1-2 weeks  
**Impact**: Enables AI features

### Current Problem
MCP workflows are partially implemented with mock external API calls:

```python
# backend/app/services/mcp_tools/video_gen_tool.py
# TODO: Implement actual Hedra API call

# backend/app/services/mcp_tools/voice_clone_tool.py
# TODO: Implement actual Cartesia API call
```

### What Needs to Be Done

#### Week 4: External API Integration
- [ ] Integrate Hedra API for video generation
  - Get API credentials
  - Implement API client
  - Add error handling and retries
  - Test with real avatar generation

- [ ] Integrate Cartesia API for voice cloning
  - Get API credentials
  - Implement API client
  - Add error handling and retries
  - Test with real voice samples

- [ ] Implement Gemini 2.0 Flash for course generation
  - Already configured, needs workflow implementation
  - Add prompt engineering for course content
  - Implement streaming responses
  - Add content validation

**Files to Modify**:
- `backend/app/services/mcp_tools/video_gen_tool.py`
- `backend/app/services/mcp_tools/voice_clone_tool.py`
- Create: `backend/app/services/workflows/course_generate.py`
- Create: `backend/app/services/workflows/content_check_pii.py`

#### MCP Workflows to Implement

**1. Course Generation Workflow** (50 credits)
```python
async def course_generate_workflow(context: TenantContext, params: dict):
    # 1. Tenant Guard validation
    # 2. Reserve 50 credits
    # 3. Call Gemini API with course outline
    # 4. Generate structured content
    # 5. Store in Databricks
    # 6. Commit credits
    # 7. Return course_id
```

**2. PII Scanning Workflow** (no cost)
```python
async def content_check_pii_workflow(context: TenantContext, params: dict):
    # 1. Scan content for PII patterns
    # 2. Detect emails, phone numbers, addresses
    # 3. Return findings with locations
    # 4. Suggest redactions
```

**3. Video Generation Workflow** (5 credits + 1 video minute)
```python
async def video_generate_workflow(context: TenantContext, params: dict):
    # 1. Verify avatar ownership
    # 2. Reserve quota (5 credits + 1 video minute)
    # 3. Call Hedra API
    # 4. Upload video to S3
    # 5. Commit quota
    # 6. Return video URL
```

### Testing Checklist
- [ ] Hedra API integration working
- [ ] Cartesia API integration working
- [ ] Gemini course generation working
- [ ] Quota enforcement tested
- [ ] Error handling covers API failures
- [ ] Workflow state tracking implemented

---

## Phase 3: Stripe Subscription Lifecycle
**Duration**: 2 weeks  
**Impact**: Enables billing and revenue

### Current Problem
Stripe integration is configured but webhook handlers are empty:

```python
# backend/app/api/v1/stripe_admin.py
@router.post("/webhook")
async def stripe_webhook(request: Request):
    # TODO: Implement webhook event processing
    pass
```

### What Needs to Be Done

#### Week 5: Webhook Implementation
- [ ] Implement webhook signature verification
- [ ] Handle `checkout.session.completed` → Activate tenant
- [ ] Handle `customer.subscription.created` → Provision entitlements
- [ ] Handle `customer.subscription.updated` → Update entitlements
- [ ] Handle `customer.subscription.deleted` → Suspend tenant
- [ ] Handle `invoice.payment_failed` → Handle failed payment
- [ ] Handle `invoice.payment_succeeded` → Record payment

**Files to Modify**:
- `backend/app/api/v1/stripe_admin.py`
- `backend/app/services/stripe_service.py`
- Create: `backend/app/services/entitlement_service.py`

**Key Implementation Pattern**:
```python
@router.post("/webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, webhook_secret
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    # Handle event
    if event["type"] == "checkout.session.completed":
        await handle_checkout_completed(event["data"]["object"])
    elif event["type"] == "customer.subscription.created":
        await handle_subscription_created(event["data"]["object"])
    # ... more handlers
    
    return {"status": "success"}
```

#### Week 6: Usage-Based Billing
- [ ] Implement usage aggregation job
- [ ] Sync usage to Stripe for metering
- [ ] Add billing dashboard API endpoints
- [ ] Test subscription lifecycle end-to-end
- [ ] Add invoice generation

**Files to Create**:
- `backend/app/services/usage_aggregation.py`
- `backend/app/api/v1/billing.py`

### Testing Checklist
- [ ] Webhook signature verification working
- [ ] All webhook events handled correctly
- [ ] Entitlements provisioned automatically
- [ ] Usage synced to Stripe correctly
- [ ] Subscription lifecycle tested end-to-end
- [ ] Failed payment handling tested

---

## Phase 4: Frontend UI Implementation
**Duration**: 3-4 weeks  
**Impact**: Enables user interaction

### Current Problem
Only 26 TypeScript files exist - minimal UI implementation:
- No course studio UI
- No avatar studio UI
- No tutoring room UI
- No billing dashboard
- No tenant admin console

### What Needs to Be Done

#### Week 7: Core Component Library
- [ ] Create design system components
- [ ] Implement TenantBadge, RoleBadge, QuotaChip
- [ ] Create QuotaBar with color thresholds
- [ ] Implement WorkflowProgress component
- [ ] Add loading states and error boundaries
- [ ] Test accessibility (keyboard navigation, screen readers)

**Files to Create**:
- `frontend/src/components/TenantBadge.tsx`
- `frontend/src/components/RoleBadge.tsx`
- `frontend/src/components/QuotaChip.tsx`
- `frontend/src/components/QuotaBar.tsx`
- `frontend/src/components/WorkflowProgress.tsx`
- `frontend/src/components/ErrorBoundary.tsx`

#### Week 8: Course Studio UI
- [ ] Create course list page with filters
- [ ] Implement course editor (3-column layout)
- [ ] Add content generation UI with progress
- [ ] Implement PII scanning UI
- [ ] Add approval workflow UI
- [ ] Test with real API integration

**Files to Create**:
- `frontend/src/pages/CourseStudio.tsx`
- `frontend/src/pages/CourseEditor.tsx`
- `frontend/src/components/CourseList.tsx`
- `frontend/src/components/ContentGenerator.tsx`

#### Week 9: Avatar Studio & Tutoring Room
- [ ] Create avatar list page
- [ ] Implement avatar creation wizard
- [ ] Add photo/voice upload UI
- [ ] Implement video generation UI
- [ ] Create tutoring room with LiveKit
- [ ] Add session controls and recording

**Files to Create**:
- `frontend/src/pages/AvatarStudio.tsx`
- `frontend/src/pages/AvatarCreator.tsx`
- `frontend/src/pages/TutoringRoom.tsx`
- `frontend/src/components/LiveKitRoom.tsx`

#### Week 10: Admin & Billing
- [ ] Create billing dashboard
- [ ] Implement usage charts
- [ ] Add subscription management UI
- [ ] Create tenant admin console
- [ ] Add user management
- [ ] Implement settings pages

**Files to Create**:
- `frontend/src/pages/BillingDashboard.tsx`
- `frontend/src/pages/TenantAdmin.tsx`
- `frontend/src/pages/Settings.tsx`
- `frontend/src/components/UsageChart.tsx`

### UI/UX Guidelines (from steering)
- Use enterprise clean color palette
- Show tenant context in header always
- Display quota usage prominently
- Provide upgrade prompts when at limit
- Show cost estimates before expensive operations
- Handle loading/error states gracefully
- Test accessibility with keyboard and screen reader

### Testing Checklist
- [ ] All pages responsive (mobile, tablet, desktop)
- [ ] Keyboard navigation working
- [ ] Screen reader compatible
- [ ] Color contrast meets WCAG 2.1 AA
- [ ] Loading states implemented
- [ ] Error handling graceful
- [ ] API integration working

---

## Phase 5: Infrastructure Provisioning
**Duration**: 2-3 weeks  
**Impact**: Enables production deployment

### Current Problem
No Infrastructure as Code - cannot deploy to production:
- No Terraform/CloudFormation
- No AWS resource provisioning
- No CI/CD pipeline

### What Needs to Be Done

#### Week 11: Terraform Infrastructure
- [ ] Create Terraform modules for AWS resources
  - S3 buckets with ABAC policies
  - KMS keys with rotation
  - ECS cluster and task definitions
  - Load balancer and target groups
  - CloudTrail logging
  - IAM roles and policies

- [ ] Create Databricks workspace setup scripts
  - Unity Catalog configuration
  - RLS function creation
  - Table creation with partitioning
  - User and group setup

**Files to Create**:
- `terraform/main.tf`
- `terraform/s3.tf`
- `terraform/kms.tf`
- `terraform/ecs.tf`
- `terraform/iam.tf`
- `terraform/cloudtrail.tf`
- `scripts/databricks_setup.sql`

#### Week 12: CI/CD Pipeline
- [ ] Create GitHub Actions workflows
  - Build and test on PR
  - Deploy to staging on merge to main
  - Deploy to production on tag
  - Run security scans
  - Run integration tests

- [ ] Set up monitoring and alerting
  - CloudWatch dashboards
  - Error rate alerts
  - Response time alerts
  - Cost alerts

**Files to Create**:
- `.github/workflows/ci.yml`
- `.github/workflows/deploy-staging.yml`
- `.github/workflows/deploy-production.yml`
- `scripts/deploy.sh`
- `cloudwatch/dashboards.json`

### Testing Checklist
- [ ] Terraform plan succeeds
- [ ] Infrastructure provisions correctly
- [ ] CI/CD pipeline runs successfully
- [ ] Monitoring dashboards working
- [ ] Alerts triggering correctly
- [ ] Deployment to staging successful

---

## Phase 6: GDPR Workflows (Lower Priority)
**Duration**: 1-2 weeks  
**Impact**: Compliance requirement

### What Needs to Be Done

- [ ] Implement data export workflow
  - Export metadata from Databricks
  - Export media from S3
  - Create secure download bundle
  - Generate pre-signed URL
  - Send email notification

- [ ] Implement data deletion workflow
  - Soft delete in Databricks
  - Permanent delete from S3
  - Schedule backup deletion
  - Send confirmation email

**Files to Create**:
- `backend/app/services/workflows/data_export.py`
- `backend/app/services/workflows/data_deletion.py`
- `backend/app/api/v1/gdpr.py`

---

## Immediate Next Steps (This Week)

### Day 1-2: Database Setup
1. Set up development Databricks workspace
2. Create database schema with RLS functions
3. Test RLS with multiple tenants
4. Document connection setup

### Day 3-4: Courses API Implementation
1. Start with `create_course` endpoint
2. Implement database insert with DatabricksTool
3. Add error handling
4. Write unit tests
5. Test with real database

### Day 5: Avatars API Start
1. Implement `create_avatar` endpoint
2. Add S3 upload for photos
3. Test quota enforcement
4. Write unit tests

---

## Development Workflow (from Solo Entrepreneur Tech Power)

### Daily Routine
```bash
# Morning
git pull origin main
cd backend && uvicorn app.main:app --reload  # Terminal 1
cd frontend && npm run dev                    # Terminal 2

# Before committing
black backend/
npm run lint
pytest tests/
npm test

# Commit
git add .
git commit -m "feat: implement course creation endpoint"
git push origin feature/course-api
```

### Testing Strategy
```bash
# Run tests frequently
pytest tests/unit/test_courses.py -v

# Check coverage
pytest --cov=backend/app/api/v1 tests/

# Property-based tests for tenant isolation
pytest tests/property/ -v
```

### Code Quality
```bash
# Format code
black backend/
isort backend/

# Lint
flake8 backend/
mypy backend/

# Frontend
npm run format
npm run lint
npm run type-check
```

---

## Secrets Management (Critical)

### Store All Secrets in Kiro Secret Store
```bash
# Database
kiro secret set DATABASE_URL "databricks://..."
kiro secret set DATABRICKS_TOKEN "..."

# AWS
kiro secret set AWS_ACCESS_KEY_ID "AKIA..."
kiro secret set AWS_SECRET_ACCESS_KEY "..."

# Stripe
kiro secret set STRIPE_SECRET_KEY "sk_live_..."
kiro secret set STRIPE_WEBHOOK_SECRET "whsec_..."

# AI Services
kiro secret set GEMINI_API_KEY "..."
kiro secret set HEDRA_API_KEY "..."
kiro secret set CARTESIA_API_KEY "..."
kiro secret set DEEPGRAM_API_KEY "..."

# LiveKit
kiro secret set LIVEKIT_API_KEY "..."
kiro secret set LIVEKIT_API_SECRET "..."
kiro secret set LIVEKIT_URL "wss://..."
```

### Never Commit Secrets
```bash
# Add to .gitignore
echo ".env*" >> .gitignore
echo "secrets/" >> .gitignore
```

---

## Success Metrics

### Phase 1 Complete When:
- [ ] All API endpoints return real data (no TODOs)
- [ ] All database queries include tenant_id filter
- [ ] RLS enforcement verified
- [ ] 80%+ test coverage
- [ ] API response time <200ms p95

### Phase 2 Complete When:
- [ ] Hedra API integration working
- [ ] Cartesia API integration working
- [ ] Course generation workflow functional
- [ ] Video generation workflow functional
- [ ] Quota enforcement tested

### Phase 3 Complete When:
- [ ] All Stripe webhooks handled
- [ ] Subscription lifecycle tested
- [ ] Usage synced to Stripe
- [ ] Billing dashboard API working

### Phase 4 Complete When:
- [ ] All UI pages implemented
- [ ] Responsive design working
- [ ] Accessibility tested (WCAG 2.1 AA)
- [ ] API integration complete

### Phase 5 Complete When:
- [ ] Infrastructure provisions successfully
- [ ] CI/CD pipeline working
- [ ] Monitoring dashboards live
- [ ] Deployment to staging successful

---

## Risk Mitigation

### High Risk Items
1. **Database RLS Complexity** - Test thoroughly with multiple tenants
2. **External API Dependencies** - Add circuit breakers and fallbacks
3. **Stripe Webhook Reliability** - Implement retry logic and idempotency
4. **Frontend Development Time** - Start with MVP, iterate

### Mitigation Strategies
- Start with simplest implementation
- Test frequently with real data
- Add comprehensive error handling
- Document as you build
- Ask for help when stuck

---

## Resources

### Documentation
- Solo Entrepreneur Tech Power: `powers/solo-entrepreneur-tech/`
- Getting Started Guide: Read steering file "getting-started"
- Deployment Checklist: Read steering file "deployment-checklist"
- Secrets Management: Read steering file "secrets-management"

### Project Docs
- Production Readiness: `PRODUCTION_READINESS_ASSESSMENT.md`
- Architecture: `ARCHITECTURE_REVAMP_SUMMARY.md`
- API Docs: `docs/API.md`
- Stripe Integration: `docs/STRIPE_SUBSCRIPTION_IMPLEMENTATION.md`

---

## Conclusion

The MomTeach AI Platform has an excellent foundation. The missing portions are well-defined and can be systematically addressed over the next 10 weeks. By following the Solo Entrepreneur Tech Stack power guidance and this action plan, you can achieve production readiness.

**Key Success Factors**:
1. Start with database operations (highest impact)
2. Test frequently with real data
3. Use Kiro Secret Store for all credentials
4. Follow the daily development workflow
5. Deploy early and often to staging
6. Monitor metrics continuously

**Estimated Timeline**: 10 weeks to production-ready
**Estimated Effort**: Full-time solo developer or 2-3 part-time developers

---

**Next Action**: Start with Day 1-2 tasks (Database Setup) immediately.
