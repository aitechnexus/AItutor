 NULL,
    cost_basis DECIMAL(10,4),
    request_id STRING,
    metadata STRING, -- JSON
    recorded_at TIMESTAMP NOT NULL
) USING DELTA
PARTITIONED BY (tenant_id, DATE(recorded_at));

-- RLS: Tenants can only see their own usage
ALTER TABLE momteach_platform.production.usage_ledger 
SET ROW FILTER tenant_filter(tenant_id);
```

**Table: audit_logs** (immutable)
```sql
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
    metadata STRING, -- JSON
    recorded_at TIMESTAMP NOT NULL
) USING DELTA
PARTITIONED BY (tenant_id, DATE(recorded_at));

-- RLS: Tenants can only see their own audit logs
ALTER TABLE momteach_platform.production.audit_logs 
SET ROW FILTER tenant_filter(tenant_id);
```

### 2.2 S3 Bucket Structure

```
momteach-platform-media/
├── tenants/{tenant_id}/
│   ├── avatars/
│   │   ├── {avatar_id}/
│   │   │   ├── photos/
│   │   │   │   ├── {photo_id}.jpg
│   │   │   │   └── metadata.json
│   │   │   ├── voices/
│   │   │   │   ├── {voice_id}.mp3
│   │   │   │   └── metadata.json
│   │   │   └── videos/
│   │   │       ├── {video_id}.mp4
│   │   │       └── metadata.json
│   ├── courses/
│   │   ├── {course_id}/
│   │   │   ├── assets/
│   │   │   └── metadata.json
│   └── sessions/
│       ├── {session_id}/
│       │   ├── recording.mp4
│       │   ├── transcript.json
│       │   └── metadata.json
└── temp-uploads/{upload_id}/
    └── {filename}
```

**S3 Bucket Policy** (ABAC):
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {"AWS": "arn:aws:iam::ACCOUNT:role/MomTeachAppRole"},
      "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"],
      "Resource": "arn:aws:s3:::momteach-platform-media/tenants/${aws:PrincipalTag/TenantId}/*",
      "Condition": {
        "StringEquals": {
          "s3:x-amz-server-side-encryption": "aws:kms"
        }
      }
    }
  ]
}
```

---

## 3. API Design

### 3.1 Authentication Endpoints

**POST /api/v1/auth/register**
- Create new tenant (pending_payment state)
- Create admin user
- Return tenant_id for Stripe checkout

**POST /api/v1/auth/login**
- Authenticate user
- Return JWT with tenant_id, user_id, role
- Set session tags for ABAC

**POST /api/v1/auth/logout**
- Invalidate JWT
- Clear session

### 3.2 Tenant Management Endpoints

**GET /api/v1/tenants/current**
- Get current tenant details
- Requires: Authenticated user

**PUT /api/v1/tenants/current**
- Update tenant settings
- Requires: Tenant Admin role

**GET /api/v1/tenants/current/entitlements**
- Get current entitlements
- Requires: Authenticated user

**GET /api/v1/tenants/current/usage**
- Get usage summary
- Query params: period (current_month, last_30_days, etc.)
- Requires: Authenticated user

### 3.3 Course Endpoints (MCP Controlled)

**POST /api/v1/courses**
- Create new course
- Requires: Teacher or Admin role

**POST /api/v1/courses/{course_id}/generate**
- Trigger MCP workflow for content generation
- Body: {outline, grade_level, subject}
- Returns: {workflow_id, estimated_time, estimated_cost}
- Requires: Teacher or Admin role

**GET /api/v1/courses/{course_id}/generate/{workflow_id}/status**
- Poll MCP workflow status
- Returns: {status, progress, result}

**POST /api/v1/courses/{course_id}/check-pii**
- Trigger MCP workflow for PII scanning
- Returns: {workflow_id}

### 3.4 Avatar Endpoints (MCP Controlled)

**POST /api/v1/avatars**
- Create new avatar
- Check quota before creation
- Requires: Teacher or Admin role

**POST /api/v1/avatars/{avatar_id}/photos**
- Upload photo
- Check quota (max 10 per avatar)
- Store in S3 with tenant prefix
- Requires: Teacher or Admin role

**POST /api/v1/avatars/{avatar_id}/voices**
- Upload voice sample
- Check quota (max 5 per avatar)
- Store in S3 with tenant prefix
- Requires: Teacher or Admin role

**POST /api/v1/avatars/{avatar_id}/generate-video**
- Trigger MCP workflow for video generation
- Body: {script, max_words: 500}
- Returns: {workflow_id, estimated_time, estimated_cost}
- Requires: Teacher or Admin role

