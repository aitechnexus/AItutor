# Getting Started with Solo Entrepreneur Tech Stack

Welcome! This power is your complete technical co-founder, helping you build, test, and deploy your SaaS application.

## Quick Setup (5 minutes)

### 1. Store Your Secrets

First, secure all your API keys and credentials:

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
kiro secret set DEEPGRAM_API_KEY "..."
kiro secret set CARTESIA_API_KEY "..."
```

### 2. Verify Your Environment

```bash
# Check Python environment
python --version  # Should be 3.10+
pip list | grep fastapi

# Check Node environment
node --version  # Should be 18+
npm --version

# Check Docker
docker --version
docker-compose --version
```

### 3. Run Initial Tests

```bash
# Backend tests
cd backend
pytest tests/

# Frontend tests
cd frontend
npm test
```

## Daily Workflow

### Morning Routine

1. **Pull latest changes**
   ```bash
   git pull origin main
   ```

2. **Start development servers**
   ```bash
   # Terminal 1: Backend
   cd backend && uvicorn app.main:app --reload
   
   # Terminal 2: Frontend
   cd frontend && npm run dev
   ```

3. **Check for issues**
   ```bash
   # Run linters
   black backend/
   npm run lint
   ```

### Feature Development

1. **Create feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Write tests first** (TDD approach)
   ```python
   # tests/test_new_feature.py
   def test_new_feature():
       result = new_feature()
       assert result == expected_value
   ```

3. **Implement feature**
   - Follow existing code patterns
   - Keep functions small and focused
   - Add docstrings and comments

4. **Run tests**
   ```bash
   pytest tests/test_new_feature.py -v
   ```

5. **Commit and push**
   ```bash
   git add .
   git commit -m "feat: add new feature description"
   git push origin feature/your-feature-name
   ```

## Key Commands

### Development

```bash
# Start backend with auto-reload
uvicorn app.main:app --reload --port 8000

# Start frontend dev server
npm run dev

# Run database migrations
python database/migrations/run_migrations.py

# Seed test data
python scripts/seed_data.py
```

### Testing

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_auth.py -v

# Run with coverage
pytest --cov=app tests/

# Frontend tests
npm test
npm run test:e2e
```

### Code Quality

```bash
# Format Python code
black backend/
isort backend/

# Lint Python
flake8 backend/
mypy backend/

# Format TypeScript
npm run format

# Lint TypeScript
npm run lint
```

### Deployment

```bash
# Build Docker image
docker build -t aitutor-backend .

# Run locally
docker-compose up

# Deploy to production (after checklist!)
./scripts/deploy.sh production
```

## Project Structure

```
AITutor/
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
│   │   ├── services/     # API clients
│   │   └── utils/        # Utilities
│   └── package.json
├── database/
│   ├── migrations/       # DB migrations
│   └── schema.sql
└── docs/                 # Documentation
```

## Common Tasks

### Add a New API Endpoint

1. Create route in `backend/app/api/v1/`
2. Add service logic in `backend/app/services/`
3. Write tests in `tests/unit/`
4. Update API documentation

### Add a New Database Table

1. Create model in `backend/app/models/`
2. Create migration in `database/migrations/`
3. Run migration: `python database/migrations/run_migrations.py`
4. Add tests for the model

### Add a New Frontend Page

1. Create page component in `frontend/src/pages/`
2. Add route in `frontend/src/App.tsx`
3. Create API service if needed
4. Add tests

## Troubleshooting

### Backend won't start

```bash
# Check if port is in use
lsof -i :8000

# Check database connection
psql $DATABASE_URL -c "SELECT 1;"

# Check environment variables
env | grep DATABASE_URL
```

### Frontend build fails

```bash
# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install

# Check for TypeScript errors
npm run type-check
```

### Tests failing

```bash
# Run with verbose output
pytest tests/ -v -s

# Run single test
pytest tests/test_auth.py::test_login -v

# Check test database
psql $TEST_DATABASE_URL -c "\dt"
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

## Next Steps

1. **Read the guides**:
   - `development-workflow.md` - Detailed daily workflow
   - `testing-strategy.md` - Testing best practices
   - `deployment-checklist.md` - Before you deploy
   - `secrets-management.md` - Secure your credentials

2. **Set up monitoring**:
   - Configure error tracking (Sentry)
   - Set up logging (CloudWatch)
   - Create health check endpoints
   - Set up alerts

3. **Plan your first deployment**:
   - Review deployment checklist
   - Test on staging environment
   - Schedule deployment window
   - Prepare rollback plan

## Getting Help

- Check the troubleshooting guide
- Review relevant steering files
- Search documentation with DuckDuckGo MCP
- Ask Kiro for specific guidance

## Resources

- Project README: `README.md`
- API Documentation: `docs/API.md`
- Architecture: `docs/ARCHITECTURE.md`
- Deployment: `docs/DEPLOYMENT.md`

Happy coding! 🚀
