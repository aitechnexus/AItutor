"""
Property-based tests for tenant isolation in AITutor
"""
import pytest
from hypothesis import given, strategies as st, assume
from uuid import UUID, uuid4

# Import mock services from conftest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from conftest import MockTenantService, MockUserService, MockTenantCreate, MockUserCreate

pytestmark = [
    pytest.mark.asyncio
]

@given(
    tenant_data=st.builds(MockTenantCreate,
        name=st.text(min_size=3, max_size=50),
        domain=st.text(min_size=3, max_size=20).filter(lambda x: x.isalnum()),
        subscription_plan=st.sampled_from(["basic", "premium", "enterprise"])
    ),
    other_tenant_data=st.builds(MockTenantCreate,
        name=st.text(min_size=3, max_size=50),
        domain=st.text(min_size=3, max_size=20).filter(lambda x: x.isalnum()),
        subscription_plan=st.sampled_from(["basic", "premium", "enterprise"])
    )
)
async def test_tenant_resource_isolation_property(
    tenant_data,
    other_tenant_data,
    db_session
):
    """
    **Feature: multi-tenant-platform, Property 2: Tenant Resource Isolation**
    
    For any tenant creation or configuration operation, the resulting tenant 
    should have completely isolated resources with unique identifiers that 
    don't conflict with other tenants.
    
    **Validates: Requirements 1.1, 1.4, 1.5**
    """
    # Ensure we have different tenant domains
    assume(tenant_data.domain != other_tenant_data.domain)
    
    tenant_service = MockTenantService(db_session)
    
    # Create first tenant
    tenant1 = await tenant_service.create_tenant(tenant_data)
    
    # Create second tenant
    tenant2 = await tenant_service.create_tenant(other_tenant_data)
    
    # Verify tenants have unique IDs
    assert tenant1.id != tenant2.id
    
    # Verify tenants have unique domains
    assert tenant1.domain != tenant2.domain
    
    # Verify each tenant can be retrieved independently
    retrieved_tenant1 = await tenant_service.get_tenant(tenant1.id)
    retrieved_tenant2 = await tenant_service.get_tenant(tenant2.id)
    
    assert retrieved_tenant1 is not None
    assert retrieved_tenant2 is not None
    assert retrieved_tenant1.id == tenant1.id
    assert retrieved_tenant2.id == tenant2.id

async def test_tenant_data_isolation_property(
    db_session,
    multiple_tenants
):
    """
    **Feature: multi-tenant-platform, Property 1: Tenant Data Isolation**
    
    For any two different tenants and any data operation, data belonging to one 
    tenant should never be accessible to users or processes operating in the 
    context of another tenant.
    
    **Validates: Requirements 1.2, 2.4, 3.2, 6.2, 7.1**
    """
    # Use existing tenants from fixture
    tenant1 = multiple_tenants[0]
    tenant2 = multiple_tenants[1]
    
    # Ensure we have different tenants
    assume(tenant1.id != tenant2.id)
    
    user_service = MockUserService(db_session)
    
    # Create users in each tenant
    user_data1 = MockUserCreate(
        email=f"user1-{uuid4().hex[:8]}@test.com",
        password="password123",
        role="student"
    )
    user_data2 = MockUserCreate(
        email=f"user2-{uuid4().hex[:8]}@test.com",
        password="password123",
        role="student"
    )
    
    user1 = await user_service.create_user(tenant1.id, user_data1)
    user2 = await user_service.create_user(tenant2.id, user_data2)
    
    # Verify complete data isolation
    
    # User1 should only be accessible from tenant1
    found_user1_in_tenant1 = await user_service.get_user(tenant1.id, user1.id)
    found_user1_in_tenant2 = await user_service.get_user(tenant2.id, user1.id)
    
    assert found_user1_in_tenant1 is not None
    assert found_user1_in_tenant2 is None
    
    # User2 should only be accessible from tenant2
    found_user2_in_tenant1 = await user_service.get_user(tenant1.id, user2.id)
    found_user2_in_tenant2 = await user_service.get_user(tenant2.id, user2.id)
    
    assert found_user2_in_tenant1 is None
    assert found_user2_in_tenant2 is not None
    
    # User lists should be completely isolated
    tenant1_users = await user_service.list_users(tenant1.id)
    tenant2_users = await user_service.list_users(tenant2.id)
    
    tenant1_user_ids = {u.id for u in tenant1_users}
    tenant2_user_ids = {u.id for u in tenant2_users}
    
    # No overlap between tenant user lists
    assert len(tenant1_user_ids.intersection(tenant2_user_ids)) == 0
    
    # Each user appears only in their own tenant
    assert user1.id in tenant1_user_ids
    assert user1.id not in tenant2_user_ids
    assert user2.id in tenant2_user_ids
    assert user2.id not in tenant1_user_ids