### 3.5 Tutoring Endpoints (LiveKit)

**POST /api/v1/tutoring/sessions**
- Create new tutoring session
- Generate LiveKit token
- Room name: `t_{tenant_id}__tutor__{session_id}`
- Returns: {session_id, room_name, token, livekit_url}
- Requires: Authenticated user

**POST /api/v1/tutoring/sessions/{session_id}/end**
- End tutoring session
- Trigger recording egress to S3
- Record usage (tutoring_minutes)
- Requires: Authenticated user

### 3.6 Billing Endpoints

**GET /api/v1/billing/current-plan**
- Get current subscription plan
- Requires: Tenant Admin role

**POST /api/v1/billing/upgrade**
- Initiate plan upgrade
- Redirect to Stripe portal
- Requires: Tenant Admin role

**GET /api/v1/billing/invoices**
- List invoices
- Requires: Tenant Admin role

**GET /api/v1/billing/usage-ledger**
- Get usage ledger with filters
- Query params: start_date, end_date, feature
- Requires: Tenant Admin role

### 3.7 GDPR Endpoints

**POST /api/v1/gdpr/export-request**
- Request data export
- Trigger MCP workflow
- Returns: {request_id, estimated_time}
- Requires: Authenticated user

**GET /api/v1/gdpr/export-request/{request_id}/status**
- Poll export status
- Returns: {status, download_url, expires_at}

**POST /api/v1/gdpr/deletion-request**
- Request account deletion
- Requires admin approval
- Returns: {request_id}
- Requires: Authenticated user

---

## 4. MCP Workflows

### 4.1 Course Generation Workflow

**Workflow**: `course_generate`

**Steps**:
1. **Tenant Guard**: Check tenant_id, verify entitlements (credits)
2. **Reserve Credits**: Atomically reserve credits in usage_ledger
3. **Generate Content**: Call Gemini API with tenant config
4. **Store Result**: Save to Databricks with tenant_id
5. **Record Usage**: Write to usage_ledger
6. **Audit Log**: Log workflow completion

**Error Handling**:
- If quota exceeded: Return error, don't call API
- If API fails: Release reserved credits, log error
- If timeout: Mark as failed, allow retry

### 4.2 Avatar Video Generation Workflow

**Workflow**: `avatar_video_generate`

**Steps**:
1. **Tenant Guard**: Check tenant_id, verify entitlements (credits)
2. **Reserve Credits**: Atomically reserve 5 credits
3. **Generate Video**: Call Hedra API
4. **Upload to S3**: Store with tenant prefix, KMS encryption
5. **Record Usage**: Write to usage_ledger (avatar_generation + storage)
6. **Audit Log**: Log workflow completion

### 4.3 PII Scanning Workflow

**Workflow**: `content_check_pii`

**Steps**:
1. **Tenant Guard**: Check tenant_id
2. **Scan Content**: Use regex + NLP to detect PII
3. **Return Results**: List of potential issues with locations
4. **Audit Log**: Log scan results

### 4.4 Data Export Workflow

**Workflow**: `gdpr_export`

**Steps**:
1. **Tenant Guard**: Check tenant_id, verify authorization
2. **Export Metadata**: Query Databricks for user data
3. **Export Media**: List S3 objects with tenant prefix
4. **Create Bundle**: Zip metadata + media
5. **Upload Bundle**: Store in S3 with 24-hour expiry
6. **Generate URL**: Pre-signed URL for download
7. **Send Email**: Notify user with download link
8. **Audit Log**: Log export request

### 4.5 Data Deletion Workflow

**Workflow**: `gdpr_delete`

**Steps**:
1. **Tenant Guard**: Check tenant_id, verify authorization
2. **Soft Delete Metadata**: Mark as deleted in Databricks
3. **Delete S3 Objects**: Permanently delete media
4. **Schedule Backup Deletion**: Queue for backup cleanup (30 days)
5. **Send Confirmation**: Email user
6. **Audit Log**: Log deletion request

---

## 5. Security Design

### 5.1 Tenant Isolation

**Database (Databricks)**:
- Row-Level Security (RLS) on all tables
- Partition by tenant_id for performance
- Session context includes tenant_id
- No cross-tenant queries possible

**Storage (S3)**:
- ABAC with IAM session tags
- Bucket policy enforces tenant prefix
- KMS encryption with tenant-specific keys (optional)
- Pre-signed URLs with short expiry (1 hour)

**Real-Time (LiveKit)**:
- Room names include tenant_id
- Token grants scoped to specific room
- Recording egress to tenant-prefixed S3 path
- No cross-tenant room access

### 5.2 Authentication & Authorization

