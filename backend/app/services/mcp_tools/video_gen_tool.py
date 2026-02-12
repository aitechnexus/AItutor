"""
VideoGenTool - Tenant-Scoped Avatar Video Generation

This tool generates photorealistic avatar videos with tenant isolation,
quota enforcement, and comprehensive audit logging.
"""
import logging
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from ...schemas.mcp import TenantContext, ToolResult
from ...core.exceptions import (
    ToolExecutionError,
    QuotaExceededError,
    PermissionDenied
)
from ..external.hedra_client import HedraClient

logger = logging.getLogger(__name__)


class VideoGenTool:
    """
    Video Generation Tool - Tenant-scoped avatar video generation
    
    Features:
    - Avatar video generation via Hedra API
    - Tenant isolation
    - Quota enforcement (credits + video minutes)
    - S3 storage with tenant prefix
    - Audit logging
    
    Security:
    - Avatar ownership verification
    - Videos stored with tenant prefix
    - No cross-tenant avatar access
    - Quota limits enforced
    """
    
    def __init__(
        self,
        hedra_api_key: Optional[str] = None,
        s3_tool=None,
        db_service=None,
        quota_service=None,
        audit_service=None
    ):
        """
        Initialize Video Generation Tool
        
        Args:
            hedra_api_key: Hedra API key
            s3_tool: S3MediaTool for video storage
            db_service: Database service for avatar lookup
            quota_service: Quota service for enforcement
            audit_service: Audit service for logging
        """
        self.hedra_api_key = hedra_api_key
        self.s3_tool = s3_tool
        self.db_service = db_service
        self.quota_service = quota_service
        self.audit_service = audit_service
        
        # Tool metadata
        self.name = "video_generate"
        self.description = "Generate photorealistic avatar videos"
        self.role_required = ["teacher", "admin"]  # Teachers and admins only
        self.quota_cost = {"credits": 5, "video_minutes": 1}  # Per video
    
    async def execute(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> ToolResult:
        """
        Generate avatar video with tenant scoping
        
        Args:
            context: Tenant context
            params: Video generation parameters
                - avatar_id: Avatar ID (required)
                - script: Text script for avatar (required)
                - max_words: Maximum words (optional, default: 500)
                - emotion: Avatar emotion (optional, default: neutral)
                
        Returns:
            ToolResult with video URL
            
        Raises:
            PermissionDenied: If avatar doesn't belong to tenant
            QuotaExceededError: If quota is insufficient
            ToolExecutionError: If generation fails
        """
        avatar_id = params.get("avatar_id")
        script = params.get("script")
        
        if not avatar_id or not script:
            return ToolResult(
                success=False,
                error="Missing required parameters: avatar_id, script"
            )
        
        reservation_id = None
        
        try:
            # Step 1: Verify avatar belongs to tenant
            avatar = await self._get_avatar(context.tenant_id, avatar_id)
            
            if not avatar:
                raise PermissionDenied(
                    f"Avatar {avatar_id} not found or access denied"
                )
            
            # Step 2: Reserve quota (5 credits + 1 video minute)
            if self.quota_service:
                reservation_id = await self.quota_service.reserve_multiple(
                    tenant_id=context.tenant_id,
                    resources={
                        "credits": 5,
                        "video_minutes": 1
                    }
                )
                
                if not reservation_id:
                    raise QuotaExceededError(
                        resource_type="credits or video_minutes",
                        required=5,
                        available=0
                    )
            
            # Step 3: Generate video
            result = await self.generate_video(context, avatar, params)
            
            # Step 4: Commit quota reservation
            if reservation_id and self.quota_service:
                await self.quota_service.commit(reservation_id)
            
            # Step 5: Audit log
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="video_generated",
                    resource_type="avatar",
                    resource_id=str(avatar_id),
                    success=True,
                    metadata={
                        "video_id": result["video_id"],
                        "s3_key": result["s3_key"]
                    }
                )
            
            return ToolResult(success=True, data=result)
            
        except (PermissionDenied, QuotaExceededError):
            # Release reservation on known errors
            if reservation_id and self.quota_service:
                await self.quota_service.release(reservation_id)
            raise
            
        except Exception as e:
            # Release reservation on error
            if reservation_id and self.quota_service:
                await self.quota_service.release(reservation_id)
            
            logger.error(
                f"Video generation error: tenant_id={context.tenant_id}, "
                f"avatar_id={avatar_id}, error={e}",
                exc_info=True
            )
            
            # Audit log error
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="video_generation_failed",
                    resource_type="avatar",
                    resource_id=str(avatar_id),
                    success=False,
                    error_message=str(e)
                )
            
            raise ToolExecutionError(f"Video generation failed: {str(e)}") from e
    
    async def generate_video(
        self,
        context: TenantContext,
        avatar: Dict[str, Any],
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate video using Hedra API
        
        Args:
            context: Tenant context
            avatar: Avatar data
            params: Generation parameters
            
        Returns:
            Dictionary with video information
        """
        avatar_id = avatar["id"]
        script = params["script"]
        max_words = params.get("max_words", 500)
        emotion = params.get("emotion", "neutral")
        
        # Truncate script if too long
        words = script.split()
        if len(words) > max_words:
            script = " ".join(words[:max_words])
            logger.warning(
                f"Script truncated to {max_words} words: "
                f"tenant_id={context.tenant_id}, avatar_id={avatar_id}"
            )
        
        # Generate video ID
        video_id = str(uuid4())
        
        # Check if Hedra API key is available
        if not self.hedra_api_key:
            logger.warning("No Hedra API key - using mock video generation")
            
            # Mock S3 key
            s3_key = f"tenants/{context.tenant_id}/avatars/{avatar_id}/videos/{video_id}.mp4"
            
            # Mock video URL
            video_url = f"https://mock-cdn.example.com/{s3_key}"
            
            return {
                "video_id": video_id,
                "avatar_id": str(avatar_id),
                "s3_key": s3_key,
                "video_url": video_url,
                "duration_seconds": 30,
                "status": "completed",
                "mock": True
            }
        
        # Use Hedra API for real video generation
        try:
            async with HedraClient(api_key=self.hedra_api_key) as hedra:
                # Step 1: Ensure character exists (or create if needed)
                character_id = avatar.get("character_id")
                
                if not character_id and avatar.get("image_url"):
                    # Create character from avatar image
                    character = await hedra.create_character(
                        image_url=avatar["image_url"],
                        name=avatar.get("name", f"Avatar {avatar_id}")
                    )
                    character_id = character["character_id"]
                    
                    # Update avatar with character_id (would be saved to DB)
                    logger.info(
                        f"Character created: tenant_id={context.tenant_id}, "
                        f"avatar_id={avatar_id}, character_id={character_id}"
                    )
                
                if not character_id:
                    raise ToolExecutionError(
                        "Avatar has no character_id and no image_url to create one"
                    )
                
                # Step 2: Generate video
                voice_id = avatar.get("voice_id")
                
                if voice_id:
                    # Use text-to-speech with cloned voice
                    job = await hedra.generate_video(
                        character_id=character_id,
                        text=script,
                        voice_id=voice_id,
                        emotion=emotion
                    )
                else:
                    # Would need pre-recorded audio URL
                    # For now, use default voice
                    job = await hedra.generate_video(
                        character_id=character_id,
                        text=script,
                        voice_id="default",  # Hedra's default voice
                        emotion=emotion
                    )
                
                # Step 3: Wait for video generation to complete
                result = await hedra.wait_for_video(
                    job_id=job["job_id"],
                    poll_interval=5,
                    max_wait=300  # 5 minutes max
                )
                
                # Step 4: Download video
                video_data = await hedra.download_video(result["video_url"])
                
                # Step 5: Upload to S3 with tenant prefix
                s3_key = f"tenants/{context.tenant_id}/avatars/{avatar_id}/videos/{video_id}.mp4"
                
                if self.s3_tool:
                    await self.s3_tool.execute(
                        context=context,
                        params={
                            "operation": "upload",
                            "key": s3_key,
                            "data": video_data,
                            "content_type": "video/mp4"
                        }
                    )
                    
                    # Generate pre-signed URL
                    video_url = await self._get_presigned_url(context, s3_key)
                else:
                    # Fallback to Hedra URL if no S3
                    video_url = result["video_url"]
                
                logger.info(
                    f"Video generated: tenant_id={context.tenant_id}, "
                    f"avatar_id={avatar_id}, video_id={video_id}, "
                    f"duration={result.get('duration_seconds')}s"
                )
                
                return {
                    "video_id": video_id,
                    "avatar_id": str(avatar_id),
                    "s3_key": s3_key,
                    "video_url": video_url,
                    "duration_seconds": result.get("duration_seconds", 30),
                    "status": "completed",
                    "hedra_job_id": job["job_id"]
                }
                
        except Exception as e:
            logger.error(
                f"Hedra API error: tenant_id={context.tenant_id}, "
                f"avatar_id={avatar_id}, error={e}",
                exc_info=True
            )
            raise ToolExecutionError(f"Video generation failed: {str(e)}") from e
    
    async def _get_avatar(
        self,
        tenant_id: UUID,
        avatar_id: UUID
    ) -> Optional[Dict[str, Any]]:
        """
        Get avatar from database with tenant check
        
        Args:
            tenant_id: Tenant UUID
            avatar_id: Avatar UUID
            
        Returns:
            Avatar data or None if not found
        """
        if not self.db_service:
            # Mock avatar for testing
            logger.warning("No database service - using mock avatar")
            return {
                "id": str(avatar_id),
                "tenant_id": str(tenant_id),
                "character_id": "mock_character",
                "voice_id": "mock_voice",
                "name": "Mock Avatar"
            }
        
        # Query avatar with tenant_id filter
        # In production, this would use DatabricksTool
        avatar = await self.db_service.query(
            sql="""
                SELECT * FROM avatars 
                WHERE id = ? AND tenant_id = ?
            """,
            params=[str(avatar_id), str(tenant_id)]
        )
        
        return avatar[0] if avatar else None
    
    async def _get_presigned_url(
        self,
        context: TenantContext,
        s3_key: str
    ) -> str:
        """
        Get pre-signed URL for video
        
        Args:
            context: Tenant context
            s3_key: S3 key
            
        Returns:
            Pre-signed URL
        """
        if self.s3_tool:
            result = await self.s3_tool.get_presigned_url(
                context=context,
                params={
                    "key": s3_key,
                    "expiry": 3600  # 1 hour
                }
            )
            return result["url"]
        else:
            # Mock URL
            return f"https://mock-cdn.example.com/{s3_key}"
