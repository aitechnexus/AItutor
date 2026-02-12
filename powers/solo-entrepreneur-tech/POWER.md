---
name: "solo-entrepreneur-tech"
displayName: "Solo Entrepreneur Tech Stack"
description: "Complete technical co-founder for solo entrepreneurs - handles development workflows, testing strategies, deployment procedures, and secrets management for building production-ready SaaS applications."
keywords: ["solo-entrepreneur", "full-stack", "deployment", "testing", "devops", "saas", "startup"]
author: "Ramesh Gnanasekaran"
---

# Solo Entrepreneur Tech Stack

Your complete technical co-founder for building, testing, and deploying production-ready applications as a solo entrepreneur.

## Overview

This power provides everything you need to handle the full technical stack of your SaaS application as a solo entrepreneur. It combines best practices, workflows, and practical guidance for:

- **Development workflows** - Daily routines, code quality, and best practices
- **Testing strategies** - Unit, integration, and E2E testing patterns
- **Deployment procedures** - Safe, repeatable deployment with rollback plans
- **Secrets management** - Secure credential storage with Kiro Secret Store
- **Database management** - Migrations, backups, and optimization
- **Security & performance** - Production-ready patterns and checklists

This is a Knowledge Base Power - pure documentation and guidance without MCP server dependencies. All the tools you need (sqlite, playwright, filesystem, etc.) are available through Kiro's standard MCP servers.

## Available Steering Files

This power includes detailed guides for specific workflows:

- **getting-started** - Quick setup guide and daily development workflow
- **deployment-checklist** - Comprehensive pre-deployment and deployment procedures
- **secrets-management** - Secure secrets handling with Kiro Secret Store

To read a specific guide:
```
Ask Kiro to read the steering file: "getting-started", "deployment-checklist", or "secrets-management"
```

## Core Capabilities

### 1. Development & Coding
- Code generation following best practices
- Refactoring and optimization recommendations
- Automated code review patterns
- API design patterns (REST/GraphQL)
- Documentation generation

### 2. Testing
- Unit test generation and patterns
- Integration test setup
- E2E test scenarios with Playwright
- Test coverage analysis
- Property-based testing strategies

### 3. Deployment
- Docker containerization
- CI/CD pipeline configuration
- Environment management
- Health checks and monitoring
- Rollback procedures

### 4. Secrets Management
- Secure storage with Kiro Secret Store
- Environment-specific secrets organization
- Rotation reminders and schedules
- Access control patterns

### 5. Database Management
- Schema design best practices
- Migration scripts and procedures
- Query optimization
- Backup strategies

### 6. Infrastructure
- AWS resource setup
- Serverless configuration
- Cost optimization
- Scaling strategies

## Quick Start

### 1. Set Up Your Secrets

Store all sensitive credentials securely:

```bash
# Stripe
kiro secret set STRIPE_SECRET_KEY "sk_test_..."
kiro secret set STRIPE_WEBHOOK_SECRET "whsec_..."

# AWS
kiro secret set AWS_ACCESS_KEY_ID "AKIA..."
kiro secret set AWS_SECRET_ACCESS_KEY "..."

# Database
kiro secret set DATABASE_URL "postgresql://..."

# AI Services
kiro secret set GEMINI_API_KEY "..."
```

### 2. Verify Your Environment

```bash
# Check Python
python --version  # Should be 3.10+

# Check Node
node --version  # Should be 18+

# Check Docker
docker --version
```

### 3. Start Development

```bash
# Backend
cd backend && uvicorn app.main:app --reload

# Frontend
cd frontend && npm run dev
```

### 4. Read the Guides

Ask Kiro to read the steering files for detailed workflows:
- Start with **getting-started** for daily development routine
- Review **deployment-checklist** before any deployment
- Follow **secrets-management** for secure credential handling

## Daily Development Workflow

### Morning Routine
1. Pull latest changes: `git pull origin main`
2. Start development servers (backend + frontend)
3. Run linters: `black backend/` and `npm run lint`

### Feature Development (TDD Approach)
1. Create feature branch: `git checkout -b feature/name`
2. Write tests first
3. Implement feature
4. Run tests: `pytest tests/`
5. Commit and push

### Code Quality
```bash
# Format code
black backend/
npm run format

# Run linters
flake8 backend/
npm run lint

# Type checking
mypy backend/
npm run type-check
```

## Testing Strategy

### Unit Tests
```python
# tests/test_feature.py
def test_new_feature():
    result = new_feature()
    assert result == expected_value
```

Run with: `pytest tests/ -v`

### Integration Tests
Test API endpoints, database interactions, and service integrations.

### E2E Tests
Use Playwright MCP for browser automation and user flow testing.

### Coverage Goals
- Aim for 80%+ code coverage
- Test edge cases and error conditions
- Mock external services

## Deployment Checklist

Before deploying to production:

### Pre-Deployment
- [ ] All tests passing
- [ ] Code linted and formatted
- [ ] No console.log or debug statements
- [ ] All secrets in Kiro Secret Store
- [ ] Database migrations tested
- [ ] Backup created

