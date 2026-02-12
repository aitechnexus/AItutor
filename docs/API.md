# AITutor API Documentation

## Overview

The AITutor API provides a comprehensive multi-tenant interface for managing AI-powered educational content and interactive tutoring sessions. All API endpoints enforce tenant isolation and require proper authentication.

## Base URL

```
Production: https://api.aitutor.com/api/v1
Development: http://localhost:8000/api/v1
```

## Authentication

### JWT Token Authentication

Most endpoints require JWT token authentication:

```bash
Authorization: Bearer <jwt_token>
```

### API Key Authentication

Some endpoints support API key authentication:

```bash
X-API-Key: <api_key>
```

## Authentication Endpoints

### POST /auth/login

Authenticate user and receive JWT token.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "password123",
  "tenant_domain": "example-school"
}
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "tenant_id": "123e4567-e89b-12d3-a456-426614174001",
  "role": "student"
}
```

### GET /auth/me

Get current user information.

**Response:**
```json
{
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "tenant_id": "123e4567-e89b-12d3-a456-426614174001",
  "tenant_domain": "example-school",
  "role": "student"
}
```

### POST /auth/api-keys

Create API key (tenant admin only).

**Request:**
```json
{
  "name": "Integration Key",
  "permissions": ["read_courses", "create_sessions"],
  "expires_at": "2024-12-31T23:59:59Z"
}
```

**Response:**
```json
{
  "api_key": "ak_1234567890abcdef",
  "key_id": "123e4567-e89b-12d3-a456-426614174002",
  "name": "Integration Key",
  "permissions": ["read_courses", "create_sessions"],
  "expires_at": "2024-12-31T23:59:59Z"
}
```

## Tenant Management

### GET /tenants/me

Get current tenant information with statistics.

**Response:**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174001",
  "name": "Example School",
  "domain": "example-school",
  "subscription_plan": "premium",
  "settings": {
    "max_users": 500,
    "max_courses": 100,
    "ai_services_enabled": ["gemini", "deepgram", "cartesia"]
  },
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-15T10:30:00Z",
  "is_active": true,
  "stats": {
    "total_users": 45,
    "total_courses": 12,
    "total_sessions": 234,
    "active_users": 38
  }
}
```

### PUT /tenants/me

Update current tenant information (tenant admin only).

**Request:**
```json
{
  "name": "Updated School Name",
  "subscription_plan": "enterprise"
}
```

### GET /tenants/me/settings

Get tenant settings.

**Response:**
```json
{
  "max_users": 500,
  "max_courses": 100,
  "ai_services_enabled": ["gemini", "deepgram", "cartesia"],
  "custom_branding": {
    "logo_url": "https://example.com/logo.png",
    "primary_color": "#1f2937"
  },
  "data_retention_days": 365,
  "api_access_enabled": true
}
```

### PUT /tenants/me/settings

Update tenant settings (tenant admin only).

**Request:**
```json
{
  "max_users": 1000,
  "ai_services_enabled": ["gemini", "deepgram", "cartesia", "hedra"],
  "custom_branding": {
    "logo_url": "https://example.com/new-logo.png",
    "primary_color": "#3b82f6"
  }
}
```

## User Management

### GET /users/me

Get current user information with statistics.

