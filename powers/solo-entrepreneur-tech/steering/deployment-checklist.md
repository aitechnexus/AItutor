# Deployment Checklist

## Pre-Deployment Checks

### Code Quality
- [ ] All tests passing (`pytest tests/` and `npm test`)
- [ ] Code linted (`black`, `flake8`, `eslint`)
- [ ] Type checking passed (`mypy`, `tsc`)
- [ ] No console.log or print statements in production code
- [ ] Code reviewed (self-review at minimum)

### Database
- [ ] Migrations tested locally
- [ ] Backup created
- [ ] Rollback plan documented
- [ ] Migration scripts reviewed
- [ ] No data loss scenarios

### Security
- [ ] All secrets in Kiro Secret Store
- [ ] No hardcoded credentials
- [ ] CORS configured correctly
- [ ] Rate limiting enabled
- [ ] SQL injection prevention verified
- [ ] XSS protection in place
- [ ] CSRF tokens implemented

### Dependencies
- [ ] All dependencies up to date
- [ ] Security vulnerabilities checked (`pip audit`, `npm audit`)
- [ ] Unused dependencies removed
- [ ] Lock files committed (`requirements.txt`, `package-lock.json`)

### Configuration
- [ ] Environment variables set
- [ ] Feature flags configured
- [ ] Logging levels appropriate
- [ ] Error tracking enabled (Sentry, etc.)
- [ ] Monitoring configured

### Documentation
- [ ] README updated
- [ ] API documentation current
- [ ] Changelog updated
- [ ] Deployment notes written

## Deployment Steps

### 1. Backup Current State

```bash
# Backup database
pg_dump $DATABASE_URL > backup_$(date +%Y%m%d_%H%M%S).sql

# Tag current version
git tag -a v$(date +%Y%m%d_%H%M%S) -m "Pre-deployment backup"
git push origin --tags
```

### 2. Run Database Migrations

```bash
# Test migrations on staging first
python database/migrations/run_migrations.py --env staging

# If successful, run on production
python database/migrations/run_migrations.py --env production
```

### 3. Deploy Backend

```bash
# Build Docker image
docker build -t aitutor-backend:$(git rev-parse --short HEAD) .

# Tag as latest
docker tag aitutor-backend:$(git rev-parse --short HEAD) aitutor-backend:latest

# Push to registry
docker push aitutor-backend:latest

# Update ECS service (or your deployment method)
aws ecs update-service \
  --cluster aitutor-cluster \
  --service aitutor-backend \
  --force-new-deployment
```

### 4. Deploy Frontend

```bash
cd frontend

# Build production bundle
npm run build

# Upload to S3
aws s3 sync dist/ s3://your-frontend-bucket/ --delete

# Invalidate CloudFront cache
aws cloudfront create-invalidation \
  --distribution-id YOUR_DISTRIBUTION_ID \
  --paths "/*"
```

### 5. Verify Deployment

```bash
# Check health endpoint
curl https://api.yourdomain.com/health

# Check frontend
curl https://yourdomain.com

# Run smoke tests
pytest tests/smoke/
```

## Post-Deployment Verification

### Immediate Checks (0-5 minutes)
- [ ] Health check endpoint responding
- [ ] Database connections working
- [ ] API endpoints functional
- [ ] Frontend loading correctly
- [ ] Authentication working
- [ ] Payment processing functional

### Short-term Monitoring (5-30 minutes)
- [ ] Error rates normal
- [ ] Response times acceptable
- [ ] No spike in 500 errors
- [ ] Database queries performing well
- [ ] Memory usage stable
- [ ] CPU usage normal

### User Flow Testing
- [ ] User can sign up
- [ ] User can log in
- [ ] User can access main features
- [ ] Payment flow works
- [ ] Email notifications sent
- [ ] Real-time features working (LiveKit)

## Monitoring Checklist

### Metrics to Watch

```bash
# Error rate
# Should be < 1%
aws cloudwatch get-metric-statistics \
  --namespace AWS/ApplicationELB \
  --metric-name HTTPCode_Target_5XX_Count \
  --start-time $(date -u -d '5 minutes ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300 \
  --statistics Sum

# Response time
# Should be < 500ms p95
aws cloudwatch get-metric-statistics \
  --namespace AWS/ApplicationELB \
  --metric-name TargetResponseTime \
  --start-time $(date -u -d '5 minutes ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300 \
  --statistics Average
```

### Logs to Check

```bash
# Backend logs
aws logs tail /aws/ecs/aitutor-backend --follow

# Frontend errors (CloudWatch)
aws logs tail /aws/cloudfront/yourdomain.com --follow

# Database slow queries
psql $DATABASE_URL -c "SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 10;"
```

## Rollback Procedure

If issues are detected:

### 1. Immediate Rollback

```bash
# Revert backend to previous version
aws ecs update-service \
  --cluster aitutor-cluster \
  --service aitutor-backend \
  --task-definition aitutor-backend:PREVIOUS_REVISION

# Revert frontend
aws s3 sync s3://your-frontend-bucket-backup/ s3://your-frontend-bucket/ --delete
aws cloudfront create-invalidation --distribution-id YOUR_DISTRIBUTION_ID --paths "/*"
```

### 2. Rollback Database Migrations

```bash
# Restore from backup
psql $DATABASE_URL < backup_TIMESTAMP.sql

# Or run down migrations
python database/migrations/rollback.py --steps 1
```

### 3. Verify Rollback

```bash
# Check health
curl https://api.yourdomain.com/health

# Run smoke tests
pytest tests/smoke/
```

## Post-Deployment Tasks

### Immediate (within 1 hour)
- [ ] Update status page
- [ ] Notify team/stakeholders
- [ ] Monitor error rates
- [ ] Check user feedback channels

### Short-term (within 24 hours)
- [ ] Review deployment metrics
- [ ] Document any issues encountered
- [ ] Update runbooks if needed
- [ ] Schedule post-mortem if issues occurred

### Long-term (within 1 week)
- [ ] Analyze performance impact
- [ ] Review cost changes
- [ ] Update documentation
- [ ] Plan next deployment

## Emergency Contacts

Keep these handy during deployment:

- **AWS Support**: [Your support plan]
- **Database Admin**: [Contact]
- **On-call Engineer**: [Contact]
- **Stripe Support**: https://support.stripe.com

## Deployment Schedule

Best times to deploy:
- ✅ Tuesday-Thursday, 10 AM - 2 PM (low traffic)
- ⚠️ Avoid Mondays (start of week issues)
- ⚠️ Avoid Fridays (weekend coverage)
- ❌ Never deploy on holidays or weekends

## Success Criteria

Deployment is successful when:
- All health checks pass
- Error rate < 1%
- Response time < 500ms p95
- No critical bugs reported
- User flows working
- Monitoring shows normal metrics

## Failure Criteria

Rollback immediately if:
- Error rate > 5%
- Response time > 2s p95
- Database connection failures
- Payment processing broken
- Critical security issue discovered
- Data loss detected
