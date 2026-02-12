# MomTeach AI Platform - Complete Project Generation Prompt

## Project Overview

Build a comprehensive multi-tenant educational AI platform called **MomTeach AI Platform** that combines AI-powered course generation with real-time interactive tutoring through photorealistic avatars, using a Databricks-native architecture for optimal scalability and analytics.

## Core Architecture

### Technology Stack

**Frontend:**
- React 19.2.0 + TypeScript 5.8.2
- Vite 6.2.0 for build tooling
- Tailwind CSS for styling
- LiveKit WebRTC for real-time communication
- IndexedDB for offline support
- Tableau Embedded Analytics for data visualization

**Backend:**
- Python 3.9+ with FastAPI
- Databricks Delta Lake as primary data store (NOT PostgreSQL)
- Redis for caching and session management
- S3 for file storage only
- Async/await patterns throughout
- Circuit breakers and retry logic for resilience
- Bulkhead pattern for resource isolation

**AI Services:**
- Google Gemini 2.0 Flash for course generation and tutoring
- Deepgram Nova-3 for speech-to-text
- Cartesia Sonic for text-to-speech with voice cloning
- Hedra for photorealistic avatar video generation
- LiveKit Agents for real-time AI tutoring sessions
- GitHub Copilot Enterprise for AI-assisted development
- MCP Server for AI agent orchestration (future)

**Data & Analytics:**
- Databricks Delta Lake with Z-ordering and auto-optimize
- Databricks SQL Serverless for cost-effective queries
- Unity Catalog for data governance and row-level security
- MLflow for AI model management and experimentation
- Delta Live Tables for real-time data processing
- Tableau Cloud for business intelligence and dashboards

**Monitoring & Observability:**
- Datadog APM for distributed tracing and performance monitoring
- Datadog Infrastructure Monitoring for resource tracking
- Datadog Log Management for centralized logging
- Custom dashboards for tenant-specific metrics
- Automated alerting with PagerDuty integration

**Infrastructure:**
- AWS ECS Fargate for containerized services
- Terraform for infrastructure as code
- Multi-region deployment for high availability
- Automated failover and disaster recovery
- Health checks and readiness probes

## Multi-Tenant Architecture Requirements

### 1. Complete Tenant Isolation

**Database Layer (Databricks Delta Lake):**
- ALL tables partitioned by `tenant_id`
- Unity Catalog row-level security policies
- NO cross-tenant data access ever
- Every query MUST include tenant_id filtering

**API Layer:**
- Tenant context middleware on all endpoints
- JWT tokens include tenant_id
- Validate tenant association on every request
- Return 403 for cross-tenant access attempts

**Storage Layer:**
- S3 paths: `tenants/{tenant_id}/...`
- Tenant-prefixed cache keys in Redis
- Isolated file storage per tenant

**Service Layer:**
- All service methods require `tenant_id` parameter
- Tenant-aware rate limiting
- Per-tenant usage tracking
- Isolated AI service configurations

### 2. Core Multi-Tenant Services

**Tenant Management:**
```python
# backend/app/services/tenant_service.py
class TenantService:
    async def create_tenant(tenant_data) -> Tenant
    async def get_tenant(tenant_id) -> Tenant
    async def get_tenant_by_domain(domain) -> Tenant
    async def update_tenant_settings(tenant_id, settings)
    async def deactivate_tenant(tenant_id)
```

**User Management:**
```python
# backend/app/services/user_service.py
class UserService:
    async def create_user(tenant_id, user_data) -> User
    async def get_user(tenant_id, user_id) -> User
    async def list_users(tenant_id) -> List[User]
    async def update_user(tenant_id, user_id, updates)
    async def delete_user(tenant_id, user_id)
```

**Usage Tracking:**
```python
# backend/app/services/usage_tracking_service.py
class UsageTrackingService:
    async def record_api_call(tenant_id, endpoint, duration)
    async def record_ai_usage(tenant_id, service, tokens, cost)
    async def record_storage_usage(tenant_id, bytes_used)
    async def get_usage_summary(tenant_id, period) -> UsageSummary
```

**Rate Limiting:**
```python
# backend/app/services/rate_limiting_service.py
class TenantRateLimitingService:
    async def check_limit(tenant_id, user_id, action) -> RateLimitResult
    async def get_tenant_rate_limits(tenant_id, plan) -> Dict
    def _get_rate_limit_key(tenant_id, action, window) -> str
```

