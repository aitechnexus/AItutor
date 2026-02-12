"""
Tenant-aware caching service with Redis integration
"""
import json
import redis.asyncio as redis
from typing import Optional, Any, Dict, List
from uuid import UUID
from datetime import timedelta
import os
from ..core.exceptions import CacheError

class TenantCacheService:
    """Service for tenant-isolated caching operations"""
    
    def __init__(self):
        self.redis_client = redis.from_url(
            os.getenv('REDIS_URL', 'redis://localhost:6379'),
            decode_responses=True
        )
    
    def _get_tenant_key(self, tenant_id: UUID, key: str) -> str:
        """Generate tenant-specific cache key"""
        return f"tenant:{tenant_id}:{key}"
    
    async def set(
        self, 
        tenant_id: UUID, 
        key: str, 
        value: Any, 
        ttl: Optional[int] = None
    ) -> bool:
        """Set value in tenant-isolated cache"""
        
        tenant_key = self._get_tenant_key(tenant_id, key)
        
        try:
            # Serialize complex objects to JSON
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            elif not isinstance(value, (str, int, float, bool)):
                value = str(value)
            
            if ttl:
                await self.redis_client.setex(tenant_key, ttl, value)
            else:
                await self.redis_client.set(tenant_key, value)
            
            return True
            
        except Exception as e:
            raise CacheError(f"Failed to set cache for tenant {tenant_id}: {str(e)}")
    
    async def get(self, tenant_id: UUID, key: str) -> Optional[Any]:
        """Get value from tenant-isolated cache"""
        
        tenant_key = self._get_tenant_key(tenant_id, key)
        
        try:
            value = await self.redis_client.get(tenant_key)
            
            if value is None:
                return None
            
            # Try to deserialize JSON
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
                
        except Exception as e:
            raise CacheError(f"Failed to get cache for tenant {tenant_id}: {str(e)}")
    
    async def delete(self, tenant_id: UUID, key: str) -> bool:
        """Delete value from tenant-isolated cache"""
        
        tenant_key = self._get_tenant_key(tenant_id, key)
        
        try:
            result = await self.redis_client.delete(tenant_key)
            return result > 0
            
        except Exception as e:
            raise CacheError(f"Failed to delete cache for tenant {tenant_id}: {str(e)}")
    
    async def exists(self, tenant_id: UUID, key: str) -> bool:
        """Check if key exists in tenant-isolated cache"""
        
        tenant_key = self._get_tenant_key(tenant_id, key)
        
        try:
            result = await self.redis_client.exists(tenant_key)
            return result > 0
            
        except Exception as e:
            raise CacheError(f"Failed to check cache existence for tenant {tenant_id}: {str(e)}")
    
    async def increment(self, tenant_id: UUID, key: str, amount: int = 1) -> int:
        """Increment numeric value in tenant-isolated cache"""
        
        tenant_key = self._get_tenant_key(tenant_id, key)
        
        try:
            return await self.redis_client.incrby(tenant_key, amount)
            
        except Exception as e:
            raise CacheError(f"Failed to increment cache for tenant {tenant_id}: {str(e)}")
    
    async def expire(self, tenant_id: UUID, key: str, ttl: int) -> bool:
        """Set expiration for tenant-isolated cache key"""
        
        tenant_key = self._get_tenant_key(tenant_id, key)
        
        try:
            result = await self.redis_client.expire(tenant_key, ttl)
            return result
            
        except Exception as e:
            raise CacheError(f"Failed to set expiration for tenant {tenant_id}: {str(e)}")
    
    async def get_keys(self, tenant_id: UUID, pattern: str = "*") -> List[str]:
        """Get all keys matching pattern for tenant"""
        
        tenant_pattern = self._get_tenant_key(tenant_id, pattern)
        
        try:
            keys = await self.redis_client.keys(tenant_pattern)
            # Remove tenant prefix from returned keys
            tenant_prefix = f"tenant:{tenant_id}:"
            return [key.replace(tenant_prefix, "", 1) for key in keys]
            
        except Exception as e:
            raise CacheError(f"Failed to get keys for tenant {tenant_id}: {str(e)}")
    
    async def clear_tenant_cache(self, tenant_id: UUID) -> int:
        """Clear all cache entries for a tenant"""
        
        tenant_pattern = f"tenant:{tenant_id}:*"
        
        try:
            keys = await self.redis_client.keys(tenant_pattern)
            if keys:
                return await self.redis_client.delete(*keys)
            return 0
            
        except Exception as e:
            raise CacheError(f"Failed to clear cache for tenant {tenant_id}: {str(e)}")
    
    # Specialized caching methods for common use cases
    
    async def cache_course_content(
        self, 
        tenant_id: UUID, 
        course_id: UUID, 
        content: Dict[str, Any],
        ttl: int = 3600
    ) -> bool:
        """Cache course content with tenant isolation"""
        
        key = f"course:{course_id}:content"
        return await self.set(tenant_id, key, content, ttl)
    
    async def get_cached_course_content(
        self, 
        tenant_id: UUID, 
        course_id: UUID
    ) -> Optional[Dict[str, Any]]:
        """Get cached course content"""
        
        key = f"course:{course_id}:content"
        return await self.get(tenant_id, key)
    
    async def cache_user_session(
        self, 
        tenant_id: UUID, 
        user_id: UUID, 
        session_data: Dict[str, Any],
        ttl: int = 1800  # 30 minutes
    ) -> bool:
        """Cache user session data"""
        
        key = f"user:{user_id}:session"
        return await self.set(tenant_id, key, session_data, ttl)
    
    async def get_cached_user_session(
        self, 
        tenant_id: UUID, 
        user_id: UUID
    ) -> Optional[Dict[str, Any]]:
        """Get cached user session data"""
        
        key = f"user:{user_id}:session"
        return await self.get(tenant_id, key)
    
    async def cache_ai_response(
        self, 
        tenant_id: UUID, 
        prompt_hash: str, 
        response: Dict[str, Any],
        ttl: int = 7200  # 2 hours
    ) -> bool:
        """Cache AI service response"""
        
        key = f"ai:response:{prompt_hash}"
        return await self.set(tenant_id, key, response, ttl)
    
    async def get_cached_ai_response(
        self, 
        tenant_id: UUID, 
        prompt_hash: str
    ) -> Optional[Dict[str, Any]]:
        """Get cached AI service response"""
        
        key = f"ai:response:{prompt_hash}"
        return await self.get(tenant_id, key)
    
    async def cache_tenant_settings(
        self, 
        tenant_id: UUID, 
        settings: Dict[str, Any],
        ttl: int = 1800  # 30 minutes
    ) -> bool:
        """Cache tenant settings"""
        
        key = "settings"
        return await self.set(tenant_id, key, settings, ttl)
    
    async def get_cached_tenant_settings(
        self, 
        tenant_id: UUID
    ) -> Optional[Dict[str, Any]]:
        """Get cached tenant settings"""
        
        key = "settings"
        return await self.get(tenant_id, key)
    
    async def get_cache_stats(self, tenant_id: UUID) -> Dict[str, Any]:
        """Get cache statistics for tenant"""
        
        try:
            keys = await self.get_keys(tenant_id)
            
            stats = {
                "tenant_id": tenant_id,
                "total_keys": len(keys),
                "key_types": {},
                "memory_usage_estimate": 0
            }
            
            # Analyze key types
            for key in keys:
                key_type = key.split(':')[0] if ':' in key else 'other'
                stats["key_types"][key_type] = stats["key_types"].get(key_type, 0) + 1
            
            return stats
            
        except Exception as e:
            raise CacheError(f"Failed to get cache stats for tenant {tenant_id}: {str(e)}")