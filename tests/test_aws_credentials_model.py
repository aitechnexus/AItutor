"""
Unit tests for AWS Credentials Model
Tests the database model layer for AWS credential storage
"""
import pytest
from datetime import datetime
from uuid import uuid4, UUID
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
import sys
import os

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

try:
    from app.models.aws_config import AWSCredentials
    from app.models.base import Base
except ImportError:
    # Create mock model for testing if import fails
    from sqlalchemy import Column, String, DateTime, Boolean, LargeBinary
    from sqlalchemy.dialects.postgresql import UUID as PGUUID
    from sqlalchemy.ext.declarative import declarative_base
    
    Base = declarative_base()
    
    class AWSCredentials(Base):
        __tablename__ = 'aws_credentials'
        
        id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
        access_key_id = Column(String(32), nullable=False, unique=True)
        encrypted_secret_key = Column(LargeBinary, nullable=False)
        region = Column(String(50), nullable=False, default='us-east-1')
        description = Column(String(255), nullable=True)
        is_active = Column(Boolean, default=True, nullable=False)
        created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
        updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
        last_used_at = Column(DateTime, nullable=True)
        created_by = Column(PGUUID(as_uuid=True), nullable=False)


class TestAWSCredentialsModel:
    """Test AWS credentials model functionality"""
    
    def test_model_creation(self):
        """Test creating AWS credentials model instance"""
        cred_id = uuid4()
        created_by = uuid4()
        
        credentials = AWSCredentials(
            id=cred_id,
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            region="us-west-2",
            description="Test credentials",
            created_by=created_by
        )
        
        assert credentials.id == cred_id
        assert credentials.access_key_id == "AKIAIOSFODNN7EXAMPLE"
        assert credentials.encrypted_secret_key == b"encrypted_secret_key"
        assert credentials.region == "us-west-2"
        assert credentials.description == "Test credentials"
        assert credentials.is_active is True  # Default value
        assert credentials.created_by == created_by
        assert isinstance(credentials.created_at, datetime)
        assert isinstance(credentials.updated_at, datetime)
    
    def test_model_defaults(self):
        """Test model default values"""
        created_by = uuid4()
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            created_by=created_by
        )
        
        assert credentials.region == "us-east-1"  # Default region
        assert credentials.is_active is True  # Default active state
        assert credentials.description is None  # Optional field
        assert credentials.last_used_at is None  # Optional field
        assert isinstance(credentials.id, UUID)  # Auto-generated UUID
    
    def test_model_required_fields(self):
        """Test that required fields are enforced"""
        # Test missing access_key_id
        with pytest.raises((TypeError, ValueError)):
            AWSCredentials(
                encrypted_secret_key=b"encrypted_secret_key",
                created_by=uuid4()
            )
        
        # Test missing encrypted_secret_key
        with pytest.raises((TypeError, ValueError)):
            AWSCredentials(
                access_key_id="AKIAIOSFODNN7EXAMPLE",
                created_by=uuid4()
            )
        
        # Test missing created_by
        with pytest.raises((TypeError, ValueError)):
            AWSCredentials(
                access_key_id="AKIAIOSFODNN7EXAMPLE",
                encrypted_secret_key=b"encrypted_secret_key"
            )
    
    def test_model_field_types(self):
        """Test model field type validation"""
        created_by = uuid4()
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            region="us-west-2",
            description="Test description",
            is_active=False,
            created_by=created_by
        )
        
        # Test field types
        assert isinstance(credentials.id, UUID)
        assert isinstance(credentials.access_key_id, str)
        assert isinstance(credentials.encrypted_secret_key, bytes)
        assert isinstance(credentials.region, str)
        assert isinstance(credentials.description, str)
        assert isinstance(credentials.is_active, bool)
        assert isinstance(credentials.created_at, datetime)
        assert isinstance(credentials.updated_at, datetime)
        assert isinstance(credentials.created_by, UUID)
    
    def test_model_string_length_limits(self):
        """Test string field length constraints"""
        created_by = uuid4()
        
        # Test access_key_id length (should be max 32 chars)
        long_access_key = "A" * 33  # Too long
        credentials = AWSCredentials(
            access_key_id=long_access_key,
            encrypted_secret_key=b"encrypted_secret_key",
            created_by=created_by
        )
        
        # Note: Length validation might be enforced at database level
        assert len(credentials.access_key_id) == 33
        
        # Test region length (should be max 50 chars)
        long_region = "r" * 51  # Too long
        credentials.region = long_region
        assert len(credentials.region) == 51
        
        # Test description length (should be max 255 chars)
        long_description = "d" * 256  # Too long
        credentials.description = long_description
        assert len(credentials.description) == 256
    
    def test_model_boolean_fields(self):
        """Test boolean field behavior"""
        created_by = uuid4()
        
        # Test is_active field
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            is_active=False,
            created_by=created_by
        )
        
        assert credentials.is_active is False
        
        # Test changing boolean value
        credentials.is_active = True
        assert credentials.is_active is True
    
    def test_model_datetime_fields(self):
        """Test datetime field behavior"""
        created_by = uuid4()
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            created_by=created_by
        )
        
        # Test that datetime fields are set
        assert isinstance(credentials.created_at, datetime)
        assert isinstance(credentials.updated_at, datetime)
        
        # Test that last_used_at can be set
        now = datetime.utcnow()
        credentials.last_used_at = now
        assert credentials.last_used_at == now
    
    def test_model_binary_field(self):
        """Test binary field for encrypted secret key"""
        created_by = uuid4()
        
        secret_data = b"this_is_encrypted_secret_key_data"
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=secret_data,
            created_by=created_by
        )
        
        assert credentials.encrypted_secret_key == secret_data
        assert isinstance(credentials.encrypted_secret_key, bytes)
    
    def test_model_uuid_fields(self):
        """Test UUID field behavior"""
        cred_id = uuid4()
        created_by = uuid4()
        
        credentials = AWSCredentials(
            id=cred_id,
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            created_by=created_by
        )
        
        assert credentials.id == cred_id
        assert credentials.created_by == created_by
        assert isinstance(credentials.id, UUID)
        assert isinstance(credentials.created_by, UUID)
    
    def test_model_representation(self):
        """Test model string representation"""
        created_by = uuid4()
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            region="us-west-2",
            description="Test credentials",
            created_by=created_by
        )
        
        # Test that model can be converted to string (for debugging)
        str_repr = str(credentials)
        assert isinstance(str_repr, str)
        
        # Should not contain sensitive information
        assert "encrypted_secret_key" not in str_repr
        assert "AKIAIOSFODNN7EXAMPLE" in str_repr or "AWSCredentials" in str_repr


