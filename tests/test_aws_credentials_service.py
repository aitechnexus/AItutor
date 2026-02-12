"""
Unit tests for AWS Credentials Service
Tests the business logic layer for AWS credential management
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, UUID
from datetime import datetime
from decimal import Decimal
import sys
import os

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.services.aws_credentials_service import AWSCredentialsService, AWSCredentialsError
from app.schemas.aws_config import (
    AWSCredentialsCreate,
    AWSCredentialsUpdate,
    AWSCredentialsResponse,
    AWSCredentialsTest,
    AWSCredentialsTestResult
)


class MockAWSCredentials:
    """Mock AWS credentials model"""
    def __init__(self, **kwargs):
        self.id = kwargs.get('id', uuid4())
        self.access_key_id = kwargs.get('access_key_id', 'AKIAIOSFODNN7EXAMPLE')
        self.encrypted_secret_key = kwargs.get('encrypted_secret_key', b'encrypted_secret')
        self.region = kwargs.get('region', 'us-east-1')
        self.description = kwargs.get('description', 'Test credentials')
        self.is_active = kwargs.get('is_active', True)
        self.created_at = kwargs.get('created_at', datetime.now())
        self.updated_at = kwargs.get('updated_at', datetime.now())
        self.last_used_at = kwargs.get('last_used_at', None)
        self.created_by = kwargs.get('created_by', uuid4())


class MockAsyncSession:
    """Mock async database session"""
    def __init__(self):
        self._data = {}
        self._committed = False
        self._rolled_back = False
    
    async def execute(self, query):
        # Mock execute method
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        result.scalars.return_value.all.return_value = []
        return result
    
    async def add(self, obj):
        self._data[obj.id] = obj
    
    async def commit(self):
        self._committed = True
    
    async def rollback(self):
        self._rolled_back = True
    
    async def refresh(self, obj):
        pass


@pytest.fixture
def mock_db_session():
    """Create mock database session"""
    return MockAsyncSession()


@pytest.fixture
def aws_service(mock_db_session):
    """Create AWS credentials service with mock dependencies"""
    return AWSCredentialsService(mock_db_session)


class TestAWSCredentialsServiceCore:
    """Test core AWS credentials service functionality"""
    
    @pytest.mark.asyncio
    async def test_service_initialization(self, mock_db_session):
        """Test service initializes correctly"""
        service = AWSCredentialsService(mock_db_session)
        
        assert service.db == mock_db_session
        assert hasattr(service, '_get_encryption_key')
        assert hasattr(service, '_encrypt_secret')
        assert hasattr(service, '_decrypt_secret')
    
    def test_encryption_key_generation(self, aws_service):
        """Test encryption key generation and retrieval"""
        with patch.dict(os.environ, {}, clear=True):
            key1 = aws_service._get_encryption_key()
            key2 = aws_service._get_encryption_key()
            
            assert isinstance(key1, bytes)
            assert len(key1) == 32  # Fernet key length
            assert key1 == key2  # Should be consistent
    
    def test_encryption_key_from_env(self, aws_service):
        """Test encryption key from environment variable"""
        test_key = "test_key_32_bytes_long_exactly!!"
        
        with patch.dict(os.environ, {'AWS_CREDENTIALS_ENCRYPTION_KEY': test_key}):
            key = aws_service._get_encryption_key()
            
            assert isinstance(key, bytes)
            assert len(key) == 32
    
    def test_secret_encryption_decryption(self, aws_service):
        """Test secret key encryption and decryption"""
        original_secret = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        
        # Encrypt the secret
        encrypted = aws_service._encrypt_secret(original_secret)
        
        assert isinstance(encrypted, bytes)
        assert encrypted != original_secret.encode()
        
        # Decrypt the secret
        decrypted = aws_service._decrypt_secret(encrypted)
        
        assert decrypted == original_secret


class TestAWSCredentialsServiceCRUD:
    """Test CRUD operations for AWS credentials"""
    
    @pytest.mark.asyncio
    async def test_create_credentials_success(self, aws_service):
        """Test successful credential creation"""
        credentials_data = AWSCredentialsCreate(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-west-2",
            description="Test credentials"
        )
        
        created_by = uuid4()
        
        # Mock the test_credentials method to return valid
        with patch.object(aws_service, 'test_credentials') as mock_test:
            mock_test.return_value = AWSCredentialsTestResult(
                is_valid=True,
                error_message=None,
                permissions=["s3:GetObject"],
                account_id="123456789012"
            )
            
            # Mock database operations
            with patch.object(aws_service.db, 'execute') as mock_execute, \
                 patch.object(aws_service.db, 'add') as mock_add, \
                 patch.object(aws_service.db, 'commit') as mock_commit, \
                 patch.object(aws_service.db, 'refresh') as mock_refresh:
                
                # Mock the created credentials object
                mock_creds = MockAWSCredentials(
                    access_key_id=credentials_data.access_key_id,
                    region=credentials_data.region,
                    description=credentials_data.description
                )
                
                # Mock add to set the credentials object
                async def mock_add_func(obj):
                    obj.id = mock_creds.id
                    obj.created_at = mock_creds.created_at
                    obj.updated_at = mock_creds.updated_at
                
                mock_add.side_effect = mock_add_func
                
                result = await aws_service.create_credentials(credentials_data, created_by)
                
                assert isinstance(result, AWSCredentialsResponse)
                assert result.access_key_id == "AKIAIOSFODNN7EXAMPLE"
                assert result.region == "us-west-2"
                assert result.description == "Test credentials"
                assert result.is_active is True
                
                # Verify database operations were called
                mock_add.assert_called_once()
                mock_commit.assert_called_once()
                mock_refresh.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_create_credentials_invalid_test(self, aws_service):
        """Test credential creation with invalid test result"""
        credentials_data = AWSCredentialsCreate(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="invalid_secret",
            region="us-west-2"
        )
        
        created_by = uuid4()
        
        # Mock the test_credentials method to return invalid
        with patch.object(aws_service, 'test_credentials') as mock_test:
            mock_test.return_value = AWSCredentialsTestResult(
                is_valid=False,
                error_message="Invalid credentials",
                permissions=None,
                account_id=None
            )
            
            with pytest.raises(AWSCredentialsError) as exc_info:
                await aws_service.create_credentials(credentials_data, created_by)
            
            assert "Invalid AWS credentials" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_get_credentials_success(self, aws_service):
        """Test successful credential retrieval"""
        credentials_id = uuid4()
        
        # Mock database query result
        mock_result = MagicMock()
        mock_creds = MockAWSCredentials(id=credentials_id)
        mock_result.scalar_one_or_none.return_value = mock_creds
        
        with patch.object(aws_service.db, 'execute', return_value=mock_result):
            result = await aws_service.get_credentials(credentials_id)
            
            assert isinstance(result, AWSCredentialsResponse)
            assert result.id == str(credentials_id)
            assert result.access_key_id == mock_creds.access_key_id
            assert result.region == mock_creds.region
    
    @pytest.mark.asyncio
    async def test_get_credentials_not_found(self, aws_service):
        """Test credential retrieval for non-existent ID"""
        credentials_id = uuid4()
        
        # Mock database query result - not found
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        
        with patch.object(aws_service.db, 'execute', return_value=mock_result):
            result = await aws_service.get_credentials(credentials_id)
            
            assert result is None
    
    @pytest.mark.asyncio
    async def test_list_credentials_success(self, aws_service):
        """Test successful credential listing"""
        # Mock multiple credentials
        mock_creds = [
            MockAWSCredentials(access_key_id="AKIAIOSFODNN7EXAMPL1"),
            MockAWSCredentials(access_key_id="AKIAIOSFODNN7EXAMPL2"),
            MockAWSCredentials(access_key_id="AKIAIOSFODNN7EXAMPL3")
        ]
        
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_creds
        
        with patch.object(aws_service.db, 'execute', return_value=mock_result):
            result = await aws_service.list_credentials()
            
            assert isinstance(result, list)
            assert len(result) == 3
            
            for i, cred in enumerate(result):
                assert isinstance(cred, AWSCredentialsResponse)
                assert cred.access_key_id == f"AKIAIOSFODNN7EXAMPL{i+1}"
    
    @pytest.mark.asyncio
    async def test_update_credentials_success(self, aws_service):
        """Test successful credential update"""
        credentials_id = uuid4()
        
        # Mock existing credentials
        mock_existing = MockAWSCredentials(
            id=credentials_id,
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            region="us-east-1"
        )
        
        updates = AWSCredentialsUpdate(
            region="us-west-2",
            description="Updated description",
            is_active=False
        )
        
        # Mock database operations
        mock_select_result = MagicMock()
        mock_select_result.scalar_one_or_none.return_value = mock_existing
        
        with patch.object(aws_service.db, 'execute') as mock_execute, \
             patch.object(aws_service.db, 'commit') as mock_commit:
            
            # First call returns existing credentials, second call is update
            mock_execute.side_effect = [mock_select_result, None]
            
            result = await aws_service.update_credentials(credentials_id, updates)
            
            assert isinstance(result, AWSCredentialsResponse)
            # Note: In real implementation, this would reflect the updates
            assert result.id == str(credentials_id)
            
            # Verify database operations
            assert mock_execute.call_count == 2  # Select + Update
            mock_commit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_update_credentials_not_found(self, aws_service):
        """Test updating non-existent credentials"""
        credentials_id = uuid4()
        updates = AWSCredentialsUpdate(region="us-west-2")
        
        # Mock database query result - not found
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        
        with patch.object(aws_service.db, 'execute', return_value=mock_result):
            with pytest.raises(AWSCredentialsError) as exc_info:
                await aws_service.update_credentials(credentials_id, updates)
            
            assert "Credentials not found" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_delete_credentials_success(self, aws_service):
        """Test successful credential deletion"""
        credentials_id = uuid4()
        
        # Mock existing credentials
        mock_existing = MockAWSCredentials(id=credentials_id)
        mock_select_result = MagicMock()
        mock_select_result.scalar_one_or_none.return_value = mock_existing
        
        with patch.object(aws_service.db, 'execute') as mock_execute, \
             patch.object(aws_service.db, 'commit') as mock_commit:
            
            # First call returns existing credentials, second call is delete
            mock_execute.side_effect = [mock_select_result, None]
            
            result = await aws_service.delete_credentials(credentials_id)
            
            assert result is True
            
            # Verify database operations
            assert mock_execute.call_count == 2  # Select + Delete
            mock_commit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_delete_credentials_not_found(self, aws_service):
        """Test deleting non-existent credentials"""
        credentials_id = uuid4()
        
        # Mock database query result - not found
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        
        with patch.object(aws_service.db, 'execute', return_value=mock_result):
            result = await aws_service.delete_credentials(credentials_id)
            
            assert result is False


class TestAWSCredentialsServiceValidation:
    """Test AWS credential validation functionality"""
    
    @pytest.mark.asyncio
    async def test_test_credentials_valid(self, aws_service):
        """Test credential validation with valid credentials"""
        test_data = AWSCredentialsTest(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-east-1"
        )
        
        # Mock boto3 STS client
        with patch('boto3.client') as mock_boto_client:
            mock_sts = MagicMock()
            mock_boto_client.return_value = mock_sts
            
            # Mock successful STS call
            mock_sts.get_caller_identity.return_value = {
                'Account': '123456789012',
                'UserId': 'AIDACKCEVSQ6C2EXAMPLE',
                'Arn': 'arn:aws:iam::123456789012:user/test-user'
            }
            
            result = await aws_service.test_credentials(test_data)
            
            assert isinstance(result, AWSCredentialsTestResult)
            assert result.is_valid is True
            assert result.error_message is None
            assert result.account_id == "123456789012"
            
            # Verify boto3 client was called correctly
            mock_boto_client.assert_called_with(
                'sts',
                aws_access_key_id=test_data.access_key_id,
                aws_secret_access_key=test_data.secret_access_key,
                region_name=test_data.region
            )
    
    @pytest.mark.asyncio
    async def test_test_credentials_invalid(self, aws_service):
        """Test credential validation with invalid credentials"""
        test_data = AWSCredentialsTest(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="invalid_secret",
            region="us-east-1"
        )
        
        # Mock boto3 STS client with exception
        with patch('boto3.client') as mock_boto_client:
            mock_sts = MagicMock()
            mock_boto_client.return_value = mock_sts
            
            # Mock failed STS call
            from botocore.exceptions import ClientError
            mock_sts.get_caller_identity.side_effect = ClientError(
                error_response={'Error': {'Code': 'InvalidUserID.NotFound'}},
                operation_name='GetCallerIdentity'
            )
            
            result = await aws_service.test_credentials(test_data)
            
            assert isinstance(result, AWSCredentialsTestResult)
            assert result.is_valid is False
            assert result.error_message is not None
            assert result.account_id is None
    
    @pytest.mark.asyncio
    async def test_get_active_credentials_exists(self, aws_service):
        """Test getting active credentials when they exist"""
        # Mock active credentials
        mock_creds = MockAWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=aws_service._encrypt_secret("test_secret"),
            region="us-west-2",
            is_active=True
        )
        
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_creds
        
        with patch.object(aws_service.db, 'execute', return_value=mock_result):
            result = await aws_service.get_active_credentials()
            
            assert result is not None
            assert len(result) == 3  # (access_key, secret_key, region)
            assert result[0] == "AKIAIOSFODNN7EXAMPLE"
            assert result[1] == "test_secret"
            assert result[2] == "us-west-2"
    
    @pytest.mark.asyncio
    async def test_get_active_credentials_none(self, aws_service):
        """Test getting active credentials when none exist"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        
        with patch.object(aws_service.db, 'execute', return_value=mock_result):
            result = await aws_service.get_active_credentials()
            
            assert result is None