### 3. AI Service Integration

**AI Service Proxy:**
```python
# backend/app/services/ai_service_proxy.py
class AIServiceProxy:
    async def generate_course(tenant_id, prompt) -> CourseContent
    async def generate_tutoring_response(tenant_id, context) -> Response
    async def generate_avatar_video(tenant_id, script) -> VideoURL
    # All methods track usage and enforce rate limits
```

**Tenant-Aware AI Service:**
```python
# backend/app/services/tenant_aware_ai_service.py
class TenantAwareAIService:
    async def get_tenant_ai_config(tenant_id) -> AIConfig
    async def validate_tenant_and_user(tenant_id, user_id)
    async def check_rate_limits(tenant_id, user_id, operation)
    async def record_ai_usage(tenant_id, service, metrics)
```

### 4. Databricks Integration (Optimized)

**Databricks Service:**
```python
# backend/app/services/databricks_service.py
class DatabricksService:
    async def execute_query(query, params) -> Results
    async def create_tenant(tenant_data) -> Tenant
    async def provision_tenant_catalog(tenant_id)
    async def record_usage(usage_data)
    async def get_tenant_analytics(tenant_id) -> Analytics
    async def optimize_tables() -> OptimizationResults
    async def get_ml_insights(tenant_id) -> MLInsights
```

**Optimized Delta Lake Table Structure:**
```sql
-- Tenants table with auto-optimize
CREATE TABLE momteach_platform.production.tenants (
    id STRING,
    name STRING,
    domain STRING,
    subscription_plan STRING,
    is_active BOOLEAN,
    created_at TIMESTAMP
) USING DELTA 
PARTITIONED BY (id)
TBLPROPERTIES (
    'delta.autoOptimize.optimizeWrite' = 'true',
    'delta.autoOptimize.autoCompact' = 'true'
);

-- Users table with Z-ordering
CREATE TABLE momteach_platform.production.users (
    id STRING,
    tenant_id STRING,
    email STRING,
    password_hash STRING,
    role STRING,
    is_active BOOLEAN,
    created_at TIMESTAMP
) USING DELTA 
PARTITIONED BY (tenant_id)
TBLPROPERTIES (
    'delta.autoOptimize.optimizeWrite' = 'true',
    'delta.autoOptimize.autoCompact' = 'true'
);

-- Optimize with Z-ordering for common queries
OPTIMIZE momteach_platform.production.users
ZORDER BY (email, role, is_active);

-- Usage metrics with liquid clustering
CREATE TABLE momteach_platform.production.usage_metrics (
    id STRING,
    tenant_id STRING,
    user_id STRING,
    metric_type STRING,
    value DOUBLE,
    recorded_at TIMESTAMP
) USING DELTA
CLUSTER BY (tenant_id, DATE(recorded_at))
TBLPROPERTIES (
    'delta.autoOptimize.optimizeWrite' = 'true',
    'delta.autoOptimize.autoCompact' = 'true'
);

-- Unity Catalog row-level security
CREATE FUNCTION tenant_access_filter(tenant_id STRING)
RETURNS BOOLEAN
RETURN current_user() = CONCAT('tenant_', tenant_id) OR is_member('platform_admins');

ALTER TABLE momteach_platform.production.users
SET ROW FILTER tenant_access_filter(tenant_id);
```

### 5. Security Features

**AWS Credentials Management:**
- Encrypted storage using Fernet encryption
- Per-tenant AWS credentials
- Secure key rotation support
- Audit logging for all access

**Stripe Integration:**
- Super admin only access
- Encrypted API keys
- Webhook signature verification
- Multi-tenant billing support

**Authentication:**
- JWT-based authentication
- Tenant domain validation
- Role-based access control (RBAC)
- API key management per tenant

**Resilience Patterns:**
- Circuit breakers for all external services
- Retry logic with exponential backoff
- Bulkhead pattern for resource isolation
- Health checks and readiness probes
- Graceful degradation strategies

### 6. Monitoring and Observability (Datadog)

**Application Performance Monitoring:**
```python
# backend/app/main.py
from ddtrace import tracer, patch_all
from ddtrace.contrib.fastapi import TraceMiddleware

# Enable automatic instrumentation
patch_all()

app = FastAPI()
app.add_middleware(TraceMiddleware, service="momteach-api")

# Custom tenant-aware tracing
@tracer.wrap(service="tenant-service", resource="create_tenant")
async def create_tenant(tenant_data: TenantCreateRequest):
    span = tracer.current_span()
    span.set_tag("tenant.name", tenant_data.name)
    span.set_tag("tenant.plan", tenant_data.subscription_plan)
    # ... implementation
```

