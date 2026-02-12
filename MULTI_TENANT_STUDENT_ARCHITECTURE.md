# Multi-Tenant Architecture for Students

## Overview

The MomTeach AI Platform is designed as a multi-tenant SaaS where each school/organization is a tenant, and students belong to those tenants. This document explains how tenant isolation works for students.

## Core Principles

### 1. Tenant Hierarchy
```
Tenant (School/Organization)
├── Tenant Admin (School Administrator)
├── Teachers (Content Creators)
└── Students (End Users)
```

### 2. Data Isolation Layers

#### Layer 1: Authentication (JWT)
Every user (including students) has a JWT token containing:
```json
{
  "user_id": "uuid",
  "tenant_id": "uuid",
  "role": "student",
  "email": "student@school.com"
}
```

#### Layer 2: Database (Row-Level Security)
All tables include `tenant_id` column with RLS policies:
```sql
-- Example: Student progress table
CREATE TABLE student_progress (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,  -- Isolates data by school
    student_id UUID NOT NULL,
    course_id UUID NOT NULL,
    chapter_id UUID NOT NULL,
    completed BOOLEAN DEFAULT FALSE,
    score DECIMAL(5,2),
    completed_at TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id)
);

-- RLS Policy: Students can only see their own data within their tenant
CREATE POLICY student_progress_isolation ON student_progress
    FOR ALL
    USING (tenant_id = current_setting('app.tenant_id')::UUID 
           AND student_id = current_setting('app.user_id')::UUID);
```

#### Layer 3: Storage (S3 ABAC)
Student data stored with tenant prefix:
```
s3://momteach-platform/
├── tenants/
│   ├── {tenant_id_1}/
│   │   ├── students/
│   │   │   ├── {student_id}/
│   │   │   │   ├── profile_photo.jpg
│   │   │   │   ├── assignments/
│   │   │   │   └── recordings/
```


#### Layer 4: API (Tenant Context Middleware)
Every API request validates tenant context:
```python
# backend/app/middleware/tenant_context.py
from fastapi import Request, HTTPException
from jose import jwt

async def tenant_context_middleware(request: Request, call_next):
    """Extract and validate tenant context from JWT"""
    
    # 1. Extract JWT token
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    
    try:
        # 2. Decode and validate
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        
        # 3. Extract tenant context
        tenant_id = payload.get("tenant_id")
        user_id = payload.get("user_id")
        role = payload.get("role")
        
        if not tenant_id or not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        # 4. Set context for downstream services
        request.state.tenant_id = tenant_id
        request.state.user_id = user_id
        request.state.role = role
        
        # 5. Set database session variables for RLS
        await set_db_session_vars(tenant_id, user_id)
        
        return await call_next(request)
        
    except Exception as e:
        raise HTTPException(status_code=401, detail="Authentication failed")
```

## Student-Specific Implementation

### 1. Student Registration Flow

```python
# backend/app/api/v1/students.py
from fastapi import APIRouter, Depends, HTTPException
from app.models import Student, Tenant
from app.services.email_service import send_welcome_email

router = APIRouter()

@router.post("/students/register")
async def register_student(
    email: str,
    full_name: str,
    tenant_domain: str,  # e.g., "lincoln-high.momteach.com"
    db: Session = Depends(get_db)
):
    """
    Register a new student to a tenant
    
    Flow:
    1. Validate tenant exists and is active
    2. Check if email already exists in tenant
    3. Create student account
    4. Send welcome email with login link
    """
    
    # 1. Find tenant by domain
    tenant = db.query(Tenant).filter(
        Tenant.domain == tenant_domain,
        Tenant.is_active == True
    ).first()
    
    if not tenant:
        raise HTTPException(status_code=404, detail="School not found")
    
    # 2. Check for duplicate email within tenant
    existing = db.query(Student).filter(
        Student.tenant_id == tenant.id,
        Student.email == email
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # 3. Create student
    student = Student(
        id=uuid4(),
        tenant_id=tenant.id,  # Critical: Associate with tenant
        email=email,
        full_name=full_name,
        role="student",
        is_active=True,
        created_at=datetime.utcnow()
    )
    
    db.add(student)
    db.commit()
    
    # 4. Send welcome email
    await send_welcome_email(student.email, tenant.name)
    
    return {"message": "Registration successful", "student_id": str(student.id)}
```


### 2. Student Login Flow

```python
# backend/app/api/v1/auth.py
@router.post("/auth/login")
async def login(
    email: str,
    password: str,
    tenant_domain: str,  # Required: Which school?
    db: Session = Depends(get_db)
):
    """
    Student login with tenant context
    
    Flow:
    1. Validate tenant exists
    2. Find student within tenant
    3. Verify password
    4. Generate JWT with tenant_id
    """
    
    # 1. Find tenant
    tenant = db.query(Tenant).filter(
        Tenant.domain == tenant_domain,
        Tenant.is_active == True
    ).first()
    
    if not tenant:
        raise HTTPException(status_code=404, detail="School not found")
    
    # 2. Find student within tenant (critical: tenant_id filter)
    student = db.query(Student).filter(
        Student.tenant_id == tenant.id,  # Tenant isolation
        Student.email == email,
        Student.is_active == True
    ).first()
    
    if not student or not verify_password(password, student.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # 3. Generate JWT with tenant context
    token_data = {
        "user_id": str(student.id),
        "tenant_id": str(tenant.id),  # Critical: Embed tenant_id
        "role": "student",
        "email": student.email,
        "exp": datetime.utcnow() + timedelta(hours=24)
    }
    
    access_token = jwt.encode(token_data, SECRET_KEY, algorithm="HS256")
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": str(student.id),
            "email": student.email,
            "full_name": student.full_name,
            "role": "student",
            "tenant_id": str(tenant.id),
            "tenant_name": tenant.name
        }
    }
```

### 3. Student Course Access

```python
# backend/app/api/v1/courses.py
@router.get("/courses")
async def get_student_courses(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Get courses available to student
    
    Tenant Isolation:
    - Only courses from student's tenant
    - Only published courses
    - Respects entitlements
    """
    
    # Extract tenant context from middleware
    tenant_id = request.state.tenant_id
    student_id = request.state.user_id
    
    # Query with tenant filter
    courses = db.query(Course).filter(
        Course.tenant_id == tenant_id,  # Tenant isolation
        Course.is_published == True,
        Course.is_active == True
    ).all()
    
    # Get student progress for each course
    progress = db.query(StudentProgress).filter(
        StudentProgress.tenant_id == tenant_id,  # Tenant isolation
        StudentProgress.student_id == student_id
    ).all()
    
    # Merge course data with progress
    result = []
    for course in courses:
        course_progress = [p for p in progress if p.course_id == course.id]
        result.append({
            "id": str(course.id),
            "title": course.title,
            "description": course.description,
            "total_chapters": len(course.chapters),
            "completed_chapters": len([p for p in course_progress if p.completed]),
            "progress_percentage": calculate_progress(course_progress, course.chapters)
        })
    
    return result
```


