# Secrets Management with Kiro Secret Store

## Overview

Never store secrets in code or .env files. Use Kiro's built-in secret store for all sensitive data.

## Storing Secrets

### Basic Usage

```bash
# Store a secret
kiro secret set SECRET_NAME "secret_value"

# Store with description
kiro secret set AWS_ACCESS_KEY_ID "AKIA..." --description "Production AWS access"

# List all secrets (values hidden)
kiro secret list

# Get a secret value
kiro secret get SECRET_NAME

# Delete a secret
kiro secret delete SECRET_NAME
```

### Environment-Specific Secrets

Use prefixes to organize by environment:

```bash
# Development
kiro secret set DEV_STRIPE_KEY "sk_test_..."
kiro secret set DEV_DATABASE_URL "postgresql://localhost/dev"

# Production
kiro secret set PROD_STRIPE_KEY "sk_live_..."
kiro secret set PROD_DATABASE_URL "postgresql://prod.example.com/db"
```

## Common Secrets for Your Project

### Payment Processing
```bash
kiro secret set STRIPE_SECRET_KEY "sk_live_..."
kiro secret set STRIPE_WEBHOOK_SECRET "whsec_..."
kiro secret set STRIPE_PUBLISHABLE_KEY "pk_live_..."
```

### AWS Services
```bash
kiro secret set AWS_ACCESS_KEY_ID "AKIA..."
kiro secret set AWS_SECRET_ACCESS_KEY "..."
kiro secret set AWS_REGION "us-east-1"
```

### Database
```bash
kiro secret set DATABASE_URL "postgresql://user:pass@host:5432/db"
kiro secret set REDIS_URL "redis://localhost:6379"
```

### Authentication
```bash
kiro secret set JWT_SECRET "your-256-bit-secret"
kiro secret set JWT_ALGORITHM "HS256"
kiro secret set JWT_EXPIRATION "3600"
```

### AI Services
```bash
kiro secret set GEMINI_API_KEY "..."
kiro secret set DEEPGRAM_API_KEY "..."
kiro secret set CARTESIA_API_KEY "..."
kiro secret set HEDRA_API_KEY "..."
```

### LiveKit
```bash
kiro secret set LIVEKIT_API_KEY "..."
kiro secret set LIVEKIT_API_SECRET "..."
kiro secret set LIVEKIT_URL "wss://your-livekit.com"
```

## Using Secrets in Code

### Python (FastAPI)
```python
import os
from functools import lru_cache

@lru_cache()
def get_settings():
    return {
        "stripe_key": os.getenv("STRIPE_SECRET_KEY"),
        "database_url": os.getenv("DATABASE_URL"),
        "jwt_secret": os.getenv("JWT_SECRET")
    }

# Usage
settings = get_settings()
stripe.api_key = settings["stripe_key"]
```

### TypeScript (React)
```typescript
// Only use public keys in frontend!
const config = {
  stripePublishableKey: import.meta.env.VITE_STRIPE_PUBLISHABLE_KEY,
  apiUrl: import.meta.env.VITE_API_URL
};
```

## Security Best Practices

### 1. Never Commit Secrets
```bash
# Add to .gitignore
echo ".env*" >> .gitignore
echo "secrets/" >> .gitignore
```

### 2. Rotation Schedule
- **API Keys**: Every 90 days
- **Database Passwords**: Every 30 days
- **JWT Secrets**: Every 180 days
- **Webhook Secrets**: Every 90 days

### 3. Access Control
- Only store secrets in Kiro Secret Store
- Use environment-specific prefixes
- Document what each secret is for
- Limit who has access to production secrets

### 4. Audit Trail
```bash
# Check when secrets were last updated
kiro secret list --show-dates

# Review secret access logs
kiro secret audit
```

## Emergency Procedures

### If a Secret is Compromised

1. **Immediately rotate the secret**:
   ```bash
   # Generate new secret
   NEW_SECRET=$(openssl rand -hex 32)
   
   # Update in Kiro
   kiro secret set COMPROMISED_SECRET "$NEW_SECRET"
   ```

2. **Update the service**:
   - Redeploy with new secret
   - Verify service is working
   - Revoke old secret at provider

3. **Document the incident**:
   ```bash
   kiro secret set COMPROMISED_SECRET "$NEW_SECRET" \
     --description "Rotated on $(date) due to compromise"
   ```

### Backup Secrets

```bash
# Export secrets (encrypted)
kiro secret export --output secrets-backup-$(date +%Y%m%d).enc

# Restore from backup
kiro secret import secrets-backup-20240211.enc
```

## Checklist

Before deploying:
- [ ] All secrets stored in Kiro Secret Store
- [ ] No secrets in .env files
- [ ] No secrets in code
- [ ] .gitignore includes .env*
- [ ] Production secrets use PROD_ prefix
- [ ] Secrets have descriptions
- [ ] Rotation schedule documented
- [ ] Backup created

## Common Mistakes to Avoid

❌ **Don't**: Store secrets in .env files
✅ **Do**: Use Kiro Secret Store

❌ **Don't**: Commit secrets to git
✅ **Do**: Add .env* to .gitignore

❌ **Don't**: Use the same secrets for dev and prod
✅ **Do**: Use environment-specific prefixes

❌ **Don't**: Share secrets via Slack/email
✅ **Do**: Use Kiro Secret Store sharing features

❌ **Don't**: Hardcode secrets in code
✅ **Do**: Load from environment variables