**Monitoring Features:**
- Distributed tracing across all services
- Real-time performance metrics per tenant
- Error tracking with stack traces
- Infrastructure monitoring (CPU, memory, disk, network)
- Log aggregation and analysis
- Custom dashboards for platform health
- Automated alerting with PagerDuty integration

**Key Metrics Tracked:**
- API response times (p50, p95, p99)
- Error rates by endpoint and tenant
- Databricks query performance
- AI service latency and costs
- Resource utilization per tenant
- Cache hit rates
- Queue depths and processing times

### 7. Business Intelligence (Tableau)

**Tableau Integration:**
```python
# backend/app/services/tableau_service.py
class TableauIntegrationService:
    async def provision_tenant_workspace(tenant_id: UUID):
        """Create tenant-specific Tableau workspace with RLS"""
        workspace = await tableau_client.create_workspace(
            name=f"tenant_{tenant_id}",
            row_level_security=f"tenant_id = '{tenant_id}'"
        )
        return workspace
    
    async def publish_dashboard(tenant_id: UUID, dashboard_type: str):
        """Publish pre-built dashboard for tenant"""
        await tableau_client.publish(
            workspace_id=f"tenant_{tenant_id}",
            template=dashboard_templates[dashboard_type],
            data_source=databricks_connection
        )
```

**Pre-Built Dashboards:**
1. **Tenant Usage Analytics**
   - Active users over time
   - Course generation trends
   - AI tutoring session metrics
   - Storage and compute usage
   - Cost breakdown by service

2. **Student Progress Dashboard**
   - Learning outcomes by subject
   - Engagement metrics
   - Quiz performance trends
   - Time spent in tutoring sessions

3. **AI Performance Dashboard**
   - Model accuracy and latency
   - Token usage and costs
   - Error rates by service
   - A/B test results

4. **Platform Health Dashboard**
   - System uptime and availability
   - API response times
   - Error rates by endpoint
   - Resource utilization

**Embedded Analytics:**
```typescript
// frontend/src/components/EmbeddedTableauDashboard.tsx
import { TableauViz } from '@tableau/embedding-api';

export const EmbeddedTableauDashboard: React.FC<Props> = ({
  tenantId,
  dashboardType
}) => {
  const vizUrl = `https://tableau.momteach.ai/views/tenant_${tenantId}/${dashboardType}`;
  
  return (
    <TableauViz
      src={vizUrl}
      toolbar="hidden"
      device="desktop"
    />
  );
};
```

## Educational Platform Features

### 1. AI Course Generation

**Features:**
- Curriculum-aligned K-12 content
- Multi-chapter lesson structure
- H5P interactive activities (quizzes, drag-drop, fill-in-blank)
- OER (Open Educational Resources) integration
- Background generation with progress tracking
- Tenant-specific content customization

**Course Creation Page (`/courses/new`):**
```typescript
// frontend/src/pages/CourseCreationPage.tsx
interface CourseFormData {
  title: string;
  subject: string;
  gradeLevel: number;
  learningObjectives: string;
  duration: number;
  curriculum: string;
}

// Features:
- Subject selection (Math, Science, English, etc.)
- Grade level slider (1-12)
- Curriculum standard selection (Common Core, NGSS, etc.)
- Learning objectives input
- Course duration configuration
- Real-time AI generation with progress tracking
```

**Implementation:**
```python
# Course generation with tenant isolation
async def generate_course(tenant_id: UUID, prompt: str):
    # Get tenant AI config
    config = await ai_service.get_tenant_ai_config(tenant_id)
    
    # Check rate limits
    await rate_limiter.check_limit(tenant_id, "course_generation")
    
    # Generate course with circuit breaker
    @circuit_breaker
    async def _generate():
        return await gemini_service.generate(prompt, config)
    
    course = await _generate()
    
    # Store with tenant isolation
    await storage.save_course(tenant_id, course)
    
    # Track usage
    await usage_tracker.record_ai_usage(tenant_id, "gemini", tokens, cost)
    
    return course
