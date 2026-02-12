"""
AWS Credentials Service for secure credential management
"""
import boto3
import logging
from typing import List, Optional
from uuid import UUID
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from cryptography.fernet import Fernet
import os
import base64

from ..models.aws_config import AWSCredentials
from ..schemas.aws_config import (
    AWSCredentialsCreate, 
    AWSCredentialsUpdate, 
    AWSCredentialsResponse,
    AWSCredentialsTest,
    AWSCredentialsTestResult
)
from ..core.exceptions import AWSCredentialsError

logger = logging.getLogger(__name__)

class AWSCredentialsService:
    """Service for managing AWS credentials securely"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self._encryption_key = self._get_encryption_key()
        self._cipher = Fernet(self._encryption_key)
    
    def _get_encryption_key(self) -> bytes:
        """Get or generate encryption key for credentials"""
        key = os.getenv('AWS_CREDENTIALS_ENCRYPTION_KEY')
        if not key:
            # Generate a new key (should be stored securely in production)
            key = Fernet.generate_key()
            logger.warning("Generated new encryption key. Store this securely: %s", key.decode())
        else:
            key = key.encode()
        return key
    
    def _encrypt_secret(self, secret: str) -> str:
        """Encrypt secret access key"""
        return self._cipher.encrypt(secret.encode()).decode()
    
    def _decrypt_secret(self, encrypted_secret: str) -> str:
        """Decrypt secret access key"""
        return self._cipher.decrypt(encrypted_secret.encode()).decode()
    
    async def create_credentials(
        self, 
        credentials_data: AWSCredentialsCreate, 
        created_by: UUID
    ) -> AWSCredentialsResponse:
        """Create new AWS credentials"""
        try:
            # Test credentials before storing
            test_result = await self.test_credentials(AWSCredentialsTest(
                access_key_id=credentials_data.access_key_id,
                secret_access_key=credentials_data.secret_access_key,
                region=credentials_data.region
            ))
            
            if not test_result.is_valid:
                raise AWSCredentialsError(f"Invalid AWS credentials: {test_result.error_message}")
            
            # Encrypt the secret key
            encrypted_secret = self._encrypt_secret(credentials_data.secret_access_key)
            
            # Create credentials record
            credentials = AWSCredentials(
                access_key_id=credentials_data.access_key_id,
                encrypted_secret_key=encrypted_secret,
                region=credentials_data.region,
                description=credentials_data.description,
                created_by=created_by
            )
            
            self.db.add(credentials)
            await self.db.commit()
            await self.db.refresh(credentials)
            
            logger.info(f"AWS credentials created: {credentials.access_key_id[:8]}...")
            
            return AWSCredentialsResponse(
                id=str(credentials.id),
                access_key_id=credentials.access_key_id,
                region=credentials.region,
                description=credentials.description,
                is_active=credentials.is_active,
                created_at=credentials.created_at,
                updated_at=credentials.updated_at,
                last_used_at=credentials.last_used_at
            )
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to create AWS credentials: {str(e)}")
            raise AWSCredentialsError(f"Failed to create credentials: {str(e)}")
    
    async def get_credentials(self, credentials_id: UUID) -> Optional[AWSCredentialsResponse]:
        """Get AWS credentials by ID (without secret)"""
        try:
            result = await self.db.execute(
                select(AWSCredentials).where(AWSCredentials.id == credentials_id)
            )
            credentials = result.scalar_one_or_none()
            
            if not credentials:
                return None
            
            return AWSCredentialsResponse(
                id=str(credentials.id),
                access_key_id=credentials.access_key_id,
                region=credentials.region,
                description=credentials.description,
                is_active=credentials.is_active,
                created_at=credentials.created_at,
                updated_at=credentials.updated_at,
                last_used_at=credentials.last_used_at
            )
            
        except Exception as e:
            logger.error(f"Failed to get AWS credentials: {str(e)}")
            raise AWSCredentialsError(f"Failed to retrieve credentials: {str(e)}")
    
    async def list_credentials(self) -> List[AWSCredentialsResponse]:
        """List all AWS credentials (without secrets)"""
        try:
            result = await self.db.execute(
                select(AWSCredentials).order_by(AWSCredentials.created_at.desc())
            )
            credentials_list = result.scalars().all()
            
            return [
                AWSCredentialsResponse(
                    id=str(cred.id),
                    access_key_id=cred.access_key_id,
                    region=cred.region,
                    description=cred.description,
                    is_active=cred.is_active,
                    created_at=cred.created_at,
                    updated_at=cred.updated_at,
                    last_used_at=cred.last_used_at
                )
                for cred in credentials_list
            ]
            
        except Exception as e:
            logger.error(f"Failed to list AWS credentials: {str(e)}")
            raise AWSCredentialsError(f"Failed to list credentials: {str(e)}")
    
    async def update_credentials(
        self, 
        credentials_id: UUID, 
        updates: AWSCredentialsUpdate
    ) -> AWSCredentialsResponse:
        """Update AWS credentials"""
        try:
            # Get existing credentials
            result = await self.db.execute(
                select(AWSCredentials).where(AWSCredentials.id == credentials_id)
            )
            credentials = result.scalar_one_or_none()
            
            if not credentials:
                raise AWSCredentialsError("Credentials not found")
            
            # Prepare update data
            update_data = {}
            
            if updates.access_key_id:
                update_data['access_key_id'] = updates.access_key_id
            
            if updates.secret_access_key:
                # Test new credentials if provided
                test_result = await self.test_credentials(AWSCredentialsTest(
                    access_key_id=updates.access_key_id or credentials.access_key_id,
                    secret_access_key=updates.secret_access_key,
                    region=updates.region or credentials.region
                ))
                
                if not test_result.is_valid:
                    raise AWSCredentialsError(f"Invalid AWS credentials: {test_result.error_message}")
                
                update_data['encrypted_secret_key'] = self._encrypt_secret(updates.secret_access_key)
            
            if updates.region:
                update_data['region'] = updates.region
            
            if updates.description is not None:
                update_data['description'] = updates.description
            
            if updates.is_active is not None:
                update_data['is_active'] = updates.is_active
            
            # Update credentials
            await self.db.execute(
                update(AWSCredentials)
                .where(AWSCredentials.id == credentials_id)
                .values(**update_data)
            )
            
            await self.db.commit()
            
            # Return updated credentials
            return await self.get_credentials(credentials_id)
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to update AWS credentials: {str(e)}")
            raise AWSCredentialsError(f"Failed to update credentials: {str(e)}")
    
    async def delete_credentials(self, credentials_id: UUID) -> bool:
        """Delete AWS credentials"""
        try:
            result = await self.db.execute(
                select(AWSCredentials).where(AWSCredentials.id == credentials_id)
            )
            credentials = result.scalar_one_or_none()
            
            if not credentials:
                return False
            
            await self.db.delete(credentials)
            await self.db.commit()
            
            logger.info(f"AWS credentials deleted: {credentials.access_key_id[:8]}...")
            return True
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to delete AWS credentials: {str(e)}")
            raise AWSCredentialsError(f"Failed to delete credentials: {str(e)}")
    
    async def get_active_credentials(self) -> Optional[tuple[str, str, str]]:
        """Get active AWS credentials for use (returns decrypted values)"""
        try:
            result = await self.db.execute(
                select(AWSCredentials)
                .where(AWSCredentials.is_active == True)
                .order_by(AWSCredentials.created_at.desc())
                .limit(1)
            )
            credentials = result.scalar_one_or_none()
            
            if not credentials:
                return None
            
            # Update last used timestamp
            await self.db.execute(
                update(AWSCredentials)
                .where(AWSCredentials.id == credentials.id)
                .values(last_used_at=datetime.utcnow())
            )
            await self.db.commit()
            
            # Return decrypted credentials
            secret_key = self._decrypt_secret(credentials.encrypted_secret_key)
            return (credentials.access_key_id, secret_key, credentials.region)
            
        except Exception as e:
            logger.error(f"Failed to get active AWS credentials: {str(e)}")
            return None
    
    async def test_credentials(self, test_data: AWSCredentialsTest) -> AWSCredentialsTestResult:
        """Test AWS credentials validity"""
        try:
            # Create boto3 session with provided credentials
            session = boto3.Session(
                aws_access_key_id=test_data.access_key_id,
                aws_secret_access_key=test_data.secret_access_key,
                region_name=test_data.region
            )
            
            # Test with STS to get caller identity
            sts_client = session.client('sts')
            identity = sts_client.get_caller_identity()
            
            # Test basic S3 permissions
            s3_client = session.client('s3')
            try:
                s3_client.list_buckets()
                permissions = ['s3:ListBuckets']
            except Exception:
                permissions = []
            
            return AWSCredentialsTestResult(
                is_valid=True,
                permissions=permissions,
                account_id=identity.get('Account')
            )
            
        except Exception as e:
            logger.warning(f"AWS credentials test failed: {str(e)}")
            return AWSCredentialsTestResult(
                is_valid=False,
                error_message=str(e)
            )

class AWSCredentialsError(Exception):
    """AWS Credentials related errors"""
    pass