**Response:**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "tenant_id": "123e4567-e89b-12d3-a456-426614174001",
  "email": "user@example.com",
  "role": "student",
  "profile": {
    "first_name": "John",
    "last_name": "Doe",
    "grade_level": "Grade 5",
    "subjects_of_interest": ["Mathematics", "Science"]
  },
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-15T10:30:00Z",
  "is_active": true,
  "last_login": "2024-01-15T09:15:00Z",
  "stats": {
    "total_courses": 5,
    "total_sessions": 23,
    "active_courses": 3
  }
}
```

### GET /users

List users in tenant.

**Query Parameters:**
- `skip` (int): Number of records to skip (default: 0)
- `limit` (int): Maximum records to return (default: 100, max: 1000)
- `role` (string): Filter by role (student, teacher, parent, tenant_admin)

**Response:**
```json
[
  {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "tenant_id": "123e4567-e89b-12d3-a456-426614174001",
    "email": "user@example.com",
    "role": "student",
    "profile": {
      "first_name": "John",
      "last_name": "Doe"
    },
    "created_at": "2024-01-01T00:00:00Z",
    "is_active": true,
    "last_login": "2024-01-15T09:15:00Z"
  }
]
```

### POST /users

Create new user (tenant admin only).

**Request:**
```json
{
  "email": "newuser@example.com",
  "password": "secure_password",
  "role": "student",
  "profile": {
    "first_name": "Jane",
    "last_name": "Smith",
    "grade_level": "Grade 4"
  }
}
```

### PUT /users/{user_id}

Update user information (tenant admin only).

**Request:**
```json
{
  "role": "teacher",
  "profile": {
    "first_name": "Jane",
    "last_name": "Smith-Johnson"
  }
}
```

### DELETE /users/{user_id}

Delete user (tenant admin only).

**Response:**
```json
{
  "message": "User deleted successfully"
}
```

## Course Management

### GET /courses

List courses in tenant.

**Query Parameters:**
- `skip` (int): Number of records to skip
- `limit` (int): Maximum records to return
- `subject` (string): Filter by subject
- `grade_level` (string): Filter by grade level
- `created_by` (uuid): Filter by creator

**Response:**
```json
[
  {
    "id": "123e4567-e89b-12d3-a456-426614174003",
    "tenant_id": "123e4567-e89b-12d3-a456-426614174001",
    "created_by": "123e4567-e89b-12d3-a456-426614174000",
    "title": "Introduction to Fractions",
    "description": "Learn the basics of fractions with interactive examples",
    "subject": "Mathematics",
    "grade_level": "Grade 5",
    "content": {
      "chapters": [
        {
          "title": "What are Fractions?",
          "slides": [
            {
              "title": "Understanding Parts of a Whole",
              "content": "A fraction represents parts of a whole...",
              "type": "text_with_image"
            }
          ]
        }
      ]
    },
    "ai_metadata": {
      "generated_by": "gemini-2.0-flash",
      "generation_time": "2024-01-15T10:00:00Z",
      "tokens_used": 1500
    },
    "created_at": "2024-01-15T10:00:00Z",
    "is_published": true
  }
]
```

### POST /courses

Create new course.

**Request:**
```json
{
  "title": "Advanced Algebra",
  "description": "Comprehensive algebra course for high school students",
  "subject": "Mathematics",
  "grade_level": "Grade 9",
  "content": {
    "chapters": []
  }
}
```

### GET /courses/{course_id}

Get specific course.

### PUT /courses/{course_id}

Update course.

### DELETE /courses/{course_id}

Delete course.

### POST /courses/generate

Generate course using AI.

**Request:**
```json
{
  "subject": "Mathematics",
  "grade_level": "Grade 5",
  "topic": "Fractions",
  "learning_objectives": [
    "Understand what fractions represent",
    "Compare and order fractions",
    "Add and subtract fractions"
  ],
  "duration_minutes": 45,
  "difficulty_level": "beginner"
}
```

**Response:**
```json
{
  "generation_id": "123e4567-e89b-12d3-a456-426614174004",
  "status": "in_progress",
  "estimated_completion": "2024-01-15T10:05:00Z"
}
```

## Tutoring Sessions

### GET /sessions

List tutoring sessions.

**Response:**
```json
[
  {
    "id": "123e4567-e89b-12d3-a456-426614174005",
    "tenant_id": "123e4567-e89b-12d3-a456-426614174001",
    "user_id": "123e4567-e89b-12d3-a456-426614174000",
    "course_id": "123e4567-e89b-12d3-a456-426614174003",
    "session_type": "interactive",
    "session_data": {
      "room_name": "tenant_123_session_456",
      "avatar_character": "teacher_female_1",
      "voice_settings": {
        "voice_id": "cartesia_voice_1",
        "speed": 1.0,
        "pitch": 1.0
      }
    },
    "started_at": "2024-01-15T14:00:00Z",
    "ended_at": "2024-01-15T14:45:00Z",
    "duration_seconds": 2700
  }
]
```

### POST /sessions

Create new tutoring session.

**Request:**
```json
{
  "course_id": "123e4567-e89b-12d3-a456-426614174003",
  "session_type": "interactive",
  "session_data": {
    "avatar_character": "teacher_female_1",
    "voice_settings": {
      "voice_id": "cartesia_voice_1"
    }
  }
}
```

**Response:**
```json
{
  "session_id": "123e4567-e89b-12d3-a456-426614174005",
  "room_name": "tenant_123_session_456",
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "livekit_url": "wss://your-project.livekit.cloud"
}
```

### GET /sessions/{session_id}

Get specific session.

### PUT /sessions/{session_id}/end

End tutoring session.

## Usage Analytics

### GET /analytics/usage

Get usage analytics for tenant.

**Query Parameters:**
- `period` (string): Time period (day, week, month, year)
- `start_date` (string): Start date (ISO format)
- `end_date` (string): End date (ISO format)

**Response:**
```json
{
  "period": "month",
  "start_date": "2024-01-01T00:00:00Z",
  "end_date": "2024-01-31T23:59:59Z",
  "metrics": {
    "api_calls": 15420,
    "ai_tokens_used": 2500000,
    "storage_bytes": 1073741824,
    "session_minutes": 12450,
    "courses_generated": 25,
    "active_users": 45
  },
  "costs": {
    "ai_services": 125.50,
    "storage": 15.25,
    "total": 140.75
  },
  "daily_breakdown": [
    {
      "date": "2024-01-01",
      "api_calls": 450,
      "ai_tokens": 75000,
      "session_minutes": 380
    }
  ]
}
```

### GET /analytics/users

Get user analytics.

### GET /analytics/courses

Get course analytics.

## Rate Limiting

All API endpoints are subject to rate limiting based on tenant subscription:

- **Basic Plan**: 1,000 requests/hour
- **Premium Plan**: 5,000 requests/hour  
- **Enterprise Plan**: 25,000 requests/hour

Rate limit headers are included in responses:

```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1642694400
```

## Error Handling

### Error Response Format

```json
{
  "error_code": "TENANT_NOT_FOUND",
  "message": "Tenant with domain 'invalid-domain' not found",
  "detail": "The specified tenant domain does not exist or is inactive"
}
```

### Common Error Codes

- `AUTHENTICATION_FAILED` (401): Invalid credentials or token
- `ACCESS_DENIED` (403): Insufficient permissions
- `TENANT_NOT_FOUND` (404): Tenant does not exist
- `USER_NOT_FOUND` (404): User does not exist
- `RATE_LIMIT_EXCEEDED` (429): Rate limit exceeded
- `TENANT_ISOLATION_VIOLATION` (403): Cross-tenant access attempt
- `USAGE_LIMIT_EXCEEDED` (402): Subscription limit exceeded

## Webhooks

### Configuration

Webhooks can be configured per tenant to receive real-time notifications:

```json
{
  "url": "https://your-app.com/webhooks/aitutor",
  "events": ["course.generated", "session.completed", "user.created"],
  "secret": "webhook_secret_key"
}
```

### Event Types

- `course.generated`: Course generation completed
- `course.published`: Course published
- `session.started`: Tutoring session started
- `session.completed`: Tutoring session ended
- `user.created`: New user registered
- `usage.limit_reached`: Usage limit threshold reached

### Webhook Payload

```json
{
  "event": "course.generated",
  "tenant_id": "123e4567-e89b-12d3-a456-426614174001",
  "timestamp": "2024-01-15T10:05:00Z",
  "data": {
    "course_id": "123e4567-e89b-12d3-a456-426614174003",
    "title": "Introduction to Fractions",
    "created_by": "123e4567-e89b-12d3-a456-426614174000"
  }
}
```

## SDK and Libraries

### Python SDK

```python
from aitutor_sdk import AITutorClient

