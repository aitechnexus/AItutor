"""
Unit tests for Tenant Guard service

Tests the tenant isolation and entitlements enforcement logic.
"""
import pytest
import sys
import os

# Add project root to path BEFORE any imports
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from uuid import UUID, uuid4
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.services.tenant_guard import TenantGuard
from backend.app.schemas.mcp import TenantContext
from backend.app.core.exceptions import TenantGuardError, TenantNotFoundError


@pytest.fixture
def mock_db():
    """Mock database connection"""
    return MagicMock()


@pytest.fixture
def mock_quota_service():
    """Mock quota service"""
    service = MagicMock()
    service.get_current_usage = AsyncMock(return_value=0)
    return service


@pytest.fixture
def mock_audit_service():
    """Mock audit service"""
    service = MagicMock()
    service.log = AsyncMock()
    return service


@pytest.fixture
def tenant_guard(mock_db, mock_quota_service, mock_audit_service):
    """Create TenantGuard instance with mocks"""
    return TenantGuard(
        db=mock_db,
        quota_service=mock_quota_service,
        audit_service=mock_audit_service
    )


@pytest.fixture
def sample_context():
    """Sample tenant context"""
    return TenantContext(
        tenant_id=UUID("12345678-1234-1234-1234-123456789012"),
        user_id=UUID("87654321-4321-4321-4321-210987654321"),
        role="student",
        session_tags={"TenantId": "12345678-1234-1234-1234-123456789012"}
    )


class TestTenantGuardValidation:
    """Test Tenant Guard validation logic"""
    
    @pytest.mark.asyncio
    async def test_validate_success(self, tenant_guard, sample_context):
        """Test successful validation"""
        # Should not raise any exception
        await tenant_guard.validate(
            context=sample_context,
            tool_name="open_lesson",
            params={"slide_id": "slide_123"}
        )
    
    @pytest.mark.asyncio
    async def test_validate_inactive_tenant(self, tenant_guard, sample_context):
        """Test validation fails for inactive tenant"""
        # Mock tenant as inactive
        tenant_guard._get_tenant = AsyncMock(return_value={
            "id": str(sample_context.tenant_id),
            "status": "suspended",
            "name": "Test Tenant"
        })
        
        with pytest.raises(TenantGuardError) as exc_info:
            await tenant_guard.validate(
                context=sample_context,
                tool_name="open_lesson",
                params={}
            )
        
        assert "not active" in str(exc_info.value)
        assert "suspended" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_validate_tenant_not_found(self, tenant_guard, sample_context):
        """Test validation fails when tenant doesn't exist"""
        # Mock tenant not found
        tenant_guard._get_tenant = AsyncMock(return_value=None)
        
        with pytest.raises(TenantNotFoundError) as exc_info:
            await tenant_guard.validate(
                context=sample_context,
                tool_name="open_lesson",
                params={}
            )
        
        assert str(sample_context.tenant_id) in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_validate_no_entitlements(self, tenant_guard, sample_context):
        """Test validation fails when no entitlements found"""
        # Mock no entitlements
        tenant_guard._get_entitlements = AsyncMock(return_value=None)
        
        with pytest.raises(TenantGuardError) as exc_info:
            await tenant_guard.validate(
                context=sample_context,
                tool_name="open_lesson",
                params={}
            )
        
        assert "No entitlements found" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_validate_invalid_s3_path(self, tenant_guard, sample_context):
        """Test validation fails for invalid S3 path"""
        with pytest.raises(TenantGuardError) as exc_info:
            await tenant_guard.validate(
                context=sample_context,
                tool_name="upload_file",
                params={"s3_path": "tenants/wrong-tenant-id/file.txt"}
            )
        
        assert "Invalid S3 path" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_validate_valid_s3_path(self, tenant_guard, sample_context):
        """Test validation succeeds for valid S3 path"""
        # Should not raise exception
        await tenant_guard.validate(
            context=sample_context,
            tool_name="upload_file",
            params={
                "s3_path": f"tenants/{sample_context.tenant_id}/avatars/avatar_123/photo.jpg"
            }
        )
    
    @pytest.mark.asyncio
    async def test_validate_feature_access_denied(self, tenant_guard, sample_context):
        """Test validation fails when feature not available"""
        # Mock entitlements without screen_sharing
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "tenant_id": str(sample_context.tenant_id),
            "tier": "free",
            "screen_sharing": False,
            "credits_per_month": 50
        })
        
        with pytest.raises(TenantGuardError) as exc_info:
            await tenant_guard.validate(
                context=sample_context,
                tool_name="start_screen_share",
                params={}
            )
        
        assert "screen_sharing" in str(exc_info.value)
        assert "upgrade" in str(exc_info.value).lower()
    
    @pytest.mark.asyncio
    async def test_validate_feature_access_granted(self, tenant_guard, sample_context):
        """Test validation succeeds when feature is available"""
        # Mock entitlements with screen_sharing
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "tenant_id": str(sample_context.tenant_id),
            "tier": "basic",
            "screen_sharing": True,
            "credits_per_month": 200
        })
        
        # Should not raise exception
        await tenant_guard.validate(
            context=sample_context,
            tool_name="start_screen_share",
            params={}
        )
    
    @pytest.mark.asyncio
    async def test_validate_quota_check_fails(self, tenant_guard, sample_context, mock_quota_service):
        """Test validation fails when quota is insufficient"""
        # Mock quota check to return False
        mock_quota_service.get_current_usage = AsyncMock(return_value=195)
        
        # Mock entitlements with 200 credits
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "tenant_id": str(sample_context.tenant_id),
            "tier": "basic",
            "credits_per_month": 200
        })
        
        with pytest.raises(TenantGuardError) as exc_info:
            await tenant_guard.validate(
                context=sample_context,
                tool_name="generate_practice",  # Costs 5 credits
                params={}
            )
        
        assert "Insufficient credits" in str(exc_info.value)


