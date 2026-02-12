# AITutor Deployment Guide

## Overview

This guide covers deploying the AITutor multi-tenant AI educational platform in various environments.

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend API   │    │   Database      │
│   React + TS    │───▶│   FastAPI       │───▶│   PostgreSQL    │
│   Port: 3000    │    │   Port: 8000    │    │   Port: 5432    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   Redis Cache   │
                       │   Port: 6379    │
                       └─────────────────┘
```

## Quick Start with Docker

### Prerequisites
- Docker and Docker Compose
- Git

### 1. Clone and Setup
```bash
git clone <repository-url>
cd AITutor
```

### 2. Environment Configuration
```bash
# Copy environment templates
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local

# Update API keys in backend/.env
# Update frontend API URL in frontend/.env.local
```

### 3. Start Services
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Check service health
docker-compose ps
```

### 4. Initialize Database
```bash
# Run database migrations
docker-compose exec backend python -c "
import asyncio
from app.core.database import init_db
asyncio.run(init_db())
"
```

### 5. Access Application
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

## Development Setup

### Prerequisites
- Node.js 18+
- Python 3.9+
- PostgreSQL 13+
- Redis 6+

### 1. Automated Setup
```bash
./scripts/setup-dev.sh
```

### 2. Manual Setup

#### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Create .env file with your configuration
cp .env.example .env
```

#### Frontend
```bash
cd frontend
npm install

# Create environment file
cp .env.example .env.local
```

#### Database
```bash
# Create databases
createdb aitutor
createdb aitutor_test

# Run migrations
cd backend
source .venv/bin/activate
python -c "
import asyncio
from app.core.database import init_db
asyncio.run(init_db())
"
```

### 3. Start Development Servers
```bash
# Terminal 1: Backend
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload

# Terminal 2: Frontend
cd frontend
npm run dev
```

## Production Deployment

### Environment Variables

#### Backend (.env)
```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/aitutor

# Redis
REDIS_URL=redis://host:6379

# Security
JWT_SECRET_KEY=your-secure-secret-key

# AI Services
GOOGLE_API_KEY=your_gemini_api_key
DEEPGRAM_API_KEY=your_deepgram_api_key
CARTESIA_API_KEY=your_cartesia_api_key
HEDRA_API_KEY=your_hedra_api_key

# LiveKit
LIVEKIT_API_KEY=your_livekit_api_key
LIVEKIT_API_SECRET=your_livekit_api_secret
LIVEKIT_URL=wss://your-project.livekit.cloud

# Environment
ENVIRONMENT=production
SQL_DEBUG=false
```

#### Frontend (.env.local)
```bash
VITE_API_URL=https://your-api-domain.com
VITE_ENVIRONMENT=production
```

### AWS Deployment

#### 1. Infrastructure Setup
```bash
cd terraform
terraform init
terraform plan
terraform apply
```

#### 2. Container Deployment
```bash
# Build and push images
docker build -t aitutor-backend ./backend
docker build -t aitutor-frontend ./frontend

# Tag and push to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com
docker tag aitutor-backend:latest <account>.dkr.ecr.us-east-1.amazonaws.com/aitutor-backend:latest
docker push <account>.dkr.ecr.us-east-1.amazonaws.com/aitutor-backend:latest
```

### Database Migration

#### Production Migration
```bash
# Backup existing data
pg_dump existing_db > backup.sql

# Run migration script
python database/migrations/001_initial_schema.py

# Verify migration
python -c "
import asyncio
from backend.app.core.database import init_db
asyncio.run(init_db())
print('Migration completed successfully')
"
```

## Multi-Tenant Configuration

### Creating Tenants

#### Via API
```bash
curl -X POST http://localhost:8000/api/v1/tenants \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Example School",
    "domain": "example-school",
    "subscription_plan": "basic"
  }'
```

#### Via Python Script
```python
import asyncio
from backend.app.services.tenant_service import TenantService
from backend.app.schemas.tenant import TenantCreate
from backend.app.core.database import AsyncSessionLocal

async def create_tenant():
    async with AsyncSessionLocal() as db:
        tenant_service = TenantService(db)
        tenant_data = TenantCreate(
            name="Example School",
            domain="example-school",
            subscription_plan="basic"
        )
        tenant = await tenant_service.create_tenant(tenant_data)
        print(f"Created tenant: {tenant.id}")

asyncio.run(create_tenant())
```

### Creating Users
```python
import asyncio
from backend.app.services.user_service import UserService
from backend.app.schemas.user import UserCreate
from backend.app.core.database import AsyncSessionLocal

async def create_user():
    async with AsyncSessionLocal() as db:
        user_service = UserService(db)
        user_data = UserCreate(
            email="admin@example-school.com",
            password="secure_password",
            role="tenant_admin"
        )
        user = await user_service.create_user(tenant_id, user_data)
        print(f"Created user: {user.id}")

asyncio.run(create_user())
```

## Monitoring and Maintenance

### Health Checks
```bash
# Backend health
curl http://localhost:8000/health

# Database connection
curl http://localhost:8000/api/v1/tenants/me
```

### Logs
```bash
# Docker logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Application logs
tail -f backend/logs/app.log
```

### Database Maintenance
```bash
# Backup
pg_dump aitutor > backup_$(date +%Y%m%d).sql

# Vacuum and analyze
psql aitutor -c "VACUUM ANALYZE;"

# Check database size
psql aitutor -c "
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables 
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
"
```

## Security Considerations

### Production Checklist
- [ ] Change default JWT secret key
- [ ] Use HTTPS for all communications
- [ ] Configure CORS properly
- [ ] Set up database connection pooling
- [ ] Enable database SSL
- [ ] Configure Redis authentication
- [ ] Set up proper firewall rules
- [ ] Enable audit logging
- [ ] Configure rate limiting
- [ ] Set up monitoring and alerting

### API Security
- JWT tokens with short expiration
- API key authentication for external integrations
- Rate limiting per tenant and user
- Input validation and sanitization
- SQL injection prevention through ORM

### Data Security
- Encryption at rest (database)
- Encryption in transit (HTTPS/TLS)
- Tenant data isolation
- Regular security audits
- Backup encryption

## Troubleshooting

### Common Issues

#### Database Connection Errors
```bash
# Check PostgreSQL status
pg_isready -h localhost -p 5432

# Check connection string
python -c "
import asyncpg
import asyncio
async def test():
    conn = await asyncpg.connect('postgresql://user:pass@localhost/aitutor')
    print('Connection successful')
    await conn.close()
asyncio.run(test())
"
```

#### Redis Connection Errors
```bash
# Check Redis status
redis-cli ping

# Test connection
python -c "
import redis
r = redis.Redis(host='localhost', port=6379, db=0)
print(r.ping())
"
```

#### Frontend Build Issues
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install

# Check for TypeScript errors
npm run build
```

### Performance Optimization

#### Database
- Add indexes for tenant_id columns
- Use connection pooling
- Configure query optimization
- Monitor slow queries

#### Caching
- Implement Redis caching for frequent queries
- Cache tenant settings and configurations
- Use CDN for static assets

#### API
- Implement response compression
- Use async/await for all I/O operations
- Configure proper rate limiting
- Monitor API response times

## Support

For deployment issues:
1. Check logs for error messages
2. Verify environment variables
3. Test database and Redis connections
4. Check API endpoints with curl
5. Review security configurations

For development support, see the main README.md file.