**JWT Structure**:
```json
{
  "tenant_id": "uuid",
  "user_id": "uuid",
  "role": "teacher",
  "session_tags": {
    "TenantId": "uuid"
  },
  "exp": 1234567890
}
```

**Role Hierarchy**:
- Student: Read own data, join sessions
- Teacher: Create courses/avatars, manage sessions
- Tenant Admin: Manage users, billing, approvals
- Superadmin: Cross-tenant access (break-glass)

**Permission Checks**:
```python
def check_permission(user: User, action: str, resource: Resource):
    # 1. Check tenant match
    if user.tenant_id != resource.tenant_id:
        raise PermissionDenied("Cross-tenant access denied")
    
    # 2. Check role permissions
    if action not in ROLE_PERMISSIONS[user.role]:
        raise PermissionDenied(f"Role {user.role} cannot {action}")
    
    # 3. Check resource ownership (if applicable)
    if action in OWNER_ONLY_ACTIONS:
        if resource.owner_id != user.id:
            raise PermissionDenied("Not resource owner")
    
    # 4. Audit log
    audit_log(user, action, resource)
```

### 5.3 Encryption

**At Rest**:
- S3: SSE-KMS with customer-managed key
- Databricks: Platform encryption enabled
- Secrets: AWS Secrets Manager

**In Transit**:
- TLS 1.3 for all API communication
- Certificate pinning for mobile apps (future)
- Signed URLs for media access

**Key Management**:
- KMS key per environment (dev, staging, prod)
- Automatic key rotation (annual)
- Key policies enforce least privilege
- CloudTrail logs all key usage

---

## 6. Performance Optimization

### 6.1 Database Optimization

**Partitioning Strategy**:
```sql
-- Partition by tenant_id for isolation
PARTITIONED BY (tenant_id)

-- Partition by tenant_id + date for time-series data
PARTITIONED BY (tenant_id, DATE(recorded_at))
```

**Query Optimization**:
- Always include tenant_id in WHERE clause (partition pruning)
- Create indexes on frequently queried columns
- Use OPTIMIZE command for Delta Lake compaction
- Cache frequently accessed tenant data

**Connection Pooling**:
```python
# Databricks connection pool
databricks_pool = DatabricksConnectionPool(
    min_connections=10,
    max_connections=100,
    timeout=30
)
```

### 6.2 Caching Strategy

**Redis Cache**:
```python
# Cache tenant entitlements (1 hour TTL)
cache_key = f"tenant:{tenant_id}:entitlements"
entitlements = redis.get(cache_key)
if not entitlements:
    entitlements = databricks.query("SELECT * FROM entitlements WHERE tenant_id = ?", [tenant_id])
    redis.setex(cache_key, 3600, json.dumps(entitlements))

# Cache user sessions (15 minutes TTL)
cache_key = f"user:{user_id}:session"
session = redis.get(cache_key)
```

**CDN for Static Assets**:
- CloudFront for frontend assets
- Edge caching for media thumbnails
- Invalidation on updates

### 6.3 API Rate Limiting

**Per-Tenant Limits**:
```python
# Rate limit by tenant_id
rate_limiter = TenantRateLimiter(
    redis=redis,
    limits={
        "api_calls": (1000, 3600),  # 1000 per hour
        "course_generation": (10, 3600),  # 10 per hour
        "avatar_generation": (5, 86400),  # 5 per day
    }
)

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    tenant_id = request.state.tenant_id
    action = get_action_from_path(request.url.path)
    
    if not rate_limiter.check_limit(tenant_id, action):
        raise HTTPException(429, "Rate limit exceeded")
    
    return await call_next(request)
```

---

## 7. Monitoring & Observability

### 7.1 Metrics

**Application Metrics**:
- API response times (p50, p95, p99)
- Error rates by endpoint
- Request volume by tenant
- Database query performance
- Cache hit rates

**Business Metrics**:
- Active tenants
- Usage by feature
- Cost per tenant
- Quota utilization

**Infrastructure Metrics**:
- CPU/memory usage
- Database connections
- S3 operations
- KMS API calls

### 7.2 Logging

**Structured Logging**:
```python
logger.info(
    "Course generated",
    extra={
        "tenant_id": tenant_id,
        "user_id": user_id,
        "course_id": course_id,
        "credits_used": 50,
        "duration_seconds": 45.2
    }
)
```

**Log Aggregation**:
- CloudWatch Logs for application logs
- Databricks query logs
- S3 access logs
- CloudTrail for KMS/IAM

### 7.3 Alerting

**Critical Alerts**:
- API error rate > 1%
- Database connection pool exhausted
- KMS key access denied
- Stripe webhook failures