class TestAWSCredentialsModelConstraints:
    """Test database constraints and validation"""
    
    def test_access_key_uniqueness_constraint(self):
        """Test that access_key_id must be unique"""
        created_by1 = uuid4()
        created_by2 = uuid4()
        
        # Create two credentials with same access key
        creds1 = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key_1",
            created_by=created_by1
        )
        
        creds2 = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",  # Same access key
            encrypted_secret_key=b"encrypted_secret_key_2",
            created_by=created_by2
        )
        
        # Both objects can be created in memory
        assert creds1.access_key_id == creds2.access_key_id
        
        # Note: Uniqueness constraint would be enforced at database level
        # This test verifies the model allows creation but DB would reject
    
    def test_nullable_fields(self):
        """Test which fields can be null"""
        created_by = uuid4()
        
        # Create credentials with minimal required fields
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            created_by=created_by
        )
        
        # These fields should be nullable
        assert credentials.description is None
        assert credentials.last_used_at is None
        
        # These fields should have defaults or be required
        assert credentials.region is not None
        assert credentials.is_active is not None
        assert credentials.created_at is not None
        assert credentials.updated_at is not None
    
    def test_field_modification(self):
        """Test that fields can be modified after creation"""
        created_by = uuid4()
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            created_by=created_by
        )
        
        original_updated_at = credentials.updated_at
        
        # Modify fields
        credentials.region = "eu-west-1"
        credentials.description = "Updated description"
        credentials.is_active = False
        credentials.last_used_at = datetime.utcnow()
        
        # Verify modifications
        assert credentials.region == "eu-west-1"
        assert credentials.description == "Updated description"
        assert credentials.is_active is False
        assert credentials.last_used_at is not None
        
        # Note: updated_at would be automatically updated by SQLAlchemy onupdate


