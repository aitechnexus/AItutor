"""
Middleware for tenant-aware request processing, usage tracking, and rate limiting
"""
import time
from typing import Callable
from fastapi import Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
from uuid import UUID
import json

from ..services.usage_tracking_service import UsageTrackingService
from ..services.rate_limiting_service import TenantRateLimitingService
from ..services.cache_service import TenantCacheService
from ..core.exceptions import RateLimitExceeded, CacheError
from ..core.database import get_db

class TenantMiddleware:
    """Middleware for tenant-aware request processing"""
    
    def __init__(self, app):
        self.app = app
        self.rate_limiter = TenantRateLimitingService()
        self.cache_service = TenantCacheService()
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        request = Request(scope, receive)
        
        # Skip middleware for health checks and static files
        if self._should_skip_middleware(request.url.path):
            await self.app(scope, receive, send)
            return
        
        start_time = time.time()
        tenant_context = None
        
        try:
            # Extract tenant context from request
            tenant_context = await self._extract_tenant_context(request)
            
            if tenant_context:
                # Check rate limits before processing request
                await self._check_rate_limits(request, tenant_context)
                
                # Add tenant context to request state
                request.state.tenant_context = tenant_context
            
            # Process the request
            response = await self._process_request(scope, receive, send, request, start_time, tenant_context)
            
        except RateLimitExceeded as e:
            response = JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "Rate limit exceeded",
                    "message": str(e),
                    "retry_after": e.retry_after
                },
                headers={"Retry-After": str(e.retry_after)} if e.retry_after else {}
            )
            await response(scope, receive, send)
            
        except HTTPException as e:
            response = JSONResponse(
                status_code=e.status_code,
                content={"error": e.detail}
            )
            await response(scope, receive, send)
            
        except Exception as e:
            response = JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"error": "Internal server error"}
            )
            await response(scope, receive, send)
    
    async def _process_request(self, scope, receive, send, request: Request, start_time: float, tenant_context):
        """Process the request and track usage"""
        
        response_captured = {}
        
        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                response_captured["status_code"] = message["status"]
                response_captured["headers"] = message.get("headers", [])
            elif message["type"] == "http.response.body":
                response_captured["body"] = message.get("body", b"")
            
            await send(message)
        
        # Process the actual request
        await self.app(scope, receive, send_wrapper)
        
        # Track usage after request completion
        if tenant_context:
            await self._track_request_usage(
                request, 
                tenant_context, 
                start_time, 
                response_captured.get("status_code", 200)
            )
    
    def _should_skip_middleware(self, path: str) -> bool:
        """Check if middleware should be skipped for this path"""
        skip_paths = [
            "/health",
            "/metrics", 
            "/docs",
            "/openapi.json",
            "/favicon.ico",
            "/static/"
        ]
        
        return any(path.startswith(skip_path) for skip_path in skip_paths)
    
    async def _extract_tenant_context(self, request: Request) -> dict:
        """Extract tenant context from request"""
        
        # Try to get tenant context from JWT token
        auth_header = request.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            # This would decode the JWT and extract tenant_id
            # For now, we'll simulate this
            try:
                # In real implementation, decode JWT here
                # payload = jwt.decode(token, secret_key, algorithms=["HS256"])
                # return payload if "tenant_id" in payload else None
                pass
            except:
                pass
        
        # Try to get tenant context from API key
        api_key = request.headers.get("x-api-key")
        if api_key:
            # This would validate API key and return tenant context
            # For now, we'll simulate this
            pass
        
        # Try to get tenant from subdomain
        host = request.headers.get("host", "")
        if "." in host:
            subdomain = host.split(".")[0]
            if subdomain != "www" and subdomain != "api":
                # This would look up tenant by subdomain
                # For now, we'll simulate this
                pass
        
        return None  # No tenant context found
    
    async def _check_rate_limits(self, request: Request, tenant_context: dict):
        """Check rate limits for the request"""
        
        tenant_id = UUID(tenant_context["tenant_id"])
        user_id = UUID(tenant_context.get("user_id")) if tenant_context.get("user_id") else None
        subscription_plan = tenant_context.get("subscription_plan", "basic")
        
        # Determine action based on endpoint
        action = self._get_action_from_path(request.url.path, request.method)
        
        if action:
            # Determine cost weight based on action
            cost_weight = self._get_cost_weight(action, request.method)
            
            result = await self.rate_limiter.check_rate_limit(
                tenant_id=tenant_id,
                action=action,
                subscription_plan=subscription_plan,
                user_id=user_id,
                cost_weight=cost_weight
            )
            
            if not result.allowed:
                raise RateLimitExceeded(
                    f"Rate limit exceeded for {action}. Limit: {result.limit}, Current: {result.current_usage}",
                    retry_after=result.retry_after,
                    limit=result.limit
                )
    
    def _get_action_from_path(self, path: str, method: str) -> str:
        """Determine rate limiting action from request path and method"""
        
        # Map API endpoints to rate limiting actions
        action_mapping = {
            "/api/v1/courses/generate": "course_generation",
            "/api/v1/avatars/generate": "avatar_generation", 
            "/api/v1/sessions": "livekit_sessions",
            "/api/v1/ai/": "ai_tokens"
        }
        
        # Check for specific endpoints
        for endpoint, action in action_mapping.items():
            if endpoint in path:
                return action
        
        # Default to API calls for all other API endpoints
        if path.startswith("/api/"):
            return "api_calls"
        
        return None
    
    def _get_cost_weight(self, action: str, method: str) -> int:
        """Get cost weight for different actions"""
        
        weights = {
            "course_generation": 10,  # Expensive AI operation
            "avatar_generation": 15,  # Very expensive operation
            "livekit_sessions": 5,    # Moderate cost
            "ai_tokens": 1,           # Per token
            "api_calls": 1            # Standard API call
        }
        
        # POST/PUT operations are typically more expensive
        multiplier = 2 if method in ["POST", "PUT", "PATCH"] else 1
        
        return weights.get(action, 1) * multiplier
    
    async def _track_request_usage(
        self, 
        request: Request, 
        tenant_context: dict, 
        start_time: float, 
        status_code: int
    ):
        """Track usage for the request"""
        
        try:
            # Get database session
            async for db in get_db():
                usage_service = UsageTrackingService(db)
                
                tenant_id = UUID(tenant_context["tenant_id"])
                user_id = UUID(tenant_context.get("user_id")) if tenant_context.get("user_id") else None
                
                response_time_ms = int((time.time() - start_time) * 1000)
                
                # Track API call
                await usage_service.record_api_call(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    endpoint=request.url.path,
                    method=request.method,
                    response_time_ms=response_time_ms,
                    status_code=status_code,
                    metadata={
                        "user_agent": request.headers.get("user-agent"),
                        "ip_address": request.client.host if request.client else None,
                        "query_params": str(request.query_params) if request.query_params else None
                    }
                )
                break
                
        except Exception as e:
            # Don't fail the request if usage tracking fails
            print(f"Failed to track usage: {e}")

