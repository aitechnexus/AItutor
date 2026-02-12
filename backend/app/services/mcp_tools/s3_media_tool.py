"""
S3MediaTool - ABAC-Enforced Media Operations

This tool provides secure S3 operations with Attribute-Based Access Control (ABAC)
enforcement, ensuring tenant isolation at the storage layer.
"""
import logging
from typing import Any, Dict, Optional
from uuid import UUID, uuid4
import boto3
from botocore.exceptions import ClientError

from ...schemas.mcp import TenantContext, ToolResult
from ...core.exceptions import SecurityError, ToolExecutionError, QuotaExceededError

logger = logging.getLogger(__name__)


class S3MediaTool:
    """
    S3 Media Tool - ABAC-enforced storage operations
    
    Features:
    - Attribute-Based Access Control (ABAC)
    - Tenant-prefixed paths
    - KMS encryption
    - Pre-signed URLs
    - Usage tracking
    
    Security:
    - All paths must start with tenants/{tenant_id}/
    - STS assume role with session tags
    - KMS encryption enforced
    - No cross-tenant access possible
    """
    
    def __init__(
        self,
        bucket_name: str = "momteach-platform-media",
        kms_key_id: Optional[str] = None,
        app_role_arn: Optional[str] = None,
        usage_service=None,
        audit_service=None
    ):
        """
        Initialize S3 Media Tool
        
        Args:
            bucket_name: S3 bucket name
            kms_key_id: KMS key ID for encryption
            app_role_arn: IAM role ARN for STS assume role
            usage_service: Usage tracking service
            audit_service: Audit service for logging
        """
        self.bucket_name = bucket_name
        self.kms_key_id = kms_key_id
        self.app_role_arn = app_role_arn
        self.usage_service = usage_service
        self.audit_service = audit_service
        
        # Tool metadata
        self.name = "s3_media_operation"
        self.description = "Execute ABAC-enforced S3 operations"
        self.role_required = None  # Available to all authenticated users
        self.quota_cost = {"storage_gb": 0}  # Tracked per operation
    
    async def execute(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> ToolResult:
        """
        Execute S3 operation with ABAC enforcement
        
        Args:
            context: Tenant context
            params: Operation parameters
                - operation: upload|download|delete|list (required)
                - key: S3 key (required for upload/download/delete)
                - data: File data (required for upload)
                - prefix: S3 prefix (required for list)
                - expiry: Pre-signed URL expiry in seconds (optional, default: 3600)
                
        Returns:
            ToolResult with operation result
            
        Raises:
            SecurityError: If path validation fails
            ToolExecutionError: If operation fails
        """
        operation = params.get("operation")
        
        if not operation:
            return ToolResult(
                success=False,
                error="Missing required parameter: operation"
            )
        
        try:
            # Route to appropriate operation
            if operation == "upload":
                result = await self.upload(context, params)
            elif operation == "download":
                result = await self.download(context, params)
            elif operation == "delete":
                result = await self.delete(context, params)
            elif operation == "list":
                result = await self.list_objects(context, params)
            elif operation == "get_presigned_url":
                result = await self.get_presigned_url(context, params)
            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown operation: {operation}"
                )
            
            return ToolResult(success=True, data=result)
            
        except SecurityError:
            # Re-raise security errors
            raise
            
        except Exception as e:
            logger.error(
                f"S3 operation error: tenant_id={context.tenant_id}, "
                f"operation={operation}, error={e}",
                exc_info=True
            )
            
            # Audit log error
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action=f"s3_{operation}_failed",
                    resource_type="storage",
                    resource_id=params.get("key", "unknown"),
                    success=False,
                    error_message=str(e)
                )
            
            raise ToolExecutionError(f"S3 operation failed: {str(e)}") from e
    
    async def upload(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Upload file to S3 with ABAC enforcement and quota reservation
        
        Args:
            context: Tenant context
            params: Upload parameters
                - key: S3 key (required)
                - data: File data (required)
                - content_type: MIME type (optional)
                - metadata: Custom metadata (optional)
                
        Returns:
            Dictionary with upload result
        """
        key = params.get("key")
        data = params.get("data")
        content_type = params.get("content_type", "application/octet-stream")
        metadata = params.get("metadata", {})
        
        if not key or not data:
            raise ValueError("Missing required parameters: key, data")
        
        # Step 1: Verify key starts with tenant prefix
        if not self._validate_s3_path(context.tenant_id, key):
            await self._audit_security_violation(
                context,
                "invalid_s3_path",
                {"key": key}
            )
            raise SecurityError(
                f"Invalid S3 key: {key}. Must start with tenants/{context.tenant_id}/"
            )
        
        # Step 2: Calculate storage size and reserve quota BEFORE upload
        file_size_gb = len(data) / (1024 ** 3)  # Convert bytes to GB
        reservation_id = None
        
        if self.usage_service:
            # Atomic quota reservation
            reservation_id = await self.usage_service.reserve(
                tenant_id=context.tenant_id,
                resource_type="storage_gb",
                amount=file_size_gb
            )
            
            if not reservation_id:
                # Quota exceeded - audit and raise
                await self._audit_security_violation(
                    context,
                    "storage_quota_exceeded",
                    {"key": key, "size_gb": file_size_gb}
                )
                raise QuotaExceededError(
                    resource_type="storage_gb",
                    required=file_size_gb,
                    available=0  # Would need to query current available
                )
        
        try:
            # Step 3: Get S3 client with session tags
            s3_client = await self._get_s3_client(context)
            
            # Step 4: Upload with KMS encryption
            put_params = {
                "Bucket": self.bucket_name,
                "Key": key,
                "Body": data,
                "ContentType": content_type,
                "Metadata": metadata
            }
            
            # Add KMS encryption if key ID provided
            if self.kms_key_id:
                put_params["ServerSideEncryption"] = "aws:kms"
                put_params["SSEKMSKeyId"] = self.kms_key_id
            
            s3_client.put_object(**put_params)
            
            # Step 5: Commit quota reservation on success
            if reservation_id and self.usage_service:
                await self.usage_service.commit(reservation_id)
            
            # Step 6: Audit log
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="s3_upload",
                    resource_type="storage",
                    resource_id=key,
                    success=True,
                    metadata={"size_bytes": len(data), "size_gb": file_size_gb}
                )
            
            logger.info(
                f"File uploaded: tenant_id={context.tenant_id}, key={key}, "
                f"size={len(data)} bytes"
            )
            
            return {
                "key": key,
                "size_bytes": len(data),
                "bucket": self.bucket_name
            }
            
        except ClientError as e:
            # Release reservation on S3 error
            if reservation_id and self.usage_service:
                await self.usage_service.release(reservation_id)
            
            logger.error(f"S3 upload error: {e}", exc_info=True)
            raise ToolExecutionError(f"Upload failed: {str(e)}") from e
        
        except Exception as e:
            # Release reservation on any error
            if reservation_id and self.usage_service:
                await self.usage_service.release(reservation_id)
            raise
    
    async def download(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Download file from S3 with ABAC enforcement
        
        Args:
            context: Tenant context
            params: Download parameters
                - key: S3 key (required)
                
        Returns:
            Dictionary with file data
        """
        key = params.get("key")
        
        if not key:
            raise ValueError("Missing required parameter: key")
        
        # Validate path
        if not self._validate_s3_path(context.tenant_id, key):
            raise SecurityError(
                f"Invalid S3 key: {key}. Must start with tenants/{context.tenant_id}/"
            )
        
        # Get S3 client
        s3_client = await self._get_s3_client(context)
        
        try:
            response = s3_client.get_object(
                Bucket=self.bucket_name,
                Key=key
            )
            
            data = response["Body"].read()
            
            # Audit log
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="s3_download",
                    resource_type="storage",
                    resource_id=key,
                    success=True
                )
            
            return {
                "key": key,
                "data": data,
                "content_type": response.get("ContentType"),
                "size_bytes": len(data)
            }
            
        except ClientError as e:
            logger.error(f"S3 download error: {e}", exc_info=True)
            raise ToolExecutionError(f"Download failed: {str(e)}") from e
    
    async def delete(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Delete file from S3 with ABAC enforcement
        
        Args:
            context: Tenant context
            params: Delete parameters
                - key: S3 key (required)
                
        Returns:
            Dictionary with deletion result
        """
        key = params.get("key")
        
        if not key:
            raise ValueError("Missing required parameter: key")
        
        # Validate path
        if not self._validate_s3_path(context.tenant_id, key):
            raise SecurityError(
                f"Invalid S3 key: {key}. Must start with tenants/{context.tenant_id}/"
            )
        
        # Get S3 client
        s3_client = await self._get_s3_client(context)
        
        try:
            s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=key
            )
            
            # Audit log
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="s3_delete",
                    resource_type="storage",
                    resource_id=key,
                    success=True
                )
            
            return {"key": key, "deleted": True}
            
        except ClientError as e:
            logger.error(f"S3 delete error: {e}", exc_info=True)
            raise ToolExecutionError(f"Delete failed: {str(e)}") from e
    
    async def list_objects(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        List objects in S3 with ABAC enforcement
        
        Args:
            context: Tenant context
            params: List parameters
                - prefix: S3 prefix (optional, defaults to tenant root)
                - max_keys: Maximum keys to return (optional, default: 1000)
                
        Returns:
            Dictionary with object list
        """
        prefix = params.get("prefix", f"tenants/{context.tenant_id}/")
        max_keys = params.get("max_keys", 1000)
        
        # Validate prefix
        if not self._validate_s3_path(context.tenant_id, prefix):
            raise SecurityError(
                f"Invalid S3 prefix: {prefix}. Must start with tenants/{context.tenant_id}/"
            )
        
        # Get S3 client
        s3_client = await self._get_s3_client(context)
        
        try:
            response = s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys
            )
            
            objects = [
                {
                    "key": obj["Key"],
                    "size": obj["Size"],
                    "last_modified": obj["LastModified"].isoformat()
                }
                for obj in response.get("Contents", [])
            ]
            
            return {
                "objects": objects,
                "count": len(objects),
                "prefix": prefix
            }
            
        except ClientError as e:
            logger.error(f"S3 list error: {e}", exc_info=True)
            raise ToolExecutionError(f"List failed: {str(e)}") from e
    
    async def get_presigned_url(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate pre-signed URL for S3 object
        
        Args:
            context: Tenant context
            params: URL parameters
                - key: S3 key (required)
                - expiry: Expiry in seconds (optional, default: 3600)
                - operation: get_object|put_object (optional, default: get_object)
                
        Returns:
            Dictionary with pre-signed URL
        """
        key = params.get("key")
        expiry = params.get("expiry", 3600)
        operation = params.get("operation", "get_object")
        
        if not key:
            raise ValueError("Missing required parameter: key")
        
        # Validate path
        if not self._validate_s3_path(context.tenant_id, key):
            raise SecurityError(
                f"Invalid S3 key: {key}. Must start with tenants/{context.tenant_id}/"
            )
        
        # Get S3 client
        s3_client = await self._get_s3_client(context)
        
        try:
            url = s3_client.generate_presigned_url(
                ClientMethod=operation,
                Params={
                    "Bucket": self.bucket_name,
                    "Key": key
                },
                ExpiresIn=expiry
            )
            
            return {
                "url": url,
                "key": key,
                "expires_in": expiry
            }
            
        except ClientError as e:
            logger.error(f"Pre-signed URL error: {e}", exc_info=True)
            raise ToolExecutionError(f"URL generation failed: {str(e)}") from e
    
    def _validate_s3_path(self, tenant_id: UUID, path: str) -> bool:
        """
        Validate S3 path follows tenant prefix rules
        
        Args:
            tenant_id: Tenant UUID
            path: S3 path or key
            
        Returns:
            True if path is valid, False otherwise
        """
        if not path:
            return False
        
        expected_prefix = f"tenants/{tenant_id}/"
        is_valid = path.startswith(expected_prefix)
        
        if not is_valid:
            logger.warning(
                f"Invalid S3 path: {path}. Expected prefix: {expected_prefix}"
            )
        
        return is_valid
    
    async def _get_s3_client(self, context: TenantContext):
        """
        Get S3 client with session tags for ABAC
        
        Args:
            context: Tenant context
            
        Returns:
            boto3 S3 client
        """
        if self.app_role_arn:
            # Assume role with session tags for ABAC
            sts_client = boto3.client("sts")
            
            response = sts_client.assume_role(
                RoleArn=self.app_role_arn,
                RoleSessionName=f"tenant-{context.tenant_id}",
                Tags=[
                    {"Key": "TenantId", "Value": str(context.tenant_id)},
                    {"Key": "UserId", "Value": str(context.user_id)}
                ]
            )
            
            credentials = response["Credentials"]
            
            return boto3.client(
                "s3",
                aws_access_key_id=credentials["AccessKeyId"],
                aws_secret_access_key=credentials["SecretAccessKey"],
                aws_session_token=credentials["SessionToken"]
            )
        else:
            # Use default credentials (for local development)
            return boto3.client("s3")
    
    async def _audit_security_violation(
        self,
        context: TenantContext,
        violation_type: str,
        metadata: Dict[str, Any]
    ) -> None:
        """
        Audit security violation
        
        Args:
            context: Tenant context
            violation_type: Type of violation
            metadata: Additional metadata
        """
        if self.audit_service:
            await self.audit_service.log(
                context=context,
                action=f"security_violation_{violation_type}",
                resource_type="storage",
                resource_id=metadata.get("key", "unknown"),
                success=False,
                metadata=metadata
            )
        else:
            logger.error(
                f"Security violation: {violation_type}, "
                f"tenant_id={context.tenant_id}, metadata={metadata}"
            )
