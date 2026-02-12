"""
LiveKitTokenTool - Room-Locked Token Generation

This tool generates LiveKit access tokens with room-level isolation,
ensuring tenants can only access their own tutoring sessions.
"""
import logging
from typing import Any, Dict, Optional
from uuid import UUID
from datetime import timedelta

try:
    from livekit import AccessToken, VideoGrants
    LIVEKIT_AVAILABLE = True
except ImportError:
    LIVEKIT_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("LiveKit SDK not installed. Install with: pip install livekit")

from ...schemas.mcp import TenantContext, ToolResult
from ...core.exceptions import ToolExecutionError

logger = logging.getLogger(__name__)


class LiveKitTokenTool:
    """
    LiveKit Token Tool - Room-locked token generation
    
    Features:
    - Tenant-scoped room names
    - Room-locked tokens
    - Configurable grants
    - TTL management
    - Audit logging
    
    Security:
    - Room names include tenant_id
    - Tokens locked to specific room
    - No cross-tenant room access
    - Short TTL (2 hours default)
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        livekit_url: Optional[str] = None,
        audit_service=None
    ):
        """
        Initialize LiveKit Token Tool
        
        Args:
            api_key: LiveKit API key
            api_secret: LiveKit API secret
            livekit_url: LiveKit server URL
            audit_service: Audit service for logging
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.livekit_url = livekit_url or "wss://livekit.example.com"
        self.audit_service = audit_service
        
        # Tool metadata
        self.name = "livekit_token_generate"
        self.description = "Generate room-locked LiveKit access tokens"
        self.role_required = None  # Available to all authenticated users
        self.quota_cost = None  # No quota cost for token generation
        
        if not LIVEKIT_AVAILABLE:
            logger.warning(
                "LiveKit SDK not available. Token generation will use mock mode."
            )
    
    async def execute(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> ToolResult:
        """
        Generate LiveKit token with room locking
        
        Args:
            context: Tenant context
            params: Token parameters
                - session_id: Tutoring session ID (required)
                - identity: User identity (optional, defaults to user_id)
                - name: Display name (optional)
                - ttl_hours: Token TTL in hours (optional, default: 2)
                - can_publish: Allow publishing (optional, default: True)
                - can_subscribe: Allow subscribing (optional, default: True)
                - can_publish_data: Allow data publishing (optional, default: True)
                
        Returns:
            ToolResult with token and room information
            
        Raises:
            ToolExecutionError: If token generation fails
        """
        session_id = params.get("session_id")
        
        if not session_id:
            return ToolResult(
                success=False,
                error="Missing required parameter: session_id"
            )
        
        try:
            # Generate token
            result = await self.generate_token(context, params)
            
            # Audit log
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="livekit_token_generated",
                    resource_type="tutoring_session",
                    resource_id=str(session_id),
                    success=True,
                    metadata={"room_name": result["room_name"]}
                )
            
            return ToolResult(success=True, data=result)
            
        except Exception as e:
            logger.error(
                f"Token generation error: tenant_id={context.tenant_id}, "
                f"session_id={session_id}, error={e}",
                exc_info=True
            )
            
            # Audit log error
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="livekit_token_generation_failed",
                    resource_type="tutoring_session",
                    resource_id=str(session_id),
                    success=False,
                    error_message=str(e)
                )
            
            raise ToolExecutionError(f"Token generation failed: {str(e)}") from e
    
    async def generate_token(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate LiveKit token with room locking
        
        Args:
            context: Tenant context
            params: Token parameters
            
        Returns:
            Dictionary with token and room information
        """
        session_id = params["session_id"]
        identity = params.get("identity", str(context.user_id))
        name = params.get("name", f"User {context.user_id}")
        ttl_hours = params.get("ttl_hours", 2)
        can_publish = params.get("can_publish", True)
        can_subscribe = params.get("can_subscribe", True)
        can_publish_data = params.get("can_publish_data", True)
        
        # Step 1: Create tenant-scoped room name
        # Format: t_{tenant_id}__tutor__{session_id}
        room_name = f"t_{context.tenant_id}__tutor__{session_id}"
        
        # Step 2: Generate token with grants
        if LIVEKIT_AVAILABLE and self.api_key and self.api_secret:
            token = AccessToken(self.api_key, self.api_secret)
            
            # Set identity (unique per user)
            token.with_identity(f"tenant_{context.tenant_id}_user_{context.user_id}")
            
            # Set display name
            token.with_name(name)
            
            # Set video grants (room-locked)
            token.with_grants(VideoGrants(
                room_join=True,
                room=room_name,  # Locked to this room only
                can_publish=can_publish,
                can_subscribe=can_subscribe,
                can_publish_data=can_publish_data
            ))
            
            # Set TTL
            token.with_ttl(timedelta(hours=ttl_hours))
            
            # Generate JWT
            jwt_token = token.to_jwt()
        else:
            # Mock token for testing
            logger.warning("Using mock LiveKit token")
            jwt_token = f"mock_token_{context.tenant_id}_{session_id}"
        
        logger.info(
            f"LiveKit token generated: tenant_id={context.tenant_id}, "
            f"session_id={session_id}, room={room_name}"
        )
        
        return {
            "token": jwt_token,
            "room_name": room_name,
            "livekit_url": self.livekit_url,
            "identity": identity,
            "ttl_hours": ttl_hours
        }