```

### 2. Interactive AI Tutoring

**Features:**
- Real-time voice conversations with AI
- Photorealistic avatar video generation
- LiveKit-based WebRTC communication
- Multi-tenant session isolation
- Session recording and analytics
- Real-time transcript display

**Tutorial Page (`/tutorial?courseId=xxx`):**
```typescript
// frontend/src/pages/TutorialPage.tsx
interface TutorialSession {
  id: string;
  courseId: string;
  courseName: string;
  status: 'connecting' | 'active' | 'ended';
  avatarVideoUrl?: string;
  roomName?: string;
}

// Features:
- Photorealistic avatar video display
- Voice interaction controls (mute/unmute)
- Video controls (enable/disable)
- Real-time conversation transcript
- Text chat interface
- Session management (start/end)
```

**Implementation:**
```python
# LiveKit agent with tenant awareness
class TutoringAgent:
    async def start_session(self, tenant_id: UUID, user_id: UUID, course_id: UUID):
        # Validate tenant and user
        await validate_tenant_and_user(tenant_id, user_id)
        
        # Create tenant-scoped room
        room_name = f"tenant_{tenant_id}_session_{session_id}"
        
        # Initialize AI services with tenant config
        config = await get_tenant_ai_config(tenant_id)
        
        # Start tutoring session with circuit breaker
        @circuit_breaker
        async def _start():
            return await livekit_agent.join_room(room_name, config)
        
        session = await _start()
        
        # Track usage
        await usage_tracker.record_tutoring_session(tenant_id, user_id, session.id)
        
        return session
```

### 3. Avatar Management

**Features:**
- Custom avatar image upload per tenant
- Voice sample upload for cloning
- Tenant-isolated avatar storage
- Avatar video generation tracking

**Storage Structure:**
```
s3://bucket/tenants/{tenant_id}/avatars/
  ├── images/{user_id}/avatar.jpg
  ├── voices/{user_id}/sample.wav
  └── videos/{session_id}/video.mp4
```

### 4. Frontend Routes

**Public Routes:**
- `/` - Landing page (redirects to login or dashboard)
- `/login` - User authentication
- `/forgot-password` - Password recovery
- `/terms` - Terms of service
- `/privacy` - Privacy policy
- `/help` - Help center
- `/contact` - Contact page

**Protected Routes (Authenticated Users):**
- `/dashboard` - Main dashboard with course overview
- `/courses/new` - AI course creation page
- `/tutorial?courseId=xxx` - Interactive tutoring session
- `/settings` - Account settings
- `/billing` - Billing management (admin only)
- `/tenant` - Tenant management (admin only)
- `/users` - User management (admin only)
- `/ai-usage` - AI usage analytics (admin only)
- `/super-admin` - Platform administration (superadmin only)

## Educational Platform Features

### 1. AI Course Generation

**Features:**
- Curriculum-aligned K-12 content
- Multi-chapter lesson structure
- H5P interactive activities (quizzes, drag-drop, fill-in-blank)
- OER (Open Educational Resources) integration
- Background generation with progress tracking
- Tenant-specific content customization

**Implementation:**
```python
# Course generation with tenant isolation
async def generate_course(tenant_id: UUID, prompt: str):
    # Get tenant AI config
    config = await ai_service.get_tenant_ai_config(tenant_id)
    
    # Check rate limits
    await rate_limiter.check_limit(tenant_id, "course_generation")
    
    # Generate course
    course = await gemini_service.generate(prompt, config)
    
    # Store with tenant isolation
    await storage.save_course(tenant_id, course)
    
    # Track usage
    await usage_tracker.record_ai_usage(tenant_id, "gemini", tokens, cost)
    
    return course
```

### 2. Interactive AI Tutoring

**Features:**
- Real-time voice conversations with AI
- Photorealistic avatar video generation
- LiveKit-based WebRTC communication
- Multi-tenant session isolation
- Session recording and analytics

**Implementation:**
```python
# LiveKit agent with tenant awareness
class TutoringAgent:
    async def start_session(tenant_id: UUID, user_id: UUID):
        # Validate tenant and user
        await validate_tenant_and_user(tenant_id, user_id)
        
        # Create tenant-scoped room
        room_name = f"tenant_{tenant_id}_session_{session_id}"
        
        # Initialize AI services with tenant config
        config = await get_tenant_ai_config(tenant_id)
        
        # Start tutoring session
        await livekit_agent.join_room(room_name, config)