class TestCheckQuota:
    """Test quota checking logic"""
    
    @pytest.mark.asyncio
    async def test_check_quota_sufficient(self, tenant_guard, mock_quota_service):
        """Test quota check passes when sufficient quota available"""
        tenant_id = uuid4()
        
        # Mock current usage: 50 out of 200
        mock_quota_service.get_current_usage = AsyncMock(return_value=50)
        
        # Mock entitlements
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "credits_per_month": 200
        })
        
        result = await tenant_guard.check_quota(tenant_id, "credits", 50)
        
        assert result is True
    
    @pytest.mark.asyncio
    async def test_check_quota_insufficient(self, tenant_guard, mock_quota_service):
        """Test quota check fails when insufficient quota"""
        tenant_id = uuid4()
        
        # Mock current usage: 190 out of 200
        mock_quota_service.get_current_usage = AsyncMock(return_value=190)
        
        # Mock entitlements
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "credits_per_month": 200
        })
        
        result = await tenant_guard.check_quota(tenant_id, "credits", 50)
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_check_quota_unlimited(self, tenant_guard, mock_quota_service):
        """Test quota check passes for unlimited quota"""
        tenant_id = uuid4()
        
        # Mock entitlements with unlimited credits
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "credits_per_month": -1  # -1 means unlimited
        })
        
        result = await tenant_guard.check_quota(tenant_id, "credits", 1000000)
        
        assert result is True
    
    @pytest.mark.asyncio
    async def test_check_quota_no_limit_defined(self, tenant_guard, mock_quota_service):
        """Test quota check fails when no limit defined"""
        tenant_id = uuid4()
        
        # Mock entitlements without credits_per_month
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "tier": "basic"
        })
        
        result = await tenant_guard.check_quota(tenant_id, "credits", 50)
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_check_quota_no_entitlements(self, tenant_guard, mock_quota_service):
        """Test quota check fails when no entitlements found"""
        tenant_id = uuid4()
        
        # Mock no entitlements
        tenant_guard._get_entitlements = AsyncMock(return_value=None)
        
        result = await tenant_guard.check_quota(tenant_id, "credits", 50)
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_check_quota_exact_limit(self, tenant_guard, mock_quota_service):
        """Test quota check at exact limit"""
        tenant_id = uuid4()
        
        # Mock current usage: 150 out of 200
        mock_quota_service.get_current_usage = AsyncMock(return_value=150)
        
        # Mock entitlements
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "credits_per_month": 200
        })
        
        # Request exactly what's available
        result = await tenant_guard.check_quota(tenant_id, "credits", 50)
        
        assert result is True
    
    @pytest.mark.asyncio
    async def test_check_quota_one_over_limit(self, tenant_guard, mock_quota_service):
        """Test quota check fails when one unit over limit"""
        tenant_id = uuid4()
        
        # Mock current usage: 150 out of 200
        mock_quota_service.get_current_usage = AsyncMock(return_value=150)
        
        # Mock entitlements
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "credits_per_month": 200
        })
        
        # Request one more than available
        result = await tenant_guard.check_quota(tenant_id, "credits", 51)
        
        assert result is False


