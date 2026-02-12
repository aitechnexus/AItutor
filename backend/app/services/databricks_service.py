"""
Databricks Service - Primary data storage using Delta Lake tables
Replaces PostgreSQL with Databricks-native multi-tenant data management
"""
import os
import json
from typing import Dict, Any, List, Optional, Union
from uuid import UUID, uuid4
from datetime import datetime, timedelta
from decimal import Decimal
from dataclasses import dataclass, asdict
from databricks import sql
import pandas as pd

@dataclass
class TenantRecord:
    """Tenant record for Delta Lake storage"""
    id: str
    name: str
    domain: str
    subscription_plan: str
    settings: Dict[str, Any]
    is_active: bool
    created_at: str
    updated_at: str

@dataclass
class UserRecord:
    """User record for Delta Lake storage"""
    id: str
    tenant_id: str
    email: str
    password_hash: str
    role: str
    is_active: bool
    last_login: Optional[str]
    created_at: str
    updated_at: str

@dataclass
class UsageRecord:
    """Usage metrics record for Delta Lake storage"""
    id: str
    tenant_id: str
    user_id: Optional[str]
    metric_type: str
    value: float
    meta_data: Dict[str, Any]
    recorded_at: str

@dataclass
class AIConfigRecord:
    """AI configuration record for Delta Lake storage"""
    id: str
    tenant_id: str
    gemini_model: str
    gemini_temperature: float
    gemini_max_tokens: int
    deepgram_model: str
    cartesia_voice_id: Optional[str]
    hedra_character_id: Optional[str]
    max_ai_calls_per_hour: int
    max_tokens_per_month: int
    monthly_ai_budget: float
    custom_settings: Dict[str, Any]
    is_active: bool
    created_at: str
    updated_at: str