### Deployment Steps
1. Backup current state
2. Run database migrations
3. Deploy backend (Docker/ECS)
4. Deploy frontend (S3/CloudFront)
5. Verify deployment

### Post-Deployment
- [ ] Health checks passing
- [ ] Error rates normal (<1%)
- [ ] Response times acceptable (<500ms)
- [ ] User flows working
- [ ] Monitor for 30 minutes

**For complete deployment procedures, read the deployment-checklist steering file.**

## Secrets Management

### Core Principles
- **Never commit secrets** to git
- **Use Kiro Secret Store** for all sensitive data
- **Rotate regularly** (API keys every 90 days)
- **Use environment prefixes** (DEV_, PROD_)

### Common Secrets
```bash
# Payment
kiro secret set STRIPE_SECRET_KEY "..."

# AWS
kiro secret set AWS_ACCESS_KEY_ID "..."

# Database
kiro secret set DATABASE_URL "..."

# Authentication
kiro secret set JWT_SECRET "..."
```

**For complete secrets management guide, read the secrets-management steering file.**

## Project Structure

```
project/
├── backend/
│   ├── app/
│   │   ├── api/          # API endpoints
│   │   ├── models/       # Database models
│   │   ├── services/     # Business logic
│   │   └── core/         # Config, security
│   ├── tests/            # Test files
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── pages/        # Page components
│   │   └── services/     # API clients
│   └── package.json
├── database/
│   ├── migrations/       # DB migrations
│   └── schema.sql
└── docs/                 # Documentation
```

## Best Practices

### Code Style
- Follow PEP 8 for Python
- Use TypeScript strict mode
- Write descriptive variable names
- Keep functions under 50 lines
- Add docstrings to all functions

### Git Workflow
- Create feature branches
- Write meaningful commit messages
- Keep commits small and focused
- Rebase before merging
- Delete branches after merge

### Testing
- Write tests before code (TDD)
- Aim for 80%+ coverage
- Test edge cases
- Mock external services
- Use fixtures for test data

### Security
- Never commit secrets
- Use Kiro Secret Store
- Validate all inputs
- Sanitize user data
- Use parameterized queries

### Performance
- Optimize database queries
- Use caching where appropriate
- Lazy load components
- Minimize bundle size
- Monitor response times

## Common Tasks

### Add New API Endpoint
1. Create route in `backend/app/api/v1/`
2. Add service logic in `backend/app/services/`
3. Write tests in `tests/unit/`
4. Update API documentation

### Add New Database Table
1. Create model in `backend/app/models/`
2. Create migration in `database/migrations/`
3. Run migration
4. Add tests for the model

### Add New Frontend Page
1. Create page component in `frontend/src/pages/`
2. Add route in `frontend/src/App.tsx`
3. Create API service if needed
4. Add tests

## Troubleshooting

### Backend Won't Start
```bash
# Check if port is in use
lsof -i :8000

# Check database connection
psql $DATABASE_URL -c "SELECT 1;"

# Check environment variables
env | grep DATABASE_URL
```

### Frontend Build Fails
```bash
# Clear and reinstall
rm -rf node_modules package-lock.json
npm install

# Check TypeScript errors
npm run type-check
```

### Tests Failing
```bash
# Run with verbose output
pytest tests/ -v -s

# Run single test
pytest tests/test_auth.py::test_login -v
```

## Monitoring & Observability

### Key Metrics
- Error rate (should be <1%)
- Response time (p95 <500ms)
- Database query performance
- Memory and CPU usage

### Logging
```bash
# Backend logs
aws logs tail /aws/ecs/backend --follow

# Database slow queries
psql $DATABASE_URL -c "SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 10;"
```

### Alerts
Set up alerts for:
- Error rate spikes
- Response time degradation
- Database connection failures
- High memory/CPU usage

## Emergency Procedures

### Rollback Deployment
```bash
# Revert backend
aws ecs update-service --service backend --task-definition backend:PREVIOUS

# Revert frontend
aws s3 sync s3://backup-bucket/ s3://frontend-bucket/ --delete
```

### Rotate Compromised Secret
```bash
# Generate new secret
NEW_SECRET=$(openssl rand -hex 32)

# Update in Kiro
kiro secret set COMPROMISED_SECRET "$NEW_SECRET"

# Redeploy services
```

## Resources

### Documentation
- Project README
- API Documentation: `docs/API.md`
- Architecture: `docs/ARCHITECTURE.md`
- Deployment: `docs/DEPLOYMENT.md`

### External Resources
- FastAPI: https://fastapi.tiangolo.com/
- React: https://react.dev/
- Docker: https://docs.docker.com/
- AWS: https://docs.aws.amazon.com/

## Getting Help

1. Check the relevant steering file for detailed guidance
2. Review troubleshooting section above
3. Search documentation with DuckDuckGo MCP
4. Ask Kiro for specific guidance on your issue

---

**Power Type:** Knowledge Base Power (no MCP servers required)
**Version:** 1.0.0
**Last Updated:** February 2026
