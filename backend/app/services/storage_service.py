"""
Tenant-aware file storage service with S3 integration
"""
import os
import boto3
from typing import Optional, Dict, Any, List
from uuid import UUID
from botocore.exceptions import ClientError
from ..core.exceptions import StorageError, TenantNotFoundError

class TenantStorageService:
    """Service for tenant-isolated file storage operations"""
    
    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        self.bucket_name = os.getenv('S3_BUCKET_NAME', 'momteach-ai-platform')
    
    def _get_tenant_prefix(self, tenant_id: UUID) -> str:
        """Generate tenant-specific S3 prefix"""
        return f"tenants/{tenant_id}"
    
    def _get_tenant_path(self, tenant_id: UUID, file_path: str) -> str:
        """Generate full tenant-isolated S3 key"""
        tenant_prefix = self._get_tenant_prefix(tenant_id)
        # Remove leading slash if present
        clean_path = file_path.lstrip('/')
        return f"{tenant_prefix}/{clean_path}"
    
    async def upload_file(
        self, 
        tenant_id: UUID, 
        file_path: str, 
        file_data: bytes,
        content_type: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> str:
        """Upload file to tenant-isolated S3 path"""
        
        s3_key = self._get_tenant_path(tenant_id, file_path)
        
        try:
            upload_args = {
                'Bucket': self.bucket_name,
                'Key': s3_key,
                'Body': file_data
            }
            
            if content_type:
                upload_args['ContentType'] = content_type
            
            if metadata:
                # Add tenant_id to metadata for additional security
                metadata['tenant_id'] = str(tenant_id)
                upload_args['Metadata'] = metadata
            
            self.s3_client.put_object(**upload_args)
            
            # Return the S3 URL
            return f"https://{self.bucket_name}.s3.amazonaws.com/{s3_key}"
            
        except ClientError as e:
            raise StorageError(f"Failed to upload file for tenant {tenant_id}: {str(e)}")
    
    async def download_file(self, tenant_id: UUID, file_path: str) -> bytes:
        """Download file from tenant-isolated S3 path"""
        
        s3_key = self._get_tenant_path(tenant_id, file_path)
        
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            
            # Verify tenant_id in metadata for additional security
            metadata = response.get('Metadata', {})
            if metadata.get('tenant_id') and metadata['tenant_id'] != str(tenant_id):
                raise StorageError(f"Tenant isolation violation: file belongs to different tenant")
            
            return response['Body'].read()
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                raise StorageError(f"File not found for tenant {tenant_id}: {file_path}")
            raise StorageError(f"Failed to download file for tenant {tenant_id}: {str(e)}")
    
    async def delete_file(self, tenant_id: UUID, file_path: str) -> bool:
        """Delete file from tenant-isolated S3 path"""
        
        s3_key = self._get_tenant_path(tenant_id, file_path)
        
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            return True
            
        except ClientError as e:
            raise StorageError(f"Failed to delete file for tenant {tenant_id}: {str(e)}")
    
    async def list_files(
        self, 
        tenant_id: UUID, 
        prefix: str = "", 
        max_keys: int = 1000
    ) -> List[Dict[str, Any]]:
        """List files in tenant-isolated S3 path"""
        
        tenant_prefix = self._get_tenant_prefix(tenant_id)
        full_prefix = f"{tenant_prefix}/{prefix}" if prefix else tenant_prefix
        
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=full_prefix,
                MaxKeys=max_keys
            )
            
            files = []
            for obj in response.get('Contents', []):
                # Remove tenant prefix from key for clean file paths
                clean_key = obj['Key'].replace(f"{tenant_prefix}/", "", 1)
                files.append({
                    'file_path': clean_key,
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'],
                    'etag': obj['ETag'].strip('"')
                })
            
            return files
            
        except ClientError as e:
            raise StorageError(f"Failed to list files for tenant {tenant_id}: {str(e)}")
    
    async def get_presigned_url(
        self, 
        tenant_id: UUID, 
        file_path: str, 
        expiration: int = 3600,
        http_method: str = 'GET'
    ) -> str:
        """Generate presigned URL for tenant-isolated file access"""
        
        s3_key = self._get_tenant_path(tenant_id, file_path)
        
        try:
            if http_method.upper() == 'GET':
                url = self.s3_client.generate_presigned_url(
                    'get_object',
                    Params={'Bucket': self.bucket_name, 'Key': s3_key},
                    ExpiresIn=expiration
                )
            elif http_method.upper() == 'PUT':
                url = self.s3_client.generate_presigned_url(
                    'put_object',
                    Params={'Bucket': self.bucket_name, 'Key': s3_key},
                    ExpiresIn=expiration
                )
            else:
                raise ValueError(f"Unsupported HTTP method: {http_method}")
            
            return url
            
        except ClientError as e:
            raise StorageError(f"Failed to generate presigned URL for tenant {tenant_id}: {str(e)}")
    
    async def upload_avatar(self, tenant_id: UUID, user_id: UUID, avatar_data: bytes) -> str:
        """Upload user avatar with tenant isolation"""
        
        file_path = f"avatars/{user_id}/avatar.jpg"
        return await self.upload_file(
            tenant_id=tenant_id,
            file_path=file_path,
            file_data=avatar_data,
            content_type="image/jpeg",
            metadata={
                "user_id": str(user_id),
                "file_type": "avatar"
            }
        )
    
    async def upload_course_content(
        self, 
        tenant_id: UUID, 
        course_id: UUID, 
        content_data: bytes,
        content_type: str = "application/json"
    ) -> str:
        """Upload course content with tenant isolation"""
        
        file_path = f"courses/{course_id}/content.json"
        return await self.upload_file(
            tenant_id=tenant_id,
            file_path=file_path,
            file_data=content_data,
            content_type=content_type,
            metadata={
                "course_id": str(course_id),
                "file_type": "course_content"
            }
        )
    
    async def upload_avatar_video(
        self, 
        tenant_id: UUID, 
        session_id: UUID, 
        video_data: bytes
    ) -> str:
        """Upload avatar video with tenant isolation"""
        
        file_path = f"avatars/videos/{session_id}/avatar_video.mp4"
        return await self.upload_file(
            tenant_id=tenant_id,
            file_path=file_path,
            file_data=video_data,
            content_type="video/mp4",
            metadata={
                "session_id": str(session_id),
                "file_type": "avatar_video"
            }
        )
    
    async def get_tenant_storage_usage(self, tenant_id: UUID) -> Dict[str, Any]:
        """Get storage usage statistics for tenant"""
        
        tenant_prefix = self._get_tenant_prefix(tenant_id)
        
        try:
            total_size = 0
            file_count = 0
            
            paginator = self.s3_client.get_paginator('list_objects_v2')
            pages = paginator.paginate(Bucket=self.bucket_name, Prefix=tenant_prefix)
            
            for page in pages:
                for obj in page.get('Contents', []):
                    total_size += obj['Size']
                    file_count += 1
            
            return {
                "tenant_id": tenant_id,
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "file_count": file_count,
                "storage_prefix": tenant_prefix
            }
            
        except ClientError as e:
            raise StorageError(f"Failed to get storage usage for tenant {tenant_id}: {str(e)}")