```

### 3. Avatar Management

**Features:**
- Custom avatar image upload per tenant
- Voice sample upload for cloning
- Tenant-isolated avatar storage
- Avatar video generation tracking

**Storage Structure:**
```
s3://bucket/tenants/{tenant_id}/avatars/
  ├── images/{user_id}/avatar.jpg
  ├── voices/{user_id}/sample.wav
  └── videos/{session_id}/video.mp4
```

## Testing Requirements

### 1. Property-Based Testing with Hypothesis

**Tenant Isolation Properties:**
```python
from hypothesis import given, strategies as st

@given(
    tenant_id=st.uuids(),
    other_tenant_id=st.uuids(),
    user_data=st.builds(UserCreateRequest)
)
async def test_tenant_isolation_property(tenant_id, other_tenant_id, user_data):
    """Property: Users in one tenant are never accessible from another"""
    assume(tenant_id != other_tenant_id)
    
    # Create user in tenant1
    user = await user_service.create_user(tenant_id, user_data)
    
    # Verify accessible in correct tenant
    found = await user_service.get_user(tenant_id, user.id)
    assert found is not None
    
    # Verify NOT accessible from other tenant
    with pytest.raises(UserNotFoundError):
        await user_service.get_user(other_tenant_id, user.id)
```

### 2. Integration Tests

**Test Structure:**
```
tests/
├── integration/
│   ├── test_api_tenant_isolation.py
│   ├── test_ai_service_proxy_integration.py
│   ├── test_tenant_aware_ai_service.py
│   ├── test_aws_config_api.py
│   └── test_stripe_admin_api.py
├── property/
│   ├── test_tenant_isolation.py
│   ├── test_ai_service_proxy_properties.py
│   └── test_stripe_security_properties.py
└── unit/
    ├── test_services/
    ├── test_models/
    └── test_api/
```

### 3. Test Coverage Requirements

- Unit tests: 90% code coverage minimum
- Property tests: All critical business logic
- Integration tests: All API endpoints
- Security tests: All authentication/authorization paths

## Project Structure

```
momteach-ai-platform/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── v1/
│   │   │   │   ├── auth.py
│   │   │   │   ├── users.py
│   │   │   │   ├── tenants.py
│   │   │   │   ├── ai_services.py
│   │   │   │   ├── aws_config.py
│   │   │   │   └── stripe_admin.py
│   │   │   └── dependencies.py
│   │   ├── core/
│   │   │   ├── database.py
│   │   │   ├── security.py
│   │   │   └── exceptions.py
│   │   ├── middleware/
│   │   │   └── tenant_middleware.py
│   │   ├── models/
│   │   │   ├── tenant.py
│   │   │   ├── user.py
│   │   │   ├── aws_config.py
│   │   │   ├── stripe_config.py
│   │   │   └── tenant_ai_config.py
│   │   ├── schemas/
│   │   │   ├── tenant.py
│   │   │   ├── user.py
│   │   │   ├── ai_config.py
│   │   │   ├── aws_config.py
│   │   │   └── stripe_config.py
│   │   ├── services/
│   │   │   ├── tenant_service.py
│   │   │   ├── user_service.py
│   │   │   ├── ai_service_proxy.py
│   │   │   ├── tenant_aware_ai_service.py
│   │   │   ├── databricks_service.py
│   │   │   ├── usage_tracking_service.py
│   │   │   ├── rate_limiting_service.py
│   │   │   ├── storage_service.py
│   │   │   ├── aws_credentials_service.py
│   │   │   ├── stripe_service.py
│   │   │   └── cache_service.py
│   │   └── main.py
│   ├── agent.py (LiveKit agent)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   │   ├── LoginPage.tsx
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── CourseCreationPage.tsx
│   │   │   ├── TutorialPage.tsx
│   │   │   ├── TenantManagementPage.tsx
│   │   │   ├── UserManagementPage.tsx
│   │   │   ├── SuperAdminPage.tsx
│   │   │   ├── AIUsageDashboardPage.tsx
│   │   │   ├── AccountSettingsPage.tsx
│   │   │   └── BillingPage.tsx
│   │   ├── services/
│   │   ├── stores/
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── terraform/
│   ├── main.tf
│   ├── variables.tf
│   ├── outputs.tf
│   └── modules/
│       └── ecs/
├── database/
│   ├── migrations/
│   └── schema.sql
├── tests/
│   ├── integration/
│   ├── property/
│   ├── unit/
│   └── conftest.py
├── scripts/
│   ├── setup-databricks-workspace.py
│   ├── setup-aws-encryption.py
│   └── deploy-production.sh
├── docs/
│   ├── API.md
│   ├── DATABRICKS_NATIVE_ARCHITECTURE.md
│   └── DEPLOYMENT.md
├── .kiro/
│   ├── specs/
│   │   └── momteach-ai-platform-sdlc/
│   │       ├── requirements.md
│   │       ├── design.md
│   │       └── tasks.md
│   └── steering/
│       ├── project-context.md
│       ├── multi-tenant-development.md
│       ├── databricks-native-development.md
│       └── testing-standards.md
├── startup-simple.sh
├── stop-services.sh
└── README.md
```

## Environment Configuration

### Backend (.env)
```bash
# Database
DATABASE_URL=sqlite+aiosqlite:///./aitutor.db  # Dev only
REDIS_URL=redis://localhost:6379

