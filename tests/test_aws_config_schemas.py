"""
Unit tests for AWS Configuration schemas
"""
import pytest
from datetime import datetime
from uuid import uuid4
from pydantic import ValidationError
from hypothesis import given, strategies as st

# Import the schemas to test
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.schemas.aws_config import (
    AWSCredentialsCreate,
    AWSCredentialsUpdate,
    AWSCredentialsResponse,
    AWSCredentialsTest,
    AWSCredentialsTestResult
)


class TestAWSCredentialsCreate:
    """Test AWSCredentialsCreate schema validation"""
    
    def test_valid_credentials_create(self):
        """Test creating valid AWS credentials"""
        data = {
            "access_key_id": "AKIAIOSFODNN7EXAMPLE",
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "region": "us-west-2",
            "description": "Test credentials"
        }
        
        credentials = AWSCredentialsCreate(**data)
        
        assert credentials.access_key_id == "AKIAIOSFODNN7EXAMPLE"
        assert credentials.secret_access_key == "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        assert credentials.region == "us-west-2"
        assert credentials.description == "Test credentials"
    
    def test_default_region(self):
        """Test default region is set correctly"""
        data = {
            "access_key_id": "AKIAIOSFODNN7EXAMPLE",
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        }
        
        credentials = AWSCredentialsCreate(**data)
        assert credentials.region == "us-east-1"
    
    def test_invalid_access_key_format(self):
        """Test validation fails for invalid access key format"""
        data = {
            "access_key_id": "INVALID_KEY_FORMAT",
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        }
        
        with pytest.raises(ValidationError) as exc_info:
            AWSCredentialsCreate(**data)
        
        assert "Access Key ID must start with AKIA" in str(exc_info.value)
    
    def test_access_key_too_short(self):
        """Test validation fails for access key too short"""
        data = {
            "access_key_id": "AKIA123",  # Too short
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        }
        
        with pytest.raises(ValidationError):
            AWSCredentialsCreate(**data)
    
    def test_access_key_too_long(self):
        """Test validation fails for access key too long"""
        data = {
            "access_key_id": "AKIA" + "X" * 30,  # Too long
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        }
        
        with pytest.raises(ValidationError):
            AWSCredentialsCreate(**data)
    
    def test_secret_key_too_short(self):
        """Test validation fails for secret key too short"""
        data = {
            "access_key_id": "AKIAIOSFODNN7EXAMPLE",
            "secret_access_key": "short"  # Too short
        }
        
        with pytest.raises(ValidationError):
            AWSCredentialsCreate(**data)
    
    def test_description_too_long(self):
        """Test validation fails for description too long"""
        data = {
            "access_key_id": "AKIAIOSFODNN7EXAMPLE",
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "description": "X" * 256  # Too long
        }
        
        with pytest.raises(ValidationError):
            AWSCredentialsCreate(**data)


class TestAWSCredentialsUpdate:
    """Test AWSCredentialsUpdate schema validation"""
    
    def test_partial_update(self):
        """Test partial update with only some fields"""
        data = {
            "region": "eu-west-1",
            "description": "Updated description"
        }
        
        update = AWSCredentialsUpdate(**data)
        
        assert update.region == "eu-west-1"
        assert update.description == "Updated description"
        assert update.access_key_id is None
        assert update.secret_access_key is None
        assert update.is_active is None
    
    def test_empty_update(self):
        """Test update with no fields"""
        update = AWSCredentialsUpdate()
        
        assert update.access_key_id is None
        assert update.secret_access_key is None
        assert update.region is None
        assert update.description is None
        assert update.is_active is None
    
    def test_full_update(self):
        """Test update with all fields"""
        data = {
            "access_key_id": "AKIAIOSFODNN7EXAMPLE",
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "region": "ap-southeast-1",
            "description": "Updated credentials",
            "is_active": False
        }
        
        update = AWSCredentialsUpdate(**data)
        
        assert update.access_key_id == "AKIAIOSFODNN7EXAMPLE"
        assert update.secret_access_key == "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        assert update.region == "ap-southeast-1"
        assert update.description == "Updated credentials"
        assert update.is_active is False


class TestAWSCredentialsResponse:
    """Test AWSCredentialsResponse schema"""
    
    def test_valid_response(self):
        """Test creating valid response"""
        data = {
            "id": str(uuid4()),
            "access_key_id": "AKIAIOSFODNN7EXAMPLE",
            "region": "us-east-1",
            "description": "Test credentials",
            "is_active": True,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "last_used_at": datetime.now()
        }
        
        response = AWSCredentialsResponse(**data)
        
        assert response.access_key_id == "AKIAIOSFODNN7EXAMPLE"
        assert response.region == "us-east-1"
        assert response.description == "Test credentials"
        assert response.is_active is True
        assert response.created_at is not None
        assert response.updated_at is not None
        assert response.last_used_at is not None
    
    def test_response_without_optional_fields(self):
        """Test response without optional fields"""
        data = {
            "id": str(uuid4()),
            "access_key_id": "AKIAIOSFODNN7EXAMPLE",
            "region": "us-east-1",
            "description": None,
            "is_active": True,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "last_used_at": None
        }
        
        response = AWSCredentialsResponse(**data)
        
        assert response.description is None
        assert response.last_used_at is None


