# MomTeach AI Platform - Spec Overview

**Version**: 2.0  
**Status**: Ready for Implementation  
**Architecture**: MCP Control Plane + ABAC + KMS + Databricks + Stripe

---

## Spec Structure

This spec follows the **requirements-first workflow** with three core documents:

### 1. [requirements.md](./requirements.md)
Complete functional and non-functional requirements including:
- User personas (School Admin, Teacher, Student, Superadmin)
- User stories with acceptance criteria
- Functional requirements (Authentication, Tenant Management, Subscription, Course Studio, Avatar Studio, Live Tutoring, Analytics, GDPR)
- Non-functional requirements (Performance, Scalability, Security, Availability, Compliance, Accessibility)
- Success metrics and risk mitigation

### 2. [design.md](./design.md)
Technical architecture and implementation design including:
- Data models (Databricks Delta Lake tables, S3 structure)
- API design (Authentication, Tenant Management, Course, Avatar, Tutoring, Billing, GDPR endpoints)
- MCP workflows (Course Generation, Avatar Video Generation, PII Scanning, Data Export, Data Deletion)
- Security design (Tenant isolation, Authentication & Authorization, Encryption)
- Performance optimization (Database, Caching, Rate Limiting)
- Monitoring & observability
- Testing strategy
- Deployment strategy
- Correctness properties (Tenant Isolation, Quota Enforcement, Audit Logging, GDPR Compliance)

### 3. [tasks.md](./tasks.md)
12-week implementation plan with 27 task groups organized into 7 phases:
- **Phase 1**: Foundation & Infrastructure (Weeks 1-2)
- **Phase 2**: MCP Control Plane (Weeks 3-4)
- **Phase 3**: Stripe Integration (Weeks 5-6)
- **Phase 4**: Core Features (Weeks 7-8)
- **Phase 5**: UI/UX Implementation (Weeks 9-10)
- **Phase 6**: GDPR Compliance (Week 11)
- **Phase 7**: Testing & Quality Assurance (Week 12)

---

## Supporting Infrastructure

### Agent Hooks (`.kiro/hooks/`)

Four specialized hooks for automated validation:

1. **ui-component-validation.kiro.hook**
   - Validates UI components for accessibility and design system compliance
   - Triggers on: File edits to `*.tsx`, `*.jsx` files
   - Checks: WCAG 2.1 AA compliance, design system adherence, responsive design

2. **mcp-workflow-validation.kiro.hook**
   - Validates MCP workflows for tenant isolation and audit logging
   - Triggers on: File edits to `backend/app/services/*`, `backend/app/api/*`
   - Checks: Tenant context propagation, quota enforcement, audit logging

3. **gdpr-compliance-check.kiro.hook**
   - Checks code for GDPR compliance requirements
   - Triggers on: File edits to `backend/app/services/*`, `backend/app/models/*`
   - Checks: Data minimization, encryption, audit trails, retention policies

4. **quota-enforcement-check.kiro.hook**
   - Ensures quota checks for expensive operations
   - Triggers on: File edits to `backend/app/api/*`, `backend/app/services/*`
   - Checks: Quota validation before operations, usage recording, upgrade prompts

### Steering Files (`.kiro/steering/`)

Two comprehensive development guidelines:

1. **ui-ux-development.md**
   - Design system (colors, typography, components)
   - Component patterns (Tenant Context Header, Quota Progress Bars, MCP Workflow Progress)
   - Accessibility requirements (keyboard navigation, screen reader support, color contrast)
   - Responsive design (breakpoints, mobile adaptations)
   - Performance optimization (bundle optimization, runtime performance)
   - Testing patterns (component tests, accessibility tests)
   - Common patterns (loading states, error states, empty states)
   - Tenant isolation in UI
   - MCP workflow integration
   - Best practices