### 4. Student Progress Tracking

```python
# backend/app/api/v1/progress.py
@router.post("/progress/chapter/{chapter_id}/complete")
async def complete_chapter(
    chapter_id: str,
    score: float,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Mark chapter as completed for student
    
    Tenant Isolation:
    - Verify chapter belongs to student's tenant
    - Record progress with tenant_id
    - Update only student's own progress
    """
    
    tenant_id = request.state.tenant_id
    student_id = request.state.user_id
    
    # 1. Verify chapter exists and belongs to tenant
    chapter = db.query(Chapter).filter(
        Chapter.id == chapter_id,
        Chapter.tenant_id == tenant_id  # Tenant isolation
    ).first()
    
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    
    # 2. Record progress with tenant_id
    progress = StudentProgress(
        id=uuid4(),
        tenant_id=tenant_id,  # Critical: Tenant isolation
        student_id=student_id,
        course_id=chapter.course_id,
        chapter_id=chapter_id,
        completed=True,
        score=score,
        completed_at=datetime.utcnow()
    )
    
    db.add(progress)
    
    # 3. Check if next chapter should unlock
    next_chapter = db.query(Chapter).filter(
        Chapter.course_id == chapter.course_id,
        Chapter.order == chapter.order + 1,
        Chapter.tenant_id == tenant_id  # Tenant isolation
    ).first()
    
    if next_chapter:
        # Unlock next chapter for this student
        unlock = ChapterUnlock(
            id=uuid4(),
            tenant_id=tenant_id,  # Critical: Tenant isolation
            student_id=student_id,
            chapter_id=next_chapter.id,
            unlocked_at=datetime.utcnow()
        )
        db.add(unlock)
    
    db.commit()
    
    return {
        "message": "Chapter completed",
        "next_chapter_unlocked": next_chapter is not None
    }
```

### 5. Student Tutoring Sessions

```python
# backend/app/api/v1/tutoring.py
@router.post("/tutoring/sessions/start")
async def start_tutoring_session(
    chapter_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Start a tutoring session for student
    
    Tenant Isolation:
    - LiveKit room scoped to tenant
    - Session data stored with tenant_id
    - Only student's own sessions accessible
    """
    
    tenant_id = request.state.tenant_id
    student_id = request.state.user_id
    
    # 1. Verify chapter access
    chapter = db.query(Chapter).filter(
        Chapter.id == chapter_id,
        Chapter.tenant_id == tenant_id  # Tenant isolation
    ).first()
    
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    
    # 2. Check if chapter is unlocked for student
    is_unlocked = db.query(ChapterUnlock).filter(
        ChapterUnlock.tenant_id == tenant_id,  # Tenant isolation
        ChapterUnlock.student_id == student_id,
        ChapterUnlock.chapter_id == chapter_id
    ).first() is not None
    
    if not is_unlocked and chapter.order > 1:
        raise HTTPException(status_code=403, detail="Chapter locked")
    
    # 3. Create session with tenant context
    session = TutoringSession(
        id=uuid4(),
        tenant_id=tenant_id,  # Critical: Tenant isolation
        student_id=student_id,
        chapter_id=chapter_id,
        status="active",
        started_at=datetime.utcnow()
    )
    
    db.add(session)
    db.commit()
    
    # 4. Generate LiveKit token with tenant-scoped room
    room_name = f"t_{tenant_id}__tutor__{session.id}"
    
    livekit_token = generate_livekit_token(
        room_name=room_name,
        participant_identity=f"student_{student_id}",
        participant_name=f"Student {student_id}",
        tenant_id=tenant_id  # For ABAC enforcement
    )
    
    return {
        "session_id": str(session.id),
        "room_name": room_name,
        "livekit_token": livekit_token,
        "livekit_url": LIVEKIT_URL
    }
```


## Frontend Implementation

### 1. Student Auth Store

```typescript
// frontend/src/stores/authStore.ts
interface StudentUser {
  id: string;
  email: string;
  full_name: string;
  role: 'student';
  tenant_id: string;
  tenant_name: string;
}

interface AuthState {
  user: StudentUser | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (email: string, password: string, tenantDomain: string) => Promise<void>;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: null,
  isAuthenticated: false,
  
  login: async (email, password, tenantDomain) => {
    const response = await fetch('/api/v1/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password, tenant_domain: tenantDomain })
    });
    
    const data = await response.json();
    
    // Store token and user data
    localStorage.setItem('token', data.access_token);
    localStorage.setItem('user', JSON.stringify(data.user));
    
    set({
      token: data.access_token,
      user: data.user,
      isAuthenticated: true
    });
  },
  
  logout: () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    set({ user: null, token: null, isAuthenticated: false });
  }
}));
```

### 2. Student Login Page

```typescript
// frontend/src/pages/StudentLoginPage.tsx
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../stores/authStore';

export default function StudentLoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [tenantDomain, setTenantDomain] = useState('');
  const [error, setError] = useState('');
  
  const { login } = useAuthStore();
  const navigate = useNavigate();
  
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    
    try {
      await login(email, password, tenantDomain);
      navigate('/courses');  // Redirect to student dashboard
    } catch (err) {
      setError('Invalid credentials or school not found');
    }
  };
  
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-900">
      <div className="max-w-md w-full bg-white rounded-lg shadow-xl p-8">
        <h2 className="text-2xl font-bold text-gray-900 mb-6">
          Student Login
        </h2>
        
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">
              School Domain
            </label>
            <input
              type="text"
              value={tenantDomain}
              onChange={(e) => setTenantDomain(e.target.value)}
              placeholder="lincoln-high.momteach.com"
              className="mt-1 block w-full border-gray-300 rounded-md"
              required
            />
            <p className="text-xs text-gray-500 mt-1">
              Ask your teacher for your school's domain
            </p>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700">
              Email
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="student@school.com"
              className="mt-1 block w-full border-gray-300 rounded-md"
              required
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700">
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 block w-full border-gray-300 rounded-md"
              required
            />
          </div>
          
          {error && (
            <div className="text-sm text-red-600">
              {error}
            </div>
          )}
          
          <button
            type="submit"
            className="w-full bg-indigo-600 text-white py-2 rounded-md hover:bg-indigo-700"
          >
            Login
          </button>
        </form>
      </div>
    </div>
  );
}
```


### 3. Tenant Context Display