client = AITutorClient(
    api_key="your_api_key",
    base_url="https://api.aitutor.com"
)

# Create course
course = client.courses.create({
    "title": "Math Basics",
    "subject": "Mathematics",
    "grade_level": "Grade 3"
})

# Start session
session = client.sessions.create({
    "course_id": course.id,
    "session_type": "interactive"
})
```

### JavaScript SDK

```javascript
import { AITutorClient } from '@aitutor/sdk';

const client = new AITutorClient({
  apiKey: 'your_api_key',
  baseUrl: 'https://api.aitutor.com'
});

// Create course
const course = await client.courses.create({
  title: 'Math Basics',
  subject: 'Mathematics',
  gradeLevel: 'Grade 3'
});

// Start session
const session = await client.sessions.create({
  courseId: course.id,
  sessionType: 'interactive'
});
```

## Testing

### Postman Collection

A comprehensive Postman collection is available with all API endpoints and example requests.

### Test Tenant

For testing purposes, use the default tenant:
- Domain: `default`
- Admin user: `admin@default.com` / `password123`

### Rate Limit Testing

Test endpoints include higher rate limits for development:
- Development: 10,000 requests/hour
- Testing: No rate limits

## Support

For API support:
- Documentation: https://docs.aitutor.com
- Support: support@aitutor.com
- Status: https://status.aitutor.com