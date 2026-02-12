# GDPR Compliance Runbook
## Data Subject Access Requests (DSAR) & Right to Erasure

## Overview

This runbook provides step-by-step procedures for handling GDPR data subject requests, including data export, deletion, and audit requirements.

---

## 1. Right of Access (Data Export)

### Request Workflow

```python
async def handle_data_export_request(tenant_id: UUID, user_id: UUID, requester_id: UUID):
    """
    Export all personal data for a user (GDPR Article 15)
    """
    
    # 1. Verify authorization
    if not await verify_export_authorization(tenant_id, user_id, requester_id):
        raise UnauthorizedError("Only user or tenant admin can request export")
    
    # 2. Audit the request
    await audit_log(
        tenant_id=tenant_id,
        user_id=requester_id,
        action="data_export_requested",
        resource_type="user",
        resource_id=str(user_id)
    )
    
    # 3. Export metadata from Databricks
    metadata_export = await export_user_metadata(tenant_id, user_id)
    
    # 4. Export media assets from S3
    media_export = await export_user_media(tenant_id, user_id)
    
    # 5. Create secure download bundle
    export_bundle = await create_export_bundle(
        tenant_id=tenant_id,
        user_id=user_id,
        metadata=metadata_export,
        media=media_export
    )
    
    # 6. Generate time-limited download URL (24 hours)
    download_url = await generate_secure_download_url(
        export_bundle,
        expires_in=86400
    )
    
    # 7. Notify user
    await send_export_notification(user_id, download_url)
    
    return {
        "export_id": export_bundle.id,
        "download_url": download_url,
        "expires_at": export_bundle.expires_at
    }
```