# Databricks
DATABRICKS_SERVER_HOSTNAME=your-workspace.cloud.databricks.com
DATABRICKS_HTTP_PATH=/sql/1.0/warehouses/your-warehouse-id
DATABRICKS_ACCESS_TOKEN=your-access-token
DATABRICKS_CATALOG=momteach_platform
DATABRICKS_SCHEMA=production

# Security
JWT_SECRET_KEY=your-jwt-secret-key
STRIPE_ENCRYPTION_KEY=your-stripe-encryption-key

# AI Services
GOOGLE_API_KEY=your_gemini_api_key
DEEPGRAM_API_KEY=your_deepgram_api_key
CARTESIA_API_KEY=your_cartesia_api_key
HEDRA_API_KEY=your_hedra_api_key

# LiveKit
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_livekit_api_key
LIVEKIT_API_SECRET=your_livekit_api_secret

# AWS
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_REGION=us-east-1

# Stripe (Super Admin)
STRIPE_PUBLISHABLE_KEY=pk_test_your_key
STRIPE_SECRET_KEY=sk_test_your_key
STRIPE_WEBHOOK_SECRET=whsec_your_secret

# Datadog Monitoring
DATADOG_API_KEY=your_datadog_api_key
DATADOG_APP_KEY=your_datadog_app_key
DATADOG_SITE=datadoghq.com
DD_SERVICE=momteach-api
DD_ENV=production
DD_VERSION=1.0.0

# Tableau Integration
TABLEAU_SERVER_URL=https://tableau.momteach.ai
TABLEAU_SITE_ID=momteach
TABLEAU_USERNAME=admin@momteach.ai
TABLEAU_PASSWORD=your_tableau_password
TABLEAU_API_VERSION=3.19

# Resilience Configuration
CIRCUIT_BREAKER_FAILURE_THRESHOLD=5
CIRCUIT_BREAKER_RECOVERY_TIMEOUT=60
RETRY_MAX_ATTEMPTS=3
RETRY_BACKOFF_MULTIPLIER=2
BULKHEAD_MAX_CONCURRENT=10
```

### Frontend (.env.local)
```bash
VITE_API_URL=http://localhost:8000
VITE_BACKEND_URL=http://localhost:8000
VITE_LIVEKIT_URL=wss://your-project.livekit.cloud
VITE_ENVIRONMENT=development
VITE_ENABLE_MULTI_TENANT=true
VITE_ENABLE_AI_TUTORING=true
VITE_ENABLE_STRIPE_BILLING=true
VITE_TABLEAU_EMBEDDED=true
VITE_DATADOG_RUM_APPLICATION_ID=your_rum_app_id
VITE_DATADOG_RUM_CLIENT_TOKEN=your_rum_client_token
```

## Critical Development Rules

### 1. Multi-Tenant Development Guidelines

**ALWAYS:**
- Include `tenant_id` in ALL database queries
- Validate tenant context in EVERY API endpoint
- Use tenant-prefixed cache keys and file paths
- Filter data by tenant_id before returning
- Log tenant context in all operations
- Wrap external service calls with circuit breakers
- Implement retry logic for transient failures
- Add distributed tracing spans for monitoring

**NEVER:**
- Allow cross-tenant data access
- Return data without tenant filtering
- Use global rate limits (always per-tenant)
- Store files without tenant prefix
- Expose tenant information in error messages
- Make external calls without timeout and retry
- Skip health checks in critical paths

### 2. Databricks-Native Patterns

**Use Databricks for:**
- All operational data storage
- Analytics and reporting
- Usage tracking and metrics
- ML model training and inference

**Optimization Requirements:**
- Enable auto-optimize on all Delta tables
- Use Z-ordering for frequently queried columns
- Implement liquid clustering for dynamic workloads
- Apply Unity Catalog row-level security
- Use Databricks SQL Serverless for cost efficiency

**Use Redis ONLY for:**
- Session management
- Caching with TTL
- Rate limiting counters

**Use S3 ONLY for:**
- File storage (avatars, videos, course content)
- With tenant-prefixed paths

### 3. Testing Standards

**Property-Based Testing:**
- Use Hypothesis for universal properties
- Test tenant isolation exhaustively
- Generate diverse test scenarios
- Validate correctness across all inputs

**Integration Testing:**
- Test complete API workflows
- Validate multi-tenant isolation
- Test AI service integration
- Verify security boundaries
- Test circuit breaker behavior
- Validate retry logic

### 4. Resilience Patterns (Fool-Proof Architecture)

**Circuit Breaker Pattern:**
```python
from circuitbreaker import circuit