```typescript
// frontend/src/components/StudentHeader.tsx
import { useAuthStore } from '../stores/authStore';
import { Building2, User } from 'lucide-react';

export default function StudentHeader() {
  const { user } = useAuthStore();
  
  return (
    <header className="bg-white border-b border-gray-200">
      <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
        <div className="flex items-center space-x-4">
          <h1 className="text-xl font-bold text-gray-900">
            MomTeach AI
          </h1>
          
          {/* Tenant Badge - Always visible */}
          <div className="flex items-center space-x-2 px-3 py-1 bg-indigo-100 rounded-full">
            <Building2 className="h-4 w-4 text-indigo-600" />
            <span className="text-sm font-medium text-indigo-900">
              {user?.tenant_name}
            </span>
          </div>
        </div>
        
        <div className="flex items-center space-x-2">
          <User className="h-5 w-5 text-gray-600" />
          <span className="text-sm text-gray-700">
            {user?.full_name}
          </span>
        </div>
      </div>
    </header>
  );
}
```

### 4. API Client with Tenant Context

```typescript
// frontend/src/services/api.ts
import axios from 'axios';

const apiClient = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json'
  }
});

// Interceptor: Add JWT token to all requests
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Interceptor: Handle tenant-related errors
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token expired or invalid - logout
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    
    if (error.response?.status === 403) {
      // Tenant access denied
      console.error('Tenant access denied:', error.response.data);
    }
    
    return Promise.reject(error);
  }
);

export default apiClient;
```

## Database Schema for Multi-Tenancy

```sql
-- Tenants table (schools/organizations)
CREATE TABLE tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    domain VARCHAR(255) UNIQUE NOT NULL,  -- e.g., "lincoln-high.momteach.com"
    subscription_plan VARCHAR(50) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Users table (students, teachers, admins)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('student', 'teacher', 'admin', 'superadmin')),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(tenant_id, email)  -- Email unique within tenant
);

-- Courses table
CREATE TABLE courses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    subject VARCHAR(100),
    grade_level VARCHAR(50),
    is_published BOOLEAN DEFAULT FALSE,
    source VARCHAR(20) DEFAULT 'ai',  -- 'ai', 'byob', 'hybrid'
    created_by UUID NOT NULL REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Chapters table
CREATE TABLE chapters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    course_id UUID NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    order_index INTEGER NOT NULL,
    duration_minutes INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Student progress table
CREATE TABLE student_progress (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    student_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id UUID NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    chapter_id UUID NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    completed BOOLEAN DEFAULT FALSE,
    score DECIMAL(5,2),
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(tenant_id, student_id, chapter_id)
);

-- Chapter unlocks table
CREATE TABLE chapter_unlocks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    student_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    chapter_id UUID NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    unlocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(tenant_id, student_id, chapter_id)
);

-- Tutoring sessions table
CREATE TABLE tutoring_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    student_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    chapter_id UUID NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL CHECK (status IN ('active', 'completed', 'cancelled')),
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP,
    duration_seconds INTEGER,
    recording_url VARCHAR(500)
);

-- Row-Level Security Policies
ALTER TABLE student_progress ENABLE ROW LEVEL SECURITY;
ALTER TABLE chapter_unlocks ENABLE ROW LEVEL SECURITY;
ALTER TABLE tutoring_sessions ENABLE ROW LEVEL SECURITY;

-- Policy: Students can only access their own data within their tenant
CREATE POLICY student_progress_policy ON student_progress
    FOR ALL
    USING (
        tenant_id = current_setting('app.tenant_id')::UUID 
        AND student_id = current_setting('app.user_id')::UUID
    );

CREATE POLICY chapter_unlocks_policy ON chapter_unlocks
    FOR ALL
    USING (
        tenant_id = current_setting('app.tenant_id')::UUID 
        AND student_id = current_setting('app.user_id')::UUID
    );

CREATE POLICY tutoring_sessions_policy ON tutoring_sessions
    FOR ALL
    USING (
        tenant_id = current_setting('app.tenant_id')::UUID 
        AND student_id = current_setting('app.user_id')::UUID
    );
```


## Security Best Practices

### 1. Always Validate Tenant Context

```python
# ❌ BAD: No tenant validation
@router.get("/courses/{course_id}")
async def get_course(course_id: str, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    return course

# ✅ GOOD: Tenant validation
@router.get("/courses/{course_id}")
async def get_course(
    course_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    tenant_id = request.state.tenant_id
    
    course = db.query(Course).filter(
        Course.id == course_id,
        Course.tenant_id == tenant_id  # Critical: Tenant isolation
    ).first()
    
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    return course
```

### 2. Use Database Session Variables for RLS

```python
async def set_db_session_vars(tenant_id: str, user_id: str):
    """Set session variables for Row-Level Security"""
    await db.execute(f"SET app.tenant_id = '{tenant_id}'")
    await db.execute(f"SET app.user_id = '{user_id}'")
```

### 3. S3 Path Validation

```python
def validate_s3_path(path: str, tenant_id: str) -> bool:
    """Ensure S3 path starts with tenant prefix"""
    expected_prefix = f"tenants/{tenant_id}/"
    return path.startswith(expected_prefix)

# Usage
@router.post("/upload/profile-photo")
async def upload_profile_photo(
    file: UploadFile,
    request: Request
):
    tenant_id = request.state.tenant_id
    student_id = request.state.user_id
    
    # Generate tenant-scoped S3 key
    s3_key = f"tenants/{tenant_id}/students/{student_id}/profile_photo.jpg"
    
    # Validate path
    if not validate_s3_path(s3_key, tenant_id):
        raise HTTPException(status_code=403, detail="Invalid path")
    
    # Upload to S3 with ABAC enforcement
    await s3_client.upload_file(file, s3_key)
```

### 4. LiveKit Room Naming Convention

```python
def generate_room_name(tenant_id: str, session_id: str) -> str:
    """Generate tenant-scoped LiveKit room name"""
    return f"t_{tenant_id}__tutor__{session_id}"

def validate_room_access(room_name: str, tenant_id: str) -> bool:
    """Verify student can access room"""
    return room_name.startswith(f"t_{tenant_id}__")
```

## Testing Multi-Tenancy

### 1. Unit Tests

