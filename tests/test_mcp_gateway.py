"""
Unit tests for MCP Gateway service

Tests cover:
- JWT authentication and tenant context extraction
- Request routing with error handling
- Tool execution with quota enforcement
- Fail-closed behavior on errors
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from uuid import uuid4, UUID
from fastapi import Request
import jwt
from datetime import datetime, timedelta

# Import directly without going through mocked modules
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import the actual modules (not mocked)
from backend.app.services.mcp_gateway import MCPGateway
from backend.app.schemas.mcp import TenantContext, ToolResult
from backend.app.core.exceptions import (
    AuthenticationError,
    TenantGuardError,
    QuotaExceededError,
    PermissionDenied,
    ToolNotFoundError,
    ToolExecutionError
)
from backend.app.core.security import JWT_SECRET_KEY, JWT_ALGORITHM


# Override conftest mocking for this test module
@pytest.fixture(scope="module", autouse=True)
def unmock_backend_modules():
    """Remove mocking of backend modules for MCP Gateway tests"""
    # Store original modules
    original_modules = {}
    modules_to_unmock = [
        'backend.app.services',
        'backend.app.schemas',
        'backend.app.core',
    ]
    
    for module_name in modules_to_unmock:
        if module_name in sys.modules:
            original_modules[module_name] = sys.modules[module_name]
            del sys.modules[module_name]
    
    yield
    
    # Restore original modules
    for module_name, module in original_modules.items():
        sys.modules[module_name] = module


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
def expired_jwt_token():
    """Create an expired JWT token for testing"""
    payload = {
        "tenant_id": str(uuid4()),
        "user_id": str(uuid4()),
        "role": "student",
        "exp": datetime.utcnow() - timedelta(hours=1)  # Expired
    }
    
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return token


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
    
    @pytest.mark.asyncio
    async def test_authenticate_expired_token(self, mcp_gateway, mock_request, expired_jwt_token):
        """Test authentication fails with expired token"""
        mock_request.headers = {"Authorization": f"Bearer {expired_jwt_token}"}
        
        with pytest.raises(AuthenticationError, match="Token has expired"):
            await mcp_gateway.authenticate(mock_request)
    
    @pytest.mark.asyncio
    async def test_authenticate_invalid_token(self, mcp_gateway, mock_request):
        """Test authentication fails with invalid token"""
        mock_request.headers = {"Authorization": "Bearer invalid.token.here"}
        
        with pytest.raises(AuthenticationError, match="Invalid token"):
            await mcp_gateway.authenticate(mock_request)
    
    @pytest.mark.asyncio
    async def test_authenticate_token_missing_required_fields(self, mcp_gateway, mock_request):
        """Test authentication fails when token is missing required fields"""
        # Create token without tenant_id
        payload = {
            "user_id": str(uuid4()),
            "role": "student",
            "exp": datetime.utcnow() + timedelta(hours=1)
        }
        token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
        mock_request.headers = {"Authorization": f"Bearer {token}"}
        
        with pytest.raises(AuthenticationError, match="Invalid token"):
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
    
    @pytest.mark.asyncio
    async def test_route_request_tenant_guard_blocked(self, mcp_gateway):
        """Test request routing handles Tenant Guard blocking"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Mock Tenant Guard error
        mcp_gateway.execute_tool = AsyncMock(
            side_effect=TenantGuardError("Tenant not active")
        )
        
        response = await mcp_gateway.route_request(
            context=context,
            tool_name="test_tool",
            params={}
        )
        
        assert response.status == "error"
        assert response.error.code == "ACCESS_DENIED"
        assert response.error.message == "Access denied"
        assert response.error.retry_allowed is False
    
    @pytest.mark.asyncio
    async def test_route_request_permission_denied(self, mcp_gateway):
        """Test request routing handles permission denied"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Mock permission denied error
        mcp_gateway.execute_tool = AsyncMock(
            side_effect=PermissionDenied("Role not authorized")
        )
        
        response = await mcp_gateway.route_request(
            context=context,
            tool_name="admin_tool",
            params={}
        )
        
        assert response.status == "error"
        assert response.error.code == "PERMISSION_DENIED"
        assert "don't have permission" in response.error.message
        assert response.error.retry_allowed is False
    
    @pytest.mark.asyncio
    async def test_route_request_tool_not_found(self, mcp_gateway):
        """Test request routing handles tool not found"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Mock tool not found error
        mcp_gateway.execute_tool = AsyncMock(
            side_effect=ToolNotFoundError("Unknown tool: nonexistent_tool")
        )
        
        response = await mcp_gateway.route_request(
            context=context,
            tool_name="nonexistent_tool",
            params={}
        )
        
        assert response.status == "error"
        assert response.error.code == "TOOL_NOT_FOUND"
        assert "Unknown tool" in response.error.message
        assert response.error.retry_allowed is False
    
    @pytest.mark.asyncio
    async def test_route_request_unexpected_error(self, mcp_gateway):
        """Test request routing handles unexpected errors with fail-closed behavior"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Mock unexpected error
        mcp_gateway.execute_tool = AsyncMock(
            side_effect=Exception("Unexpected database error")
        )
        
        response = await mcp_gateway.route_request(
            context=context,
            tool_name="test_tool",
            params={}
        )
        
        assert response.status == "error"
        assert response.error.code == "INTERNAL_ERROR"
        assert response.error.message == "An error occurred. Please try again."
        assert response.error.retry_allowed is True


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
    
    @pytest.mark.asyncio
    async def test_execute_tool_tenant_guard_validation(self, mcp_gateway):
        """Test tool execution calls Tenant Guard for validation"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Mock Tenant Guard to raise error
        mcp_gateway.tenant_guard.validate = AsyncMock(
            side_effect=TenantGuardError("Tenant not active")
        )
        
        with pytest.raises(TenantGuardError, match="Tenant not active"):
            await mcp_gateway.execute_tool(
                context=context,
                tool_name="test_tool",
                params={}
            )
    
    @pytest.mark.asyncio
    async def test_execute_tool_registry_not_initialized(self, mcp_gateway):
        """Test tool execution fails gracefully when registry not initialized"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Set tool_registry to None
        mcp_gateway.tool_registry = None
        
        with pytest.raises(ToolNotFoundError, match="Tool registry not initialized"):
            await mcp_gateway.execute_tool(
                context=context,
                tool_name="test_tool",
                params={}
            )
    
    @pytest.mark.asyncio
    async def test_execute_tool_not_found(self, mcp_gateway):
        """Test tool execution handles tool not found"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Mock tool registry returning None
        mcp_gateway.tool_registry.get = AsyncMock(return_value=None)
        
        with pytest.raises(ToolNotFoundError, match="Unknown tool"):
            await mcp_gateway.execute_tool(
                context=context,
                tool_name="nonexistent_tool",
                params={}
            )
    
    @pytest.mark.asyncio
    async def test_execute_tool_wraps_unexpected_errors(self, mcp_gateway):
        """Test tool execution wraps unexpected errors"""
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="student",
            session_tags={}
        )
        
        # Mock tool that raises unexpected error
        mock_tool = AsyncMock()
        mock_tool.execute = AsyncMock(side_effect=ValueError("Invalid input"))
        
        mcp_gateway.tool_registry.get = AsyncMock(return_value=mock_tool)
        
        with pytest.raises(ToolExecutionError, match="Tool execution failed"):
            await mcp_gateway.execute_tool(
                context=context,
                tool_name="test_tool",
                params={}
            )


