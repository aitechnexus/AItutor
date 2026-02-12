# Immediate Next Steps - Start Here
## MomTeach AI Platform - Using Solo Entrepreneur Tech Stack Power

**Date**: February 12, 2026  
**Priority**: CRITICAL - Database Operations  
**Time Estimate**: This Week (5 days)

---

## What I've Done For You

### 1. Created Comprehensive Action Plan ✅
**File**: `MISSING_PORTIONS_ACTION_PLAN.md`

This document provides:
- Complete breakdown of all missing portions
- 10-week timeline to production
- Prioritized tasks with dependencies
- Testing checklists for each phase
- Risk mitigation strategies

### 2. Started Database Implementation ✅
**File**: `backend/app/services/course_service.py`

Created a complete service layer for courses with:
- `create_course()` - Insert with tenant isolation
- `get_course()` - Retrieve with RLS enforcement
- `list_courses()` - List with filters and pagination
- `update_course()` - Update with validation
- `delete_course()` - Soft delete
- `create_version()` - Version history
- `get_versions()` - Version retrieval

All methods include:
- Tenant isolation (tenant_id in all queries)
- Audit logging
- Error handling
- Proper typing

---

## Your Immediate Tasks (This Week)

### Day 1: Database Setup (TODAY)

#### Step 1: Set Up Databricks Connection
```bash
# Store Databricks credentials in Kiro Secret Store
kiro secret set DATABRICKS_HOST "https://your-workspace.databricks.com"
kiro secret set DATABRICKS_TOKEN "dapi..."
kiro secret set DATABRICKS_HTTP_PATH "/sql/1.0/warehouses/..."
```

#### Step 2: Create Database Schema
You need to create the tables in Databricks. Here's the SQL:

```sql
-- Courses table
CREATE TABLE IF NOT EXISTS courses (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    title STRING NOT NULL,
    description STRING,
    grade_level STRING NOT NULL,
    subject STRING NOT NULL,
    status STRING DEFAULT 'draft',
    content STRING,
    outline STRING,
    created_at TIMESTAMP DEFAULT current_timestamp(),
    updated_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id);

-- Add RLS function
CREATE OR REPLACE FUNCTION check_tenant_access(tenant_id STRING)
RETURNS BOOLEAN
RETURN current_user() = tenant_id OR is_member('admin');

-- Apply RLS policy
ALTER TABLE courses SET ROW FILTER check_tenant_access(tenant_id) ON;

-- Course versions table
CREATE TABLE IF NOT EXISTS course_versions (
    id STRING PRIMARY KEY,
    course_id STRING NOT NULL,
    tenant_id STRING NOT NULL,
    version_number INT NOT NULL,
    content STRING,
    changes STRING,
    created_by STRING NOT NULL,
    created_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id);

ALTER TABLE course_versions SET ROW FILTER check_tenant_access(tenant_id) ON;

-- Create indexes
CREATE INDEX idx_courses_tenant ON courses(tenant_id);
CREATE INDEX idx_courses_status ON courses(status);
CREATE INDEX idx_course_versions_course ON course_versions(course_id);
```

#### Step 3: Update Environment Configuration
```bash
# backend/.env
DATABASE_URL=databricks://...
DATABRICKS_HOST=https://your-workspace.databricks.com
DATABRICKS_TOKEN=dapi...
DATABRICKS_HTTP_PATH=/sql/1.0/warehouses/...
```

### Day 2: Integrate Course Service

#### Step 1: Update courses.py to Use Service
You need to replace the TODO comments in `backend/app/api/v1/courses.py` with actual service calls.

Here's the pattern for `create_course`:

```python
@router.post("", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
async def create_course(
    course: CourseCreate,
    context: TenantContext = Depends(require_role(["teacher", "admin"])),
    course_service: CourseService = Depends(get_course_service)
):
    """Create new course"""
    try:
        result = await course_service.create_course(
            context=context,
            title=course.title,
            description=course.description,
            grade_level=str(course.grade_level),
            subject=course.subject,
            status="draft"
        )
        return CourseResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

#### Step 2: Create Dependency Injection
Add to `backend/app/api/dependencies.py`:

```python
from ..services.course_service import CourseService
from ..services.mcp_tools.databricks_tool import DatabricksTool

async def get_course_service() -> CourseService:
    """Get course service instance"""
    db_tool = DatabricksTool(audit_service=None)  # TODO: Add audit service
    return CourseService(databricks_tool=db_tool, audit_service=None)
```

#### Step 3: Update All Course Endpoints
Replace all TODO comments in these functions:
- `list_courses()` - Use `course_service.list_courses()`
- `get_course()` - Use `course_service.get_course()`
- `update_course()` - Use `course_service.update_course()`
- `delete_course()` - Use `course_service.delete_course()`
- `get_course_versions()` - Use `course_service.get_versions()`

### Day 3: Testing

#### Step 1: Write Unit Tests
Create `tests/unit/test_course_service.py`:

```python
import pytest
from uuid import uuid4
from backend.app.services.course_service import CourseService
from backend.app.schemas.auth import TenantContext

