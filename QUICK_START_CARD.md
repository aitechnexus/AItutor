# 🚀 Quick Start Card
## MomTeach AI Platform - Missing Portions Implementation

---

## 📋 What's Missing (Priority Order)

1. **Database Operations** (2-3 weeks) ← START HERE
2. **MCP Workflows** (1-2 weeks)
3. **Stripe Integration** (2 weeks)
4. **Frontend UI** (3-4 weeks)
5. **Infrastructure** (2-3 weeks)

---

## 🎯 This Week's Goal

**Complete Course API Database Operations**

✅ Database schema created  
✅ Course service implemented  
⏳ Databricks connection (YOUR NEXT TASK)  
⏳ Update courses.py  
⏳ Write tests  
⏳ Verify working  

---

## 🔧 Setup (30 minutes)

### 1. Store Secrets
```bash
kiro secret set DATABRICKS_HOST "https://..."
kiro secret set DATABRICKS_TOKEN "dapi..."
kiro secret set DATABRICKS_HTTP_PATH "/sql/1.0/..."
```

### 2. Create Database
```bash
# Run in Databricks SQL workspace
cat database/schema_complete.sql | databricks sql execute
```

### 3. Test Connection
```bash
cd backend
python -c "from databricks import sql; print('Testing...'); conn = sql.connect(...); print('Connected!')"
```

---

## 📝 Daily Workflow

### Morning
```bash
git pull origin main
cd backend && uvicorn app.main:app --reload  # Terminal 1
cd frontend && npm run dev                    # Terminal 2
```

### Before Commit
```bash
black backend/
pytest tests/unit/ -v
git add .
git commit -m "feat: implement course database operations"
git push
```

---

## 📂 Files to Modify Today

1. `backend/app/api/dependencies.py` - Add course service dependency
2. `backend/app/api/v1/courses.py` - Replace all TODOs
3. `backend/app/core/database.py` - Configure Databricks
4. `tests/unit/test_course_service.py` - Create tests

---

## 🧪 Testing Commands

```bash
# Unit tests
pytest tests/unit/test_course_service.py -v

# With coverage
pytest --cov=backend/app/services tests/unit/

# Integration tests
pytest tests/integration/ -v

# Single test
pytest tests/unit/test_course_service.py::test_create_course -v
```

---

## 🔍 Verify Working

```bash
# Test create course
curl -X POST http://localhost:8000/api/v1/courses \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Test","description":"Test","grade_level":5,"subject":"Math"}'

# Test list courses
curl http://localhost:8000/api/v1/courses \
  -H "Authorization: Bearer TOKEN"
```

---

## 📚 Documentation

- **Action Plan**: `MISSING_PORTIONS_ACTION_PLAN.md`
- **Next Steps**: `IMMEDIATE_NEXT_STEPS.md`
- **Summary**: `WORK_COMPLETED_SUMMARY.md`
- **Database**: `database/schema_complete.sql`
- **Service**: `backend/app/services/course_service.py`

---

## 🆘 Common Issues

### Databricks Connection Fails
```bash
# Verify credentials
kiro secret get DATABRICKS_TOKEN

# Check environment
env | grep DATABRICKS
```

### RLS Not Working
```sql
-- Verify RLS enabled
SHOW CREATE TABLE courses;

-- Test query
SELECT * FROM courses WHERE tenant_id = 'test-id';
```

### Tests Failing
```bash
# Verbose output
pytest tests/unit/test_course_service.py -v -s

# Check imports
python -c "from backend.app.services.course_service import CourseService"
```

---

## ✅ Success Criteria

By end of week:
- [ ] Databricks connection working
- [ ] Database schema created
- [ ] Course service integrated
- [ ] All course endpoints working
- [ ] Tests passing (80%+ coverage)
- [ ] Can CRUD courses via API

---

## 🎓 Pattern to Follow

**Course Service** → **Avatar Service** → **Tutoring Service**

Same pattern for all:
1. Create service file (`*_service.py`)
2. Implement CRUD methods
3. Update API file (replace TODOs)
4. Write tests
5. Verify working

---

## 📞 Ask Kiro

- "Show me how to set up Databricks connection"
- "Help me implement list_courses endpoint"
- "Write tests for course service"
- "Debug this RLS error"
- "How do I implement avatar service?"

---

## 🚦 Status

**Current**: 67% Complete  
**This Week**: Database Operations (Courses)  
**Next Week**: Database Operations (Avatars + Tutoring)  
**Timeline**: 10 weeks to production

---

**START HERE**: `IMMEDIATE_NEXT_STEPS.md` → Day 1, Step 1

🚀 Let's build!
