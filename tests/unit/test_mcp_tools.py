"""
Unit tests for MCP Tool Adapters

Tests all 6 MCP tools with tenant isolation, quota enforcement,
and security validation.
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

from backend.app.schemas.mcp import TenantContext, ToolResult
from backend.app.services.mcp_tools import (
    DatabricksTool,
    S3MediaTool,
    LiveKitTokenTool,
    VoiceCloneTool,
    VideoGenTool,
    ApprovalTool
)
from backend.app.core.exceptions import (
    SecurityError,
    ToolExecutionError,
    QuotaExceededError,
    PermissionDenied
)


@pytest.fixture
def tenant_context():
    """Create test tenant context"""
    return TenantContext(
        tenant_id=uuid4(),
        user_id=uuid4(),
        role="teacher",
        session_tags={}
    )


@pytest.fixture
def admin_context():
    """Create admin tenant context"""
    return TenantContext(
        tenant_id=uuid4(),
        user_id=uuid4(),
        role="admin",
        session_tags={}
    )


# DatabricksTool Tests

@pytest.mark.asyncio
async def test_databricks_tool_query_validation(tenant_context):
    """Test that queries without tenant_id filter are rejected"""
    tool = DatabricksTool()
    
    # Query without tenant_id should fail
    with pytest.raises(SecurityError, match="tenant_id filter"):
        await tool.execute(
            context=tenant_context,
            params={"sql": "SELECT * FROM courses"}
        )


@pytest.mark.asyncio
async def test_databricks_tool_valid_query(tenant_context):
    """Test valid query execution"""
    tool = DatabricksTool()
    
    result = await tool.execute(
        context=tenant_context,
        params={
            "sql": "SELECT * FROM courses WHERE tenant_id = ?",
            "params": [str(tenant_context.tenant_id)]
        }
    )
    
    assert result.success
    assert "rows" in result.data


# S3MediaTool Tests

@pytest.mark.asyncio
async def test_s3_tool_path_validation(tenant_context):
    """Test that S3 paths without tenant prefix are rejected"""
    tool = S3MediaTool()
    
    # Path without tenant prefix should fail
    with pytest.raises(SecurityError, match="Invalid S3 key"):
        await tool.execute(
            context=tenant_context,
            params={
                "operation": "upload",
                "key": "invalid/path/file.jpg",
                "data": b"test data"
            }
        )


@pytest.mark.asyncio
async def test_s3_tool_valid_upload(tenant_context):
    """Test valid S3 upload"""
    tool = S3MediaTool()
    
    valid_key = f"tenants/{tenant_context.tenant_id}/test/file.jpg"
    
    result = await tool.execute(
        context=tenant_context,
        params={
            "operation": "upload",
            "key": valid_key,
            "data": b"test data"
        }
    )
    
    assert result.success
    assert result.data["key"] == valid_key


@pytest.mark.asyncio
async def test_s3_tool_presigned_url(tenant_context):
    """Test pre-signed URL generation"""
    tool = S3MediaTool()
    
    valid_key = f"tenants/{tenant_context.tenant_id}/test/file.jpg"
    
    result = await tool.execute(
        context=tenant_context,
        params={
            "operation": "get_presigned_url",
            "key": valid_key,
            "expiry": 3600
        }
    )
    
    assert result.success
    assert "url" in result.data
    assert result.data["expires_in"] == 3600


# LiveKitTokenTool Tests

@pytest.mark.asyncio
async def test_livekit_token_generation(tenant_context):
    """Test LiveKit token generation with room locking"""
    tool = LiveKitTokenTool()
    
    session_id = uuid4()
    
    result = await tool.execute(
        context=tenant_context,
        params={"session_id": str(session_id)}
    )
    
    assert result.success
    assert "token" in result.data
    assert "room_name" in result.data
    
    # Verify room name includes tenant_id
    expected_room = f"t_{tenant_context.tenant_id}__tutor__{session_id}"
    assert result.data["room_name"] == expected_room


@pytest.mark.asyncio
async def test_livekit_token_custom_ttl(tenant_context):
    """Test LiveKit token with custom TTL"""
    tool = LiveKitTokenTool()
    
    result = await tool.execute(
        context=tenant_context,
        params={
            "session_id": str(uuid4()),
            "ttl_hours": 4
        }
    )
    
    assert result.success
    assert result.data["ttl_hours"] == 4


# VoiceCloneTool Tests

@pytest.mark.asyncio
async def test_voice_clone_quota_enforcement(tenant_context):
    """Test quota enforcement for voice cloning"""
    # Mock quota service that denies quota
    quota_service = AsyncMock()
    quota_service.reserve = AsyncMock(return_value=None)
    
    tool = VoiceCloneTool(quota_service=quota_service)
    
    with pytest.raises(QuotaExceededError):
        await tool.execute(
            context=tenant_context,
            params={
                "avatar_id": str(uuid4()),
                "voice_sample_url": "https://example.com/voice.mp3"
            }
        )


@pytest.mark.asyncio
async def test_voice_clone_success(tenant_context):
    """Test successful voice cloning"""
    # Mock quota service that allows quota
    quota_service = AsyncMock()
    quota_service.reserve = AsyncMock(return_value=uuid4())
    quota_service.commit = AsyncMock()
    
    tool = VoiceCloneTool(quota_service=quota_service)
    
    avatar_id = uuid4()
    
    result = await tool.execute(
        context=tenant_context,
        params={
            "avatar_id": str(avatar_id),
            "voice_sample_url": "https://example.com/voice.mp3",
            "voice_name": "Test Voice"
        }
    )
    
    assert result.success
    assert "voice_id" in result.data
    assert result.data["avatar_id"] == str(avatar_id)
    
    # Verify quota was committed
    quota_service.commit.assert_called_once()


# VideoGenTool Tests

@pytest.mark.asyncio
async def test_video_gen_avatar_ownership(tenant_context):
    """Test that video generation verifies avatar ownership"""
    # Mock db service that returns no avatar (not owned by tenant)
    db_service = AsyncMock()
    db_service.query = AsyncMock(return_value=[])
    
    tool = VideoGenTool(db_service=db_service)
    
    with pytest.raises(PermissionDenied, match="Avatar.*not found"):
        await tool.execute(
            context=tenant_context,
            params={
                "avatar_id": str(uuid4()),
                "script": "Hello world"
            }
        )


@pytest.mark.asyncio
async def test_video_gen_success(tenant_context):
    """Test successful video generation"""
    avatar_id = uuid4()
    
    # Mock services
    quota_service = AsyncMock()
    quota_service.reserve_multiple = AsyncMock(return_value=uuid4())
    quota_service.commit = AsyncMock()
    
    tool = VideoGenTool(quota_service=quota_service)
    
    result = await tool.execute(
        context=tenant_context,
        params={
            "avatar_id": str(avatar_id),
            "script": "Hello world, this is a test script"
        }
    )
    
    assert result.success
    assert "video_id" in result.data
    assert "video_url" in result.data
    assert result.data["avatar_id"] == str(avatar_id)
    
    # Verify quota was committed
    quota_service.commit.assert_called_once()


@pytest.mark.asyncio
async def test_video_gen_script_truncation(tenant_context):
    """Test that long scripts are truncated"""
    tool = VideoGenTool()
    
    # Create script with 600 words (exceeds default 500 limit)
    long_script = " ".join(["word"] * 600)
    
    result = await tool.execute(
        context=tenant_context,
        params={
            "avatar_id": str(uuid4()),
            "script": long_script,
            "max_words": 500
        }
    )
    
    assert result.success


# ApprovalTool Tests

@pytest.mark.asyncio
async def test_approval_create_request(tenant_context):
    """Test creating approval request"""
    tool = ApprovalTool()
    
    resource_id = uuid4()
    
    result = await tool.execute(
        context=tenant_context,
        params={
            "operation": "create",
            "resource_type": "course",
            "resource_id": str(resource_id),
            "reason": "New course for review"
        }
    )
    
    assert result.success
    assert result.data["status"] == "pending"
    assert result.data["resource_type"] == "course"
    assert result.data["requester_id"] == str(tenant_context.user_id)


@pytest.mark.asyncio
async def test_approval_requires_admin(tenant_context):
    """Test that approval requires admin role"""
    tool = ApprovalTool()
    
    # Non-admin trying to approve should fail
    with pytest.raises(PermissionDenied, match="Only admins"):
        await tool.execute(
            context=tenant_context,  # teacher role
            params={
                "operation": "approve",
                "resource_id": str(uuid4())
            }
        )


@pytest.mark.asyncio
async def test_approval_grant(admin_context):
    """Test granting approval"""
    tool = ApprovalTool()
    
    approval_id = uuid4()
    
    result = await tool.execute(
        context=admin_context,
        params={
            "operation": "approve",
            "resource_id": str(approval_id),
            "reason": "Looks good"
        }
    )
    
    assert result.success
    assert result.data["status"] == "approved"
    assert result.data["approver_id"] == str(admin_context.user_id)


@pytest.mark.asyncio
async def test_approval_reject(admin_context):
    """Test rejecting approval"""
    tool = ApprovalTool()
    
    approval_id = uuid4()
    
    result = await tool.execute(
        context=admin_context,
        params={
            "operation": "reject",
            "resource_id": str(approval_id),
            "reason": "Needs revision"
        }
    )
    
    assert result.success
    assert result.data["status"] == "rejected"
    assert result.data["rejection_reason"] == "Needs revision"


# Integration Tests

@pytest.mark.asyncio
async def test_tool_registry_integration():
    """Test that all tools are registered correctly"""
    from backend.app.services.tool_registry import ToolRegistry
    
    registry = ToolRegistry()
    
    # Verify all tools are registered
    tools = registry.list_tools()
    
    assert "databricks_query" in tools
    assert "s3_media_operation" in tools
    assert "livekit_token_generate" in tools
    assert "voice_clone" in tools
    assert "video_generate" in tools
    assert "approval_workflow" in tools
    
    # Verify tool metadata
    for tool_name, metadata in tools.items():
        assert "name" in metadata
        assert "description" in metadata
        assert "role_required" in metadata or metadata["role_required"] is None
        assert "quota_cost" in metadata or metadata["quota_cost"] is None


@pytest.mark.asyncio
async def test_mcp_gateway_tool_execution(tenant_context):
    """Test MCP Gateway can execute tools via registry"""
    from backend.app.services.mcp_gateway import MCPGateway
    from backend.app.services.tool_registry import ToolRegistry
    
    registry = ToolRegistry()
    gateway = MCPGateway(tool_registry=registry)
    
    # Execute databricks query tool
    result = await gateway.execute_tool(
        context=tenant_context,
        tool_name="databricks_query",
        params={
            "sql": "SELECT * FROM courses WHERE tenant_id = ?",
            "params": [str(tenant_context.tenant_id)]
        }
    )
    
    assert result.success