@pytest.mark.asyncio
async def test_create_course():
    """Test course creation with tenant isolation"""
    context = TenantContext(
        tenant_id=uuid4(),
        user_id=uuid4(),
        role="teacher"
    )
    
    service = CourseService(databricks_tool=mock_db, audit_service=None)
    
    result = await service.create_course(
        context=context,
        title="Test Course",
        description="Test Description",
        grade_level="5",
        subject="Math"
    )
    
    assert result["title"] == "Test Course"
    assert result["tenant_id"] == str(context.tenant_id)
```

#### Step 2: Run Tests
```bash
cd backend
pytest tests/unit/test_course_service.py -v
```

#### Step 3: Test with Real Database
```bash
# Start backend
uvicorn app.main:app --reload

# Test create course
curl -X POST http://localhost:8000/api/v1/courses \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Introduction to Math",
    "description": "Basic math concepts",
    "grade_level": 5,
    "subject": "Mathematics"
  }'

# Test list courses
curl http://localhost:8000/api/v1/courses \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### Day 4-5: Avatar Service (Same Pattern)

Follow the same pattern for avatars:

1. Create `backend/app/services/avatar_service.py`
2. Implement all CRUD operations
3. Update `backend/app/api/v1/avatars.py`
4. Write tests
5. Test with real database

---

## Quick Reference Commands

### Development Workflow
```bash
# Morning routine
git pull origin main
cd backend && uvicorn app.main:app --reload  # Terminal 1
cd frontend && npm run dev                    # Terminal 2

# Before committing
black backend/
pytest tests/unit/ -v
git add .
git commit -m "feat: implement course database operations"
git push
```

### Testing
```bash
# Run specific tests
pytest tests/unit/test_course_service.py -v

# Run with coverage
pytest --cov=backend/app/services tests/unit/

# Run integration tests
pytest tests/integration/ -v
```

### Code Quality
```bash
# Format
black backend/
isort backend/

# Lint
flake8 backend/
mypy backend/
```

---

## Files You Need to Modify

### Priority 1 (This Week)
1. `backend/app/api/v1/courses.py` - Replace all TODOs
2. `backend/app/api/dependencies.py` - Add service dependencies
3. `backend/app/core/database.py` - Configure Databricks connection
4. Create: `tests/unit/test_course_service.py`

### Priority 2 (Next Week)
1. `backend/app/services/avatar_service.py` - Create service
2. `backend/app/api/v1/avatars.py` - Replace all TODOs
3. `backend/app/services/tutoring_service.py` - Create service
4. `backend/app/api/v1/tutoring.py` - Replace all TODOs

---

## Common Issues & Solutions

### Issue: Databricks Connection Fails
**Solution**:
```bash
# Verify credentials
kiro secret get DATABRICKS_TOKEN

# Test connection
python -c "from databricks import sql; conn = sql.connect(...); print('Connected!')"
```

### Issue: RLS Not Working
**Solution**:
```sql
-- Verify RLS is enabled
SHOW CREATE TABLE courses;

-- Check current user
SELECT current_user();

-- Test RLS
SELECT * FROM courses WHERE tenant_id = 'test-tenant-id';
```

### Issue: Tests Failing
**Solution**:
```bash
# Run with verbose output
pytest tests/unit/test_course_service.py -v -s

# Check for import errors
python -c "from backend.app.services.course_service import CourseService"
```

---

## Success Criteria for This Week

By end of week, you should have:
- [ ] Databricks connection working
- [ ] Database schema created with RLS
- [ ] Course service fully implemented
- [ ] All course API endpoints working (no TODOs)
- [ ] Unit tests passing
- [ ] Integration tests with real database passing
- [ ] Can create, read, update, delete courses via API

---

## Next Week Preview

Once courses are done, you'll tackle:
1. Avatar service and API (same pattern)
2. Tutoring service and API (same pattern)
3. MCP workflow implementations (Hedra, Cartesia integration)
4. Stripe webhook handlers

---

## Getting Help

### Documentation
- Action Plan: `MISSING_PORTIONS_ACTION_PLAN.md`
- Solo Entrepreneur Power: `powers/solo-entrepreneur-tech/POWER.md`
- Getting Started: Read steering file "getting-started"
- Secrets Management: Read steering file "secrets-management"

### Ask Kiro
- "Show me how to implement the list_courses endpoint"
- "Help me write tests for course service"
- "How do I configure Databricks connection?"
- "Debug this RLS query error"

---

## Remember

1. **Test frequently** - Run tests after every change
2. **Commit often** - Small, focused commits
3. **Use Kiro Secret Store** - Never commit credentials
4. **Follow the pattern** - Course service is the template for others
5. **Ask for help** - Don't get stuck, ask Kiro

---

**START HERE**: Day 1, Step 1 - Set up Databricks connection

Good luck! 🚀
