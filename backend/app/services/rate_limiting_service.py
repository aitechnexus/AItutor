"""
Tenant-aware rate limiting service with Redis sliding window implementation
"""
import time
import redis.asyncio as redis
from typing import Dict, Any, Optional, List
from uuid import UUID
from datetime import datetime, timedelta
from dataclasses import dataclass
import os
from ..core.exceptions import RateLimitExceeded, CacheError

@dataclass
class RateLimitResult:
    """Result of rate limit check"""
    allowed: bool
    limit: int
    current_usage: int
    reset_time: datetime
    retry_after: Optional[int] = None

@dataclass
class RateLimitConfig:
    """Rate limit configuration"""
    limit: int
    window_seconds: int
    burst_limit: Optional[int] = None

class TenantRateLimitingService:
    """Service for tenant-aware rate limiting using sliding window algorithm"""
    
    def __init__(self):
        self.redis_client = redis.from_url(
            os.getenv('REDIS_URL', 'redis://localhost:6379'),
            decode_responses=True
        )
        
        # Default rate limits by subscription plan
        self.default_limits = {
            "basic": {
                "api_calls": RateLimitConfig(1000, 3600),  # 1000/hour
                "course_generation": RateLimitConfig(10, 86400),  # 10/day
                "avatar_generation": RateLimitConfig(5, 86400),  # 5/day
                "ai_tokens": RateLimitConfig(100000, 2592000),  # 100k/month
                "livekit_sessions": RateLimitConfig(2, 3600),  # 2/hour
            },
            "premium": {
                "api_calls": RateLimitConfig(5000, 3600),  # 5000/hour
                "course_generation": RateLimitConfig(50, 86400),  # 50/day
                "avatar_generation": RateLimitConfig(25, 86400),  # 25/day
                "ai_tokens": RateLimitConfig(500000, 2592000),  # 500k/month
                "livekit_sessions": RateLimitConfig(5, 3600),  # 5/hour
            },
            "enterprise": {
                "api_calls": RateLimitConfig(20000, 3600),  # 20000/hour
                "course_generation": RateLimitConfig(200, 86400),  # 200/day
                "avatar_generation": RateLimitConfig(100, 86400),  # 100/day
                "ai_tokens": RateLimitConfig(2000000, 2592000),  # 2M/month
                "livekit_sessions": RateLimitConfig(10, 3600),  # 10/hour
            }
        }
    
    def _get_rate_limit_key(self, tenant_id: UUID, action: str, window_start: int) -> str:
        """Generate rate limit key for sliding window"""
        return f"rate_limit:tenant:{tenant_id}:{action}:{window_start}"
    
    def _get_user_rate_limit_key(self, tenant_id: UUID, user_id: UUID, action: str, window_start: int) -> str:
        """Generate user-specific rate limit key"""
        return f"rate_limit:tenant:{tenant_id}:user:{user_id}:{action}:{window_start}"
    
    async def get_tenant_rate_limits(self, tenant_id: UUID, subscription_plan: str) -> Dict[str, RateLimitConfig]:
        """Get rate limits for tenant based on subscription plan"""
        
        # Check for custom rate limits in database (would be implemented)
        # For now, return default limits based on subscription plan
        return self.default_limits.get(subscription_plan, self.default_limits["basic"])
    
    async def check_rate_limit(
        self, 
        tenant_id: UUID, 
        action: str, 
        subscription_plan: str,
        user_id: Optional[UUID] = None,
        cost_weight: int = 1
    ) -> RateLimitResult:
        """Check if action is within rate limits using sliding window"""
        
        rate_limits = await self.get_tenant_rate_limits(tenant_id, subscription_plan)
        
        if action not in rate_limits:
            # No rate limit configured for this action
            return RateLimitResult(
                allowed=True,
                limit=0,
                current_usage=0,
                reset_time=datetime.now()
            )
        
        config = rate_limits[action]
        current_time = int(time.time())
        window_start = current_time - (current_time % config.window_seconds)
        
        # Check tenant-level rate limit
        tenant_result = await self._check_sliding_window_limit(
            tenant_id, action, config, window_start, cost_weight
        )
        
        if not tenant_result.allowed:
            return tenant_result
        
        # Check user-level rate limit if user_id provided
        if user_id:
            user_result = await self._check_user_rate_limit(
                tenant_id, user_id, action, config, window_start, cost_weight
            )
            if not user_result.allowed:
                return user_result
        
        # Record the usage
        await self._record_usage(tenant_id, action, window_start, cost_weight, user_id)
        
        return tenant_result
    
    async def _check_sliding_window_limit(
        self, 
        tenant_id: UUID, 
        action: str, 
        config: RateLimitConfig,
        window_start: int,
        cost_weight: int
    ) -> RateLimitResult:
        """Check rate limit using sliding window algorithm"""
        
        try:
            # Get current window usage
            current_key = self._get_rate_limit_key(tenant_id, action, window_start)
            current_usage = await self.redis_client.get(current_key)
            current_usage = int(current_usage) if current_usage else 0
            
            # Get previous window usage for sliding calculation
            prev_window_start = window_start - config.window_seconds
            prev_key = self._get_rate_limit_key(tenant_id, action, prev_window_start)
            prev_usage = await self.redis_client.get(prev_key)
            prev_usage = int(prev_usage) if prev_usage else 0
            
            # Calculate sliding window usage
            current_time = int(time.time())
            window_progress = (current_time - window_start) / config.window_seconds
            sliding_usage = int(prev_usage * (1 - window_progress) + current_usage)
            
            # Check if adding this request would exceed limit
            projected_usage = sliding_usage + cost_weight
            
            reset_time = datetime.fromtimestamp(window_start + config.window_seconds)
            
            if projected_usage > config.limit:
                retry_after = int((window_start + config.window_seconds) - current_time)
                return RateLimitResult(
                    allowed=False,
                    limit=config.limit,
                    current_usage=sliding_usage,
                    reset_time=reset_time,
                    retry_after=max(retry_after, 1)
                )
            
            return RateLimitResult(
                allowed=True,
                limit=config.limit,
                current_usage=sliding_usage,
                reset_time=reset_time
            )
            
        except Exception as e:
            raise CacheError(f"Failed to check rate limit for tenant {tenant_id}: {str(e)}")
    
    async def _check_user_rate_limit(
        self, 
        tenant_id: UUID, 
        user_id: UUID, 
        action: str, 
        config: RateLimitConfig,
        window_start: int,
        cost_weight: int
    ) -> RateLimitResult:
        """Check user-specific rate limits (typically more restrictive)"""
        
        # User limits are typically 10% of tenant limits to prevent abuse
        user_limit = max(1, config.limit // 10)
        
        try:
            current_key = self._get_user_rate_limit_key(tenant_id, user_id, action, window_start)
            current_usage = await self.redis_client.get(current_key)
            current_usage = int(current_usage) if current_usage else 0
            
            projected_usage = current_usage + cost_weight
            reset_time = datetime.fromtimestamp(window_start + config.window_seconds)
            
            if projected_usage > user_limit:
                current_time = int(time.time())
                retry_after = int((window_start + config.window_seconds) - current_time)
                return RateLimitResult(
                    allowed=False,
                    limit=user_limit,
                    current_usage=current_usage,
                    reset_time=reset_time,
                    retry_after=max(retry_after, 1)
                )
            
            return RateLimitResult(
                allowed=True,
                limit=user_limit,
                current_usage=current_usage,
                reset_time=reset_time
            )
            
        except Exception as e:
            raise CacheError(f"Failed to check user rate limit: {str(e)}")
    
    async def _record_usage(
        self, 
        tenant_id: UUID, 
        action: str, 
        window_start: int, 
        cost_weight: int,
        user_id: Optional[UUID] = None
    ):
        """Record usage in current window"""
        
        try:
            # Record tenant usage
            tenant_key = self._get_rate_limit_key(tenant_id, action, window_start)
            await self.redis_client.incrby(tenant_key, cost_weight)
            await self.redis_client.expire(tenant_key, 7200)  # 2 hours TTL
            
            # Record user usage if provided
            if user_id:
                user_key = self._get_user_rate_limit_key(tenant_id, user_id, action, window_start)
                await self.redis_client.incrby(user_key, cost_weight)
                await self.redis_client.expire(user_key, 7200)  # 2 hours TTL
                
        except Exception as e:
            # Don't fail the request if we can't record usage
            pass
    
    async def get_current_usage(
        self, 
        tenant_id: UUID, 
        action: str, 
        subscription_plan: str,
        user_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """Get current usage statistics"""
        
        rate_limits = await self.get_tenant_rate_limits(tenant_id, subscription_plan)
        
        if action not in rate_limits:
            return {"error": f"No rate limit configured for action: {action}"}
        
        config = rate_limits[action]
        current_time = int(time.time())
        window_start = current_time - (current_time % config.window_seconds)
        
        try:
            # Get tenant usage
            tenant_key = self._get_rate_limit_key(tenant_id, action, window_start)
            tenant_usage = await self.redis_client.get(tenant_key)
            tenant_usage = int(tenant_usage) if tenant_usage else 0
            
            result = {
                "tenant_id": tenant_id,
                "action": action,
                "tenant_usage": tenant_usage,
                "tenant_limit": config.limit,
                "window_seconds": config.window_seconds,
                "reset_time": datetime.fromtimestamp(window_start + config.window_seconds).isoformat()
            }
            
            # Get user usage if requested
            if user_id:
                user_key = self._get_user_rate_limit_key(tenant_id, user_id, action, window_start)
                user_usage = await self.redis_client.get(user_key)
                user_usage = int(user_usage) if user_usage else 0
                user_limit = max(1, config.limit // 10)
                
                result.update({
                    "user_id": user_id,
                    "user_usage": user_usage,
                    "user_limit": user_limit
                })
            
            return result
            
        except Exception as e:
            raise CacheError(f"Failed to get current usage for tenant {tenant_id}: {str(e)}")
    
    async def reset_rate_limit(self, tenant_id: UUID, action: str, user_id: Optional[UUID] = None):
        """Reset rate limit for tenant/user (admin operation)"""
        
        current_time = int(time.time())
        
        # Reset current and previous windows
        for offset in [0, -3600, -86400]:  # Current, 1 hour ago, 1 day ago
            window_start = current_time - (current_time % 3600) + offset
            
            tenant_key = self._get_rate_limit_key(tenant_id, action, window_start)
            await self.redis_client.delete(tenant_key)
            
            if user_id:
                user_key = self._get_user_rate_limit_key(tenant_id, user_id, action, window_start)
                await self.redis_client.delete(user_key)
    
    async def get_tenant_rate_limit_stats(self, tenant_id: UUID, subscription_plan: str) -> Dict[str, Any]:
        """Get comprehensive rate limit statistics for tenant"""
        
        rate_limits = await self.get_tenant_rate_limits(tenant_id, subscription_plan)
        stats = {
            "tenant_id": tenant_id,
            "subscription_plan": subscription_plan,
            "actions": {}
        }
        
        for action in rate_limits.keys():
            usage_stats = await self.get_current_usage(tenant_id, action, subscription_plan)
            stats["actions"][action] = usage_stats
        
        return stats