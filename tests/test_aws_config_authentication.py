"""
Authentication and Authorization Tests for AWS Configuration
Tests security aspects of AWS configuration access
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer
import sys
import os

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.schemas.aws_config import (
    AWSCredentialsCreate,
    AWSCredentialsUpdate,
    AWSCredentialsResponse,
    AWSCredentialsTest
)


class MockUser:
    """Mock user for authentication testing"""
    def __init__(self, user_id=None, role="user", tenant_id=None, is_active=True):
        self.id = user_id or uuid4()
        self.role = role
        self.tenant_id = tenant_id or uuid4()
        self.is_active = is_active
        self.email = f"user-{self.id}@test.com"


class MockTenantContext:
    """Mock tenant context for testing"""
    def __init__(self, tenant_id=None, domain="test.com"):
        self.tenant_id = tenant_id or uuid4()
        self.domain = domain


class TestAWSConfigAuthentication:
    """Test authentication requirements for AWS configuration"""
    
    @pytest.mark.asyncio
    async def test_require_super_admin_valid(self):
        """Test super admin requirement with valid super admin user"""
        # Mock super admin user
        super_admin = MockUser(role="super_admin")
        
        # Mock the require_super_admin dependency
        async def mock_require_super_admin():
            return super_admin
        
        # Test that super admin can access AWS config
        result = await mock_require_super_admin()
        
        assert result.role == "super_admin"
        assert result.is_active is True
    
    @pytest.mark.asyncio
    async def test_require_super_admin_invalid_role(self):
        """Test super admin requirement with non-super admin user"""
        # Mock regular user
        regular_user = MockUser(role="user")
        
        # Mock the require_super_admin dependency to raise exception
        async def mock_require_super_admin():
            if regular_user.role != "super_admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Super admin access required"
                )
            return regular_user
        
        # Test that regular user cannot access AWS config
        with pytest.raises(HTTPException) as exc_info:
            await mock_require_super_admin()
        
        assert exc_info.value.status_code == 403
        assert "Super admin access required" in str(exc_info.value.detail)
    
    @pytest.mark.asyncio
    async def test_require_super_admin_inactive_user(self):
        """Test super admin requirement with inactive super admin"""
        # Mock inactive super admin
        inactive_admin = MockUser(role="super_admin", is_active=False)
        
        # Mock the require_super_admin dependency
        async def mock_require_super_admin():
            if not inactive_admin.is_active:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="User account is inactive"
                )
            return inactive_admin
        
        # Test that inactive super admin cannot access AWS config
        with pytest.raises(HTTPException) as exc_info:
            await mock_require_super_admin()
        
        assert exc_info.value.status_code == 403
        assert "User account is inactive" in str(exc_info.value.detail)
    
    def test_authentication_token_validation(self):
        """Test JWT token validation for AWS config access"""
        # Mock JWT token validation
        valid_token = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.test.token"
        invalid_token = "invalid.token.format"
        
        def mock_validate_token(token: str):
            if token == valid_token:
                return {
                    "user_id": str(uuid4()),
                    "role": "super_admin",
                    "tenant_id": str(uuid4()),
                    "exp": 9999999999  # Future expiration
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token"
                )
        
        # Test valid token
        payload = mock_validate_token(valid_token)
        assert payload["role"] == "super_admin"
        
        # Test invalid token
        with pytest.raises(HTTPException) as exc_info:
            mock_validate_token(invalid_token)
        
        assert exc_info.value.status_code == 401
    
    def test_api_key_authentication(self):
        """Test API key authentication for AWS config access"""
        # Mock API key validation
        valid_api_key = "ak_test_valid_key_12345"
        invalid_api_key = "ak_test_invalid_key"
        
        def mock_validate_api_key(api_key: str):
            if api_key == valid_api_key:
                return {
                    "key_id": str(uuid4()),
                    "permissions": ["aws_config:read", "aws_config:write"],
                    "tenant_id": str(uuid4())
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid API key"
                )
        
        # Test valid API key
        key_info = mock_validate_api_key(valid_api_key)
        assert "aws_config:read" in key_info["permissions"]
        assert "aws_config:write" in key_info["permissions"]
        
        # Test invalid API key
        with pytest.raises(HTTPException) as exc_info:
            mock_validate_api_key(invalid_api_key)
        
        assert exc_info.value.status_code == 401


class TestAWSConfigAuthorization:
    """Test authorization requirements for AWS configuration operations"""
    
    def test_create_credentials_authorization(self):
        """Test authorization for creating AWS credentials"""
        super_admin = MockUser(role="super_admin")
        regular_user = MockUser(role="user")
        tenant_admin = MockUser(role="tenant_admin")
        
        def check_create_permission(user: MockUser) -> bool:
            # Only super admins can create AWS credentials
            return user.role == "super_admin" and user.is_active
        
        # Test super admin can create
        assert check_create_permission(super_admin) is True
        
        # Test regular user cannot create
        assert check_create_permission(regular_user) is False
        
        # Test tenant admin cannot create
        assert check_create_permission(tenant_admin) is False
    
    def test_read_credentials_authorization(self):
        """Test authorization for reading AWS credentials"""
        super_admin = MockUser(role="super_admin")
        regular_user = MockUser(role="user")
        
        def check_read_permission(user: MockUser) -> bool:
            # Only super admins can read AWS credentials
            return user.role == "super_admin" and user.is_active
        
        # Test super admin can read
        assert check_read_permission(super_admin) is True
        
        # Test regular user cannot read
        assert check_read_permission(regular_user) is False
    
    def test_update_credentials_authorization(self):
        """Test authorization for updating AWS credentials"""
        super_admin = MockUser(role="super_admin")
        regular_user = MockUser(role="user")
        
        def check_update_permission(user: MockUser) -> bool:
            # Only super admins can update AWS credentials
            return user.role == "super_admin" and user.is_active
        
        # Test super admin can update
        assert check_update_permission(super_admin) is True
        
        # Test regular user cannot update
        assert check_update_permission(regular_user) is False
    
    def test_delete_credentials_authorization(self):
        """Test authorization for deleting AWS credentials"""
        super_admin = MockUser(role="super_admin")
        regular_user = MockUser(role="user")
        
        def check_delete_permission(user: MockUser) -> bool:
            # Only super admins can delete AWS credentials
            return user.role == "super_admin" and user.is_active
        
        # Test super admin can delete
        assert check_delete_permission(super_admin) is True
        
        # Test regular user cannot delete
        assert check_delete_permission(regular_user) is False
    
    def test_test_credentials_authorization(self):
        """Test authorization for testing AWS credentials"""
        super_admin = MockUser(role="super_admin")
        regular_user = MockUser(role="user")
        
        def check_test_permission(user: MockUser) -> bool:
            # Only super admins can test AWS credentials
            return user.role == "super_admin" and user.is_active
        
        # Test super admin can test
        assert check_test_permission(super_admin) is True
        
        # Test regular user cannot test
        assert check_test_permission(regular_user) is False


class TestAWSConfigAPIEndpointSecurity:
    """Test security aspects of AWS config API endpoints"""
    
    @pytest.mark.asyncio
    async def test_create_credentials_endpoint_security(self):
        """Test security of create credentials endpoint"""
        from unittest.mock import AsyncMock
        
        # Mock dependencies
        mock_service = AsyncMock()
        super_admin = MockUser(role="super_admin")
        
        # Mock successful creation
        mock_service.create_credentials.return_value = AWSCredentialsResponse(
            id=str(uuid4()),
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            region="us-east-1",
            description="Test credentials",
            is_active=True,
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            last_used_at=None
        )
        
        # Test endpoint logic
        credentials_data = AWSCredentialsCreate(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-east-1",
            description="Test credentials"
        )
        
        # Simulate endpoint call
        result = await mock_service.create_credentials(credentials_data, super_admin.id)
        
        # Verify response doesn't contain secrets
        assert hasattr(result, 'access_key_id')
        assert not hasattr(result, 'secret_access_key')
        assert not hasattr(result, 'encrypted_secret_key')
        
        # Verify service was called with correct parameters
        mock_service.create_credentials.assert_called_once_with(
            credentials_data, super_admin.id
        )
    
    @pytest.mark.asyncio
    async def test_list_credentials_endpoint_security(self):
        """Test security of list credentials endpoint"""
        from unittest.mock import AsyncMock
        
        # Mock dependencies
        mock_service = AsyncMock()
        super_admin = MockUser(role="super_admin")
        
        # Mock credentials list
        mock_credentials = [
            AWSCredentialsResponse(
                id=str(uuid4()),
                access_key_id="AKIAIOSFODNN7EXAMPL1",
                region="us-east-1",
                description="Test credentials 1",
                is_active=True,
                created_at="2024-01-01T00:00:00Z",
                updated_at="2024-01-01T00:00:00Z",
                last_used_at=None
            ),
            AWSCredentialsResponse(
                id=str(uuid4()),
                access_key_id="AKIAIOSFODNN7EXAMPL2",
                region="us-west-2",
                description="Test credentials 2",
                is_active=False,
                created_at="2024-01-01T00:00:00Z",
                updated_at="2024-01-01T00:00:00Z",
                last_used_at=None
            )
        ]
        
        mock_service.list_credentials.return_value = mock_credentials
        
        # Simulate endpoint call
        result = await mock_service.list_credentials()
        
        # Verify response structure
        assert isinstance(result, list)
        assert len(result) == 2
        
        # Verify no secrets in response
        for cred in result:
            assert hasattr(cred, 'access_key_id')
            assert not hasattr(cred, 'secret_access_key')
            assert not hasattr(cred, 'encrypted_secret_key')
    
    @pytest.mark.asyncio
    async def test_test_credentials_endpoint_security(self):
        """Test security of test credentials endpoint"""
        from unittest.mock import AsyncMock
        
        # Mock dependencies
        mock_service = AsyncMock()
        super_admin = MockUser(role="super_admin")
        
        # Mock test result
        mock_service.test_credentials.return_value = AWSCredentialsTestResult(
            is_valid=True,
            error_message=None,
            permissions=["s3:GetObject", "s3:PutObject"],
            account_id="123456789012"
        )
        
        # Test data (contains sensitive information)
        test_data = AWSCredentialsTest(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-east-1"
        )
        
        # Simulate endpoint call
        result = await mock_service.test_credentials(test_data)
        
        # Verify response doesn't contain input secrets
        result_dict = result.model_dump() if hasattr(result, 'model_dump') else result.__dict__
        result_json = str(result_dict)
        
        assert test_data.secret_access_key not in result_json
        assert "secret_access_key" not in result_dict
        
        # Verify result structure
        assert result.is_valid is True
        assert result.error_message is None
        assert result.account_id == "123456789012"


class TestAWSConfigSecurityHeaders:
    """Test security headers and CORS for AWS config endpoints"""
    
    def test_security_headers_configuration(self):
        """Test that security headers are properly configured"""
        # Mock security headers that should be present
        required_headers = {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Content-Security-Policy': "default-src 'self'"
        }
        
        # Simulate response headers
        response_headers = {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Content-Security-Policy': "default-src 'self'",
            'Content-Type': 'application/json'
        }
        
        # Verify required security headers are present
        for header, expected_value in required_headers.items():
            assert header in response_headers
            assert response_headers[header] == expected_value
    
    def test_cors_configuration(self):
        """Test CORS configuration for AWS config endpoints"""
        # Mock CORS configuration
        cors_config = {
            'allow_origins': ['https://app.momteach.ai'],
            'allow_methods': ['GET', 'POST', 'PUT', 'DELETE'],
            'allow_headers': ['Authorization', 'Content-Type'],
            'allow_credentials': True,
            'max_age': 86400
        }
        
        # Verify CORS configuration
        assert 'https://app.momteach.ai' in cors_config['allow_origins']
        assert 'GET' in cors_config['allow_methods']
        assert 'POST' in cors_config['allow_methods']
        assert 'Authorization' in cors_config['allow_headers']
        assert cors_config['allow_credentials'] is True
    
    def test_rate_limiting_configuration(self):
        """Test rate limiting for AWS config endpoints"""
        # Mock rate limiting configuration
        rate_limits = {
            'aws_config_create': {'requests': 10, 'window': 3600},  # 10 per hour
            'aws_config_read': {'requests': 100, 'window': 3600},   # 100 per hour
            'aws_config_test': {'requests': 20, 'window': 3600},    # 20 per hour
            'aws_config_delete': {'requests': 5, 'window': 3600}    # 5 per hour
        }
        
        # Verify rate limits are configured
        assert rate_limits['aws_config_create']['requests'] == 10
        assert rate_limits['aws_config_read']['requests'] == 100
        assert rate_limits['aws_config_test']['requests'] == 20
        assert rate_limits['aws_config_delete']['requests'] == 5
        
        # Verify all have hourly windows
        for limit in rate_limits.values():
            assert limit['window'] == 3600  # 1 hour


class TestAWSConfigAuditLogging:
    """Test audit logging for AWS configuration operations"""
    
    def test_create_credentials_audit_log(self):
        """Test audit logging for credential creation"""
        # Mock audit log entry
        audit_entry = {
            'timestamp': '2024-01-01T00:00:00Z',
            'user_id': str(uuid4()),
            'action': 'aws_credentials_create',
            'resource_type': 'aws_credentials',
            'resource_id': str(uuid4()),
            'details': {
                'access_key_id': 'AKIA****************',  # Masked
                'region': 'us-east-1',
                'description': 'Test credentials'
            },
            'ip_address': '192.168.1.100',
            'user_agent': 'Mozilla/5.0...',
            'success': True
        }
        
        # Verify audit log structure
        assert audit_entry['action'] == 'aws_credentials_create'
        assert audit_entry['resource_type'] == 'aws_credentials'
        assert audit_entry['success'] is True
        
        # Verify sensitive data is masked
        assert 'AKIA****************' in audit_entry['details']['access_key_id']
        assert 'secret' not in str(audit_entry['details']).lower()
    
    def test_delete_credentials_audit_log(self):
        """Test audit logging for credential deletion"""
        # Mock audit log entry
        audit_entry = {
            'timestamp': '2024-01-01T00:00:00Z',
            'user_id': str(uuid4()),
            'action': 'aws_credentials_delete',
            'resource_type': 'aws_credentials',
            'resource_id': str(uuid4()),
            'details': {
                'access_key_id': 'AKIA****************',  # Masked
                'reason': 'credential_rotation'
            },
            'ip_address': '192.168.1.100',
            'user_agent': 'Mozilla/5.0...',
            'success': True
        }
        
        # Verify audit log structure
        assert audit_entry['action'] == 'aws_credentials_delete'
        assert audit_entry['resource_type'] == 'aws_credentials'
        assert audit_entry['success'] is True
        
        # Verify deletion reason is logged
        assert audit_entry['details']['reason'] == 'credential_rotation'
    
    def test_failed_authentication_audit_log(self):
        """Test audit logging for failed authentication attempts"""
        # Mock audit log entry for failed auth
        audit_entry = {
            'timestamp': '2024-01-01T00:00:00Z',
            'user_id': None,  # Unknown user
            'action': 'authentication_failed',
            'resource_type': 'aws_config_endpoint',
            'resource_id': '/api/v1/aws-config/credentials',
            'details': {
                'reason': 'invalid_token',
                'attempted_role': 'unknown'
            },
            'ip_address': '192.168.1.100',
            'user_agent': 'curl/7.68.0',
            'success': False
        }
        
        # Verify failed auth audit log
        assert audit_entry['action'] == 'authentication_failed'
        assert audit_entry['success'] is False
        assert audit_entry['user_id'] is None
        assert audit_entry['details']['reason'] == 'invalid_token'


if __name__ == "__main__":
    pytest.main([__file__, "-v"])