2. **mcp-development.md**
   - MCP-first architecture principles
   - MCP Gateway implementation (JWT authentication, request routing)
   - Tenant Guard implementation (hard wall enforcement, atomic quota reservation)
   - MCP tool adapters (DatabricksTool, S3MediaTool, LiveKitTokenTool, VideoGenTool)
   - MCP workflow patterns (Course Generation, PII Scanning)
   - Error handling (fail-closed behavior)
   - Testing MCP workflows (unit tests, property-based tests)
   - Best practices and common pitfalls

### MCP Servers (`.kiro/settings/mcp.json`)

Six configured MCP servers for development and production:

1. **sqlite-tools**
   - Local database operations
   - Database: `./aitutor.db`
   - Auto-approved: read-query, list-tables, describe-table

2. **powerpoint**
   - Presentation generation for documentation
   - Auto-approved: create_presentation, add_slide, save_presentation

3. **aws-diagrams**
   - Architecture diagram generation
   - Auto-approved: generate_diagram, get_diagram_examples, list_icons

4. **aws-docs**
   - AWS documentation access
   - Auto-approved: search_documentation, read_documentation

5. **web-search**
   - Web search capabilities (Brave Search)
   - Requires: BRAVE_API_KEY environment variable
   - Auto-approved: brave_web_search

6. **github-tools** (disabled by default)
   - GitHub repository operations
   - Requires: GITHUB_PERSONAL_ACCESS_TOKEN environment variable
   - Auto-approved: search_repositories, get_file_contents, list_issues

---

## Key Architecture Principles

### 1. MCP-First Architecture
All AI workflows MUST go through the MCP Control Plane. Direct API calls to AI services are prohibited. This provides:
- Centralized control for all AI operations
- Automatic audit trail for every AI call
- Tenant isolation enforced at the MCP layer
- Cost control with quota checks before execution
- Fail-safe behavior (fail closed on any violation)

### 2. Tenant Isolation
Complete isolation at every layer:
- **Database**: Row-Level Security (RLS) on all Databricks tables
- **Storage**: ABAC with IAM session tags for S3 access
- **Real-Time**: LiveKit rooms scoped to tenant
- **UI**: Tenant context always visible in header
- **API**: All queries filtered by tenant_id

### 3. Subscription-Based Billing
Stripe integration with usage-based metering:
- **Plans**: Starter ($29/mo), Professional ($99/mo), Enterprise ($299/mo), Custom
- **Entitlements**: Avatars, credits, storage, concurrency, retention
- **Metering**: Append-only usage ledger
- **Enforcement**: Quota checks before expensive operations
- **Transparency**: Real-time usage dashboard with forecasting

### 4. GDPR Compliance
Built-in compliance workflows:
- **Data Export**: Metadata + media bundle within 30 days
- **Data Deletion**: Databricks + S3 + backups within 30 days
- **Audit Trail**: Immutable logs retained 7 years
- **Encryption**: At rest (KMS) and in transit (TLS 1.3)
- **Access Control**: Deny-by-default with least privilege

### 5. Security by Design
Multi-layered security:
- **Authentication**: JWT with tenant context
- **Authorization**: RBAC with role hierarchy
- **Encryption**: KMS-managed keys with rotation
- **Audit Logging**: CloudTrail + Databricks + Application logs
- **Break-Glass**: Time-limited superadmin access with audit trail

---

## Development Workflow

### Starting a New Task

1. **Read the spec documents**:
   ```bash
   # Review requirements
   cat .kiro/specs/momteach-ai-platform/requirements.md
   
   # Review design
   cat .kiro/specs/momteach-ai-platform/design.md
   
   # Find your task
   cat .kiro/specs/momteach-ai-platform/tasks.md
   ```

2. **Review relevant steering files**:
   ```bash
   # For UI work
   cat .kiro/steering/ui-ux-development.md
   
   # For MCP work
   cat .kiro/steering/mcp-development.md
   ```

3. **Implement the task**:
   - Follow the design specifications
   - Adhere to steering guidelines
   - Write tests (unit, integration, property-based)
   - Ensure hooks pass validation