class TestCheckFeatureAccess:
    """Test feature access checking"""
    
    @pytest.mark.asyncio
    async def test_check_feature_access_granted(self, tenant_guard):
        """Test feature access check passes when feature is enabled"""
        tenant_id = uuid4()
        
        # Mock entitlements with screen_sharing enabled
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "screen_sharing": True
        })
        
        result = await tenant_guard.check_feature_access(tenant_id, "screen_sharing")
        
        assert result is True
    
    @pytest.mark.asyncio
    async def test_check_feature_access_denied(self, tenant_guard):
        """Test feature access check fails when feature is disabled"""
        tenant_id = uuid4()
        
        # Mock entitlements with screen_sharing disabled
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "screen_sharing": False
        })
        
        result = await tenant_guard.check_feature_access(tenant_id, "screen_sharing")
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_check_feature_access_not_defined(self, tenant_guard):
        """Test feature access check fails when feature not defined"""
        tenant_id = uuid4()
        
        # Mock entitlements without the feature
        tenant_guard._get_entitlements = AsyncMock(return_value={
            "tier": "basic"
        })
        
        result = await tenant_guard.check_feature_access(tenant_id, "custom_feature")
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_check_feature_access_no_entitlements(self, tenant_guard):
        """Test feature access check fails when no entitlements"""
        tenant_id = uuid4()
        
        # Mock no entitlements
        tenant_guard._get_entitlements = AsyncMock(return_value=None)
        
        result = await tenant_guard.check_feature_access(tenant_id, "screen_sharing")
        
        assert result is False


class TestS3PathValidation:
    """Test S3 path validation"""
    
    def test_validate_s3_path_valid(self, tenant_guard):
        """Test S3 path validation passes for valid path"""
        tenant_id = UUID("12345678-1234-1234-1234-123456789012")
        s3_path = f"tenants/{tenant_id}/avatars/avatar_123/photo.jpg"
        
        result = tenant_guard._validate_s3_path(tenant_id, s3_path)
        
        assert result is True
    
    def test_validate_s3_path_invalid_tenant(self, tenant_guard):
        """Test S3 path validation fails for wrong tenant"""
        tenant_id = UUID("12345678-1234-1234-1234-123456789012")
        wrong_tenant_id = UUID("87654321-4321-4321-4321-210987654321")
        s3_path = f"tenants/{wrong_tenant_id}/avatars/avatar_123/photo.jpg"
        
        result = tenant_guard._validate_s3_path(tenant_id, s3_path)
        
        assert result is False
    
    def test_validate_s3_path_no_tenant_prefix(self, tenant_guard):
        """Test S3 path validation fails for path without tenant prefix"""
        tenant_id = UUID("12345678-1234-1234-1234-123456789012")
        s3_path = "avatars/avatar_123/photo.jpg"
        
        result = tenant_guard._validate_s3_path(tenant_id, s3_path)
        
        assert result is False
    
    def test_validate_s3_path_empty(self, tenant_guard):
        """Test S3 path validation fails for empty path"""
        tenant_id = UUID("12345678-1234-1234-1234-123456789012")
        
        result = tenant_guard._validate_s3_path(tenant_id, "")
        
        assert result is False
    
    def test_validate_s3_path_none(self, tenant_guard):
        """Test S3 path validation fails for None"""
        tenant_id = UUID("12345678-1234-1234-1234-123456789012")
        
        result = tenant_guard._validate_s3_path(tenant_id, None)
        
        assert result is False


class TestToolQuotaCost:
    """Test tool quota cost mapping"""
    
    def test_get_tool_quota_cost_generate_practice(self, tenant_guard):
        """Test quota cost for generate_practice tool"""
        cost = tenant_guard._get_tool_quota_cost("generate_practice")
        
        assert cost is not None
        assert cost["credits"] == 5
    
    def test_get_tool_quota_cost_start_quiz(self, tenant_guard):
        """Test quota cost for start_quiz tool"""
        cost = tenant_guard._get_tool_quota_cost("start_quiz")
        
        assert cost is not None
        assert cost["credits"] == 1
    
    def test_get_tool_quota_cost_summarize_session(self, tenant_guard):
        """Test quota cost for summarize_session tool"""
        cost = tenant_guard._get_tool_quota_cost("summarize_session")
        
        assert cost is not None
        assert cost["credits"] == 2
    
    def test_get_tool_quota_cost_create_homework_pack(self, tenant_guard):
        """Test quota cost for create_homework_pack tool"""
        cost = tenant_guard._get_tool_quota_cost("create_homework_pack")
        
        assert cost is not None
        assert cost["credits"] == 10
    
    def test_get_tool_quota_cost_no_cost(self, tenant_guard):
        """Test quota cost for tool with no cost"""
        cost = tenant_guard._get_tool_quota_cost("open_lesson")
        
        assert cost is None
    
    def test_get_tool_quota_cost_unknown_tool(self, tenant_guard):
        """Test quota cost for unknown tool"""
        cost = tenant_guard._get_tool_quota_cost("unknown_tool")
        
        assert cost is None