class TestTenantContextFromJWT:
    """Tests for TenantContext.from_jwt() class method"""
    
    def test_from_jwt_valid_token(self):
        """Test extracting tenant context from valid JWT"""
        tenant_id = uuid4()
        user_id = uuid4()
        session_id = uuid4()
        
        payload = {
            "tenant_id": str(tenant_id),
            "user_id": str(user_id),
            "session_id": str(session_id),
            "role": "teacher",
            "exp": datetime.utcnow() + timedelta(hours=1)
        }
        
        token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
        context = TenantContext.from_jwt(token)
        
        assert context.tenant_id == tenant_id
        assert context.user_id == user_id
        assert context.session_id == session_id
        assert context.role == "teacher"
        assert context.session_tags["TenantId"] == str(tenant_id)
        assert context.session_tags["UserId"] == str(user_id)
        assert context.session_tags["Role"] == "teacher"
    
    def test_from_jwt_without_session_id(self):
        """Test extracting tenant context from JWT without session_id"""
        tenant_id = uuid4()
        user_id = uuid4()
        
        payload = {
            "tenant_id": str(tenant_id),
            "user_id": str(user_id),
            "role": "student",
            "exp": datetime.utcnow() + timedelta(hours=1)
        }
        
        token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
        context = TenantContext.from_jwt(token)
        
        assert context.tenant_id == tenant_id
        assert context.user_id == user_id
        assert context.session_id is None
        assert context.role == "student"
    
    def test_from_jwt_expired_token(self):
        """Test from_jwt raises error for expired token"""
        payload = {
            "tenant_id": str(uuid4()),
            "user_id": str(uuid4()),
            "role": "student",
            "exp": datetime.utcnow() - timedelta(hours=1)
        }
        
        token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
        
        with pytest.raises(jwt.InvalidTokenError, match="Token has expired"):
            TenantContext.from_jwt(token)
    
    def test_from_jwt_missing_tenant_id(self):
        """Test from_jwt raises error when tenant_id is missing"""
        payload = {
            "user_id": str(uuid4()),
            "role": "student",
            "exp": datetime.utcnow() + timedelta(hours=1)
        }
        
        token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
        
        with pytest.raises(jwt.InvalidTokenError, match="Missing required field"):
            TenantContext.from_jwt(token)
    
    def test_from_jwt_invalid_uuid(self):
        """Test from_jwt raises error for invalid UUID"""
        payload = {
            "tenant_id": "not-a-valid-uuid",
            "user_id": str(uuid4()),
            "role": "student",
            "exp": datetime.utcnow() + timedelta(hours=1)
        }
        
        token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
        
        with pytest.raises(jwt.InvalidTokenError, match="Invalid UUID"):
            TenantContext.from_jwt(token)
