"""
ApprovalTool - Workflow Queue Management

This tool manages approval workflows for content, ensuring proper
review and authorization before publication.
"""
import logging
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4
from datetime import datetime, timezone

from ...schemas.mcp import TenantContext, ToolResult
from ...core.exceptions import ToolExecutionError, PermissionDenied

logger = logging.getLogger(__name__)


class ApprovalTool:
    """
    Approval Tool - Workflow queue management
    
    Features:
    - Approval request creation
    - Approval/rejection workflow
    - Status tracking
    - Notification system
    - Audit logging
    
    Security:
    - Tenant isolation
    - Role-based approval rights
    - Approval history tracking
    - No cross-tenant approvals
    """
    
    def __init__(
        self,
        db_service=None,
        notification_service=None,
        audit_service=None
    ):
        """
        Initialize Approval Tool
        
        Args:
            db_service: Database service for approval storage
            notification_service: Notification service for alerts
            audit_service: Audit service for logging
        """
        self.db_service = db_service
        self.notification_service = notification_service
        self.audit_service = audit_service
        
        # Tool metadata
        self.name = "approval_workflow"
        self.description = "Manage approval workflows for content"
        self.role_required = None  # Available to all, but actions are role-gated
        self.quota_cost = None  # No quota cost for approvals
    
    async def execute(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> ToolResult:
        """
        Execute approval workflow operation
        
        Args:
            context: Tenant context
            params: Operation parameters
                - operation: create|approve|reject|list|get (required)
                - resource_type: Type of resource (required for create)
                - resource_id: Resource ID (required for create/approve/reject/get)
                - reason: Approval/rejection reason (optional)
                - metadata: Additional metadata (optional)
                
        Returns:
            ToolResult with operation result
            
        Raises:
            PermissionDenied: If user lacks permission
            ToolExecutionError: If operation fails
        """
        operation = params.get("operation")
        
        if not operation:
            return ToolResult(
                success=False,
                error="Missing required parameter: operation"
            )
        
        try:
            # Route to appropriate operation
            if operation == "create":
                result = await self.create_approval_request(context, params)
            elif operation == "approve":
                result = await self.approve(context, params)
            elif operation == "reject":
                result = await self.reject(context, params)
            elif operation == "list":
                result = await self.list_approvals(context, params)
            elif operation == "get":
                result = await self.get_approval(context, params)
            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown operation: {operation}"
                )
            
            return ToolResult(success=True, data=result)
            
        except PermissionDenied:
            # Re-raise permission errors
            raise
            
        except Exception as e:
            logger.error(
                f"Approval workflow error: tenant_id={context.tenant_id}, "
                f"operation={operation}, error={e}",
                exc_info=True
            )
            
            # Audit log error
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action=f"approval_{operation}_failed",
                    resource_type="approval",
                    resource_id=params.get("resource_id", "unknown"),
                    success=False,
                    error_message=str(e)
                )
            
            raise ToolExecutionError(f"Approval workflow failed: {str(e)}") from e
    
    async def create_approval_request(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create new approval request
        
        Args:
            context: Tenant context
            params: Request parameters
                - resource_type: Type of resource (course, avatar, etc.)
                - resource_id: Resource ID
                - reason: Request reason (optional)
                - metadata: Additional metadata (optional)
                
        Returns:
            Dictionary with approval request information
        """
        resource_type = params.get("resource_type")
        resource_id = params.get("resource_id")
        reason = params.get("reason", "")
        metadata = params.get("metadata", {})
        
        if not resource_type or not resource_id:
            raise ValueError("Missing required parameters: resource_type, resource_id")
        
        # Generate approval ID
        approval_id = str(uuid4())
        
        # Create approval request
        approval = {
            "id": approval_id,
            "tenant_id": str(context.tenant_id),
            "requester_id": str(context.user_id),
            "resource_type": resource_type,
            "resource_id": str(resource_id),
            "status": "pending",
            "reason": reason,
            "metadata": metadata,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Store in database
        if self.db_service:
            await self.db_service.execute(
                sql="""
                    INSERT INTO approval_requests 
                    (id, tenant_id, requester_id, resource_type, resource_id, 
                     status, reason, metadata, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                params=[
                    approval["id"],
                    approval["tenant_id"],
                    approval["requester_id"],
                    approval["resource_type"],
                    approval["resource_id"],
                    approval["status"],
                    approval["reason"],
                    str(approval["metadata"]),
                    approval["created_at"],
                    approval["updated_at"]
                ]
            )
        
        # Send notification to admins
        if self.notification_service:
            await self.notification_service.notify_admins(
                tenant_id=context.tenant_id,
                subject=f"New approval request: {resource_type}",
                message=f"User {context.user_id} requested approval for {resource_type} {resource_id}",
                metadata={"approval_id": approval_id}
            )
        
        # Audit log
        if self.audit_service:
            await self.audit_service.log(
                context=context,
                action="approval_request_created",
                resource_type=resource_type,
                resource_id=str(resource_id),
                success=True,
                metadata={"approval_id": approval_id}
            )
        
        logger.info(
            f"Approval request created: tenant_id={context.tenant_id}, "
            f"approval_id={approval_id}, resource={resource_type}/{resource_id}"
        )
        
        return approval
    
    async def approve(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Approve request
        
        Args:
            context: Tenant context
            params: Approval parameters
                - resource_id: Approval request ID (required)
                - reason: Approval reason (optional)
                
        Returns:
            Dictionary with updated approval
            
        Raises:
            PermissionDenied: If user is not admin
        """
        # Check if user is admin
        if context.role not in ["admin", "superadmin"]:
            raise PermissionDenied(
                "Only admins can approve requests"
            )
        
        approval_id = params.get("resource_id")
        reason = params.get("reason", "")
        
        if not approval_id:
            raise ValueError("Missing required parameter: resource_id")
        
        # Get approval request
        approval = await self._get_approval(context.tenant_id, approval_id)
        
        if not approval:
            raise ValueError(f"Approval request {approval_id} not found")
        
        if approval["status"] != "pending":
            raise ValueError(
                f"Approval request {approval_id} is not pending (status: {approval['status']})"
            )
        
        # Update approval
        approval["status"] = "approved"
        approval["approver_id"] = str(context.user_id)
        approval["approval_reason"] = reason
        approval["approved_at"] = datetime.now(timezone.utc).isoformat()
        approval["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        # Update in database
        if self.db_service:
            await self.db_service.execute(
                sql="""
                    UPDATE approval_requests 
                    SET status = ?, approver_id = ?, approval_reason = ?, 
                        approved_at = ?, updated_at = ?
                    WHERE id = ? AND tenant_id = ?
                """,
                params=[
                    approval["status"],
                    approval["approver_id"],
                    approval["approval_reason"],
                    approval["approved_at"],
                    approval["updated_at"],
                    approval_id,
                    str(context.tenant_id)
                ]
            )
        
        # Notify requester
        if self.notification_service:
            await self.notification_service.notify_user(
                user_id=approval["requester_id"],
                subject=f"Approval granted: {approval['resource_type']}",
                message=f"Your request for {approval['resource_type']} {approval['resource_id']} has been approved",
                metadata={"approval_id": approval_id}
            )
        
        # Audit log
        if self.audit_service:
            await self.audit_service.log(
                context=context,
                action="approval_granted",
                resource_type=approval["resource_type"],
                resource_id=approval["resource_id"],
                success=True,
                metadata={"approval_id": approval_id}
            )
        
        logger.info(
            f"Approval granted: tenant_id={context.tenant_id}, "
            f"approval_id={approval_id}, approver={context.user_id}"
        )
        
        return approval
    
    async def reject(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Reject request
        
        Args:
            context: Tenant context
            params: Rejection parameters
                - resource_id: Approval request ID (required)
                - reason: Rejection reason (required)
                
        Returns:
            Dictionary with updated approval
            
        Raises:
            PermissionDenied: If user is not admin
        """
        # Check if user is admin
        if context.role not in ["admin", "superadmin"]:
            raise PermissionDenied(
                "Only admins can reject requests"
            )
        
        approval_id = params.get("resource_id")
        reason = params.get("reason")
        
        if not approval_id or not reason:
            raise ValueError("Missing required parameters: resource_id, reason")
        
        # Get approval request
        approval = await self._get_approval(context.tenant_id, approval_id)
        
        if not approval:
            raise ValueError(f"Approval request {approval_id} not found")
        
        if approval["status"] != "pending":
            raise ValueError(
                f"Approval request {approval_id} is not pending (status: {approval['status']})"
            )
        
        # Update approval
        approval["status"] = "rejected"
        approval["approver_id"] = str(context.user_id)
        approval["rejection_reason"] = reason
        approval["rejected_at"] = datetime.now(timezone.utc).isoformat()
        approval["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        # Update in database
        if self.db_service:
            await self.db_service.execute(
                sql="""
                    UPDATE approval_requests 
                    SET status = ?, approver_id = ?, rejection_reason = ?, 
                        rejected_at = ?, updated_at = ?
                    WHERE id = ? AND tenant_id = ?
                """,
                params=[
                    approval["status"],
                    approval["approver_id"],
                    approval["rejection_reason"],
                    approval["rejected_at"],
                    approval["updated_at"],
                    approval_id,
                    str(context.tenant_id)
                ]
            )
        
        # Notify requester
        if self.notification_service:
            await self.notification_service.notify_user(
                user_id=approval["requester_id"],
                subject=f"Approval rejected: {approval['resource_type']}",
                message=f"Your request for {approval['resource_type']} {approval['resource_id']} has been rejected. Reason: {reason}",
                metadata={"approval_id": approval_id}
            )
        
        # Audit log
        if self.audit_service:
            await self.audit_service.log(
                context=context,
                action="approval_rejected",
                resource_type=approval["resource_type"],
                resource_id=approval["resource_id"],
                success=True,
                metadata={"approval_id": approval_id, "reason": reason}
            )
        
        logger.info(
            f"Approval rejected: tenant_id={context.tenant_id}, "
            f"approval_id={approval_id}, approver={context.user_id}"
        )
        
        return approval
    
    async def list_approvals(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        List approval requests
        
        Args:
            context: Tenant context
            params: List parameters
                - status: Filter by status (optional)
                - resource_type: Filter by resource type (optional)
                - limit: Maximum results (optional, default: 100)
                
        Returns:
            Dictionary with approval list
        """
        status = params.get("status")
        resource_type = params.get("resource_type")
        limit = params.get("limit", 100)
        
        # Build query
        sql = "SELECT * FROM approval_requests WHERE tenant_id = ?"
        query_params = [str(context.tenant_id)]
        
        if status:
            sql += " AND status = ?"
            query_params.append(status)
        
        if resource_type:
            sql += " AND resource_type = ?"
            query_params.append(resource_type)
        
        sql += " ORDER BY created_at DESC LIMIT ?"
        query_params.append(limit)
        
        # Execute query
        if self.db_service:
            approvals = await self.db_service.execute(sql, query_params)
        else:
            # Mock data
            approvals = []
        
        return {
            "approvals": approvals,
            "count": len(approvals)
        }
    
    async def get_approval(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Get approval request details
        
        Args:
            context: Tenant context
            params: Get parameters
                - resource_id: Approval request ID (required)
                
        Returns:
            Dictionary with approval details
        """
        approval_id = params.get("resource_id")
        
        if not approval_id:
            raise ValueError("Missing required parameter: resource_id")
        
        approval = await self._get_approval(context.tenant_id, approval_id)
        
        if not approval:
            raise ValueError(f"Approval request {approval_id} not found")
        
        return approval
    
    async def _get_approval(
        self,
        tenant_id: UUID,
        approval_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get approval from database
        
        Args:
            tenant_id: Tenant UUID
            approval_id: Approval request ID
            
        Returns:
            Approval data or None if not found
        """
        if not self.db_service:
            # Mock approval for testing
            logger.warning("No database service - using mock approval")
            return {
                "id": approval_id,
                "tenant_id": str(tenant_id),
                "requester_id": "mock_user",
                "resource_type": "course",
                "resource_id": "mock_resource",
                "status": "pending",
                "reason": "Mock approval request",
                "metadata": {},
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        
        # Query approval
        result = await self.db_service.execute(
            sql="""
                SELECT * FROM approval_requests 
                WHERE id = ? AND tenant_id = ?
            """,
            params=[approval_id, str(tenant_id)]
        )
        
        return result[0] if result else None