```python
# tests/test_tenant_isolation.py
import pytest
from app.models import Student, Course
from app.api.v1.courses import get_student_courses

@pytest.mark.asyncio
async def test_student_cannot_access_other_tenant_courses():
    """Test that students can only see courses from their tenant"""
    
    # Setup: Create two tenants with courses
    tenant1 = create_tenant("School A")
    tenant2 = create_tenant("School B")
    
    student1 = create_student(tenant1.id, "student1@schoola.com")
    student2 = create_student(tenant2.id, "student2@schoolb.com")
    
    course1 = create_course(tenant1.id, "Math 101")
    course2 = create_course(tenant2.id, "Science 101")
    
    # Test: Student 1 should only see courses from Tenant 1
    request = MockRequest(tenant_id=tenant1.id, user_id=student1.id)
    courses = await get_student_courses(request, db)
    
    assert len(courses) == 1
    assert courses[0]["id"] == str(course1.id)
    assert courses[0]["title"] == "Math 101"
    
    # Test: Student 2 should only see courses from Tenant 2
    request = MockRequest(tenant_id=tenant2.id, user_id=student2.id)
    courses = await get_student_courses(request, db)
    
    assert len(courses) == 1
    assert courses[0]["id"] == str(course2.id)
    assert courses[0]["title"] == "Science 101"
```

### 2. Property-Based Tests

```python
from hypothesis import given, strategies as st

@given(
    tenant_id=st.uuids(),
    student_id=st.uuids(),
    course_id=st.uuids()
)
@pytest.mark.asyncio
async def test_tenant_isolation_property(tenant_id, student_id, course_id):
    """Property: All queries must include tenant_id filter"""
    
    # Create course in tenant
    course = create_course(tenant_id, "Test Course")
    
    # Query with correct tenant_id should succeed
    request = MockRequest(tenant_id=tenant_id, user_id=student_id)
    result = await get_course(course.id, request, db)
    assert result is not None
    
    # Query with different tenant_id should fail
    other_tenant_id = uuid4()
    request = MockRequest(tenant_id=other_tenant_id, user_id=student_id)
    
    with pytest.raises(HTTPException) as exc:
        await get_course(course.id, request, db)
    
    assert exc.value.status_code == 404
```

## Monitoring & Observability

### 1. Audit Logging

```python
# backend/app/services/audit_logger.py
async def log_student_action(
    tenant_id: str,
    student_id: str,
    action: str,
    resource_type: str,
    resource_id: str,
    metadata: dict = None
):
    """Log student actions for audit trail"""
    
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "tenant_id": tenant_id,
        "student_id": student_id,
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "metadata": metadata or {}
    }
    
    # Write to audit log (Databricks, CloudWatch, etc.)
    await audit_log_writer.write(log_entry)

# Usage
@router.post("/progress/chapter/{chapter_id}/complete")
async def complete_chapter(chapter_id: str, request: Request):
    tenant_id = request.state.tenant_id
    student_id = request.state.user_id
    
    # ... complete chapter logic ...
    
    # Audit log
    await log_student_action(
        tenant_id=tenant_id,
        student_id=student_id,
        action="chapter_completed",
        resource_type="chapter",
        resource_id=chapter_id,
        metadata={"score": score}
    )
```

### 2. Metrics by Tenant

```python
# backend/app/services/metrics.py
from prometheus_client import Counter, Histogram

# Metrics with tenant_id label
student_logins = Counter(
    'student_logins_total',
    'Total student logins',
    ['tenant_id']
)

chapter_completions = Counter(
    'chapter_completions_total',
    'Total chapter completions',
    ['tenant_id', 'course_id']
)

tutoring_session_duration = Histogram(
    'tutoring_session_duration_seconds',
    'Tutoring session duration',
    ['tenant_id']
)

# Usage
@router.post("/auth/login")
async def login(email: str, password: str, tenant_domain: str):
    # ... login logic ...
    
    student_logins.labels(tenant_id=str(tenant.id)).inc()
    
    return {"access_token": token}
```


## Admin/Superadmin Controls for Student Management

### 1. Student Management Dashboard

```python
# backend/app/api/v1/admin/students.py
from fastapi import APIRouter, Depends, HTTPException, Query
from app.models import User, Tenant
from app.middleware.auth import require_role

router = APIRouter()

@router.get("/admin/students")
@require_role(["admin", "superadmin"])
async def list_students(
    request: Request,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    search: str = Query(None),
    is_active: bool = Query(None),
    db: Session = Depends(get_db)
):
    """
    List all students in tenant (admin) or all tenants (superadmin)
    
    Admin: Can only see students in their tenant
    Superadmin: Can see students across all tenants
    """
    
    tenant_id = request.state.tenant_id
    role = request.state.role
    
    # Build query
    query = db.query(User).filter(User.role == "student")
    
    # Tenant isolation for admins
    if role == "admin":
        query = query.filter(User.tenant_id == tenant_id)
    
    # Optional filters
    if search:
        query = query.filter(
            or_(
                User.full_name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%")
            )
        )
    
    if is_active is not None:
        query = query.filter(User.is_active == is_active)
    
    # Pagination
    total = query.count()
    students = query.offset((page - 1) * limit).limit(limit).all()
    
    return {
        "students": [
            {
                "id": str(s.id),
                "email": s.email,
                "full_name": s.full_name,
                "tenant_id": str(s.tenant_id),
                "tenant_name": s.tenant.name,
                "is_active": s.is_active,
                "created_at": s.created_at.isoformat(),
                "last_login": s.last_login.isoformat() if s.last_login else None
            }
            for s in students
        ],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        }
    }

@router.post("/admin/students")
@require_role(["admin", "superadmin"])
async def create_student(
    email: str,
    full_name: str,
    password: str,
    tenant_id: str = None,  # Superadmin can specify tenant
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Create a new student account
    
    Admin: Creates student in their tenant
    Superadmin: Can create student in any tenant
    """
    
    role = request.state.role
    admin_tenant_id = request.state.tenant_id
    
    # Determine target tenant
    if role == "admin":
        target_tenant_id = admin_tenant_id  # Admin can only create in their tenant
    else:
        target_tenant_id = tenant_id or admin_tenant_id  # Superadmin can specify
    
    # Validate tenant exists
    tenant = db.query(Tenant).filter(
        Tenant.id == target_tenant_id,
        Tenant.is_active == True
    ).first()
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Check for duplicate email in tenant
    existing = db.query(User).filter(
        User.tenant_id == target_tenant_id,
        User.email == email
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Email already exists in this tenant")
    
    # Create student
    student = User(
        id=uuid4(),
        tenant_id=target_tenant_id,
        email=email,
        full_name=full_name,
        hashed_password=hash_password(password),
        role="student",
        is_active=True,
        created_at=datetime.utcnow()
    )
    
    db.add(student)
    db.commit()
    
    # Audit log
    await log_admin_action(
        admin_id=request.state.user_id,
        action="student_created",
        target_id=str(student.id),
        tenant_id=target_tenant_id
    )
    
    return {
        "message": "Student created successfully",
        "student_id": str(student.id)
    }

@router.put("/admin/students/{student_id}")
@require_role(["admin", "superadmin"])
async def update_student(
    student_id: str,
    full_name: str = None,
    email: str = None,
    is_active: bool = None,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Update student information
    
    Admin: Can only update students in their tenant
    Superadmin: Can update students in any tenant
    """
    
    role = request.state.role
    admin_tenant_id = request.state.tenant_id
    
    # Find student
    student = db.query(User).filter(
        User.id == student_id,
        User.role == "student"
    ).first()
    
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Tenant isolation for admins
    if role == "admin" and student.tenant_id != admin_tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Update fields
    if full_name:
        student.full_name = full_name
    if email:
        student.email = email
    if is_active is not None:
        student.is_active = is_active
    
    student.updated_at = datetime.utcnow()
    db.commit()
    
    # Audit log
    await log_admin_action(
        admin_id=request.state.user_id,
        action="student_updated",
        target_id=student_id,
        tenant_id=str(student.tenant_id),
        metadata={"fields_updated": [k for k, v in locals().items() if v is not None]}
    )
    
    return {"message": "Student updated successfully"}

@router.delete("/admin/students/{student_id}")
@require_role(["admin", "superadmin"])
async def delete_student(
    student_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Delete student account (soft delete)
    
    Admin: Can only delete students in their tenant
    Superadmin: Can delete students in any tenant
    """
    
    role = request.state.role
    admin_tenant_id = request.state.tenant_id
    
    # Find student
    student = db.query(User).filter(
        User.id == student_id,
        User.role == "student"
    ).first()
    
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Tenant isolation for admins
    if role == "admin" and student.tenant_id != admin_tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Soft delete
    student.is_active = False
    student.deleted_at = datetime.utcnow()
    db.commit()
    
    # Audit log
    await log_admin_action(
        admin_id=request.state.user_id,
        action="student_deleted",
        target_id=student_id,
        tenant_id=str(student.tenant_id)
    )
    
    return {"message": "Student deleted successfully"}

@router.post("/admin/students/{student_id}/reset-password")
@require_role(["admin", "superadmin"])
async def reset_student_password(
    student_id: str,
    new_password: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Reset student password
    
    Admin: Can only reset passwords for students in their tenant
    Superadmin: Can reset passwords for any student
    """
    
    role = request.state.role
    admin_tenant_id = request.state.tenant_id
    
    # Find student
    student = db.query(User).filter(
        User.id == student_id,
        User.role == "student"
    ).first()
    
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Tenant isolation for admins
    if role == "admin" and student.tenant_id != admin_tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Update password
    student.hashed_password = hash_password(new_password)
    student.updated_at = datetime.utcnow()
    db.commit()
    
    # Audit log
    await log_admin_action(
        admin_id=request.state.user_id,
        action="password_reset",
        target_id=student_id,
        tenant_id=str(student.tenant_id)
    )
    
    # Send email notification
    await send_password_reset_email(student.email, new_password)
    
    return {"message": "Password reset successfully"}
```


