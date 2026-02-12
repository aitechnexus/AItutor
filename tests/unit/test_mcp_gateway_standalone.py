"""
Standalone unit tests for MCP Gateway service (bypasses conftest mocking)

Tests cover:
- JWT authentication and tenant context extraction
- Request routing with error handling
- Tool execution with quota enforcement
- Fail-closed behavior on errors
"""
import pytest
import sys
import os

# Add project root to path BEFORE any imports
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from unittest.mock import Mock, AsyncMock
from uuid import uuid4
from fastapi import Request
import jwt
from datetime import datetime, timedelta

from backend.app.services.mcp_gateway import MCPGateway
from backend.app.schemas.mcp import TenantContext, ToolResult
from backend.app.core.exceptions import (
    AuthenticationError,
    TenantGuardError,
    QuotaExceededError,
    PermissionDenied,
    ToolNotFoundError,
)
from backend.app.core.security import JWT_SECRET_KEY, JWT_ALGORITHM


@pytest.fixture
def mock_request():
    """Create a mock FastAPI Request"""
    request = Mock(spec=Request)
    request.client = Mock()
    request.client.host = "127.0.0.1"
    request.headers = {}
    return request


@pytest.fixture
def valid_jwt_token():
    """Create a valid JWT token for testing"""
    tenant_id = uuid4()
    user_id = uuid4()
    
    payload = {
        "tenant_id": str(tenant_id),
        "user_id": str(user_id),
        "role": "student",
        "exp": datetime.utcnow() + timedelta(hours=1)
    }
    
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return token, tenant_id, user_id


@pytest.fixture
def mcp_gateway():
    """Create MCPGateway instance with mocked dependencies"""
    tenant_guard = AsyncMock()
    tool_registry = AsyncMock()
    audit_service = AsyncMock()
    
    gateway = MCPGateway(
        tenant_guard=tenant_guard,
        tool_registry=tool_registry,
        audit_service=audit_service
    )
    
    return gateway


class TestAuthenticate:
    """Tests for authenticate() method"""
    
    @pytest.mark.asyncio
    async def test_authenticate_with_valid_token(self, mcp_gateway, mock_request, valid_jwt_token):
        """Test successful authentication with valid JWT token"""
        token, tenant_id, user_id = valid_jwt_token
        mock_request.headers = {"Authorization": f"Bearer {token}"}
        
        context = await mcp_gateway.authenticate(mock_request)
        
        assert isinstance(context, TenantContext)
        assert context.tenant_id == tenant_id
        assert context.user_id == user_id
        assert context.role == "student"
        assert context.session_tags["TenantId"] == str(tenant_id)
        assert context.ip_address == "127.0.0.1"
    
    @pytest.mark.asyncio
    async def test_authenticate_missing_authorization_header(self, mcp_gateway, mock_request):
        """Test authentication fails when Authorization header is missing"""
        mock_request.headers = {}
        
        with pytest.raises(AuthenticationError, match="Missing Authorization header"):
            await mcp_gateway.authenticate(mock_request)
    
    @pytest.mark.asyncio
    async def test_authenticate_invalid_header_format(self, mcp_gateway, mock_request):
        """Test authentication fails with invalid header format"""
        mock_request.headers = {"Authorization": "InvalidFormat token123"}
        
        with pytest.raises(AuthenticationError, match="Invalid Authorization header format"):
            await mcp_gateway.authenticate(mock_request)


class TestRouteRequest:
    """Tests for route_request() method"""
    
    @pytest.mark.asyncio
    async def test_route_request_success(self, mcp_gateway):
        """Test successful request routing"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Mock tool execution
        mock_tool = AsyncMock()
        mock_tool.execute = AsyncMock(return_value=ToolResult(
            success=True,
            data={"result": "success"}
        ))
        mock_tool.role_required = ["student", "teacher"]  # Add role_required
        mcp_gateway.tool_registry.get = AsyncMock(return_value=mock_tool)
        
        response = await mcp_gateway.route_request(
            context=context,
            tool_name="test_tool",
            params={"param1": "value1"}
        )
        
        assert response.status == "success"
        assert response.result == {"result": "success"}
        assert response.request_id is not None
        assert response.execution_time_ms is not None
    
    @pytest.mark.asyncio
    async def test_route_request_quota_exceeded(self, mcp_gateway):
        """Test request routing handles quota exceeded error"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Mock quota exceeded error
        mcp_gateway.execute_tool = AsyncMock(
            side_effect=QuotaExceededError("credits", 10, 5)
        )
        
        response = await mcp_gateway.route_request(
            context=context,
            tool_name="test_tool",
            params={}
        )
        
        assert response.status == "error"
        assert response.error.code == "QUOTA_EXCEEDED"
        assert "Insufficient credits" in response.error.message
        assert response.error.retry_allowed is False


class TestExecuteTool:
    """Tests for execute_tool() method"""
    
    @pytest.mark.asyncio
    async def test_execute_tool_success(self, mcp_gateway):
        """Test successful tool execution"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Mock tool
        mock_tool = AsyncMock()
        mock_tool.execute = AsyncMock(return_value=ToolResult(
            success=True,
            data={"output": "test result"}
        ))
        mock_tool.role_required = ["student", "teacher"]
        
        mcp_gateway.tool_registry.get = AsyncMock(return_value=mock_tool)
        
        result = await mcp_gateway.execute_tool(
            context=context,
            tool_name="test_tool",
            params={"input": "test"}
        )
        
        assert result.success is True
        assert result.data == {"output": "test result"}
        
        # Verify Tenant Guard was called
        mcp_gateway.tenant_guard.validate.assert_called_once_with(
            context, "test_tool", {"input": "test"}
        )
        
        # Verify audit log was called
        mcp_gateway.audit_service.log.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_tool_role_check(self, mcp_gateway):
        """Test tool execution enforces role-based access"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Mock tool that requires admin role
        mock_tool = AsyncMock()
        mock_tool.role_required = ["admin"]
        
        mcp_gateway.tool_registry.get = AsyncMock(return_value=mock_tool)
        
        with pytest.raises(PermissionDenied, match="Role 'student' not authorized"):
            await mcp_gateway.execute_tool(
                context=context,
                tool_name="admin_tool",
                params={}
            )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