@circuit(failure_threshold=5, recovery_timeout=60)
async def call_external_service():
    # Service call with automatic circuit breaking
    pass
```

**Retry with Exponential Backoff:**
```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
async def resilient_api_call():
    # Automatic retry with backoff
    pass
```

**Bulkhead Pattern:**
```python
import asyncio

class Bulkhead:
    def __init__(self, max_concurrent: int = 10):
        self.semaphore = asyncio.Semaphore(max_concurrent)
    
    async def execute(self, func):
        async with self.semaphore:
            return await func()
```

**Health Checks:**
```python
@router.get("/health/ready")
async def readiness_check():
    checks = {
        "databricks": await check_databricks(),
        "redis": await check_redis(),
        "s3": await check_s3(),
        "ai_services": await check_ai_services()
    }
    all_healthy = all(checks.values())
    return {"status": "ready" if all_healthy else "not_ready", "checks": checks}
```

### 5. Monitoring and Observability

**Distributed Tracing:**
```python
from ddtrace import tracer

@tracer.wrap(service="course-service", resource="generate_course")
async def generate_course(tenant_id: UUID, prompt: str):
    span = tracer.current_span()
    span.set_tag("tenant_id", str(tenant_id))
    span.set_tag("prompt_length", len(prompt))
    # ... implementation
```

**Structured Logging:**
```python
import logging

logger = logging.getLogger(__name__)

def log_with_context(tenant_id: UUID, message: str, **kwargs):
    logger.info(
        message,
        extra={
            "tenant_id": str(tenant_id),
            "trace_id": tracer.current_span().trace_id,
            **kwargs
        }
    )
```

**Custom Metrics:**
```python
from datadog import statsd

# Track tenant-specific metrics
statsd.increment('course.generated', tags=[f'tenant:{tenant_id}'])
statsd.histogram('ai.latency', duration_ms, tags=[f'service:gemini'])
statsd.gauge('tenant.active_users', user_count, tags=[f'tenant:{tenant_id}'])
```

### 6. Agentic Coding with GitHub Copilot

**Custom Instructions:**
```yaml
# .github/copilot-instructions.md
- Always include tenant_id in database queries
- Use async/await for all I/O operations
- Follow multi-tenant development guidelines
- Include property-based tests with Hypothesis
- Use Databricks for all data operations
- Apply tenant isolation patterns
- Wrap external calls with circuit breakers
- Add distributed tracing spans
- Include comprehensive error handling
```

**Code Review Automation:**
- AI-powered code review for every PR
- Automatic tenant isolation validation
- Security vulnerability detection
- Performance optimization suggestions
- Test coverage analysis

## Startup Scripts

### startup-simple.sh
```bash
#!/bin/bash
# Start all services in proper order:
# 1. Backend API (wait for health check)
# 2. LiveKit Agent
# 3. Frontend (only after backend is healthy)