@given(
    file_paths=st.lists(st.text(min_size=5, max_size=50), min_size=1, max_size=5)
)
async def test_storage_isolation_property(
    file_paths,
    multiple_tenants
):
    """
    **Feature: multi-tenant-platform, Property 4: Storage Isolation**
    
    For any file storage operation, files belonging to one tenant should be 
    completely isolated from other tenants with tenant-prefixed paths.
    
    **Validates: Requirements 3.1, 3.2, 6.1**
    """
    from AITutor.backend.app.services.storage_service import TenantStorageService
    
    storage_service = TenantStorageService()
    
    # Use existing tenants from fixture
    tenant1 = multiple_tenants[0]
    tenant2 = multiple_tenants[1]
    
    # Ensure we have different tenants
    assume(tenant1.id != tenant2.id)
    
    # Test storage path isolation for each file path
    for file_path in file_paths:
        # Clean the file path
        clean_path = file_path.strip().replace('/', '_').replace('\\', '_')
        assume(len(clean_path) > 0)
        
        # Generate tenant-specific paths
        tenant1_path = storage_service._get_tenant_path(tenant1.id, clean_path)
        tenant2_path = storage_service._get_tenant_path(tenant2.id, clean_path)
        
        # Verify paths are different
        assert tenant1_path != tenant2_path
        
        # Verify tenant isolation in paths
        assert f"tenants/{tenant1.id}" in tenant1_path
        assert f"tenants/{tenant2.id}" in tenant2_path
        
        # Verify no cross-tenant contamination
        assert str(tenant1.id) not in tenant2_path
        assert str(tenant2.id) not in tenant1_path
        
        # Verify file path is preserved
        assert clean_path in tenant1_path
        assert clean_path in tenant2_path

@given(
    cache_keys=st.lists(st.text(min_size=3, max_size=30), min_size=1, max_size=5)
)
async def test_cache_isolation_property(
    cache_keys,
    multiple_tenants
):
    """
    **Feature: multi-tenant-platform, Property 5: Cache Isolation**
    
    For any caching operation, cache entries should be completely isolated 
    per tenant with tenant-prefixed keys.
    
    **Validates: Requirements 4.1, 4.2**
    """
    from AITutor.backend.app.services.cache_service import TenantCacheService
    
    cache_service = TenantCacheService()
    
    # Use existing tenants from fixture
    tenant1 = multiple_tenants[0]
    tenant2 = multiple_tenants[1]
    
    # Ensure we have different tenants
    assume(tenant1.id != tenant2.id)
    
    # Test cache key isolation for each key
    for cache_key in cache_keys:
        # Clean the cache key
        clean_key = cache_key.strip().replace(' ', '_')
        assume(len(clean_key) > 0)
        
        # Generate tenant-specific cache keys
        tenant1_key = cache_service._get_tenant_key(tenant1.id, clean_key)
        tenant2_key = cache_service._get_tenant_key(tenant2.id, clean_key)
        
        # Verify keys are different
        assert tenant1_key != tenant2_key
        
        # Verify tenant isolation in keys
        assert f"tenant:{tenant1.id}" in tenant1_key
        assert f"tenant:{tenant2.id}" in tenant2_key
        
        # Verify no cross-tenant contamination
        assert str(tenant1.id) not in tenant2_key
        assert str(tenant2.id) not in tenant1_key
        
        # Verify original key is preserved
        assert clean_key in tenant1_key
        assert clean_key in tenant2_key

@given(
    actions=st.lists(st.sampled_from(["api_calls", "course_generation", "avatar_generation"]), min_size=1, max_size=3)
)
async def test_rate_limiting_isolation_property(
    actions,
    multiple_tenants
):
    """
    **Feature: multi-tenant-platform, Property 6: Rate Limiting Isolation**
    
    For any rate limiting operation, limits should be enforced independently 
    per tenant without affecting other tenants.
    
    **Validates: Requirements 5.1, 5.2, 5.3**
    """
    from AITutor.backend.app.services.rate_limiting_service import TenantRateLimitingService
    
    rate_limiter = TenantRateLimitingService()
    
    # Use existing tenants from fixture
    tenant1 = multiple_tenants[0]
    tenant2 = multiple_tenants[1]
    
    # Ensure we have different tenants
    assume(tenant1.id != tenant2.id)
    
    # Test rate limiting isolation for each action
    for action in actions:
        window_start = 1640995200  # Fixed timestamp for testing
        
        # Generate tenant-specific rate limit keys
        tenant1_key = rate_limiter._get_rate_limit_key(tenant1.id, action, window_start)
        tenant2_key = rate_limiter._get_rate_limit_key(tenant2.id, action, window_start)
        
        # Verify keys are different
        assert tenant1_key != tenant2_key
        
        # Verify tenant isolation in keys
        assert str(tenant1.id) in tenant1_key
        assert str(tenant2.id) in tenant2_key
        
        # Verify no cross-tenant contamination
        assert str(tenant1.id) not in tenant2_key
        assert str(tenant2.id) not in tenant1_key
        
        # Verify action and window are preserved
        assert action in tenant1_key
        assert action in tenant2_key
        assert str(window_start) in tenant1_key
        assert str(window_start) in tenant2_key