### 2. Student Progress Management

```python
# backend/app/api/v1/admin/progress.py
@router.get("/admin/students/{student_id}/progress")
@require_role(["admin", "superadmin"])
async def get_student_progress(
    student_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    View student's progress across all courses
    
    Admin: Can only view students in their tenant
    Superadmin: Can view any student
    """
    
    role = request.state.role
    admin_tenant_id = request.state.tenant_id
    
    # Find student
    student = db.query(User).filter(
        User.id == student_id,
        User.role == "student"
    ).first()
    
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Tenant isolation for admins
    if role == "admin" and student.tenant_id != admin_tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get all progress
    progress = db.query(StudentProgress).filter(
        StudentProgress.student_id == student_id,
        StudentProgress.tenant_id == student.tenant_id
    ).all()
    
    # Group by course
    courses_progress = {}
    for p in progress:
        course_id = str(p.course_id)
        if course_id not in courses_progress:
            courses_progress[course_id] = {
                "course_id": course_id,
                "course_title": p.course.title,
                "chapters": []
            }
        
        courses_progress[course_id]["chapters"].append({
            "chapter_id": str(p.chapter_id),
            "chapter_title": p.chapter.title,
            "completed": p.completed,
            "score": float(p.score) if p.score else None,
            "completed_at": p.completed_at.isoformat() if p.completed_at else None
        })
    
    return {
        "student_id": student_id,
        "student_name": student.full_name,
        "courses": list(courses_progress.values())
    }

@router.post("/admin/students/{student_id}/unlock-chapter/{chapter_id}")
@require_role(["admin", "superadmin"])
async def unlock_chapter_for_student(
    student_id: str,
    chapter_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Manually unlock a chapter for a student (admin override)
    
    Admin: Can only unlock for students in their tenant
    Superadmin: Can unlock for any student
    """
    
    role = request.state.role
    admin_tenant_id = request.state.tenant_id
    
    # Find student
    student = db.query(User).filter(
        User.id == student_id,
        User.role == "student"
    ).first()
    
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Tenant isolation for admins
    if role == "admin" and student.tenant_id != admin_tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Verify chapter exists and belongs to tenant
    chapter = db.query(Chapter).filter(
        Chapter.id == chapter_id,
        Chapter.tenant_id == student.tenant_id
    ).first()
    
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    
    # Check if already unlocked
    existing = db.query(ChapterUnlock).filter(
        ChapterUnlock.student_id == student_id,
        ChapterUnlock.chapter_id == chapter_id,
        ChapterUnlock.tenant_id == student.tenant_id
    ).first()
    
    if existing:
        return {"message": "Chapter already unlocked"}
    
    # Create unlock
    unlock = ChapterUnlock(
        id=uuid4(),
        tenant_id=student.tenant_id,
        student_id=student_id,
        chapter_id=chapter_id,
        unlocked_at=datetime.utcnow(),
        unlocked_by=request.state.user_id  # Track who unlocked
    )
    
    db.add(unlock)
    db.commit()
    
    # Audit log
    await log_admin_action(
        admin_id=request.state.user_id,
        action="chapter_unlocked",
        target_id=student_id,
        tenant_id=str(student.tenant_id),
        metadata={"chapter_id": chapter_id}
    )
    
    return {"message": "Chapter unlocked successfully"}

@router.post("/admin/students/{student_id}/reset-progress/{course_id}")
@require_role(["admin", "superadmin"])
async def reset_student_progress(
    student_id: str,
    course_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Reset student's progress for a course
    
    Admin: Can only reset for students in their tenant
    Superadmin: Can reset for any student
    """
    
    role = request.state.role
    admin_tenant_id = request.state.tenant_id
    
    # Find student
    student = db.query(User).filter(
        User.id == student_id,
        User.role == "student"
    ).first()
    
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Tenant isolation for admins
    if role == "admin" and student.tenant_id != admin_tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Delete all progress for this course
    db.query(StudentProgress).filter(
        StudentProgress.student_id == student_id,
        StudentProgress.course_id == course_id,
        StudentProgress.tenant_id == student.tenant_id
    ).delete()
    
    # Delete all chapter unlocks for this course
    chapter_ids = db.query(Chapter.id).filter(
        Chapter.course_id == course_id,
        Chapter.tenant_id == student.tenant_id
    ).all()
    
    db.query(ChapterUnlock).filter(
        ChapterUnlock.student_id == student_id,
        ChapterUnlock.chapter_id.in_([c[0] for c in chapter_ids]),
        ChapterUnlock.tenant_id == student.tenant_id
    ).delete()
    
    db.commit()
    
    # Audit log
    await log_admin_action(
        admin_id=request.state.user_id,
        action="progress_reset",
        target_id=student_id,
        tenant_id=str(student.tenant_id),
        metadata={"course_id": course_id}
    )
    
    return {"message": "Progress reset successfully"}
```


