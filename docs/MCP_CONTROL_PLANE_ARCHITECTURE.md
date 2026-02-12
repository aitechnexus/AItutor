# MCP Control Plane Architecture
## Full MCP-Driven Control for Course Creation & Avatar Video Generation

## Overview

This document describes the **MCP-first architecture** that provides full control over AI workflows while maintaining Option A tenancy guarantees (ABAC + KMS + RLS + GDPR compliance).

**Key Principle**: MCP is the control plane; Option A infrastructure is the data plane.

---

## Architecture Components

### Control Plane (MCP Layer)

```
┌─────────────────────────────────────────────────────────────┐
│                      MCP Gateway                             │
│  • Authenticates user (JWT)                                 │
│  • Extracts: tenant_id, user_id, role                       │
│  • Assigns MCP session with immutable tenant context        │
│  • Routes to workflows                                       │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                   Tenant Guard (Hard Wall)                   │
│  • Verifies tenant_id exists and role allowed               │
│  • Enforces Stripe entitlements from Databricks             │
│  • Enforces S3 path restrictions (tenant prefix only)       │
│  • Produces audit events (Databricks + CloudTrail)          │
│  • FAIL CLOSED on any violation                             │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                  MCP Tool Adapters                           │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │ DatabricksTool   │  │ S3MediaTool      │                │
│  │ (RLS-enforced)   │  │ (ABAC-enforced)  │                │
│  └──────────────────┘  └──────────────────┘                │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │ LiveKitTokenTool │  │ VoiceCloneTool   │                │
│  │ (room-locked)    │  │ (tenant-scoped)  │                │
│  └──────────────────┘  └──────────────────┘                │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │ VideoGenTool     │  │ ApprovalTool     │                │
│  │ (tenant-scoped)  │  │ (workflow queue) │                │
│  └──────────────────┘  └──────────────────┘                │
└─────────────────────────────────────────────────────────────┘
```

### Data Plane (Option A Infrastructure)

```
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│   Databricks    │  │   AWS S3 + KMS  │  │    LiveKit      │
│ Unity Catalog   │  │  (Media Assets) │  │  (Real-time)    │
│  (Metadata)     │  │                 │  │                 │
│                 │  │ tenants/        │  │ Rooms:          │
│ • tenants       │  │ ├─{tenant_id}/  │  │ t_{tenant_id}__ │
│ • users         │  │ │ ├─avatars/    │  │   tutor__       │
│ • entitlements  │  │ │ ├─courses/    │  │   {session_id}  │
│ • usage_ledger  │  │ │ ├─voices/     │  │                 │
│ • audit_logs    │  │ │ └─generated/  │  │ Egress → S3     │
│                 │  │ └─livekit/      │  │ tenant prefix   │
│ RLS Enforced    │  │ ABAC + KMS      │  │ Token-locked    │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

---

## MCP Tool Catalog

### 1. StripeEntitlementsTool

**Purpose**: Read/enforce subscription limits and record usage

**Inputs**:
- `tenant_id` (required)
- `operation` (required): check_quota | reserve_quota | release_quota | record_usage
- `resource_type` (required): avatars | voice_clones | video_minutes | course_credits
- `amount` (optional): units to reserve/record

**Outputs**:
- `allowed`: boolean
- `remaining`: current quota remaining
- `limit`: total quota from subscription

**Tenant Guard Checks**:
- ✅ Verify tenant_id matches session context
- ✅ Query entitlements table with RLS
- ✅ Audit log all quota operations

**Implementation**:
```python
async def check_quota(tenant_id: UUID, resource_type: str) -> dict:
    """Check if tenant has quota remaining"""
    entitlements = await databricks.query("""
        SELECT * FROM entitlements WHERE tenant_id = ?
    """, [str(tenant_id)])
    
    usage = await databricks.query("""
        SELECT SUM(units) as used 
        FROM usage_ledger 
        WHERE tenant_id = ? 
        AND feature = ?
        AND recorded_at >= date_trunc('month', current_date())
    """, [str(tenant_id), resource_type])
    
    limit = entitlements[f'max_{resource_type}']
    remaining = limit - usage['used']
    
    return {
        'allowed': remaining > 0,
        'remaining': remaining,
        'limit': limit
    }
```