# Kill existing processes on ports 3000, 5173, 8000
# Start backend: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
# Start agent: python agent.py start
# Start frontend: npm run dev
```

## Success Criteria

### Functional Requirements
- ✅ Complete tenant isolation (zero cross-tenant access)
- ✅ AI course generation with tenant customization
- ✅ Real-time AI tutoring with avatars
- ✅ Usage tracking and billing per tenant
- ✅ Rate limiting per tenant and user
- ✅ Secure credential management (AWS, Stripe)

### Technical Requirements
- ✅ 60+ integration tests passing (68%+ pass rate)
- ✅ Property-based tests for tenant isolation
- ✅ Databricks Delta Lake as primary data store
- ✅ Sub-200ms API response times (95th percentile)
- ✅ Support 1000+ concurrent tenants
- ✅ 99.9% uptime with proper failover

### Security Requirements
- ✅ Encrypted credentials at rest
- ✅ JWT-based authentication
- ✅ Row-level security in Databricks
- ✅ Audit logging for all operations
- ✅ FERPA/COPPA compliance support

## Implementation Priority

1. **Phase 1: Core Multi-Tenant Infrastructure (Months 1-2)**
   - Databricks workspace setup with optimization
   - Tenant and user management
   - Authentication and authorization
   - Basic API endpoints
   - Circuit breakers and retry logic
   - Health checks and readiness probes
   - Datadog APM integration
   - GitHub Copilot setup

2. **Phase 2: AI Service Integration (Months 3-4)**
   - AI service proxy with resilience patterns
   - Tenant-aware AI service
   - Usage tracking in Databricks
   - Rate limiting with bulkheads
   - MLflow for model management
   - Advanced Datadog dashboards
   - Tableau workspace setup

3. **Phase 3: Educational Features (Months 5-6)**
   - Course generation with fallbacks
   - Interactive tutoring
   - Avatar management
   - Content storage
   - Embedded Tableau analytics
   - Pre-built dashboard templates

4. **Phase 4: Billing and Analytics (Months 7-8)**
   - Stripe integration
   - Usage analytics with Tableau
   - Billing automation
   - Reporting dashboards
   - Cross-tenant benchmarking
   - Cost optimization

5. **Phase 5: Production Deployment (Months 9-10)**
   - Terraform infrastructure
   - CI/CD pipelines with automated testing
   - Multi-region deployment
   - Chaos engineering validation
   - Monitoring and alerting
   - Documentation and runbooks

6. **Phase 6: Advanced Features (Future)**
   - MCP Server for agent orchestration
   - Advanced ML personalization
   - Predictive analytics
   - Automated insights generation
   - Multi-agent collaboration workflows

## Key Success Metrics

- **Test Coverage**: 60/88 integration tests passing (68%)
- **Service Health**: Backend, Frontend, and Agent all running
- **API Response**: Health endpoint responding correctly
- **Tenant Isolation**: All isolation tests passing
- **Multi-Tenant Features**: All endpoints operational
- **Databricks Performance**: Query latency <500ms (p95)
- **System Uptime**: 99.9% availability target
- **Monitoring Coverage**: 100% of services instrumented with Datadog
- **Error Rate**: <0.1% across all endpoints
- **AI Service Latency**: <2s for course generation, <500ms for tutoring
- **Cost Efficiency**: Databricks SQL Serverless reduces query costs by 50-70%
- **Developer Productivity**: 30-40% improvement with GitHub Copilot
- **MTTR**: <15 minutes with comprehensive monitoring and alerting

## Technology Enhancement Summary

### Implemented Technologies
1. **Databricks Optimization**: Z-ordering, auto-optimize, Unity Catalog RLS, MLflow
2. **Datadog Monitoring**: APM, infrastructure monitoring, log management, custom dashboards
3. **Tableau Analytics**: Embedded dashboards, tenant-specific analytics, self-service BI
4. **Resilience Patterns**: Circuit breakers, retry logic, bulkheads, health checks
5. **GitHub Copilot**: AI-assisted development, automated code review, test generation

### Future Technologies (Phase 6)
1. **MCP Server**: AI agent orchestration and multi-agent workflows
2. **Chaos Engineering**: Proactive resilience testing and validation
3. **Advanced ML**: Predictive analytics and automated insights

### Cost-Benefit Analysis
- **Monthly Technology Cost**: ~$3,800 (Datadog $600, Tableau $2,200, Copilot $400, Other $600)
- **Annual Technology Cost**: ~$45,600
- **Expected Annual Benefit**: ~$395,000 (productivity, uptime, optimization, retention)
- **ROI**: 767%
- **Payback Period**: 1.4 months

---

**This enhanced prompt provides everything needed to regenerate the MomTeach AI Platform from scratch with:**
- Complete multi-tenant architecture with Databricks optimization
- Production-grade monitoring and observability with Datadog
- Business intelligence and analytics with Tableau
- Fool-proof architecture with comprehensive resilience patterns
- AI-assisted development with GitHub Copilot
- Comprehensive testing with property-based validation
- Future-ready for MCP Server and advanced AI orchestration
