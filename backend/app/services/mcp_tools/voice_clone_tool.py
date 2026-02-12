"""
VoiceCloneTool - Tenant-Scoped Voice Cloning

This tool provides voice cloning capabilities with tenant isolation,
ensuring voice samples and cloned voices are scoped to the tenant.
"""
import logging
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from ...schemas.mcp import TenantContext, ToolResult
from ...core.exceptions import ToolExecutionError, QuotaExceededError
from ..external.cartesia_client import CartesiaClient

logger = logging.getLogger(__name__)


class VoiceCloneTool:
    """
    Voice Clone Tool - Tenant-scoped voice cloning
    
    Features:
    - Voice sample upload
    - Voice cloning via Cartesia API
    - Tenant isolation
    - Quota enforcement
    - Audit logging
    
    Security:
    - Voice samples stored with tenant prefix
    - Cloned voices scoped to tenant
    - No cross-tenant voice access
    - Quota limits enforced
    """
    
    def __init__(
        self,
        cartesia_api_key: Optional[str] = None,
        s3_tool=None,
        quota_service=None,
        audit_service=None
    ):
        """
        Initialize Voice Clone Tool
        
        Args:
            cartesia_api_key: Cartesia API key
            s3_tool: S3MediaTool for voice sample storage
            quota_service: Quota service for enforcement
            audit_service: Audit service for logging
        """
        self.cartesia_api_key = cartesia_api_key
        self.s3_tool = s3_tool
        self.quota_service = quota_service
        self.audit_service = audit_service
        
        # Tool metadata
        self.name = "voice_clone"
        self.description = "Clone voice from audio samples"
        self.role_required = ["teacher", "admin"]  # Teachers and admins only
        self.quota_cost = {"credits": 10}  # 10 credits per voice clone
    
    async def execute(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> ToolResult:
        """
        Clone voice from audio samples
        
        Args:
            context: Tenant context
            params: Voice cloning parameters
                - avatar_id: Avatar ID (required)
                - voice_sample_url: URL to voice sample (required)
                - voice_name: Name for cloned voice (optional)
                - language: Voice language (optional, default: en-US)
                
        Returns:
            ToolResult with cloned voice information
            
        Raises:
            QuotaExceededError: If quota is insufficient
            ToolExecutionError: If cloning fails
        """
        avatar_id = params.get("avatar_id")
        voice_sample_url = params.get("voice_sample_url")
        
        if not avatar_id or not voice_sample_url:
            return ToolResult(
                success=False,
                error="Missing required parameters: avatar_id, voice_sample_url"
            )
        
        reservation_id = None
        
        try:
            # Step 1: Reserve quota (10 credits)
            if self.quota_service:
                reservation_id = await self.quota_service.reserve(
                    tenant_id=context.tenant_id,
                    resource_type="credits",
                    amount=10
                )
                
                if not reservation_id:
                    raise QuotaExceededError(
                        resource_type="credits",
                        required=10,
                        available=0
                    )
            
            # Step 2: Clone voice
            result = await self.clone_voice(context, params)
            
            # Step 3: Commit quota reservation
            if reservation_id and self.quota_service:
                await self.quota_service.commit(reservation_id)
            
            # Step 4: Audit log
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="voice_cloned",
                    resource_type="avatar",
                    resource_id=str(avatar_id),
                    success=True,
                    metadata={"voice_id": result["voice_id"]}
                )
            
            return ToolResult(success=True, data=result)
            
        except QuotaExceededError:
            # Release reservation on quota error
            if reservation_id and self.quota_service:
                await self.quota_service.release(reservation_id)
            raise
            
        except Exception as e:
            # Release reservation on error
            if reservation_id and self.quota_service:
                await self.quota_service.release(reservation_id)
            
            logger.error(
                f"Voice cloning error: tenant_id={context.tenant_id}, "
                f"avatar_id={avatar_id}, error={e}",
                exc_info=True
            )
            
            # Audit log error
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="voice_cloning_failed",
                    resource_type="avatar",
                    resource_id=str(avatar_id),
                    success=False,
                    error_message=str(e)
                )
            
            raise ToolExecutionError(f"Voice cloning failed: {str(e)}") from e
    
    async def clone_voice(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Clone voice using Cartesia API
        
        Args:
            context: Tenant context
            params: Cloning parameters
            
        Returns:
            Dictionary with cloned voice information
        """
        avatar_id = params["avatar_id"]
        voice_sample_url = params["voice_sample_url"]
        voice_name = params.get("voice_name", f"Voice {uuid4()}")
        language = params.get("language", "en-US")
        
        # Extract language code (en-US -> en)
        lang_code = language.split("-")[0]
        
        # Check if Cartesia API key is available
        if not self.cartesia_api_key:
            logger.warning("No Cartesia API key - using mock voice cloning")
            
            voice_id = str(uuid4())
            
            return {
                "voice_id": voice_id,
                "voice_name": voice_name,
                "language": language,
                "avatar_id": str(avatar_id),
                "tenant_id": str(context.tenant_id),
                "status": "ready",
                "mock": True
            }
        
        # Use Cartesia API for real voice cloning
        try:
            async with CartesiaClient(api_key=self.cartesia_api_key) as cartesia:
                # Clone voice from audio sample
                voice = await cartesia.clone_voice(
                    audio_url=voice_sample_url,
                    name=f"{voice_name} (Tenant: {context.tenant_id})",
                    language=lang_code,
                    description=f"Cloned voice for avatar {avatar_id}"
                )
                
                voice_id = voice["voice_id"]
                
                logger.info(
                    f"Voice cloned: tenant_id={context.tenant_id}, "
                    f"avatar_id={avatar_id}, voice_id={voice_id}, "
                    f"language={language}"
                )
                
                return {
id={context.tenant_id}, "
                f"avatar_id={avatar_id}, error={e}",
                exc_info=True
            )
            raise ToolExecutionError(f"Voice cloning failed: {str(e)}") from e                    "voice_id": voice_id,
                    "voice_name": voice_name,
                    "language": language,
                    "avatar_id": str(avatar_id),
                    "tenant_id": str(context.tenant_id),
                    "status": voice.get("status", "ready"),
                    "cartesia_voice_id": voice_id
                }
                
        except Exception as e:
            logger.error(
                f"Cartesia API error: tenant_