class TestAWSCredentialsServiceErrorHandling:
    """Test error handling in AWS credentials service"""
    
    @pytest.mark.asyncio
    async def test_create_credentials_database_error(self, aws_service):
        """Test credential creation with database error"""
        credentials_data = AWSCredentialsCreate(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        )
        
        created_by = uuid4()
        
        # Mock successful test but database error
        with patch.object(aws_service, 'test_credentials') as mock_test, \
             patch.object(aws_service.db, 'add') as mock_add, \
             patch.object(aws_service.db, 'rollback') as mock_rollback:
            
            mock_test.return_value = AWSCredentialsTestResult(is_valid=True)
            mock_add.side_effect = Exception("Database error")
            
            with pytest.raises(AWSCredentialsError) as exc_info:
                await aws_service.create_credentials(credentials_data, created_by)
            
            assert "Failed to create credentials" in str(exc_info.value)
            mock_rollback.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_credentials_database_error(self, aws_service):
        """Test credential retrieval with database error"""
        credentials_id = uuid4()
        
        with patch.object(aws_service.db, 'execute') as mock_execute:
            mock_execute.side_effect = Exception("Database connection error")
            
            with pytest.raises(AWSCredentialsError) as exc_info:
                await aws_service.get_credentials(credentials_id)
            
            assert "Failed to retrieve credentials" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_update_credentials_with_secret_validation(self, aws_service):
        """Test credential update with new secret key validation"""
        credentials_id = uuid4()
        
        # Mock existing credentials
        mock_existing = MockAWSCredentials(id=credentials_id)
        mock_select_result = MagicMock()
        mock_select_result.scalar_one_or_none.return_value = mock_existing
        
        updates = AWSCredentialsUpdate(
            access_key_id="AKIAIOSFODNN7NEWKEY",
            secret_access_key="new_secret_key"
        )
        
        # Mock test_credentials to return invalid
        with patch.object(aws_service, 'test_credentials') as mock_test, \
             patch.object(aws_service.db, 'execute', return_value=mock_select_result):
            
            mock_test.return_value = AWSCredentialsTestResult(
                is_valid=False,
                error_message="Invalid new credentials"
            )
            
            with pytest.raises(AWSCredentialsError) as exc_info:
                await aws_service.update_credentials(credentials_id, updates)
            
            assert "Invalid AWS credentials" in str(exc_info.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])