### 3. Bulk Student Operations

```python
# backend/app/api/v1/admin/bulk_operations.py
@router.post("/admin/students/bulk-import")
@require_role(["admin", "superadmin"])
async def bulk_import_students(
    file: UploadFile,
    tenant_id: str = None,  # Superadmin can specify tenant
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Bulk import students from CSV file
    
    CSV Format: email, full_name, password (optional)
    
    Admin: Imports to their tenant
    Superadmin: Can import to any tenant
    """
    
    role = request.state.role
    admin_tenant_id = request.state.tenant_id
    
    # Determine target tenant
    if role == "admin":
        target_tenant_id = admin_tenant_id
    else:
        target_tenant_id = tenant_id or admin_tenant_id
    
    # Validate tenant
    tenant = db.query(Tenant).filter(
        Tenant.id == target_tenant_id,
        Tenant.is_active == True
    ).first()
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Parse CSV
    content = await file.read()
    csv_data = content.decode('utf-8').splitlines()
    reader = csv.DictReader(csv_data)
    
    results = {
        "success": 0,
        "failed": 0,
        "errors": []
    }
    
    for row in reader:
        try:
            email = row.get('email')
            full_name = row.get('full_name')
            password = row.get('password') or generate_random_password()
            
            # Validate
            if not email or not full_name:
                results["failed"] += 1
                results["errors"].append(f"Missing required fields for {email}")
                continue
            
            # Check for duplicate
            existing = db.query(User).filter(
                User.tenant_id == target_tenant_id,
                User.email == email
            ).first()
            
            if existing:
                results["failed"] += 1
                results["errors"].append(f"Email already exists: {email}")
                continue
            
            # Create student
            student = User(
                id=uuid4(),
                tenant_id=target_tenant_id,
                email=email,
                full_name=full_name,
                hashed_password=hash_password(password),
                role="student",
                is_active=True,
                created_at=datetime.utcnow()
            )
            
            db.add(student)
            results["success"] += 1
            
            # Send welcome email
            await send_welcome_email(email, password, tenant.name)
            
        except Exception as e:
            results["failed"] += 1
            results["errors"].append(f"Error processing {email}: {str(e)}")
    
    db.commit()
    
    # Audit log
    await log_admin_action(
        admin_id=request.state.user_id,
        action="bulk_import",
        target_id=target_tenant_id,
        tenant_id=target_tenant_id,
        metadata=results
    )
    
    return results

@router.post("/admin/students/bulk-activate")
@require_role(["admin", "superadmin"])
async def bulk_activate_students(
    student_ids: List[str],
    is_active: bool,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Bulk activate/deactivate students
    
    Admin: Can only affect students in their tenant
    Superadmin: Can affect students in any tenant
    """
    
    role = request.state.role
    admin_tenant_id = request.state.tenant_id
    
    # Find students
    query = db.query(User).filter(
        User.id.in_(student_ids),
        User.role == "student"
    )
    
    # Tenant isolation for admins
    if role == "admin":
        query = query.filter(User.tenant_id == admin_tenant_id)
    
    students = query.all()
    
    if not students:
        raise HTTPException(status_code=404, detail="No students found")
    
    # Update status
    for student in students:
        student.is_active = is_active
        student.updated_at = datetime.utcnow()
    
    db.commit()
    
    # Audit log
    await log_admin_action(
        admin_id=request.state.user_id,
        action="bulk_activate" if is_active else "bulk_deactivate",
        target_id=",".join(student_ids),
        tenant_id=admin_tenant_id,
        metadata={"count": len(students)}
    )
    
    return {
        "message": f"{len(students)} students {'activated' if is_active else 'deactivated'}",
        "count": len(students)
    }

@router.post("/admin/students/bulk-assign-course")
@require_role(["admin", "superadmin"])
async def bulk_assign_course(
    student_ids: List[str],
    course_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Assign a course to multiple students
    
    Admin: Can only assign to students in their tenant
    Superadmin: Can assign to students in any tenant
    """
    
    role = request.state.role
    admin_tenant_id = request.state.tenant_id
    
    # Verify course exists
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Find students
    query = db.query(User).filter(
        User.id.in_(student_ids),
        User.role == "student"
    )
    
    # Tenant isolation for admins
    if role == "admin":
        query = query.filter(User.tenant_id == admin_tenant_id)
    
    students = query.all()
    
    if not students:
        raise HTTPException(status_code=404, detail="No students found")
    
    # Unlock first chapter for each student
    first_chapter = db.query(Chapter).filter(
        Chapter.course_id == course_id,
        Chapter.order_index == 1
    ).first()
    
    if first_chapter:
        for student in students:
            # Check if already unlocked
            existing = db.query(ChapterUnlock).filter(
                ChapterUnlock.student_id == student.id,
                ChapterUnlock.chapter_id == first_chapter.id,
                ChapterUnlock.tenant_id == student.tenant_id
            ).first()
            
            if not existing:
                unlock = ChapterUnlock(
                    id=uuid4(),
                    tenant_id=student.tenant_id,
                    student_id=student.id,
                    chapter_id=first_chapter.id,
                    unlocked_at=datetime.utcnow(),
                    unlocked_by=request.state.user_id
                )
                db.add(unlock)
    
    db.commit()
    
    # Audit log
    await log_admin_action(
        admin_id=request.state.user_id,
        action="bulk_assign_course",
        target_id=course_id,
        tenant_id=admin_tenant_id,
        metadata={"student_count": len(students)}
    )
    
    return {
        "message": f"Course assigned to {len(students)} students",
        "count": len(students)
    }
```


