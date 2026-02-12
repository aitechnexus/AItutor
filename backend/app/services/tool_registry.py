"""
Tool Registry - Central registry for all MCP tools

This registry provides a centralized way to discover and access
MCP tools with their metadata and capabilities.
"""
import logging
from typing import Dict, Optional, Any

from .mcp_tools import (
    DatabricksTool,
    S3MediaTool,
    LiveKitTokenTool,
    VoiceCloneTool,
    VideoGenTool,
    ApprovalTool
)

logger = logging.getLogger(__name__)


class ToolRegistry:
    """
    Tool Registry - Central registry for MCP tools
    
    Features:
    - Tool registration and discovery
    - Tool metadata access
    - Lazy initialization
    - Dependency injection
    """
    
    def __init__(
        self,
        db_service=None,
        s3_tool=None,
        quota_service=None,
        audit_service=None,
        notification_service=None,
        **tool_configs
    ):
        """
        Initialize Tool Registry
        
        Args:
            db_service: Database service
            s3_tool: S3 media tool
            quota_service: Quota service
            audit_service: Audit service
            notification_service: Notification service
            **tool_configs: Tool-specific configurations
        """
        self.db_service = db_service
        self.s3_tool = s3_tool
        self.quota_service = quota_service
        self.audit_service = audit_service
        self.notification_service = notification_service
        self.tool_configs = tool_configs
        
        # Tool instances cache
        self._tools: Dict[str, Any] = {}
        
        # Initialize tools
        self._initialize_tools()
    
    def _initialize_tools(self):
        """Initialize all MCP tools"""
        
        # DatabricksTool
        self._tools["databricks_query"] = DatabricksTool(
            db_service=self.db_service,
            audit_service=self.audit_service
        )
        
        # S3MediaTool
        self._tools["s3_media_operation"] = S3MediaTool(
            bucket_name=self.tool_configs.get("s3_bucket_name", "momteach-platform-media"),
            kms_key_id=self.tool_configs.get("kms_key_id"),
            app_role_arn=self.tool_configs.get("app_role_arn"),
            usage_service=self.quota_service,
            audit_service=self.audit_service
        )
        
        # LiveKitTokenTool
        self._tools["livekit_token_generate"] = LiveKitTokenTool(
            api_key=self.tool_configs.get("livekit_api_key"),
            api_secret=self.tool_configs.get("livekit_api_secret"),
            livekit_url=self.tool_configs.get("livekit_url"),
            audit_service=self.audit_service
        )
        
        # VoiceCloneTool
        self._tools["voice_clone"] = VoiceCloneTool(
            cartesia_api_key=self.tool_configs.get("cartesia_api_key"),
            s3_tool=self._tools["s3_media_operation"],
            quota_service=self.quota_service,
            audit_service=self.audit_service
        )
        
        # VideoGenTool
        self._tools["video_generate"] = VideoGenTool(
            hedra_api_key=self.tool_configs.get("hedra_api_key"),
            s3_tool=self._tools["s3_media_operation"],
            db_service=self.db_service,
            quota_service=self.quota_service,
            audit_service=self.audit_service
        )
        
        # ApprovalTool
        self._tools["approval_workflow"] = ApprovalTool(
            db_service=self.db_service,
            notification_service=self.notification_service,
            audit_service=self.audit_service
        )
        
        logger.info(f"Initialized {len(self._tools)} MCP tools")
    
    async def get(self, tool_name: str) -> Optional[Any]:
        """
        Get tool by name
        
        Args:
            tool_name: Name of the tool
            
        Returns:
            Tool instance or None if not found
        """
        tool = self._tools.get(tool_name)
        
        if not tool:
            logger.warning(f"Tool not found: {tool_name}")
        
        return tool
    
    def list_tools(self) -> Dict[str, Dict[str, Any]]:
        """
        List all available tools with metadata
        
        Returns:
            Dictionary of tool name -> metadata
        """
        tools_metadata = {}
        
        for name, tool in self._tools.items():
            tools_metadata[name] = {
                "name": tool.name,
                "description": tool.description,
                "role_required": tool.role_required,
                "quota_cost": tool.quota_cost
            }
        
        return tools_metadata
    
    def get_tool_metadata(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata for specific tool
        
        Args:
            tool_name: Name of the tool
            
        Returns:
            Tool metadata or None if not found
        """
        tool = self._tools.get(tool_name)
        
        if not tool:
            return None
        
        return {
            "name": tool.name,
            "description": tool.description,
            "role_required": tool.role_required,
            "quota_cost": tool.quota_cost
        }
