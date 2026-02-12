"""
Pydantic schemas for MCP (Model Context Protocol) operations
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime
import jwt
import os


class TenantContext(BaseModel):
    """Tenant context extracted from JWT token"""
    tenant_id: UUID
    user_id: UUID
    session_id: Optional[UUID] = None
    role: str  # student, teacher, admin, superadmin
    session_tags: Dict[str, str] = Field(default_factory=dict)
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    
    @classmethod
    def from_jwt(cls, token: str) -> "TenantContext":
        """Extract tenant context from JWT token"""
        from ..core.security import JWT_SECRET_KEY, JWT_ALGORITHM
        
        try:
            payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
            
            # Extract required fields
            tenant_id = UUID(payload["tenant_id"])
            user_id = UUID(payload["user_id"])
            role = payload.get("role", "student")
            
            # Build session tags for ABAC
            session_tags = {
                "TenantId": str(tenant_id),
                "UserId": str(user_id),
                "Role": role
            }
            
            # Extract optional session_id if present
            session_id = None
            if "session_id" in payload:
                session_id = UUID(payload["session_id"])
            
            return cls(
                tenant_id=tenant_id,
                user_id=user_id,
                session_id=session_id,
                role=role,
                session_tags=session_tags
            )
        except jwt.ExpiredSignatureError:
            raise jwt.InvalidTokenError("Token has expired")
        except jwt.InvalidTokenError as e:
            raise jwt.InvalidTokenError(f"Invalid token: {str(e)}")
        except KeyError as e:
            raise jwt.InvalidTokenError(f"Missing required field in token: {str(e)}")
        except ValueError as e:
            raise jwt.InvalidTokenError(f"Invalid UUID in token: {str(e)}")


class ToolRequest(BaseModel):
    """Request to execute an MCP tool"""
    tool_name: str
    params: Dict[str, Any]
    session_id: Optional[UUID] = None


class ErrorInfo(BaseModel):
    """Error information for tool responses"""
    code: str
    message: str
    retry_allowed: bool = False


class ToolResponse(BaseModel):
    """Response from MCP tool execution"""
    status: str  # success, error
    request_id: UUID
    result: Optional[Dict[str, Any]] = None
    error: Optional[ErrorInfo] = None
    execution_time_ms: Optional[int] = None


class ToolResult(BaseModel):
    """Internal result from tool execution"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None  # Alias for error_message
    error_message: Optional[str] = None
    
    def __init__(self, **data):
        # Support both 'error' and 'error_message' parameters
        if 'error' in data and 'error_message' not in data:
            data['error_message'] = data['error']
        super().__init__(**data)