### 4. Frontend: Admin Student Management Page

```typescript
// frontend/src/pages/AdminStudentManagementPage.tsx
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { 
  Users, Plus, Search, Edit, Trash2, Lock, Unlock, 
  Download, Upload, RotateCcw, BookOpen 
} from 'lucide-react';
import { useAuthStore } from '../stores/authStore';

interface Student {
  id: string;
  email: string;
  full_name: string;
  tenant_id: string;
  tenant_name: string;
  is_active: boolean;
  created_at: string;
  last_login: string | null;
}

export default function AdminStudentManagementPage() {
  const { user } = useAuthStore();
  const queryClient = useQueryClient();
  
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedStudents, setSelectedStudents] = useState<string[]>([]);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showImportModal, setShowImportModal] = useState(false);
  
  const isSuperAdmin = user?.role === 'superadmin';
  
  // Fetch students
  const { data: studentsData, isLoading } = useQuery({
    queryKey: ['admin-students', searchQuery],
    queryFn: async () => {
      const response = await fetch(
        `/api/v1/admin/students?search=${searchQuery}`,
        {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        }
      );
      return response.json();
    }
  });
  
  // Bulk activate/deactivate
  const bulkActivateMutation = useMutation({
    mutationFn: async ({ studentIds, isActive }: { studentIds: string[], isActive: boolean }) => {
      const response = await fetch('/api/v1/admin/students/bulk-activate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({ student_ids: studentIds, is_active: isActive })
      });
      return response.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-students'] });
      setSelectedStudents([]);
    }
  });
  
  // Delete student
  const deleteMutation = useMutation({
    mutationFn: async (studentId: string) => {
      const response = await fetch(`/api/v1/admin/students/${studentId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      return response.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-students'] });
    }
  });
  
  const handleSelectAll = () => {
    if (selectedStudents.length === studentsData?.students.length) {
      setSelectedStudents([]);
    } else {
      setSelectedStudents(studentsData?.students.map((s: Student) => s.id) || []);
    }
  };
  
  const handleSelectStudent = (studentId: string) => {
    setSelectedStudents(prev =>
      prev.includes(studentId)
        ? prev.filter(id => id !== studentId)
        : [...prev, studentId]
    );
  };
  
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center">
            <Users className="h-8 w-8 text-indigo-600 mr-3" />
            Student Management
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            {isSuperAdmin 
              ? 'Manage students across all tenants' 
              : 'Manage students in your organization'}
          </p>
        </div>
        
        <div className="flex space-x-3">
          <button
            onClick={() => setShowImportModal(true)}
            className="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
          >
            <Upload className="h-4 w-4 mr-2" />
            Import CSV
          </button>
          
          <button
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center px-4 py-2 border border-transparent rounded-md text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4 mr-2" />
            Add Student
          </button>
        </div>
      </div>
      
      {/* Search and Filters */}
      <div className="bg-white rounded-lg shadow p-4">
        <div className="flex items-center space-x-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-5 w-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search by name or email..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-md focus:ring-indigo-500 focus:border-indigo-500"
            />
          </div>
          
          {selectedStudents.length > 0 && (
            <div className="flex items-center space-x-2">
              <span className="text-sm text-gray-600">
                {selectedStudents.length} selected
              </span>
              
              <button
                onClick={() => bulkActivateMutation.mutate({ 
                  studentIds: selectedStudents, 
                  isActive: true 
                })}
                className="inline-flex items-center px-3 py-1 border border-gray-300 rounded-md text-sm text-gray-700 bg-white hover:bg-gray-50"
              >
                <Unlock className="h-4 w-4 mr-1" />
                Activate
              </button>
              
              <button
                onClick={() => bulkActivateMutation.mutate({ 
                  studentIds: selectedStudents, 
                  isActive: false 
                })}
                className="inline-flex items-center px-3 py-1 border border-gray-300 rounded-md text-sm text-gray-700 bg-white hover:bg-gray-50"
              >
                <Lock className="h-4 w-4 mr-1" />
                Deactivate
              </button>
            </div>
          )}
        </div>
      </div>
      
      {/* Students Table */}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left">
                <input
                  type="checkbox"
                  checked={selectedStudents.length === studentsData?.students.length}
                  onChange={handleSelectAll}
                  className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                />
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Student
              </th>
              {isSuperAdmin && (
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Tenant
                </th>
              )}
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Status
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Last Login
              </th>
              <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {isLoading ? (
              <tr>
                <td colSpan={isSuperAdmin ? 6 : 5} className="px-6 py-4 text-center text-gray-500">
                  Loading...
                </td>
              </tr>
            ) : studentsData?.students.length === 0 ? (
              <tr>
                <td colSpan={isSuperAdmin ? 6 : 5} className="px-6 py-4 text-center text-gray-500">
                  No students found
                </td>
              </tr>
            ) : (
              studentsData?.students.map((student: Student) => (
                <tr key={student.id} className="hover:bg-gray-50">
                  <td className="px-6 py-4">
                    <input
                      type="checkbox"
                      checked={selectedStudents.includes(student.id)}
                      onChange={() => handleSelectStudent(student.id)}
                      className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                    />
                  </td>
                  <td className="px-6 py-4">
                    <div>
                      <div className="text-sm font-medium text-gray-900">
                        {student.full_name}
                      </div>
                      <div className="text-sm text-gray-500">
                        {student.email}
                      </div>
                    </div>
                  </td>
                  {isSuperAdmin && (
                    <td className="px-6 py-4 text-sm text-gray-900">
                      {student.tenant_name}
                    </td>
                  )}
                  <td className="px-6 py-4">
                    <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                      student.is_active
                        ? 'bg-green-100 text-green-800'
                        : 'bg-red-100 text-red-800'
                    }`}>
                      {student.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-500">
                    {student.last_login 
                      ? new Date(student.last_login).toLocaleDateString()
                      : 'Never'}
                  </td>
                  <td className="px-6 py-4 text-right text-sm font-medium">
                    <div className="flex justify-end space-x-2">
                      <button
                        onClick={() => window.location.href = `/admin/students/${student.id}/progress`}
                        className="text-indigo-600 hover:text-indigo-900"
                        title="View Progress"
                      >
                        <BookOpen className="h-4 w-4" />
                      </button>
                      
                      <button
                        onClick={() => window.location.href = `/admin/students/${student.id}/edit`}
                        className="text-gray-600 hover:text-gray-900"
                        title="Edit"
                      >
                        <Edit className="h-4 w-4" />
                      </button>
                      
                      <button
                        onClick={() => {
                          if (confirm('Are you sure you want to delete this student?')) {
                            deleteMutation.mutate(student.id);
                          }
                        }}
                        className="text-red-600 hover:text-red-900"
                        title="Delete"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
```


### 5. Tenant-Level Controls (Superadmin Only)

```python
# backend/app/api/v1/superadmin/tenants.py
@router.get("/superadmin/tenants")
@require_role(["superadmin"])
async def list_tenants(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    search: str = Query(None),
    is_active: bool = Query(None),
    db: Session = Depends(get_db)
):
    """List all tenants (superadmin only)"""
    
    query = db.query(Tenant)
    
    if search:
        query = query.filter(
            or_(
                Tenant.name.ilike(f"%{search}%"),
                Tenant.domain.ilike(f"%{search}%")
            )
        )
    
    if is_active is not None:
        query = query.filter(Tenant.is_active == is_active)
    
    total = query.count()
    tenants = query.offset((page - 1) * limit).limit(limit).all()
    
    return {
        "tenants": [
            {
                "id": str(t.id),
                "name": t.name,
                "domain": t.domain,
                "subscription_plan": t.subscription_plan,
                "is_active": t.is_active,
                "student_count": db.query(User).filter(
                    User.tenant_id == t.id,
                    User.role == "student"
                ).count(),
                "created_at": t.created_at.isoformat()
            }
            for t in tenants
        ],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        }
    }

@router.post("/superadmin/tenants/{tenant_id}/suspend")
@require_role(["superadmin"])
async def suspend_tenant(
    tenant_id: str,
    reason: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Suspend a tenant (all students lose access)
    """
    
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Suspend tenant
    tenant.is_active = False
    tenant.suspended_at = datetime.utcnow()
    tenant.suspension_reason = reason
    
    # Deactivate all users in tenant
    db.query(User).filter(User.tenant_id == tenant_id).update({
        "is_active": False
    })
    
    db.commit()
    
    # Audit log
    await log_admin_action(
        admin_id=request.state.user_id,
        action="tenant_suspended",
        target_id=tenant_id,
        tenant_id=tenant_id,
        metadata={"reason": reason}
    )
    
    # Send notification emails
    admins = db.query(User).filter(
        User.tenant_id == tenant_id,
        User.role.in_(["admin", "teacher"])
    ).all()
    
    for admin in admins:
        await send_suspension_email(admin.email, tenant.name, reason)
    
    return {"message": "Tenant suspended successfully"}

@router.post("/superadmin/tenants/{tenant_id}/reactivate")
@require_role(["superadmin"])
async def reactivate_tenant(
    tenant_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """Reactivate a suspended tenant"""
    
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Reactivate tenant
    tenant.is_active = True
    tenant.suspended_at = None
    tenant.suspension_reason = None
    
    # Reactivate all users in tenant
    db.query(User).filter(User.tenant_id == tenant_id).update({
        "is_active": True
    })
    
    db.commit()
    
    # Audit log
    await log_admin_action(
        admin_id=request.state.user_id,
        action="tenant_reactivated",
        target_id=tenant_id,
        tenant_id=tenant_id
    )
    
    return {"message": "Tenant reactivated successfully"}

@router.get("/superadmin/tenants/{tenant_id}/analytics")
@require_role(["superadmin"])
async def get_tenant_analytics(
    tenant_id: str,
    db: Session = Depends(get_db)
):
    """Get analytics for a specific tenant"""
    
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Student metrics
    total_students = db.query(User).filter(
        User.tenant_id == tenant_id,
        User.role == "student"
    ).count()
    
    active_students = db.query(User).filter(
        User.tenant_id == tenant_id,
        User.role == "student",
        User.is_active == True
    ).count()
    
    # Course metrics
    total_courses = db.query(Course).filter(
        Course.tenant_id == tenant_id
    ).count()
    
    published_courses = db.query(Course).filter(
        Course.tenant_id == tenant_id,
        Course.is_published == True
    ).count()
    
    # Progress metrics
    total_completions = db.query(StudentProgress).filter(
        StudentProgress.tenant_id == tenant_id,
        StudentProgress.completed == True
    ).count()
    
    # Tutoring metrics
    total_sessions = db.query(TutoringSession).filter(
        TutoringSession.tenant_id == tenant_id
    ).count()
    
    active_sessions = db.query(TutoringSession).filter(
        TutoringSession.tenant_id == tenant_id,
        TutoringSession.status == "active"
    ).count()
    
    return {
        "tenant_id": str(tenant_id),
        "tenant_name": tenant.name,
        "students": {
            "total": total_students,
            "active": active_students,
            "inactive": total_students - active_students
        },
        "courses": {
            "total": total_courses,
            "published": published_courses,
            "draft": total_courses - published_courses
        },
        "progress": {
            "total_completions": total_completions,
            "avg_per_student": total_completions / total_students if total_students > 0 else 0
        },
        "tutoring": {
            "total_sessions": total_sessions,
            "active_sessions": active_sessions
        }
    }
```

## Summary: Admin Control Hierarchy

### Superadmin Powers
- ✅ View and manage ALL tenants
- ✅ View and manage ALL students across tenants
- ✅ Create students in ANY tenant
- ✅ Suspend/reactivate entire tenants
- ✅ View cross-tenant analytics
- ✅ Override any tenant-level restrictions
- ✅ Access break-glass emergency controls

### Tenant Admin Powers
- ✅ View and manage students in THEIR tenant only
- ✅ Create students in their tenant
- ✅ Reset student passwords
- ✅ View student progress
- ✅ Unlock chapters for students (admin override)
- ✅ Reset student progress
- ✅ Bulk import students
- ✅ Bulk activate/deactivate students
- ✅ Assign courses to students
- ❌ Cannot access other tenants
- ❌ Cannot suspend their own tenant
- ❌ Cannot view cross-tenant data

### Teacher Powers
- ✅ View students enrolled in their courses
- ✅ View student progress in their courses
- ❌ Cannot create/delete students
- ❌ Cannot reset passwords
- ❌ Cannot access admin controls

### Student Powers
- ✅ View their own courses and progress
- ✅ Complete chapters and quizzes
- ✅ Join tutoring sessions
- ❌ Cannot see other students' data
- ❌ Cannot access admin features
- ❌ Cannot modify course content

## Key Security Principles

1. **Tenant Isolation**: Every query includes `tenant_id` filter
2. **Role-Based Access**: Middleware enforces role requirements
3. **Audit Logging**: All admin actions logged immutably
4. **Fail-Closed**: Access denied by default
5. **Least Privilege**: Users get minimum permissions needed
6. **Data Sovereignty**: Student data stays within tenant boundaries

---

**Status**: Multi-tenant architecture with admin controls fully documented
**Next Steps**: Implement backend APIs and frontend admin pages
