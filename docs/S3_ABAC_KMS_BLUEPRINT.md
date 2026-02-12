# S3 ABAC + KMS Security Blueprint
## Tenant Isolation for Media Assets

## Overview

This document provides production-ready IAM policies, KMS key policies, and S3 bucket policies for tenant-isolated media storage using Attribute-Based Access Control (ABAC).

---

## 1. S3 Bucket Policy (Tenant Isolation + Encryption Enforcement)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyUnencryptedObjectUploads",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::momteach-platform-media/*",
      "Condition": {
        "StringNotEquals": {
          "s3:x-amz-server-side-encryption": "aws:kms"
        }
      }
    },
    {
      "Sid": "DenyIncorrectKMSKey",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::momteach-platform-media/*",
      "Condition": {
        "StringNotEquals": {
          "s3:x-amz-server-side-encryption-aws-kms-key-id": "arn:aws:kms:us-east-1:ACCOUNT_ID:key/KEY_ID"
        }
      }
    },
    {
      "Sid": "EnforceTenantPrefixAccess",
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::ACCOUNT_ID:role/MomTeachAppRole"
      },
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject"
      ],
      "Resource": "arn:aws:s3:::momteach-platform-media/tenants/${aws:PrincipalTag/TenantId}/*",
      "Condition": {
        "StringEquals": {
          "s3:x-amz-server-side-encryption": "aws:kms"
        }
      }
    },
    {
      "Sid": "AllowListOwnTenantPrefix",
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::ACCOUNT_ID:role/MomTeachAppRole"
      },
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::momteach-platform-media",
      "Condition": {
        "StringLike": {
          "s3:prefix": "tenants/${aws:PrincipalTag/TenantId}/*"
        }
      }
    }
  ]
}
```