class CacheMiddleware:
    """Middleware for tenant-aware caching"""
    
    def __init__(self, app):
        self.app = app
        self.cache_service = TenantCacheService()
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        request = Request(scope, receive)
        
        # Only cache GET requests
        if request.method != "GET":
            await self.app(scope, receive, send)
            return
        
        # Check if request has tenant context
        tenant_context = getattr(request.state, 'tenant_context', None)
        if not tenant_context:
            await self.app(scope, receive, send)
            return
        
        # Generate cache key
        cache_key = self._generate_cache_key(request)
        tenant_id = UUID(tenant_context["tenant_id"])
        
        try:
            # Try to get cached response
            cached_response = await self.cache_service.get(tenant_id, cache_key)
            
            if cached_response and self._is_cacheable_endpoint(request.url.path):
                # Return cached response
                response = JSONResponse(
                    content=cached_response["content"],
                    status_code=cached_response["status_code"],
                    headers={"X-Cache": "HIT"}
                )
                await response(scope, receive, send)
                return
        
        except CacheError:
            # Continue with normal processing if cache fails
            pass
        
        # Process request normally and cache response
        response_data = {}
        
        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                response_data["status_code"] = message["status"]
                response_data["headers"] = dict(message.get("headers", []))
            elif message["type"] == "http.response.body":
                body = message.get("body", b"")
                if body:
                    try:
                        response_data["content"] = json.loads(body.decode())
                    except:
                        response_data["content"] = body.decode()
            
            await send(message)
        
        await self.app(scope, receive, send_wrapper)
        
        # Cache successful responses
        if (response_data.get("status_code") == 200 and 
            "content" in response_data and 
            self._is_cacheable_endpoint(request.url.path)):
            
            try:
                cache_ttl = self._get_cache_ttl(request.url.path)
                await self.cache_service.set(
                    tenant_id, 
                    cache_key, 
                    response_data, 
                    cache_ttl
                )
            except CacheError:
                # Don't fail if caching fails
                pass
    
    def _generate_cache_key(self, request: Request) -> str:
        """Generate cache key for request"""
        
        # Include path, query parameters, and relevant headers
        key_parts = [
            request.url.path,
            str(sorted(request.query_params.items())) if request.query_params else "",
            request.headers.get("accept", ""),
        ]
        
        return "request:" + ":".join(key_parts)
    
    def _is_cacheable_endpoint(self, path: str) -> bool:
        """Check if endpoint should be cached"""
        
        cacheable_patterns = [
            "/api/v1/courses",
            "/api/v1/users/me",
            "/api/v1/tenants/me/settings"
        ]
        
        return any(pattern in path for pattern in cacheable_patterns)
    
    def _get_cache_ttl(self, path: str) -> int:
        """Get cache TTL based on endpoint"""
        
        ttl_mapping = {
            "/api/v1/courses": 1800,      # 30 minutes
            "/api/v1/users/me": 300,      # 5 minutes
            "/api/v1/tenants/me": 1800,   # 30 minutes
        }
        
        for pattern, ttl in ttl_mapping.items():
            if pattern in path:
                return ttl
        
        return 300  # Default 5 minutes