class TestEntitlementsCache:
    """Test entitlements caching"""
    
    @pytest.mark.asyncio
    async def test_entitlements_cached(self, tenant_guard):
        """Test entitlements are cached after first fetch"""
        tenant_id = uuid4()
        
        # First call - should fetch from database
        entitlements1 = await tenant_guard._get_entitlements(tenant_id)
        
        # Second call - should use cache
        entitlements2 = await tenant_guard._get_entitlements(tenant_id)
        
        # Should return same object from cache
        assert entitlements1 == entitlements2
        assert tenant_id in tenant_guard._entitlements_cache
    
    @pytest.mark.asyncio
    async def test_entitlements_cache_per_tenant(self, tenant_guard):
        """Test entitlements cache is per-tenant"""
        tenant_id1 = uuid4()
        tenant_id2 = uuid4()
        
        # Fetch for both tenants
        entitlements1 = await tenant_guard._get_entitlements(tenant_id1)
        entitlements2 = await tenant_guard._get_entitlements(tenant_id2)
        
        # Both should be cached
        assert tenant_id1 in tenant_guard._entitlements_cache
        assert tenant_id2 in tenant_guard._entitlements_cache
        
        # Should be different
        assert entitlements1["tenant_id"] != entitlements2["tenant_id"]


class TestAuditLogging:
    """Test audit logging"""
    
    @pytest.mark.asyncio
    async def test_audit_security_event(self, tenant_guard, sample_context, mock_audit_service):
        """Test security events are audited"""
        await tenant_guard._audit_security_event(
            context=sample_context,
            event_type="test_event",
            tool_name="test_tool",
            metadata={"key": "value"}
        )
        
        # Verify audit service was called
        mock_audit_service.log.assert_called_once()
        call_args = mock_audit_service.log.call_args
        
        assert call_args.kwargs["context"] == sample_context
        assert call_args.kwargs["action"] == "tenant_guard_test_event"
        assert call_args.kwargs["resource_type"] == "tool"
        assert call_args.kwargs["resource_id"] == "test_tool"
        assert call_args.kwargs["success"] is False
        assert call_args.kwargs["metadata"] == {"key": "value"}
    
    @pytest.mark.asyncio
    async def test_validation_success_audited(self, tenant_guard, sample_context, mock_audit_service):
        """Test successful validation is audited"""
        await tenant_guard.validate(
            context=sample_context,
            tool_name="open_lesson",
            params={}
        )
        
        # Verify audit service was called for success
        assert mock_audit_service.log.called
        
        # Find the success log call
        success_calls = [
            call for call in mock_audit_service.log.call_args_list
            if call.kwargs.get("action") == "tenant_guard_passed"
        ]
        
        assert len(success_calls) == 1
        assert success_calls[0].kwargs["success"] is True
    
    @pytest.mark.asyncio
    async def test_validation_failure_audited(self, tenant_guard, sample_context, mock_audit_service):
        """Test failed validation is audited"""
        # Mock inactive tenant
        tenant_guard._get_tenant = AsyncMock(return_value={
            "id": str(sample_context.tenant_id),
            "status": "suspended",
            "name": "Test Tenant"
        })
        
        with pytest.raises(TenantGuardError):
            await tenant_guard.validate(
                context=sample_context,
                tool_name="open_lesson",
                params={}
            )
        
        # Verify audit service was called for failure
        assert mock_audit_service.log.called
        
        # Find the failure log call
        failure_calls = [
            call for call in mock_audit_service.log.call_args_list
            if "inactive_tenant" in call.kwargs.get("action", "")
        ]
        
        assert len(failure_calls) == 1
        assert failure_calls[0].kwargs["success"] is False


class TestFailClosedBehavior:
    """Test fail-closed behavior on errors"""
    
    @pytest.mark.asyncio
    async def test_validation_fails_on_exception(self, tenant_guard, sample_context):
        """Test validation fails closed on unexpected exception"""
        # Mock _get_tenant to raise exception
        tenant_guard._get_tenant = AsyncMock(side_effect=Exception("Database error"))
        
        with pytest.raises(TenantGuardError) as exc_info:
            await tenant_guard.validate(
                context=sample_context,
                tool_name="open_lesson",
                params={}
            )
        
        assert "Validation failed" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_quota_check_fails_on_exception(self, tenant_guard):
        """Test quota check fails closed on exception"""
        tenant_id = uuid4()
        
        # Mock _get_entitlements to raise exception
        tenant_guard._get_entitlements = AsyncMock(side_effect=Exception("Database error"))
        
        result = await tenant_guard.check_quota(tenant_id, "credits", 50)
        
        # Should fail closed (return False)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_feature_access_fails_on_exception(self, tenant_guard):
        """Test feature access check fails closed on exception"""
        tenant_id = uuid4()
        
        # Mock _get_entitlements to raise exception
        tenant_guard._get_entitlements = AsyncMock(side_effect=Exception("Database error"))
        
        result = await tenant_guard.check_feature_access(tenant_id, "screen_sharing")
        
        # Should fail closed (return False)
        assert result is False
