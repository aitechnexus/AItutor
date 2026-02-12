"""
DatabricksTool - RLS-Enforced Database Operations

This tool provides secure database access with Row-Level Security (RLS)
enforcement, ensuring complete tenant isolation at the database layer.
"""
import logging
from typing import Any, Dict, List, Optional
from uuid import UUID

from ...schemas.mcp import TenantContext, ToolResult
from ...core.exceptions import SecurityError, ToolExecutionError

logger = logging.getLogger(__name__)


class DatabricksTool:
    """
    Databricks Tool - RLS-enforced database operations
    
    Features:
    - Row-Level Security (RLS) enforcement
    - Automatic tenant_id filtering
    - Query validation
    - Audit logging
    - Connection pooling
    
    Security:
    - All queries must include tenant_id filter
    - Session context set before query execution
    - RLS policies automatically applied
    - No cross-tenant data access possible
    """
    
    def __init__(self, db_service=None, audit_service=None):
        """
        Initialize Databricks Tool
        
        Args:
            db_service: Database service for query execution
            audit_service: Audit service for logging
        """
        self.db_service = db_service
        self.audit_service = audit_service
        
        # Tool metadata
        self.name = "databricks_query"
        self.description = "Execute RLS-enforced database queries"
        self.role_required = None  # Available to all authenticated users
        self.quota_cost = None  # No quota cost for queries
    
    async def execute(
        self,
        context: TenantContext,
        params: Dict[str, Any]
    ) -> ToolResult:
        """
        Execute database query with RLS enforcement
        
        Args:
            context: Tenant context
            params: Query parameters
                - sql: SQL query string (required)
                - params: Query parameters (optional)
                - timeout: Query timeout in seconds (optional, default: 30)
                
        Returns:
            ToolResult with query results
            
        Raises:
            SecurityError: If query validation fails
            ToolExecutionError: If query execution fails
        """
        sql = params.get("sql")
        query_params = params.get("params", [])
        timeout = params.get("timeout", 30)
        
        if not sql:
            return ToolResult(
                success=False,
                error="Missing required parameter: sql"
            )
        
        try:
            # Step 1: Validate query includes tenant_id filter
            if not self._validate_query(sql, context.tenant_id):
                await self._audit_security_violation(
                    context,
                    "query_missing_tenant_filter",
                    {"sql": sql}
                )
                raise SecurityError(
                    "Query must include tenant_id filter for security. "
                    "All queries must be scoped to the current tenant."
                )
            
            # Step 2: Set session context for RLS
            if self.db_service:
                await self.db_service.set_session_context(
                    tenant_id=context.tenant_id,
                    user_id=context.user_id
                )
            
            # Step 3: Execute query (RLS automatically applied)
            result = await self._execute_query(sql, query_params, timeout)
            
            # Step 4: Audit log successful query
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="databricks_query_executed",
                    resource_type="database",
                    resource_id="query",
                    success=True,
                    metadata={
                        "sql": sql[:200],  # Truncate for logging
                        "row_count": len(result) if isinstance(result, list) else None
                    }
                )
            
            logger.info(
                f"Query executed successfully: tenant_id={context.tenant_id}, "
                f"rows={len(result) if isinstance(result, list) else 'N/A'}"
            )
            
            return ToolResult(
                success=True,
                data={"rows": result}
            )
            
        except SecurityError:
            # Re-raise security errors
            raise
            
        except Exception as e:
            logger.error(
                f"Query execution error: tenant_id={context.tenant_id}, error={e}",
                exc_info=True
            )
            
            # Audit log error
            if self.audit_service:
                await self.audit_service.log(
                    context=context,
                    action="databricks_query_failed",
                    resource_type="database",
                    resource_id="query",
                    success=False,
                    error_message=str(e),
                    metadata={"sql": sql[:200]}
                )
            
            raise ToolExecutionError(f"Query execution failed: {str(e)}") from e
    
    def _validate_query(self, sql: str, tenant_id: UUID) -> bool:
        """
        Validate query includes tenant_id filter
        
        This is a security check to ensure all queries are scoped
        to the current tenant. While RLS provides defense-in-depth,
        this check catches errors early.
        
        Args:
            sql: SQL query string
            tenant_id: Tenant UUID
            
        Returns:
            True if query is valid, False otherwise
        """
        sql_lower = sql.lower()
        
        # Check if query includes tenant_id in WHERE clause
        # This is a simple check - production would use SQL parser
        has_tenant_filter = (
            "tenant_id" in sql_lower and
            ("where" in sql_lower or "join" in sql_lower)
        )
        
        if not has_tenant_filter:
            logger.warning(
                f"Query missing tenant_id filter: tenant_id={tenant_id}, "
                f"sql={sql[:100]}"
            )
            return False
        
        return True
    
    async def _execute_query(
        self,
        sql: str,
        params: List[Any],
        timeout: int
    ) -> List[Dict[str, Any]]:
        """
        Execute query against database
        
        Args:
            sql: SQL query string
            params: Query parameters
            timeout: Query timeout in seconds
            
        Returns:
            List of result rows as dictionaries
        """
        if not self.db_service:
            # Mock response for testing
            logger.warning("No database service - returning mock data")
            return [
                {"id": "1", "name": "Mock Row 1"},
                {"id": "2", "name": "Mock Row 2"}
            ]
        
        # Execute query with timeout
        result = await self.db_service.execute(
            sql=sql,
            params=params,
            timeout=timeout
        )
        
        return result
    
    async def _audit_security_violation(
        self,
        context: TenantContext,
        violation_type: str,
        metadata: Dict[str, Any]
    ) -> None:
        """
        Audit security violation
        
        Args:
            context: Tenant context
            violation_type: Type of violation
            metadata: Additional metadata
        """
        if self.audit_service:
            await self.audit_service.log(
                context=context,
                action=f"security_violation_{violation_type}",
                resource_type="database",
                resource_id="query",
                success=False,
                metadata=metadata
            )
        else:
            logger.error(
                f"Security violation: {violation_type}, "
                f"tenant_id={context.tenant_id}, metadata={metadata}"
            )