**Warning Alerts**:
- API response time p95 > 500ms
- Tenant approaching quota (90%)
- High AI service costs
- Unusual access patterns

---

## 8. Testing Strategy

### 8.1 Unit Tests

**Coverage Target**: 80%

**Key Areas**:
- Service layer business logic
- Tenant isolation checks
- Quota enforcement
- Permission checks

### 8.2 Integration Tests

**Test Scenarios**:
- End-to-end API flows
- Stripe webhook handling
- MCP workflow execution
- LiveKit session creation

### 8.3 Property-Based Tests

**Properties to Test**:
- Tenant isolation (no cross-tenant access)
- Quota enforcement (never exceed limits)
- Audit logging (all actions logged)
- Idempotency (safe retries)

**Example**:
```python
from hypothesis import given, strategies as st

@given(
    tenant_id=st.uuids(),
    user_id=st.uuids(),
    course_data=st.fixed_dictionaries({
        'title': st.text(min_size=1, max_size=100),
        'content': st.text(min_size=1, max_size=10000)
    })
)
async def test_course_creation_tenant_isolation(tenant_id, user_id, course_data):
    """Property: Courses are always isolated to their tenant"""
    
    # Create course for tenant A
    course = await create_course(tenant_id, user_id, course_data)
    
    # Verify course has correct tenant_id
    assert course.tenant_id == tenant_id
    
    # Verify course is not accessible from other tenants
    other_tenant_id = uuid4()
    with pytest.raises(PermissionDenied):
        await get_course(other_tenant_id, course.id)
```

---

## 9. Deployment Strategy

### 9.1 Infrastructure

**AWS Services**:
- ECS Fargate for backend (auto-scaling)
- S3 for media storage
- KMS for encryption
- CloudFront for CDN
- Route 53 for DNS
- CloudTrail for audit logging

**Databricks**:
- SQL Serverless for queries
- Unity Catalog for governance
- Delta Lake for storage

**Third-Party**:
- Stripe for billing
- LiveKit Cloud for real-time
- AI services (Gemini, Deepgram, Cartesia, Hedra)

### 9.2 CI/CD Pipeline

**Stages**:
1. **Lint**: Ruff, ESLint
2. **Test**: pytest, vitest
3. **Build**: Docker images
4. **Security Scan**: Trivy, Snyk
5. **Deploy to Staging**: ECS update
6. **Integration Tests**: Smoke tests
7. **Deploy to Production**: Blue-green deployment
8. **Monitor**: CloudWatch, Datadog

### 9.3 Rollback Strategy

**Automated Rollback**:
- Error rate > 5% for 5 minutes
- API response time p95 > 1s for 5 minutes
- Health check failures

**Manual Rollback**:
- Database migration issues
- Third-party service outages
- Security incidents

---

## 10. Correctness Properties

### 10.1 Tenant Isolation Properties

**Property 1.1**: No cross-tenant data access
```
∀ tenant_a, tenant_b, resource_r:
  tenant_a ≠ tenant_b ∧ resource_r.tenant_id = tenant_b
  ⟹ tenant_a cannot access resource_r
```

**Property 1.2**: All database queries include tenant_id
```
∀ query_q:
  query_q accesses tenant-scoped table
  ⟹ query_q.where_clause includes tenant_id filter
```

**Property 1.3**: All S3 paths include tenant prefix
```
∀ s3_operation_o:
  o.path starts with "tenants/{tenant_id}/"
```

### 10.2 Quota Enforcement Properties

**Property 2.1**: Never exceed quota
```
∀ tenant_t, resource_type_r:
  usage(t, r) ≤ entitlement(t, r)
```

**Property 2.2**: Atomic quota reservation
```
∀ operation_o requiring credits_c:
  reserve(c) succeeds ⟹ usage += c atomically
  reserve(c) fails ⟹ usage unchanged
```

### 10.3 Audit Logging Properties

**Property 3.1**: All sensitive actions logged
```
∀ action_a ∈ SENSITIVE_ACTIONS:
  execute(a) ⟹ ∃ audit_log_entry for a
```

**Property 3.2**: Audit logs immutable
```
∀ audit_log_entry_e:
  e.created_at ≤ now() ∧ e cannot be modified or deleted
```

### 10.4 GDPR Compliance Properties

**Property 4.1**: Data export completeness
```
∀ user_u:
  export(u) includes all personal_data(u) from all systems
```

**Property 4.2**: Data deletion completeness
```
∀ user_u:
  delete(u) ⟹ personal_data(u) removed from all systems within 30 days
```

---

**Status**: Design approved and ready for implementation ✅
