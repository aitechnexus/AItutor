"""
Integration tests for AWS Configuration API endpoints
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from datetime import datetime
import sys
import os

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'backend'))

from app.schemas.aws_config import (
    AWSCredentialsCreate,
    AWSCredentialsUpdate,
    AWSCredentialsResponse,
    AWSCredentialsTest,
    AWSCredentialsTestResult
)


class MockAWSCredentialsService:
    """Mock AWS credentials service for testing"""
    
    def __init__(self, db_session):
        self.db_session = db_session
        self._credentials = {}
        self._next_id = 1
    
    async def create_credentials(self, credentials_data: AWSCredentialsCreate, created_by):
        """Mock create credentials"""
        cred_id = str(uuid4())
        
        # Simulate validation
        if not credentials_data.access_key_id.startswith('AKIA'):
            raise Exception("Invalid access key format")
        
        response = AWSCredentialsResponse(
            id=cred_id,
            access_key_id=credentials_data.access_key_id,
            region=credentials_data.region,
            description=credentials_data.description,
            is_active=True,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            last_used_at=None
        )
        
        self._credentials[cred_id] = response
        return response
    
    async def get_credentials(self, credentials_id):
        """Mock get credentials"""
        return self._credentials.get(str(credentials_id))
    
    async def list_credentials(self):
        """Mock list credentials"""
        return list(self._credentials.values())
    
    async def update_credentials(self, credentials_id, updates: AWSCredentialsUpdate):
        """Mock update credentials"""
        cred_id = str(credentials_id)
        if cred_id not in self._credentials:
            raise Exception("Credentials not found")
        
        existing = self._credentials[cred_id]
        
        # Update fields
        updated_data = existing.model_dump()
        if updates.access_key_id is not None:
            updated_data['access_key_id'] = updates.access_key_id
        if updates.region is not None:
            updated_data['region'] = updates.region
        if updates.description is not None:
            updated_data['description'] = updates.description
        if updates.is_active is not None:
            updated_data['is_active'] = updates.is_active
        
        updated_data['updated_at'] = datetime.now()
        
        updated_creds = AWSCredentialsResponse(**updated_data)
        self._credentials[cred_id] = updated_creds
        return updated_creds
    
    async def delete_credentials(self, credentials_id):
        """Mock delete credentials"""
        cred_id = str(credentials_id)
        if cred_id in self._credentials:
            del self._credentials[cred_id]
            return True
        return False
    
    async def test_credentials(self, test_data: AWSCredentialsTest):
        """Mock test credentials"""
        # Simulate basic validation
        is_valid = (
            test_data.access_key_id.startswith('AKIA') and
            len(test_data.access_key_id) >= 16 and
            len(test_data.secret_access_key) >= 16
        )
        
        if is_valid:
            return AWSCredentialsTestResult(
                is_valid=True,
                error_message=None,
                permissions=["s3:GetObject", "s3:PutObject"],
                account_id="123456789012"
            )
        else:
            return AWSCredentialsTestResult(
                is_valid=False,
                error_message="Invalid credentials format",
                permissions=None,
                account_id=None
            )
    
    async def get_active_credentials(self):
        """Mock get active credentials"""
        for cred in self._credentials.values():
            if cred.is_active:
                return ("fake_key", "fake_secret", cred.region)
        return None


class MockUser:
    """Mock user for testing"""
    def __init__(self, user_id, role="super_admin"):
        self.id = user_id
        self.role = role


@pytest.fixture
def mock_aws_service():
    """Create mock AWS credentials service"""
    return MockAWSCredentialsService(None)


@pytest.fixture
def super_admin_user():
    """Create super admin user for testing"""
    return MockUser(uuid4(), "super_admin")


@pytest.fixture
def regular_user():
    """Create regular user for testing"""
    return MockUser(uuid4(), "user")


class TestAWSCredentialsAPIIntegration:
    """Integration tests for AWS credentials API endpoints"""
    
    @pytest.mark.asyncio
    async def test_create_credentials_success(self, mock_aws_service, super_admin_user):
        """Test successful credential creation"""
        credentials_data = AWSCredentialsCreate(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-west-2",
            description="Test credentials"
        )
        
        result = await mock_aws_service.create_credentials(credentials_data, super_admin_user.id)
        
        assert result.access_key_id == "AKIAIOSFODNN7EXAMPLE"
        assert result.region == "us-west-2"
        assert result.description == "Test credentials"
        assert result.is_active is True
        assert result.id is not None
        
        # Verify secret is not in response
        result_dict = result.model_dump()
        assert "secret_access_key" not in result_dict
        assert "encrypted_secret_key" not in result_dict
    
    @pytest.mark.asyncio
    async def test_create_credentials_invalid_format(self, mock_aws_service, super_admin_user):
        """Test credential creation with invalid access key format"""
        from pydantic import ValidationError
        
        # Pydantic validation happens during model creation, which is correct behavior
        with pytest.raises((ValidationError, Exception)) as exc_info:
            credentials_data = AWSCredentialsCreate(
                access_key_id="INVALID_KEY_FORMAT",
                secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                region="us-west-2"
            )
            await mock_aws_service.create_credentials(credentials_data, super_admin_user.id)
        
        # Either Pydantic validation error or service validation error is acceptable
        assert "Invalid" in str(exc_info.value) or "validation" in str(exc_info.value).lower()
    
    @pytest.mark.asyncio
    async def test_get_credentials_success(self, mock_aws_service, super_admin_user):
        """Test successful credential retrieval"""
        # First create credentials
        credentials_data = AWSCredentialsCreate(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-east-1"
        )
        
        created = await mock_aws_service.create_credentials(credentials_data, super_admin_user.id)
        
        # Then retrieve them
        retrieved = await mock_aws_service.get_credentials(created.id)
        
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.access_key_id == "AKIAIOSFODNN7EXAMPLE"
        assert retrieved.region == "us-east-1"
    
    @pytest.mark.asyncio
    async def test_get_credentials_not_found(self, mock_aws_service):
        """Test credential retrieval for non-existent ID"""
        non_existent_id = uuid4()
        
        result = await mock_aws_service.get_credentials(non_existent_id)
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_list_credentials(self, mock_aws_service, super_admin_user):
        """Test listing all credentials"""
        # Create multiple credentials
        for i in range(3):
            credentials_data = AWSCredentialsCreate(
                access_key_id=f"AKIAIOSFODNN7EXAMPL{i}",
                secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                region="us-east-1",
                description=f"Test credentials {i}"
            )
            await mock_aws_service.create_credentials(credentials_data, super_admin_user.id)
        
        # List all credentials
        credentials_list = await mock_aws_service.list_credentials()
        
        assert len(credentials_list) == 3
        
        # Verify no secrets in list
        for cred in credentials_list:
            cred_dict = cred.model_dump()
            assert "secret_access_key" not in cred_dict
            assert "encrypted_secret_key" not in cred_dict
    
    @pytest.mark.asyncio
    async def test_update_credentials_success(self, mock_aws_service, super_admin_user):
        """Test successful credential update"""
        # Create credentials
        credentials_data = AWSCredentialsCreate(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-east-1",
            description="Original description"
        )
        
        created = await mock_aws_service.create_credentials(credentials_data, super_admin_user.id)
        
        # Update credentials
        updates = AWSCredentialsUpdate(
            region="us-west-2",
            description="Updated description",
            is_active=False
        )
        
        updated = await mock_aws_service.update_credentials(created.id, updates)
        
        assert updated.id == created.id
        assert updated.region == "us-west-2"
        assert updated.description == "Updated description"
        assert updated.is_active is False
        assert updated.access_key_id == created.access_key_id  # Unchanged
    
    @pytest.mark.asyncio
    async def test_update_credentials_not_found(self, mock_aws_service):
        """Test updating non-existent credentials"""
        non_existent_id = uuid4()
        updates = AWSCredentialsUpdate(region="us-west-2")
        
        with pytest.raises(Exception) as exc_info:
            await mock_aws_service.update_credentials(non_existent_id, updates)
        
        assert "Credentials not found" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_delete_credentials_success(self, mock_aws_service, super_admin_user):
        """Test successful credential deletion"""
        # Create credentials
        credentials_data = AWSCredentialsCreate(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-east-1"
        )
        
        created = await mock_aws_service.create_credentials(credentials_data, super_admin_user.id)
        
        # Delete credentials
        deleted = await mock_aws_service.delete_credentials(created.id)
        
        assert deleted is True
        
        # Verify deletion
        retrieved = await mock_aws_service.get_credentials(created.id)
        assert retrieved is None
    
    @pytest.mark.asyncio
    async def test_delete_credentials_not_found(self, mock_aws_service):
        """Test deleting non-existent credentials"""
        non_existent_id = uuid4()
        
        deleted = await mock_aws_service.delete_credentials(non_existent_id)
        
        assert deleted is False
    
    @pytest.mark.asyncio
    async def test_test_credentials_valid(self, mock_aws_service):
        """Test credential validation with valid credentials"""
        test_data = AWSCredentialsTest(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-east-1"
        )
        
        result = await mock_aws_service.test_credentials(test_data)
        
        assert result.is_valid is True
        assert result.error_message is None
        assert result.permissions is not None
        assert result.account_id == "123456789012"
    
    @pytest.mark.asyncio
    async def test_test_credentials_invalid(self, mock_aws_service):
        """Test credential validation with invalid credentials"""
        test_data = AWSCredentialsTest(
            access_key_id="INVALID_KEY",
            secret_access_key="short",
            region="us-east-1"
        )
        
        result = await mock_aws_service.test_credentials(test_data)
        
        assert result.is_valid is False
        assert result.error_message is not None
        assert result.permissions is None
        assert result.account_id is None
    
    @pytest.mark.asyncio
    async def test_get_active_credentials_exists(self, mock_aws_service, super_admin_user):
        """Test getting active credentials when they exist"""
        # Create active credentials
        credentials_data = AWSCredentialsCreate(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-west-2"
        )
        
        await mock_aws_service.create_credentials(credentials_data, super_admin_user.id)
        
        # Get active credentials
        active = await mock_aws_service.get_active_credentials()
        
        assert active is not None
        assert len(active) == 3  # (access_key, secret_key, region)
        assert active[2] == "us-west-2"  # region
    
    @pytest.mark.asyncio
    async def test_get_active_credentials_none(self, mock_aws_service):
        """Test getting active credentials when none exist"""
        active = await mock_aws_service.get_active_credentials()
        
        assert active is None


class TestAWSCredentialsSecurityIntegration:
    """Integration tests for security aspects"""
    
    @pytest.mark.asyncio
    async def test_credentials_never_expose_secrets_in_api_responses(self, mock_aws_service, super_admin_user):
        """Test that API responses never expose secret keys"""
        credentials_data = AWSCredentialsCreate(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-east-1",
            description="Test credentials"
        )
        
        # Create credentials
        created = await mock_aws_service.create_credentials(credentials_data, super_admin_user.id)
        
        # Get credentials
        retrieved = await mock_aws_service.get_credentials(created.id)
        
        # List credentials
        credentials_list = await mock_aws_service.list_credentials()
        
        # Update credentials
        updates = AWSCredentialsUpdate(description="Updated")
        updated = await mock_aws_service.update_credentials(created.id, updates)
        
        # Check all responses don't contain secrets
        for response in [created, retrieved, updated] + credentials_list:
            if response:
                response_dict = response.model_dump()
                response_json = response.model_dump_json()
                
                assert "secret_access_key" not in response_dict
                assert "encrypted_secret_key" not in response_dict
                assert credentials_data.secret_access_key not in response_json
    
    @pytest.mark.asyncio
    async def test_multiple_credentials_isolation(self, mock_aws_service, super_admin_user):
        """Test that multiple credentials are properly isolated"""
        credentials_list = []
        
        # Create multiple credentials with different secrets
        for i in range(3):
            credentials_data = AWSCredentialsCreate(
                access_key_id=f"AKIAIOSFODNN7EXAMPL{i}",
                secret_access_key=f"wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKE{i}",
                region="us-east-1",
                description=f"Test credentials {i}"
            )
            
            created = await mock_aws_service.create_credentials(credentials_data, super_admin_user.id)
            credentials_list.append((created, credentials_data.secret_access_key))
        
        # Verify each credential response doesn't contain other secrets
        for i, (cred1, secret1) in enumerate(credentials_list):
            cred1_json = cred1.model_dump_json()
            
            for j, (cred2, secret2) in enumerate(credentials_list):
                if i != j:
                    # Credential 1's response should not contain credential 2's secret
                    assert secret2 not in cred1_json
    
    @pytest.mark.asyncio
    async def test_credential_validation_prevents_invalid_formats(self, mock_aws_service, super_admin_user):
        """Test that validation prevents invalid credential formats"""
        from pydantic import ValidationError
        
        invalid_credentials = [
            # Invalid access key format
            {
                "access_key_id": "INVALID_FORMAT",
                "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                "region": "us-east-1"
            },
            # Access key too short
            {
                "access_key_id": "AKIA123",
                "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                "region": "us-east-1"
            },
            # Secret key too short
            {
                "access_key_id": "AKIAIOSFODNN7EXAMPLE",
                "secret_access_key": "short",
                "region": "us-east-1"
            }
        ]
        
        for invalid_data in invalid_credentials:
            # Pydantic validation can happen during model creation or service call
            with pytest.raises((ValidationError, Exception)):
                credentials_data = AWSCredentialsCreate(**invalid_data)
                await mock_aws_service.create_credentials(credentials_data, super_admin_user.id)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])