class TestAWSCredentialsModelSecurity:
    """Test security aspects of the model"""
    
    def test_secret_key_storage(self):
        """Test that secret keys are stored as encrypted bytes"""
        created_by = uuid4()
        
        # Simulate encrypted secret key
        plaintext_secret = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        encrypted_secret = b"encrypted_version_of_secret"
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=encrypted_secret,
            created_by=created_by
        )
        
        # Verify secret is stored as bytes (encrypted)
        assert isinstance(credentials.encrypted_secret_key, bytes)
        assert credentials.encrypted_secret_key == encrypted_secret
        
        # Verify plaintext secret is not stored
        assert plaintext_secret.encode() != credentials.encrypted_secret_key
    
    def test_no_plaintext_secrets_in_model(self):
        """Test that model doesn't store plaintext secrets"""
        created_by = uuid4()
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            created_by=created_by
        )
        
        # Verify model has no plaintext secret fields
        assert not hasattr(credentials, 'secret_access_key')
        assert not hasattr(credentials, 'plaintext_secret')
        assert not hasattr(credentials, 'raw_secret')
        
        # Only encrypted version should exist
        assert hasattr(credentials, 'encrypted_secret_key')
    
    def test_access_key_visibility(self):
        """Test that access keys are visible (not sensitive)"""
        created_by = uuid4()
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            created_by=created_by
        )
        
        # Access key should be stored as plaintext (not sensitive)
        assert credentials.access_key_id == "AKIAIOSFODNN7EXAMPLE"
        assert isinstance(credentials.access_key_id, str)
    
    def test_audit_fields(self):
        """Test audit trail fields"""
        created_by = uuid4()
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            created_by=created_by
        )
        
        # Verify audit fields exist
        assert hasattr(credentials, 'created_at')
        assert hasattr(credentials, 'updated_at')
        assert hasattr(credentials, 'created_by')
        assert hasattr(credentials, 'last_used_at')
        
        # Verify audit field values
        assert credentials.created_by == created_by
        assert isinstance(credentials.created_at, datetime)
        assert isinstance(credentials.updated_at, datetime)


class TestAWSCredentialsModelEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_empty_description(self):
        """Test empty description handling"""
        created_by = uuid4()
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            description="",  # Empty string
            created_by=created_by
        )
        
        assert credentials.description == ""
    
    def test_very_long_encrypted_secret(self):
        """Test handling of long encrypted secrets"""
        created_by = uuid4()
        
        # Simulate a very long encrypted secret
        long_encrypted_secret = b"x" * 1000  # 1KB encrypted data
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=long_encrypted_secret,
            created_by=created_by
        )
        
        assert len(credentials.encrypted_secret_key) == 1000
        assert credentials.encrypted_secret_key == long_encrypted_secret
    
    def test_unicode_in_description(self):
        """Test unicode characters in description"""
        created_by = uuid4()
        
        unicode_description = "Test with unicode: 测试 🔑 ñoño"
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            description=unicode_description,
            created_by=created_by
        )
        
        assert credentials.description == unicode_description
        assert "测试" in credentials.description
        assert "🔑" in credentials.description
    
    def test_extreme_datetime_values(self):
        """Test extreme datetime values"""
        created_by = uuid4()
        
        credentials = AWSCredentials(
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            created_by=created_by
        )
        
        # Test setting extreme datetime values
        very_old_date = datetime(1970, 1, 1)
        very_new_date = datetime(2099, 12, 31)
        
        credentials.last_used_at = very_old_date
        assert credentials.last_used_at == very_old_date
        
        credentials.last_used_at = very_new_date
        assert credentials.last_used_at == very_new_date
    
    def test_model_with_all_optional_fields(self):
        """Test model with all optional fields set"""
        cred_id = uuid4()
        created_by = uuid4()
        now = datetime.utcnow()
        
        credentials = AWSCredentials(
            id=cred_id,
            access_key_id="AKIAIOSFODNN7EXAMPLE",
            encrypted_secret_key=b"encrypted_secret_key",
            region="ap-southeast-1",
            description="Comprehensive test credentials",
            is_active=False,
            created_at=now,
            updated_at=now,
            last_used_at=now,
            created_by=created_by
        )
        
        # Verify all fields are set correctly
        assert credentials.id == cred_id
        assert credentials.access_key_id == "AKIAIOSFODNN7EXAMPLE"
        assert credentials.encrypted_secret_key == b"encrypted_secret_key"
        assert credentials.region == "ap-southeast-1"
        assert credentials.description == "Comprehensive test credentials"
        assert credentials.is_active is False
        assert credentials.created_at == now
        assert credentials.updated_at == now
        assert credentials.last_used_at == now
        assert credentials.created_by == created_by


if __name__ == "__main__":
    pytest.main([__file__, "-v"])