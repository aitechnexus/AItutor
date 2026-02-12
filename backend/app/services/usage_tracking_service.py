"""
Comprehensive usage tracking service for multi-tenant platform
"""
from typing import Dict, Any, List, Optional
from uuid import UUID
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc
from dataclasses import dataclass

from ..models.usage_metric import UsageMetric
from ..models.tenant import Tenant
from ..models.user import User
from ..core.exceptions import UsageTrackingError

@dataclass
class UsageSummary:
    """Usage summary for a tenant"""
    tenant_id: UUID
    period: str
    total_api_calls: int
    total_ai_tokens: int
    total_storage_bytes: int
    total_sessions: int
    total_cost: Decimal
    breakdown: Dict[str, Any]

@dataclass
class UsageAnalytics:
    """Detailed usage analytics"""
    tenant_id: UUID
    period: str
    daily_breakdown: List[Dict[str, Any]]
    service_breakdown: Dict[str, Any]
    user_breakdown: List[Dict[str, Any]]
    peak_usage_times: List[Dict[str, Any]]

class UsageTrackingService:
    """Service for tracking and analyzing platform usage per tenant"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def record_api_call(
        self, 
        tenant_id: UUID, 
        user_id: Optional[UUID], 
        endpoint: str,
        method: str = "GET",
        response_time_ms: Optional[int] = None,
        status_code: int = 200,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Record API call usage"""
        
        usage_metric = UsageMetric(
            tenant_id=tenant_id,
            user_id=user_id,
            metric_type="api_call",
            value=1,
            meta_data={
                "endpoint": endpoint,
                "method": method,
                "response_time_ms": response_time_ms,
                "status_code": status_code,
                **(metadata or {})
            }
        )
        
        self.db.add(usage_metric)
        await self.db.commit()
    
    async def record_ai_usage(
        self,
        tenant_id: UUID,
        service: str,
        operation: str,
        tokens_used: int = 0,
        duration_seconds: float = 0,
        cost: Decimal = Decimal('0'),
        success: bool = True,
        user_id: Optional[UUID] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Record AI service usage"""
        
        # Record token usage
        if tokens_used > 0:
            token_metric = UsageMetric(
                tenant_id=tenant_id,
                user_id=user_id,
                metric_type="ai_tokens",
                value=tokens_used,
                meta_data={
                    "service": service,
                    "operation": operation,
                    "duration_seconds": duration_seconds,
                    "cost": str(cost),
                    "success": success,
                    **(metadata or {})
                }
            )
            self.db.add(token_metric)
        
        # Record operation
        operation_metric = UsageMetric(
            tenant_id=tenant_id,
            user_id=user_id,
            metric_type=f"{service}_{operation}",
            value=1,
            meta_data={
                "service": service,
                "operation": operation,
                "tokens_used": tokens_used,
                "duration_seconds": duration_seconds,
                "cost": str(cost),
                "success": success,
                **(metadata or {})
            }
        )
        self.db.add(operation_metric)
        
        await self.db.commit()
    
    async def record_storage_usage(
        self,
        tenant_id: UUID,
        operation: str,
        bytes_used: int,
        file_type: str,
        user_id: Optional[UUID] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Record storage operation usage"""
        
        usage_metric = UsageMetric(
            tenant_id=tenant_id,
            user_id=user_id,
            metric_type="storage_bytes",
            value=bytes_used,
            meta_data={
                "operation": operation,  # upload, download, delete
                "file_type": file_type,
                **(metadata or {})
            }
        )
        
        self.db.add(usage_metric)
        await self.db.commit()
    
    async def record_session_start(
        self,
        tenant_id: UUID,
        user_id: UUID,
        session_type: str,
        room_name: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Record session start"""
        
        usage_metric = UsageMetric(
            tenant_id=tenant_id,
            user_id=user_id,
            metric_type="session_start",
            value=1,
            meta_data={
                "session_type": session_type,
                "room_name": room_name,
                **(metadata or {})
            }
        )
        
        self.db.add(usage_metric)
        await self.db.commit()
    
    async def record_session_duration(
        self,
        tenant_id: UUID,
        user_id: UUID,
        session_type: str,
        duration_seconds: int,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Record session duration"""
        
        usage_metric = UsageMetric(
            tenant_id=tenant_id,
            user_id=user_id,
            metric_type="session_duration",
            value=duration_seconds,
            meta_data={
                "session_type": session_type,
                **(metadata or {})
            }
        )
        
        self.db.add(usage_metric)
        await self.db.commit()
    
    async def record_cache_hit(self, tenant_id: UUID, cache_type: str):
        """Record cache hit"""
        
        usage_metric = UsageMetric(
            tenant_id=tenant_id,
            metric_type="cache_hit",
            value=1,
            meta_data={"cache_type": cache_type}
        )
        
        self.db.add(usage_metric)
        await self.db.commit()
    
    async def record_cache_miss(self, tenant_id: UUID, cache_type: str):
        """Record cache miss"""
        
        usage_metric = UsageMetric(
            tenant_id=tenant_id,
            metric_type="cache_miss",
            value=1,
            meta_data={"cache_type": cache_type}
        )
        
        self.db.add(usage_metric)
        await self.db.commit()
    
    async def get_usage_summary(
        self, 
        tenant_id: UUID, 
        period: str = "current_month",
        services: Optional[List[str]] = None
    ) -> UsageSummary:
        """Get usage summary for tenant"""
        
        start_date, end_date = self._get_period_dates(period)
        
        # Base query
        query = select(
            UsageMetric.metric_type,
            func.sum(UsageMetric.value).label('total_value'),
            func.count(UsageMetric.id).label('count')
        ).where(
            and_(
                UsageMetric.tenant_id == tenant_id,
                UsageMetric.recorded_at >= start_date,
                UsageMetric.recorded_at <= end_date
            )
        ).group_by(UsageMetric.metric_type)
        
        result = await self.db.execute(query)
        metrics = result.fetchall()
        
        # Process metrics
        total_api_calls = 0
        total_ai_tokens = 0
        total_storage_bytes = 0
        total_sessions = 0
        breakdown = {}
        
        for metric in metrics:
            metric_type = metric.metric_type
            total_value = metric.total_value
            count = metric.count
            
            breakdown[metric_type] = {
                "total_value": total_value,
                "count": count
            }
            
            if metric_type == "api_call":
                total_api_calls = total_value
            elif metric_type == "ai_tokens":
                total_ai_tokens = total_value
            elif metric_type == "storage_bytes":
                total_storage_bytes = total_value
            elif metric_type in ["session_start", "tutoring_session"]:
                total_sessions += total_value
        
        # Calculate estimated cost (would be more sophisticated in production)
        total_cost = self._calculate_estimated_cost(
            total_api_calls, total_ai_tokens, total_storage_bytes, total_sessions
        )
        
        return UsageSummary(
            tenant_id=tenant_id,
            period=period,
            total_api_calls=total_api_calls,
            total_ai_tokens=total_ai_tokens,
            total_storage_bytes=total_storage_bytes,
            total_sessions=total_sessions,
            total_cost=total_cost,
            breakdown=breakdown
        )
    
    async def get_usage_analytics(
        self, 
        tenant_id: UUID, 
        period: str = "current_month",
        filters: Optional[Dict[str, Any]] = None
    ) -> UsageAnalytics:
        """Get detailed usage analytics"""
        
        start_date, end_date = self._get_period_dates(period)
        
        # Daily breakdown
        daily_breakdown = await self._get_daily_breakdown(tenant_id, start_date, end_date)
        
        # Service breakdown
        service_breakdown = await self._get_service_breakdown(tenant_id, start_date, end_date)
        
        # User breakdown
        user_breakdown = await self._get_user_breakdown(tenant_id, start_date, end_date)
        
        # Peak usage times
        peak_usage_times = await self._get_peak_usage_times(tenant_id, start_date, end_date)
        
        return UsageAnalytics(
            tenant_id=tenant_id,
            period=period,
            daily_breakdown=daily_breakdown,
            service_breakdown=service_breakdown,
            user_breakdown=user_breakdown,
            peak_usage_times=peak_usage_times
        )
    
    async def get_recent_usage(
        self, 
        tenant_id: UUID, 
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get recent usage records for tenant"""
        
        query = select(UsageMetric).where(
            UsageMetric.tenant_id == tenant_id
        ).order_by(desc(UsageMetric.recorded_at)).limit(limit)
        
        result = await self.db.execute(query)
        metrics = result.scalars().all()
        
        return [
            {
                "id": metric.id,
                "metric_type": metric.metric_type,
                "value": metric.value,
                "metadata": metric.meta_data,
                "recorded_at": metric.recorded_at.isoformat(),
                "user_id": metric.user_id
            }
            for metric in metrics
        ]
    
    def _get_period_dates(self, period: str) -> tuple[datetime, datetime]:
        """Get start and end dates for period"""
        
        now = datetime.utcnow()
        
        if period == "current_hour":
            start_date = now.replace(minute=0, second=0, microsecond=0)
            end_date = now
        elif period == "current_day":
            start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = now
        elif period == "current_week":
            start_date = now - timedelta(days=now.weekday())
            start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = now
        elif period == "current_month":
            start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            end_date = now
        elif period == "last_30_days":
            start_date = now - timedelta(days=30)
            end_date = now
        else:
            # Default to current month
            start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            end_date = now
        
        return start_date, end_date
    
    async def _get_daily_breakdown(
        self, 
        tenant_id: UUID, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """Get daily usage breakdown"""
        
        query = select(
            func.date(UsageMetric.recorded_at).label('date'),
            UsageMetric.metric_type,
            func.sum(UsageMetric.value).label('total_value')
        ).where(
            and_(
                UsageMetric.tenant_id == tenant_id,
                UsageMetric.recorded_at >= start_date,
                UsageMetric.recorded_at <= end_date
            )
        ).group_by(
            func.date(UsageMetric.recorded_at),
            UsageMetric.metric_type
        ).order_by(func.date(UsageMetric.recorded_at))
        
        result = await self.db.execute(query)
        return [
            {
                "date": row.date.isoformat(),
                "metric_type": row.metric_type,
                "total_value": row.total_value
            }
            for row in result.fetchall()
        ]
    
    async def _get_service_breakdown(
        self, 
        tenant_id: UUID, 
        start_date: datetime, 
        end_date: datetime
    ) -> Dict[str, Any]:
        """Get service usage breakdown"""
        
        # This would analyze meta_data to break down by service
        # Simplified implementation for now
        query = select(
            UsageMetric.metric_type,
            func.sum(UsageMetric.value).label('total_value')
        ).where(
            and_(
                UsageMetric.tenant_id == tenant_id,
                UsageMetric.recorded_at >= start_date,
                UsageMetric.recorded_at <= end_date
            )
        ).group_by(UsageMetric.metric_type)
        
        result = await self.db.execute(query)
        return {
            row.metric_type: row.total_value
            for row in result.fetchall()
        }
    
    async def _get_user_breakdown(
        self, 
        tenant_id: UUID, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """Get user usage breakdown"""
        
        query = select(
            UsageMetric.user_id,
            func.sum(UsageMetric.value).label('total_value'),
            func.count(UsageMetric.id).label('total_operations')
        ).where(
            and_(
                UsageMetric.tenant_id == tenant_id,
                UsageMetric.recorded_at >= start_date,
                UsageMetric.recorded_at <= end_date,
                UsageMetric.user_id.isnot(None)
            )
        ).group_by(UsageMetric.user_id).order_by(desc('total_value')).limit(10)
        
        result = await self.db.execute(query)
        return [
            {
                "user_id": str(row.user_id),
                "total_value": row.total_value,
                "total_operations": row.total_operations
            }
            for row in result.fetchall()
        ]
    
    async def _get_peak_usage_times(
        self, 
        tenant_id: UUID, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """Get peak usage times"""
        
        query = select(
            func.extract('hour', UsageMetric.recorded_at).label('hour'),
            func.sum(UsageMetric.value).label('total_value')
        ).where(
            and_(
                UsageMetric.tenant_id == tenant_id,
                UsageMetric.recorded_at >= start_date,
                UsageMetric.recorded_at <= end_date
            )
        ).group_by(func.extract('hour', UsageMetric.recorded_at)).order_by(desc('total_value'))
        
        result = await self.db.execute(query)
        return [
            {
                "hour": int(row.hour),
                "total_value": row.total_value
            }
            for row in result.fetchall()
        ]
    
    def _calculate_estimated_cost(
        self, 
        api_calls: int, 
        ai_tokens: int, 
        storage_bytes: int, 
        sessions: int
    ) -> Decimal:
        """Calculate estimated cost based on usage"""
        
        # Simplified cost calculation (would be more sophisticated in production)
        cost = Decimal('0')
        
        # API calls: $0.001 per call
        cost += Decimal(str(api_calls)) * Decimal('0.001')
        
        # AI tokens: $0.00002 per token
        cost += Decimal(str(ai_tokens)) * Decimal('0.00002')
        
        # Storage: $0.023 per GB per month
        storage_gb = Decimal(str(storage_bytes)) / Decimal('1073741824')  # Convert to GB
        cost += storage_gb * Decimal('0.023')
        
        # Sessions: $0.10 per session
        cost += Decimal(str(sessions)) * Decimal('0.10')
        
        return cost.quantize(Decimal('0.01'))