class DatabricksService:
    """Service for Databricks-native data operations with multi-tenant isolation"""
    
    def __init__(self):
        self.server_hostname = os.getenv("DATABRICKS_SERVER_HOSTNAME")
        self.http_path = os.getenv("DATABRICKS_HTTP_PATH")
        self.access_token = os.getenv("DATABRICKS_ACCESS_TOKEN")
        self.catalog = os.getenv("DATABRICKS_CATALOG", "momteach_platform")
        self.schema = os.getenv("DATABRICKS_SCHEMA", "production")
        
        # Initialize connection
        self.connection = None
    
    def get_connection(self):
        """Get Databricks SQL connection"""
        if not self.connection:
            self.connection = sql.connect(
                server_hostname=self.server_hostname,
                http_path=self.http_path,
                access_token=self.access_token
            )
        return self.connection
    
    async def execute_query(self, query: str, parameters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Execute SQL query and return results"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            if parameters:
                cursor.execute(query, parameters)
            else:
                cursor.execute(query)
            
            # Get column names
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            
            # Fetch results
            rows = cursor.fetchall()
            
            # Convert to list of dictionaries
            results = []
            for row in rows:
                results.append(dict(zip(columns, row)))
            
            return results
            
        finally:
            cursor.close()
    
    async def execute_command(self, query: str, parameters: Dict[str, Any] = None) -> bool:
        """Execute SQL command (INSERT, UPDATE, DELETE)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            if parameters:
                cursor.execute(query, parameters)
            else:
                cursor.execute(query)
            
            return True
            
        finally:
            cursor.close()
    
    # Tenant Management
    
    async def create_tenant(self, tenant_data: Dict[str, Any]) -> TenantRecord:
        """Create new tenant in Delta Lake"""
        tenant_id = str(uuid4())
        now = datetime.utcnow().isoformat()
        
        tenant = TenantRecord(
            id=tenant_id,
            name=tenant_data["name"],
            domain=tenant_data["domain"],
            subscription_plan=tenant_data.get("subscription_plan", "basic"),
            settings=tenant_data.get("settings", {}),
            is_active=True,
            created_at=now,
            updated_at=now
        )
        
        # Insert into Delta Lake table
        query = f"""
        INSERT INTO {self.catalog}.{self.schema}.tenants
        (id, name, domain, subscription_plan, settings, is_active, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        await self.execute_command(query, [
            tenant.id, tenant.name, tenant.domain, tenant.subscription_plan,
            json.dumps(tenant.settings), tenant.is_active, tenant.created_at, tenant.updated_at
        ])
        
        return tenant
    
    async def get_tenant(self, tenant_id: UUID) -> Optional[TenantRecord]:
        """Get tenant by ID with proper isolation"""
        query = f"""
        SELECT * FROM {self.catalog}.{self.schema}.tenants
        WHERE id = ? AND is_active = true
        """
        
        results = await self.execute_query(query, [str(tenant_id)])
        
        if not results:
            return None
        
        row = results[0]
        return TenantRecord(
            id=row["id"],
            name=row["name"],
            domain=row["domain"],
            subscription_plan=row["subscription_plan"],
            settings=json.loads(row["settings"]) if row["settings"] else {},
            is_active=row["is_active"],
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )
    
    async def get_tenant_by_domain(self, domain: str) -> Optional[TenantRecord]:
        """Get tenant by domain"""
        query = f"""
        SELECT * FROM {self.catalog}.{self.schema}.tenants
        WHERE domain = ? AND is_active = true
        """
        
        results = await self.execute_query(query, [domain])
        
        if not results:
            return None
        
        row = results[0]
        return TenantRecord(
            id=row["id"],
            name=row["name"],
            domain=row["domain"],
            subscription_plan=row["subscription_plan"],
            settings=json.loads(row["settings"]) if row["settings"] else {},
            is_active=row["is_active"],
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )
    
    async def update_tenant(self, tenant_id: UUID, updates: Dict[str, Any]) -> bool:
        """Update tenant with proper isolation"""
        set_clauses = []
        parameters = []
        
        for key, value in updates.items():
            if key == "settings":
                set_clauses.append("settings = ?")
                parameters.append(json.dumps(value))
            else:
                set_clauses.append(f"{key} = ?")
                parameters.append(value)
        
        set_clauses.append("updated_at = ?")
        parameters.append(datetime.utcnow().isoformat())
        parameters.append(str(tenant_id))
        
        query = f"""
        UPDATE {self.catalog}.{self.schema}.tenants
        SET {', '.join(set_clauses)}
        WHERE id = ? AND is_active = true
        """
        
        return await self.execute_command(query, parameters)
    
    # User Management
    
    async def create_user(self, user_data: Dict[str, Any]) -> UserRecord:
        """Create new user with tenant isolation"""
        user_id = str(uuid4())
        now = datetime.utcnow().isoformat()
        
        user = UserRecord(
            id=user_id,
            tenant_id=str(user_data["tenant_id"]),
            email=user_data["email"],
            password_hash=user_data["password_hash"],
            role=user_data.get("role", "student"),
            is_active=True,
            last_login=None,
            created_at=now,
            updated_at=now
        )
        
        query = f"""
        INSERT INTO {self.catalog}.{self.schema}.users
        (id, tenant_id, email, password_hash, role, is_active, last_login, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        await self.execute_command(query, [
            user.id, user.tenant_id, user.email, user.password_hash,
            user.role, user.is_active, user.last_login, user.created_at, user.updated_at
        ])
        
        return user
    
    async def get_user(self, user_id: UUID, tenant_id: UUID) -> Optional[UserRecord]:
        """Get user with tenant isolation"""
        query = f"""
        SELECT * FROM {self.catalog}.{self.schema}.users
        WHERE id = ? AND tenant_id = ? AND is_active = true
        """
        
        results = await self.execute_query(query, [str(user_id), str(tenant_id)])
        
        if not results:
            return None
        
        row = results[0]
        return UserRecord(
            id=row["id"],
            tenant_id=row["tenant_id"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            is_active=row["is_active"],
            last_login=row["last_login"],
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )
    
    async def get_user_by_email(self, email: str, tenant_id: UUID) -> Optional[UserRecord]:
        """Get user by email with tenant isolation"""
        query = f"""
        SELECT * FROM {self.catalog}.{self.schema}.users
        WHERE email = ? AND tenant_id = ? AND is_active = true
        """
        
        results = await self.execute_query(query, [email, str(tenant_id)])
        
        if not results:
            return None
        
        row = results[0]
        return UserRecord(
            id=row["id"],
            tenant_id=row["tenant_id"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            is_active=row["is_active"],
            last_login=row["last_login"],
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )
    
    # Usage Tracking
    
    async def record_usage(self, usage_data: Dict[str, Any]) -> UsageRecord:
        """Record usage metrics with tenant isolation"""
        usage_id = str(uuid4())
        now = datetime.utcnow().isoformat()
        
        usage = UsageRecord(
            id=usage_id,
            tenant_id=str(usage_data["tenant_id"]),
            user_id=str(usage_data["user_id"]) if usage_data.get("user_id") else None,
            metric_type=usage_data["metric_type"],
            value=float(usage_data["value"]),
            meta_data=usage_data.get("meta_data", {}),
            recorded_at=now
        )
        
        query = f"""
        INSERT INTO {self.catalog}.{self.schema}.usage_metrics
        (id, tenant_id, user_id, metric_type, value, meta_data, recorded_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        
        await self.execute_command(query, [
            usage.id, usage.tenant_id, usage.user_id, usage.metric_type,
            usage.value, json.dumps(usage.meta_data), usage.recorded_at
        ])
        
        return usage
    
    async def get_usage_summary(self, tenant_id: UUID, period: str = "current_month") -> Dict[str, Any]:
        """Get usage summary with tenant isolation"""
        start_date, end_date = self._get_period_dates(period)
        
        query = f"""
        SELECT 
            metric_type,
            SUM(value) as total_value,
            COUNT(*) as count
        FROM {self.catalog}.{self.schema}.usage_metrics
        WHERE tenant_id = ? 
        AND recorded_at >= ? 
        AND recorded_at <= ?
        GROUP BY metric_type
        """
        
        results = await self.execute_query(query, [str(tenant_id), start_date, end_date])
        
        summary = {
            "tenant_id": str(tenant_id),
            "period": period,
            "total_api_calls": 0,
            "total_ai_tokens": 0,
            "total_storage_bytes": 0,
            "total_sessions": 0,
            "breakdown": {}
        }
        
        for row in results:
            metric_type = row["metric_type"]
            total_value = row["total_value"]
            count = row["count"]
            
            summary["breakdown"][metric_type] = {
                "total_value": total_value,
                "count": count
            }
            
            if metric_type == "api_call":
                summary["total_api_calls"] = total_value
            elif metric_type == "ai_tokens":
                summary["total_ai_tokens"] = total_value
            elif metric_type == "storage_bytes":
                summary["total_storage_bytes"] = total_value
            elif metric_type in ["session_start", "tutoring_session"]:
                summary["total_sessions"] += total_value
        
        return summary
    
    # AI Configuration Management
    
    async def create_ai_config(self, config_data: Dict[str, Any]) -> AIConfigRecord:
        """Create AI configuration with tenant isolation"""
        config_id = str(uuid4())
        now = datetime.utcnow().isoformat()
        
        config = AIConfigRecord(
            id=config_id,
            tenant_id=str(config_data["tenant_id"]),
            gemini_model=config_data.get("gemini_model", "gemini-2.0-flash"),
            gemini_temperature=config_data.get("gemini_temperature", 0.7),
            gemini_max_tokens=config_data.get("gemini_max_tokens", 4000),
            deepgram_model=config_data.get("deepgram_model", "nova-2"),
            cartesia_voice_id=config_data.get("cartesia_voice_id"),
            hedra_character_id=config_data.get("hedra_character_id"),
            max_ai_calls_per_hour=config_data.get("max_ai_calls_per_hour", 100),
            max_tokens_per_month=config_data.get("max_tokens_per_month", 1000000),
            monthly_ai_budget=config_data.get("monthly_ai_budget", 100.0),
            custom_settings=config_data.get("custom_settings", {}),
            is_active=True,
            created_at=now,
            updated_at=now
        )
        
        query = f"""
        INSERT INTO {self.catalog}.{self.schema}.ai_configs
        (id, tenant_id, gemini_model, gemini_temperature, gemini_max_tokens, 
         deepgram_model, cartesia_voice_id, hedra_character_id, 
         max_ai_calls_per_hour, max_tokens_per_month, monthly_ai_budget,
         custom_settings, is_active, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        await self.execute_command(query, [
            config.id, config.tenant_id, config.gemini_model, config.gemini_temperature,
            config.gemini_max_tokens, config.deepgram_model, config.cartesia_voice_id,
            config.hedra_character_id, config.max_ai_calls_per_hour, config.max_tokens_per_month,
            config.monthly_ai_budget, json.dumps(config.custom_settings), config.is_active,
            config.created_at, config.updated_at
        ])
        
        return config
    
    async def get_ai_config(self, tenant_id: UUID) -> Optional[AIConfigRecord]:
        """Get AI configuration with tenant isolation"""
        query = f"""
        SELECT * FROM {self.catalog}.{self.schema}.ai_configs
        WHERE tenant_id = ? AND is_active = true
        """
        
        results = await self.execute_query(query, [str(tenant_id)])
        
        if not results:
            return None
        
        row = results[0]
        return AIConfigRecord(
            id=row["id"],
            tenant_id=row["tenant_id"],
            gemini_model=row["gemini_model"],
            gemini_temperature=row["gemini_temperature"],
            gemini_max_tokens=row["gemini_max_tokens"],
            deepgram_model=row["deepgram_model"],
            cartesia_voice_id=row["cartesia_voice_id"],
            hedra_character_id=row["hedra_character_id"],
            max_ai_calls_per_hour=row["max_ai_calls_per_hour"],
            max_tokens_per_month=row["max_tokens_per_month"],
            monthly_ai_budget=row["monthly_ai_budget"],
            custom_settings=json.loads(row["custom_settings"]) if row["custom_settings"] else {},
            is_active=row["is_active"],
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )
    
    # Analytics and Reporting
    
    async def get_tenant_analytics(self, tenant_id: UUID, period: str = "current_month") -> Dict[str, Any]:
        """Get comprehensive tenant analytics using Databricks SQL"""
        start_date, end_date = self._get_period_dates(period)
        
        # Complex analytics query leveraging Databricks capabilities
        query = f"""
        WITH daily_usage AS (
            SELECT 
                DATE(recorded_at) as usage_date,
                metric_type,
                SUM(value) as daily_value,
                COUNT(*) as daily_count
            FROM {self.catalog}.{self.schema}.usage_metrics
            WHERE tenant_id = ? 
            AND recorded_at >= ? 
            AND recorded_at <= ?
            GROUP BY DATE(recorded_at), metric_type
        ),
        user_activity AS (
            SELECT 
                user_id,
                COUNT(DISTINCT DATE(recorded_at)) as active_days,
                SUM(value) as total_usage
            FROM {self.catalog}.{self.schema}.usage_metrics
            WHERE tenant_id = ? 
            AND recorded_at >= ? 
            AND recorded_at <= ?
            AND user_id IS NOT NULL
            GROUP BY user_id
        )
        SELECT 
            'daily_usage' as metric_category,
            usage_date,
            metric_type,
            daily_value,
            daily_count
        FROM daily_usage
        UNION ALL
        SELECT 
            'user_activity' as metric_category,
            NULL as usage_date,
            user_id as metric_type,
            total_usage as daily_value,
            active_days as daily_count
        FROM user_activity
        """
        
        results = await self.execute_query(query, [
            str(tenant_id), start_date, end_date,
            str(tenant_id), start_date, end_date
        ])
        
        # Process results into structured analytics
        analytics = {
            "tenant_id": str(tenant_id),
            "period": period,
            "daily_breakdown": [],
            "user_activity": [],
            "summary": {}
        }
        
        for row in results:
            if row["metric_category"] == "daily_usage":
                analytics["daily_breakdown"].append({
                    "date": row["usage_date"],
                    "metric_type": row["metric_type"],
                    "value": row["daily_value"],
                    "count": row["daily_count"]
                })
            elif row["metric_category"] == "user_activity":
                analytics["user_activity"].append({
                    "user_id": row["metric_type"],
                    "total_usage": row["daily_value"],
                    "active_days": row["daily_count"]
                })
        
        return analytics
    
    # Advanced Analytics and ML Features
    
    async def get_cross_tenant_benchmarks(self, tenant_id: UUID, metrics: List[str] = None) -> Dict[str, Any]:
        """Get cross-tenant benchmarks with privacy protection"""
        if not metrics:
            metrics = ["avg_session_duration", "course_completion_rate", "ai_usage_efficiency"]
        
        # Get anonymized benchmarks without exposing individual tenant data
        query = f"""
        WITH tenant_metrics AS (
            SELECT 
                t.subscription_plan,
                COUNT(DISTINCT u.id) as user_count_bucket,
                AVG(s.duration_seconds) as avg_session_duration,
                COUNT(DISTINCT c.id) / COUNT(DISTINCT u.id) as courses_per_user,
                SUM(um.tokens_used) / COUNT(um.id) as avg_tokens_per_call,
                SUM(um.cost) / COUNT(DISTINCT u.id) as cost_per_user
            FROM {self.catalog}.{self.schema}.tenants t
            LEFT JOIN {self.catalog}.{self.schema}.users u ON t.id = u.tenant_id
            LEFT JOIN {self.catalog}.{self.schema}.tutoring_sessions s ON t.id = s.tenant_id 
                AND s.started_at >= current_date() - INTERVAL 30 DAYS
            LEFT JOIN {self.catalog}.{self.schema}.courses c ON t.id = c.tenant_id
            LEFT JOIN {self.catalog}.{self.schema}.usage_metrics um ON t.id = um.tenant_id 
                AND um.recorded_at >= current_date() - INTERVAL 30 DAYS
            WHERE t.is_active = true
            GROUP BY t.id, t.subscription_plan
            HAVING COUNT(DISTINCT u.id) >= 5  -- Privacy: only include tenants with 5+ users
        ),
        benchmarks AS (
            SELECT 
                subscription_plan,
                PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY avg_session_duration) as p25_session_duration,
                PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY avg_session_duration) as p50_session_duration,
                PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY avg_session_duration) as p75_session_duration,
                PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY courses_per_user) as p25_courses_per_user,
                PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY courses_per_user) as p50_courses_per_user,
                PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY courses_per_user) as p75_courses_per_user,
                PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY cost_per_user) as p25_cost_per_user,
                PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY cost_per_user) as p50_cost_per_user,
                PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY cost_per_user) as p75_cost_per_user
            FROM tenant_metrics
            GROUP BY subscription_plan
        ),
        current_tenant AS (
            SELECT 
                t.subscription_plan,
                AVG(s.duration_seconds) as current_avg_session_duration,
                COUNT(DISTINCT c.id) / COUNT(DISTINCT u.id) as current_courses_per_user,
                SUM(um.cost) / COUNT(DISTINCT u.id) as current_cost_per_user
            FROM {self.catalog}.{self.schema}.tenants t
            LEFT JOIN {self.catalog}.{self.schema}.users u ON t.id = u.tenant_id
            LEFT JOIN {self.catalog}.{self.schema}.tutoring_sessions s ON t.id = s.tenant_id 
                AND s.started_at >= current_date() - INTERVAL 30 DAYS
            LEFT JOIN {self.catalog}.{self.schema}.courses c ON t.id = c.tenant_id
            LEFT JOIN {self.catalog}.{self.schema}.usage_metrics um ON t.id = um.tenant_id 
                AND um.recorded_at >= current_date() - INTERVAL 30 DAYS
            WHERE t.id = ?
            GROUP BY t.subscription_plan
        )
        SELECT 
            b.subscription_plan,
            b.p25_session_duration,
            b.p50_session_duration,
            b.p75_session_duration,
            b.p25_courses_per_user,
            b.p50_courses_per_user,
            b.p75_courses_per_user,
            b.p25_cost_per_user,
            b.p50_cost_per_user,
            b.p75_cost_per_user,
            ct.current_avg_session_duration,
            ct.current_courses_per_user,
            ct.current_cost_per_user
        FROM benchmarks b
        JOIN current_tenant ct ON b.subscription_plan = ct.subscription_plan
        """
        
        results = await self.execute_query(query, [str(tenant_id)])
        
        if not results:
            return {"error": "Insufficient data for benchmarking"}
        
        row = results[0]
        return {
            "tenant_id": str(tenant_id),
            "subscription_plan": row["subscription_plan"],
            "benchmarks": {
                "session_duration": {
                    "p25": row["p25_session_duration"],
                    "p50": row["p50_session_duration"],
                    "p75": row["p75_session_duration"],
                    "current": row["current_avg_session_duration"],
                    "percentile_rank": self._calculate_percentile_rank(
                        row["current_avg_session_duration"],
                        [row["p25_session_duration"], row["p50_session_duration"], row["p75_session_duration"]]
                    )
                },
                "courses_per_user": {
                    "p25": row["p25_courses_per_user"],
                    "p50": row["p50_courses_per_user"],
                    "p75": row["p75_courses_per_user"],
                    "current": row["current_courses_per_user"],
                    "percentile_rank": self._calculate_percentile_rank(
                        row["current_courses_per_user"],
                        [row["p25_courses_per_user"], row["p50_courses_per_user"], row["p75_courses_per_user"]]
                    )
                },
                "cost_per_user": {
                    "p25": row["p25_cost_per_user"],
                    "p50": row["p50_cost_per_user"],
                    "p75": row["p75_cost_per_user"],
                    "current": row["current_cost_per_user"],
                    "percentile_rank": self._calculate_percentile_rank(
                        row["current_cost_per_user"],
                        [row["p25_cost_per_user"], row["p50_cost_per_user"], row["p75_cost_per_user"]]
                    )
                }
            }
        }
    
    async def get_predictive_insights(self, tenant_id: UUID) -> Dict[str, Any]:
        """Get predictive insights using Databricks ML capabilities"""
        
        # Get historical data for trend analysis
        query = f"""
        WITH daily_metrics AS (
            SELECT 
                DATE(recorded_at) as metric_date,
                COUNT(*) as daily_api_calls,
                SUM(tokens_used) as daily_tokens,
                SUM(cost) as daily_cost,
                COUNT(DISTINCT user_id) as daily_active_users
            FROM {self.catalog}.{self.schema}.usage_metrics
            WHERE tenant_id = ?
            AND recorded_at >= current_date() - INTERVAL 30 DAYS
            GROUP BY DATE(recorded_at)
            ORDER BY metric_date
        ),
        trend_analysis AS (
            SELECT 
                AVG(daily_api_calls) as avg_daily_calls,
                STDDEV(daily_api_calls) as stddev_daily_calls,
                AVG(daily_cost) as avg_daily_cost,
                STDDEV(daily_cost) as stddev_daily_cost,
                AVG(daily_active_users) as avg_daily_users,
                STDDEV(daily_active_users) as stddev_daily_users,
                -- Simple linear trend calculation
                CORR(CAST(metric_date AS LONG), daily_api_calls) as calls_trend,
                CORR(CAST(metric_date AS LONG), daily_cost) as cost_trend,
                CORR(CAST(metric_date AS LONG), daily_active_users) as users_trend
            FROM daily_metrics
        )
        SELECT * FROM trend_analysis
        """
        
        results = await self.execute_query(query, [str(tenant_id)])
        
        if not results:
            return {"error": "Insufficient data for predictions"}
        
        row = results[0]
        
        # Generate predictions based on trends
        predictions = {
            "tenant_id": str(tenant_id),
            "prediction_date": datetime.utcnow().isoformat(),
            "monthly_projections": {
                "api_calls": {
                    "current_avg": row["avg_daily_calls"] * 30 if row["avg_daily_calls"] else 0,
                    "trend_direction": "increasing" if row["calls_trend"] > 0.1 else "decreasing" if row["calls_trend"] < -0.1 else "stable",
                    "confidence": min(abs(row["calls_trend"]) * 100, 95) if row["calls_trend"] else 0
                },
                "cost": {
                    "current_avg": row["avg_daily_cost"] * 30 if row["avg_daily_cost"] else 0,
                    "trend_direction": "increasing" if row["cost_trend"] > 0.1 else "decreasing" if row["cost_trend"] < -0.1 else "stable",
                    "confidence": min(abs(row["cost_trend"]) * 100, 95) if row["cost_trend"] else 0
                },
                "active_users": {
                    "current_avg": row["avg_daily_users"] if row["avg_daily_users"] else 0,
                    "trend_direction": "increasing" if row["users_trend"] > 0.1 else "decreasing" if row["users_trend"] < -0.1 else "stable",
                    "confidence": min(abs(row["users_trend"]) * 100, 95) if row["users_trend"] else 0
                }
            },
            "recommendations": []
        }
        
        # Generate recommendations based on trends
        if row["cost_trend"] and row["cost_trend"] > 0.2:
            predictions["recommendations"].append({
                "type": "cost_optimization",
                "priority": "high",
                "message": "Cost is trending upward. Consider optimizing AI usage or reviewing rate limits."
            })
        
        if row["users_trend"] and row["users_trend"] < -0.1:
            predictions["recommendations"].append({
                "type": "user_engagement",
                "priority": "medium",
                "message": "User activity is declining. Consider engagement campaigns or feature improvements."
            })
        
        return predictions
    
    async def get_real_time_analytics(self, tenant_id: UUID) -> Dict[str, Any]:
        """Get real-time analytics using Delta Live Tables"""
        
        # Real-time metrics for the last hour
        query = f"""
        SELECT 
            COUNT(*) as requests_last_hour,
            COUNT(DISTINCT user_id) as active_users_last_hour,
            SUM(tokens_used) as tokens_last_hour,
            SUM(cost) as cost_last_hour,
            AVG(duration_seconds) as avg_response_time,
            SUM(CASE WHEN success = false THEN 1 ELSE 0 END) as errors_last_hour,
            COUNT(DISTINCT service) as services_used
        FROM {self.catalog}.{self.schema}.usage_metrics
        WHERE tenant_id = ?
        AND recorded_at >= current_timestamp() - INTERVAL 1 HOUR
        """
        
        results = await self.execute_query(query, [str(tenant_id)])
        
        if not results:
            return {"error": "No recent data available"}
        
        row = results[0]
        
        # Get service breakdown
        service_query = f"""
        SELECT 
            service,
            operation,
            COUNT(*) as requests,
            AVG(duration_seconds) as avg_duration,
            SUM(CASE WHEN success = false THEN 1 ELSE 0 END) as errors
        FROM {self.catalog}.{self.schema}.usage_metrics
        WHERE tenant_id = ?
        AND recorded_at >= current_timestamp() - INTERVAL 1 HOUR
        GROUP BY service, operation
        ORDER BY requests DESC
        """
        
        service_results = await self.execute_query(service_query, [str(tenant_id)])
        
        return {
            "tenant_id": str(tenant_id),
            "timestamp": datetime.utcnow().isoformat(),
            "last_hour_summary": {
                "total_requests": row["requests_last_hour"],
                "active_users": row["active_users_last_hour"],
                "tokens_used": row["tokens_last_hour"],
                "total_cost": float(row["cost_last_hour"]) if row["cost_last_hour"] else 0,
                "avg_response_time": row["avg_response_time"],
                "error_count": row["errors_last_hour"],
                "services_used": row["services_used"],
                "error_rate": (row["errors_last_hour"] / row["requests_last_hour"] * 100) if row["requests_last_hour"] > 0 else 0
            },
            "service_breakdown": [
                {
                    "service": result["service"],
                    "operation": result["operation"],
                    "requests": result["requests"],
                    "avg_duration": result["avg_duration"],
                    "errors": result["errors"],
                    "error_rate": (result["errors"] / result["requests"] * 100) if result["requests"] > 0 else 0
                }
                for result in service_results
            ]
        }
    
    async def create_ml_features(self, tenant_id: UUID, user_id: UUID) -> Dict[str, Any]:
        """Create ML features for personalized learning"""
        
        # Calculate learning behavior features
        query = f"""
        WITH user_sessions AS (
            SELECT 
                s.user_id,
                s.duration_seconds,
                s.total_interactions,
                s.ai_responses_count,
                s.student_questions_count,
                DATE(s.started_at) as session_date
            FROM {self.catalog}.{self.schema}.tutoring_sessions s
            WHERE s.tenant_id = ? AND s.user_id = ?
            AND s.started_at >= current_date() - INTERVAL 30 DAYS
        ),
        user_usage AS (
            SELECT 
                um.user_id,
                um.service,
                um.operation,
                COUNT(*) as usage_count,
                AVG(um.duration_seconds) as avg_duration,
                SUM(um.tokens_used) as total_tokens
            FROM {self.catalog}.{self.schema}.usage_metrics um
            WHERE um.tenant_id = ? AND um.user_id = ?
            AND um.recorded_at >= current_date() - INTERVAL 30 DAYS
            GROUP BY um.user_id, um.service, um.operation
        ),
        features AS (
            SELECT 
                ? as tenant_id,
                ? as user_id,
                -- Session-based features
                COUNT(DISTINCT us.session_date) as active_days,
                AVG(us.duration_seconds) as avg_session_duration,
                SUM(us.total_interactions) as total_interactions,
                AVG(us.ai_responses_count) as avg_ai_responses_per_session,
                AVG(us.student_questions_count) as avg_questions_per_session,
                
                -- Usage pattern features
                COUNT(DISTINCT uu.service) as services_used,
                SUM(uu.usage_count) as total_api_calls,
                AVG(uu.avg_duration) as avg_api_response_time,
                SUM(uu.total_tokens) as total_tokens_consumed,
                
                -- Engagement features
                CASE 
                    WHEN COUNT(DISTINCT us.session_date) >= 20 THEN 'high'
                    WHEN COUNT(DISTINCT us.session_date) >= 10 THEN 'medium'
                    ELSE 'low'
                END as engagement_level,
                
                -- Learning efficiency
                CASE 
                    WHEN AVG(us.student_questions_count) > AVG(us.ai_responses_count) THEN 'curious'
                    WHEN AVG(us.ai_responses_count) > AVG(us.student_questions_count) * 2 THEN 'passive'
                    ELSE 'balanced'
                END as learning_style
                
            FROM user_sessions us
            FULL OUTER JOIN user_usage uu ON us.user_id = uu.user_id
        )
        SELECT * FROM features
        """
        
        results = await self.execute_query(query, [
            str(tenant_id), str(user_id),
            str(tenant_id), str(user_id),
            str(tenant_id), str(user_id)
        ])
        
        if not results:
            return {"error": "Insufficient data for feature generation"}
        
        row = results[0]
        
        # Store features in ML features table
        features_data = {
            "tenant_id": str(tenant_id),
            "user_id": str(user_id),
            "active_days": row["active_days"] or 0,
            "avg_session_duration": row["avg_session_duration"] or 0,
            "total_interactions": row["total_interactions"] or 0,
            "avg_ai_responses_per_session": row["avg_ai_responses_per_session"] or 0,
            "avg_questions_per_session": row["avg_questions_per_session"] or 0,
            "services_used": row["services_used"] or 0,
            "total_api_calls": row["total_api_calls"] or 0,
            "avg_api_response_time": row["avg_api_response_time"] or 0,
            "total_tokens_consumed": row["total_tokens_consumed"] or 0,
            "engagement_level": row["engagement_level"] or "low",
            "learning_style": row["learning_style"] or "balanced"
        }
        
        # Store individual features
        feature_records = []
        for feature_name, feature_value in features_data.items():
            if feature_name not in ["tenant_id", "user_id", "engagement_level", "learning_style"]:
                feature_id = str(uuid4())
                feature_record = {
                    "id": feature_id,
                    "tenant_id": str(tenant_id),
                    "user_id": str(user_id),
                    "feature_type": "learning_behavior",
                    "feature_name": feature_name,
                    "feature_value": float(feature_value) if isinstance(feature_value, (int, float)) else 0.0,
                    "computed_at": datetime.utcnow().isoformat()
                }
                feature_records.append(feature_record)
        
        # Batch insert features
        if feature_records:
            insert_query = f"""
            INSERT INTO {self.catalog}.{self.schema}.ml_features
            (id, tenant_id, user_id, feature_type, feature_name, feature_value, computed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            
            for record in feature_records:
                await self.execute_command(insert_query, [
                    record["id"], record["tenant_id"], record["user_id"],
                    record["feature_type"], record["feature_name"],
                    record["feature_value"], record["computed_at"]
                ])
        
        return {
            "tenant_id": str(tenant_id),
            "user_id": str(user_id),
            "features_generated": len(feature_records),
            "features": features_data
        }
    
    def _calculate_percentile_rank(self, value: float, percentiles: List[float]) -> int:
        """Calculate percentile rank of a value"""
        if not value or not percentiles:
            return 0
        
        p25, p50, p75 = percentiles
        
        if value <= p25:
            return 25
        elif value <= p50:
            return 50
        elif value <= p75:
            return 75
        else:
            return 90  # Above 75th percentile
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
        
        return start_date.isoformat(), end_date.isoformat()
    
    async def initialize_tables(self):
        """Initialize Delta Lake tables for multi-tenant data"""
        
        # Create tenants table
        await self.execute_command(f"""
        CREATE TABLE IF NOT EXISTS {self.catalog}.{self.schema}.tenants (
            id STRING,
            name STRING,
            domain STRING,
            subscription_plan STRING,
            settings STRING,
            is_active BOOLEAN,
            created_at TIMESTAMP,
            updated_at TIMESTAMP
        ) USING DELTA
        PARTITIONED BY (subscription_plan)
        """)
        
        # Create users table
        await self.execute_command(f"""
        CREATE TABLE IF NOT EXISTS {self.catalog}.{self.schema}.users (
            id STRING,
            tenant_id STRING,
            email STRING,
            password_hash STRING,
            role STRING,
            is_active BOOLEAN,
            last_login TIMESTAMP,
            created_at TIMESTAMP,
            updated_at TIMESTAMP
        ) USING DELTA
        PARTITIONED BY (tenant_id)
        """)
        
        # Create usage_metrics table
        await self.execute_command(f"""
        CREATE TABLE IF NOT EXISTS {self.catalog}.{self.schema}.usage_metrics (
            id STRING,
            tenant_id STRING,
            user_id STRING,
            metric_type STRING,
            value DOUBLE,
            meta_data STRING,
            recorded_at TIMESTAMP
        ) USING DELTA
        PARTITIONED BY (tenant_id, DATE(recorded_at))
        """)
        
        # Create ai_configs table
        await self.execute_command(f"""
        CREATE TABLE IF NOT EXISTS {self.catalog}.{self.schema}.ai_configs (
            id STRING,
            tenant_id STRING,
            gemini_model STRING,
            gemini_temperature DOUBLE,
            gemini_max_tokens INT,
            deepgram_model STRING,
            cartesia_voice_id STRING,
            hedra_character_id STRING,
            max_ai_calls_per_hour INT,
            max_tokens_per_month BIGINT,
            monthly_ai_budget DOUBLE,
            custom_settings STRING,
            is_active BOOLEAN,
            created_at TIMESTAMP,
            updated_at TIMESTAMP
        ) USING DELTA
        PARTITIONED BY (tenant_id)
        """)
        
        print("✅ Databricks Delta Lake tables initialized successfully")

# Global instance
databricks_service = DatabricksService()