"""
MCP Gateway Service - Central orchestration point for all MCP tool executions

This service implements the MCP-first architecture where all AI operations
flow through a centralized control plane with tenant isolation, quota enforcement,
and comprehensive audit logging.
"""
import time
import logging
from typing import Optional, Dict, Any
from uuid import UUID, uuid4
from fastapi import Request
import jwt

from ..schemas.mcp import TenantContext, ToolRequest, ToolResponse, ErrorInfo, ToolResult
from ..core.exceptions import (
    MCPError,
    TenantGuardError,
    QuotaExceededError,
    PermissionDenied,
    ToolExecutionError,
    ToolNotFoundError,
    AuthenticationError
)

logger = logging.getLogger(__name__)


class MCPGateway:
    """
    MCP Gateway - Central control plane for all MCP tool executions
    
    Responsibilities:
    - Authenticate requests (JWT validation)
    - Extract tenant context
    - Route to Tenant Guard for validation
    - Execute tools with quota enforcement
    - Audit log all operations
    - Handle errors with fail-closed behavior
    """
    
    def __init__(self, tenant_guard=None, tool_registry=None, audit_service=None):
        """
        Initialize MCP Gateway
        
        Args:
            tenant_guard: TenantGuard service for validation (injected for testing)
            tool_registry: ToolRegistry for tool lookup (injected for testing)
            audit_service: AuditService for logging (injected for testing)
        """
        self.tenant_guard = tenant_guard
        self.tool_registry = tool_registry
        self.audit_service = audit_service
        
        # Initialize tool registry if not provided
        if not self.tool_registry:
            from .tool_registry import ToolRegistry
            self.tool_registry = ToolRegistry(
                audit_service=audit_service
            )
    
    async def authenticate(self, request: Request) -> TenantContext:
        """
        Extract and validate tenant context from JWT token
        
        Args:
            request: FastAPI Request object
            
        Returns:
            TenantContext with tenant_id, user_id, role, session_tags
            
        Raises:
            AuthenticationError: If token is missing, invalid, or expired
        """
        # Extract Authorization header
        auth_header = request.headers.get("Authorization", "")
        
        if not auth_header:
            raise AuthenticationError("Missing Authorization header")
        
        if not auth_header.startswith("Bearer "):
            raise AuthenticationError("Invalid Authorization header format. Expected 'Bearer <token>'")
        
        # Extract token
        token = auth_header.replace("Bearer ", "")
        
        try:
            # Parse JWT and extract tenant context
            context = TenantContext.from_jwt(token)
            
            # Add request metadata
            context.ip_address = request.client.host if request.client else None
            context.user_agent = request.headers.get("user-agent")
            
            logger.info(
                f"Authenticated request for tenant_id={context.tenant_id}, "
                f"user_id={context.user_id}, role={context.role}"
            )
            
            return context
            
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Token has expired")
        except jwt.InvalidTokenError as e:
            raise AuthenticationError(f"Invalid token: {str(e)}")
        except Exception as e:
            logger.error(f"Authentication error: {e}", exc_info=True)
            raise AuthenticationError("Authentication failed")
    
    async def route_request(
        self,
        context: TenantContext,
        tool_name: str,
        params: Dict[str, Any]
    ) -> ToolResponse:
        """
        Route request through Tenant Guard to tool execution
        
        This is the main entry point for tool execution. It orchestrates:
        1. Tenant Guard validation
        2. Tool lookup
        3. Quota reservation
        4. Tool execution
        5. Quota commit/release
        6. Audit logging
        
        Args:
            context: Tenant context from authenticate()
            tool_name: Name of the tool to execute
            params: Tool parameters
            
        Returns:
            ToolResponse with status, result, or error
        """
        request_id = uuid4()
        start_time = time.time()
        
        logger.info(
            f"Routing request: request_id={request_id}, tool={tool_name}, "
            f"tenant_id={context.tenant_id}, user_id={context.user_id}"
        )
        
        try:
            # Validate tenant context
            if not context.tenant_id:
                raise ValueError("Missing tenant_id in context")
            
            # Execute tool with full error handling
            result = await self.execute_tool(context, tool_name, params)
            
            # Calculate execution time
            execution_time_ms = int((time.time() - start_time) * 1000)
            
            # Return success response
            return ToolResponse(
                status="success",
                request_id=request_id,
                result=result.data,
                execution_time_ms=execution_time_ms
            )
            
        except QuotaExceededError as e:
            # User-facing error for quota exceeded
            execution_time_ms = int((time.time() - start_time) * 1000)
            
            logger.warning(
                f"Quota exceeded: request_id={request_id}, tenant_id={context.tenant_id}, "
                f"resource={e.resource_type}, required={e.required}, available={e.available}"
            )
            
            # Audit log quota exceeded
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="quota_exceeded",
                    resource_type="tool",
                    resource_id=tool_name,
                    success=False,
                    error_message=str(e),
                    metadata={
                        "request_id": str(request_id),
                        "resource_type": e.resource_type,
                        "required": e.required,
                        "available": e.available
                    }
                )
            
            return ToolResponse(
                status="error",
                request_id=request_id,
                error=ErrorInfo(
                    code="QUOTA_EXCEEDED",
                    message=f"Insufficient {e.resource_type}. Please upgrade your plan.",
                    retry_allowed=False
                ),
                execution_time_ms=execution_time_ms
            )
            
        except TenantGuardError as e:
            # Security violation - fail closed
            execution_time_ms = int((time.time() - start_time) * 1000)
            
            logger.error(
                f"Tenant Guard blocked request: request_id={request_id}, "
                f"tenant_id={context.tenant_id}, error={str(e)}"
            )
            
            # Audit log security violation
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="tenant_guard_blocked",
                    resource_type="tool",
                    resource_id=tool_name,
                    success=False,
                    error_message=str(e),
                    metadata={"request_id": str(request_id)}
                )
            
            return ToolResponse(
                status="error",
                request_id=request_id,
                error=ErrorInfo(
                    code="ACCESS_DENIED",
                    message="Access denied",
                    retry_allowed=False
                ),
                execution_time_ms=execution_time_ms
            )
            
        except PermissionDenied as e:
            # User lacks permission
            execution_time_ms = int((time.time() - start_time) * 1000)
            
            logger.warning(
                f"Permission denied: request_id={request_id}, tenant_id={context.tenant_id}, "
                f"user_id={context.user_id}, role={context.role}, tool={tool_name}"
            )
            
            # Audit log permission denied
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="permission_denied",
                    resource_type="tool",
                    resource_id=tool_name,
                    success=False,
                    error_message=str(e),
                    metadata={"request_id": str(request_id)}
                )
            
            return ToolResponse(
                status="error",
                request_id=request_id,
                error=ErrorInfo(
                    code="PERMISSION_DENIED",
                    message="You don't have permission to use this tool",
                    retry_allowed=False
                ),
                execution_time_ms=execution_time_ms
            )
            
        except ToolNotFoundError as e:
            # Tool not found
            execution_time_ms = int((time.time() - start_time) * 1000)
            
            logger.error(
                f"Tool not found: request_id={request_id}, tool={tool_name}"
            )
            
            return ToolResponse(
                status="error",
                request_id=request_id,
                error=ErrorInfo(
                    code="TOOL_NOT_FOUND",
                    message=f"Unknown tool: {tool_name}",
                    retry_allowed=False
                ),
                execution_time_ms=execution_time_ms
            )
            
        except Exception as e:
            # Unexpected error - fail closed
            execution_time_ms = int((time.time() - start_time) * 1000)
            
            logger.error(
                f"Tool execution error: request_id={request_id}, tool={tool_name}, "
                f"error={str(e)}",
                exc_info=True
            )
            
            # Audit log error
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="tool_execution_error",
                    resource_type="tool",
                    resource_id=tool_name,
                    success=False,
                    error_message=str(e),
                    metadata={"request_id": str(request_id)}
                )
            
            return ToolResponse(
                status="error",
                request_id=request_id,
                error=ErrorInfo(
                    code="INTERNAL_ERROR",
                    message="An error occurred. Please try again.",
                    retry_allowed=True
                ),
                execution_time_ms=execution_time_ms
            )
    
    async def execute_tool(
        self,
        context: TenantContext,
        tool_name: str,
        params: Dict[str, Any]
    ) -> ToolResult:
        """
        Execute tool with quota enforcement and audit logging
        
        This method implements the core tool execution flow:
        1. Validate with Tenant Guard
        2. Get tool from registry
        3. Reserve quota if needed
        4. Execute tool
        5. Commit or release quota
        6. Audit log
        
        Args:
            context: Tenant context
            tool_name: Name of the tool to execute
            params: Tool parameters
            
        Returns:
            ToolResult with success status and data
            
        Raises:
            TenantGuardError: If validation fails
            QuotaExceededError: If quota is insufficient
            PermissionDenied: If user lacks permission
            ToolNotFoundError: If tool doesn't exist
            ToolExecutionError: If tool execution fails
        """
        reservation_id = None
        
        try:
            # Step 1: Tenant Guard validation
            if self.tenant_guard:
                await self.tenant_guard.validate(context, tool_name, params)
            
            # Step 2: Get tool from registry
            if not self.tool_registry:
                raise ToolNotFoundError(f"Tool registry not initialized")
            
            tool = await self.tool_registry.get(tool_name)
            if not tool:
                raise ToolNotFoundError(f"Unknown tool: {tool_name}")
            
            # Step 3: Check role-based access
            if hasattr(tool, 'role_required') and tool.role_required:
                if context.role not in tool.role_required:
                    raise PermissionDenied(
                        f"Role '{context.role}' not authorized for tool '{tool_name}'. "
                        f"Required roles: {tool.role_required}"
                    )
            
            # Step 4: Reserve quota if tool has cost
            if hasattr(tool, 'quota_cost') and tool.quota_cost:
                # For now, we'll skip quota reservation as QuotaService is not yet implemented
                # This will be implemented in task 1.5
                pass
            
            # Step 5: Execute tool
            result = await tool.execute(context, params)
            
            # Step 6: Commit quota reservation
            if reservation_id:
                # Will be implemented with QuotaService
                pass
            
            # Step 7: Audit log success
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="tool_executed",
                    resource_type="tool",
                    resource_id=tool_name,
                    success=True,
                    metadata={
                        "params": params,
                        "result": result.data if result.success else None
                    }
                )
            
            return result
            
        except (TenantGuardError, QuotaExceededError, PermissionDenied, ToolNotFoundError):
            # Re-raise known exceptions
            raise
            
        except Exception as e:
            # Release quota reservation on failure
            if reservation_id:
                # Will be implemented with QuotaService
                pass
            
            # Wrap unexpected errors
            raise ToolExecutionError(f"Tool execution failed: {str(e)}") from e
