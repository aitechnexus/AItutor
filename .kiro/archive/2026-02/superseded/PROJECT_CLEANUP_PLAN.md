# Project Cleanup Plan
## Removing Outdated Components for New Architecture Scope

## Files to Remove (Outdated Documentation)

### Root Level - Outdated Analysis/Summary Files
- [ ] `AGENTHOOKS.MD` - Superseded by .kiro/hooks/
- [ ] `COMPREHENSIVE_REQUIREMENTS_COVERAGE_ANALYSIS.md` - Old analysis, no longer relevant
- [ ] `DATABRICKS_AND_INFRASTRUCTURE_IMPLEMENTATION_SUMMARY.md` - Superseded by new architecture docs
- [ ] `DESIGN_COVERAGE_FINAL_REPORT.md` - Old design analysis
- [ ] `SERVICES_RESTART_SUMMARY.md` - Temporary operational doc
- [ ] `SKILLS.MD` - Superseded by .kiro/skills/
- [ ] `SPECS.MD` - Superseded by .kiro/specs/
- [ ] `STEERING_AGENT.MD` - Superseded by .kiro/steering/
- [ ] `STRIPE_INTEGRATION_SUMMARY.md` - Superseded by docs/STRIPE_SUBSCRIPTION_IMPLEMENTATION.md
- [ ] `TECHNOLOGY_ENHANCEMENT_FEASIBILITY.md` - Old feasibility study
- [ ] `TEST_FIXES_SUMMARY.md` - Temporary test fix documentation
- [ ] `MCP_SERVER_CONFIG.MD` - Superseded by mcp_config.json

### Root Level - Outdated Frontend Config
- [ ] `src/` directory - Old frontend structure, superseded by `frontend/src/`
- [ ] `tsconfig.json` - Root level, should be in frontend/
- [ ] `tsconfig.node.json` - Root level, should be in frontend/
- [ ] `vite.config.ts` - Root level, should be in frontend/
- [ ] `package.json` - Root level, should be in frontend/
- [ ] `test-app.cjs` - Temporary test file

### Root Level - Temporary/Log Files
- [ ] `agent.log` - Runtime log
- [ ] `agent.pid` - Runtime PID
- [ ] `backend.log` - Runtime log
- [ ] `backend.pid` - Runtime PID
- [ ] `frontend.log` - Runtime log
- [ ] `frontend.pid` - Runtime PID
- [ ] `aitutor.db` - Old SQLite database
- [ ] `dev.db` - Development database

## Files to Keep (Current Architecture)

### Root Level - Essential Documentation
- [x] `README.md` - Main project documentation
- [x] `ARCHITECTURE_REVAMP_SUMMARY.md` - Current architecture overview
- [x] `INTEGRATION_TEST_FINAL_REPORT.md` - Current test status
- [x] `PROJECT_GENERATION_PROMPT.md` - Project context
- [x] `docker-compose.yml` - Container orchestration
- [x] `pytest.ini` - Test configuration
- [x] `.env.local` - Environment configuration

### Root Level - Operational Scripts
- [x] `startup.sh` - Service startup
- [x] `startup-simple.sh` - Simple startup
- [x] `restart-services.sh` - Service restart
- [x] `stop-services.sh` - Service shutdown

### Docs - Production Architecture
- [x] `docs/PRODUCTION_ARCHITECTURE_BLUEPRINT.md` - Core architecture
- [x] `docs/STRIPE_SUBSCRIPTION_IMPLEMENTATION.md` - Billing implementation
- [x] `docs/S3_ABAC_KMS_BLUEPRINT.md` - Security policies
- [x] `docs/GDPR_COMPLIANCE_RUNBOOK.md` - Compliance procedures
- [x] `docs/IMPLEMENTATION_ROADMAP.md` - Implementation plan
- [x] `docs/DATABRICKS_NATIVE_ARCHITECTURE.md` - Data layer architecture
- [x] `docs/API.md` - API documentation
- [x] `docs/DEPLOYMENT.md` - Deployment guide

### Backend - All Current Code
- [x] `backend/` - Complete backend application
- [x] `database/` - Database migrations and schema
- [x] `tests/` - All test suites
- [x] `scripts/` - Utility scripts

### Frontend - All Current Code
- [x] `frontend/` - Complete React application

### Infrastructure
- [x] `terraform/` - Infrastructure as code
- [x] `.github/` - CI/CD workflows
- [x] `.kiro/` - Development tooling

## Cleanup Actions

1. Remove outdated documentation files
2. Remove old src/ directory
3. Remove temporary log/pid files
4. Remove old database files
5. Clean up root-level config files that belong in frontend/
6. Update README.md with new architecture references
