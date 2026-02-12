"""
Property-based tests for multi-tenant services
"""
import pytest
from hypothesis import given, strategies as st, assume
from uuid import UUID, uuid4
from decimal import Decimal

from backend.app.services.cache_service import TenantCacheService
from backend.app.services.rate_limiting_service import TenantRateLimitingService
from backend.app.services.storage_service import TenantStorageService
from backend.app.services.usage_tracking_service import UsageTrackingService

pytestmark = [
    pytest.mark.property,
    pytest.mark.multi_tenant,
    pytest.mark.asyncio
]

@given(
    tenant_id=st.uuids(),
    other_tenant_id=st.uuids(),
    cache_key=st.text(min_size=1, max_size=50),
    cache_value=st.text(min_size=1, max_size=100)
)
async def test_cache_tenant_isolation_property(
    tenant_id: UUID,
    other_tenant_id: UUID,
    cache_key: str,
    cache_value: str
):
    """
    **Feature: multi-tenant-platform, Property 11: Cache Tenant Isolation**
    
    For any cached data or caching operation, the cache keys and data should be 
    tenant-specific to prevent cross-tenant data leakage through the caching layer.
    
    **Validates: Requirements 10.2**
    """
    # Ensure we have different tenants
    assume(tenant_id != other_tenant_id)
    
    cache_service = TenantCacheService()
    
    # Set value for first tenant
    await cache_service.set(tenant_id, cache_key, cache_value)
    
    # Verify value exists for first tenant
    retrieved_value = await cache_service.get(tenant_id, cache_key)
    assert retrieved_value == cache_value
    
    # Verify value does NOT exist for other tenant
    other_value = await cache_service.get(other_tenant_id, cache_key)
    assert other_value is None
    
    # Verify cache keys are isolated
    tenant1_keys = await cache_service.get_keys(tenant_id)
    tenant2_keys = await cache_service.get_keys(other_tenant_id)
    
    assert cache_key in tenant1_keys
    assert cache_key not in tenant2_keys