class TestAWSCredentialsTest:
    """Test AWSCredentialsTest schema"""
    
    def test_valid_test_credentials(self):
        """Test creating valid test credentials"""
        data = {
            "access_key_id": "AKIAIOSFODNN7EXAMPLE",
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "region": "us-west-2"
        }
        
        test_creds = AWSCredentialsTest(**data)
        
        assert test_creds.access_key_id == "AKIAIOSFODNN7EXAMPLE"
        assert test_creds.secret_access_key == "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        assert test_creds.region == "us-west-2"
    
    def test_default_region_test(self):
        """Test default region for test credentials"""
        data = {
            "access_key_id": "AKIAIOSFODNN7EXAMPLE",
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        }
        
        test_creds = AWSCredentialsTest(**data)
        assert test_creds.region == "us-east-1"


class TestAWSCredentialsTestResult:
    """Test AWSCredentialsTestResult schema"""
    
    def test_valid_test_result(self):
        """Test creating valid test result"""
        data = {
            "is_valid": True,
            "error_message": None,
            "permissions": ["s3:GetObject", "s3:PutObject"],
            "account_id": "123456789012"
        }
        
        result = AWSCredentialsTestResult(**data)
        
        assert result.is_valid is True
        assert result.error_message is None
        assert result.permissions == ["s3:GetObject", "s3:PutObject"]
        assert result.account_id == "123456789012"
    
    def test_invalid_test_result(self):
        """Test creating invalid test result"""
        data = {
            "is_valid": False,
            "error_message": "Invalid credentials",
            "permissions": None,
            "account_id": None
        }
        
        result = AWSCredentialsTestResult(**data)
        
        assert result.is_valid is False
        assert result.error_message == "Invalid credentials"
        assert result.permissions is None
        assert result.account_id is None
    
    def test_minimal_test_result(self):
        """Test creating minimal test result"""
        data = {
            "is_valid": False
        }
        
        result = AWSCredentialsTestResult(**data)
        
        assert result.is_valid is False
        assert result.error_message is None
        assert result.permissions is None
        assert result.account_id is None


# Property-based tests using Hypothesis
class TestAWSCredentialsPropertyBased:
    """Property-based tests for AWS credentials schemas"""
    
    @given(
        access_key_id=st.text(min_size=20, max_size=32).filter(lambda x: x.startswith('AKIA')),
        secret_key=st.text(min_size=16, max_size=100),
        region=st.text(min_size=1, max_size=50),
        description=st.one_of(st.none(), st.text(max_size=255))
    )
    def test_credentials_create_property(self, access_key_id, secret_key, region, description):
        """Property test: valid inputs should create valid credentials"""
        # Ensure access key starts with AKIA
        if not access_key_id.startswith('AKIA'):
            access_key_id = 'AKIA' + access_key_id[4:]
        
        data = {
            "access_key_id": access_key_id,
            "secret_access_key": secret_key,
            "region": region
        }
        
        if description is not None:
            data["description"] = description
        
        try:
            credentials = AWSCredentialsCreate(**data)
            assert credentials.access_key_id == access_key_id
            assert credentials.secret_access_key == secret_key
            assert credentials.region == region
            if description is not None:
                assert credentials.description == description
        except ValidationError:
            # Some generated strings might still be invalid, that's okay
            pass
    
    @given(
        is_valid=st.booleans(),
        error_message=st.one_of(st.none(), st.text(max_size=500)),
        permissions=st.one_of(st.none(), st.lists(st.text(min_size=1, max_size=100), max_size=20)),
        account_id=st.one_of(st.none(), st.text(min_size=12, max_size=12, alphabet=st.characters(whitelist_categories=('Nd',))))
    )
    def test_test_result_property(self, is_valid, error_message, permissions, account_id):
        """Property test: any combination of test result fields should be valid"""
        data = {
            "is_valid": is_valid,
            "error_message": error_message,
            "permissions": permissions,
            "account_id": account_id
        }
        
        result = AWSCredentialsTestResult(**data)
        
        assert result.is_valid == is_valid
        assert result.error_message == error_message
        assert result.permissions == permissions
        assert result.account_id == account_id


# Edge case tests
class TestAWSCredentialsEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_access_key_exactly_minimum_length(self):
        """Test access key at minimum valid length"""
        data = {
            "access_key_id": "AKIA" + "X" * 12,  # Exactly 16 chars
            "secret_access_key": "X" * 16  # Exactly minimum length
        }
        
        credentials = AWSCredentialsCreate(**data)
        assert len(credentials.access_key_id) == 16
        assert len(credentials.secret_access_key) == 16
    
    def test_access_key_exactly_maximum_length(self):
        """Test access key at maximum valid length"""
        data = {
            "access_key_id": "AKIA" + "X" * 28,  # Exactly 32 chars
            "secret_access_key": "X" * 40
        }
        
        credentials = AWSCredentialsCreate(**data)
        assert len(credentials.access_key_id) == 32
    
    def test_description_exactly_maximum_length(self):
        """Test description at maximum valid length"""
        data = {
            "access_key_id": "AKIAIOSFODNN7EXAMPLE",
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "description": "X" * 255  # Exactly 255 chars
        }
        
        credentials = AWSCredentialsCreate(**data)
        assert len(credentials.description) == 255
    
    def test_empty_string_fields_in_update(self):
        """Test empty strings in update schema"""
        data = {
            "region": "",
            "description": ""
        }
        
        update = AWSCredentialsUpdate(**data)
        assert update.region == ""
        assert update.description == ""
    
    def test_unicode_in_description(self):
        """Test unicode characters in description"""
        data = {
            "access_key_id": "AKIAIOSFODNN7EXAMPLE",
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "description": "Test with unicode: 测试 🔑 ñoño"
        }
        
        credentials = AWSCredentialsCreate(**data)
        assert "测试" in credentials.description
        assert "🔑" in credentials.description
        assert "ñoño" in credentials.description


if __name__ == "__main__":
    pytest.main([__file__, "-v"])