4. **Verify implementation**:
   ```bash
   # Run tests
   pytest tests/integration/ -v
   
   # Check diagnostics
   # (hooks will run automatically on file save)
   ```

### Testing Strategy

**Unit Tests** (80% coverage target):
- Service layer business logic
- Tenant isolation checks
- Quota enforcement
- Permission checks

**Integration Tests**:
- End-to-end API flows
- Stripe webhook handling
- MCP workflow execution
- LiveKit session creation

**Property-Based Tests**:
- Tenant isolation (no cross-tenant access)
- Quota enforcement (never exceed limits)
- Audit logging (all actions logged)
- GDPR compliance (export/delete completeness)

**Security Tests**:
- Cross-tenant access prevention
- ABAC enforcement
- RLS enforcement
- Break-glass access controls

---

## Success Criteria

Before marking the spec as complete, ensure:

- [ ] All 66 core integration tests passing
- [ ] 80%+ unit test coverage
- [ ] All property-based tests passing
- [ ] Zero cross-tenant access vulnerabilities
- [ ] API response time p95 < 200ms
- [ ] WCAG 2.1 AA compliance
- [ ] GDPR workflows tested and documented
- [ ] Production deployment successful

---

## Related Documentation

### Architecture Documents
- [Production Architecture Blueprint](../../../docs/PRODUCTION_ARCHITECTURE_BLUEPRINT.md)
- [MCP Control Plane Architecture](../../../docs/MCP_CONTROL_PLANE_ARCHITECTURE.md)
- [S3 ABAC + KMS Blueprint](../../../docs/S3_ABAC_KMS_BLUEPRINT.md)
- [Databricks Native Architecture](../../../docs/DATABRICKS_NATIVE_ARCHITECTURE.md)

### Implementation Guides
- [Stripe Subscription Implementation](../../../docs/STRIPE_SUBSCRIPTION_IMPLEMENTATION.md)
- [GDPR Compliance Runbook](../../../docs/GDPR_COMPLIANCE_RUNBOOK.md)
- [Implementation Roadmap](../../../docs/IMPLEMENTATION_ROADMAP.md)
- [UI/UX Requirements](../../../docs/UI_UX_REQUIREMENTS.md)

### Project Summaries
- [Architecture Revamp Summary](../../../ARCHITECTURE_REVAMP_SUMMARY.md)
- [UI/UX Implementation Summary](../../../UI_UX_IMPLEMENTATION_SUMMARY.md)
- [Integration Test Final Report](../../../INTEGRATION_TEST_FINAL_REPORT.md)

---

## Quick Reference

### Key Commands

```bash
# Start services
./start-services.sh

# Stop services
./stop-services.sh

# Run tests
pytest tests/integration/ -v --tb=short

# Check database
sqlite3 aitutor.db ".tables"

# View logs
tail -f backend.log
tail -f frontend.log
tail -f agent.log
```

### Key URLs

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Tenant Management: http://localhost:8000/docs#/tenants
- Stripe Admin: http://localhost:8000/docs#/stripe-admin

### Environment Variables

```bash
# Backend (.env)
DATABASE_URL=sqlite:///./aitutor.db
SECRET_KEY=your-secret-key
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
AWS_REGION=us-east-1
KMS_KEY_ID=arn:aws:kms:...
S3_BUCKET=momteach-platform-media

# Frontend (.env.local)
VITE_API_URL=http://localhost:8000
VITE_LIVEKIT_URL=wss://livekit.example.com
```

---

**Status**: Spec structure complete and ready for implementation ✅

**Next Steps**:
1. Review all three spec documents (requirements, design, tasks)
2. Set up development environment
3. Start with Phase 1 tasks (Foundation & Infrastructure)
4. Follow the 12-week implementation plan
5. Use hooks and steering files for guidance
6. Test continuously with property-based tests
7. Deploy to production with monitoring

**Questions?** Review the related documentation or consult the steering files for specific guidance.
