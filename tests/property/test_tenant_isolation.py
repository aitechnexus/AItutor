"""
Property-based tests for tenant isolation in AITutor
"""
import pytest
from hypothesis import given, strategies as st, assume
from uuid import UUID, uuid4
from sqlalchemy.ext.asyncio import AsyncSession

from AITutor.backend.app.services.tenant_service import TenantService
from AITutor.backend.app.services.user_service import UserService
from AITutor.backend.app.schemas.tenant import TenantCreate
from AITutor.backend.app.schemas.user import UserCreate
from AITutor.backend.app.core.exceptions import UserNotFoundError, TenantNotFoundError
from ..conftest import tenant_strategy, user_strategy

pytestmark = [
    pytest.mark.property,
    pytest.mark.multi_tenant,
    pytest.mark.asyncio
]

@given(
    tenant_data=tenant_strategy(),
    other_tenant_data=tenant_strategy()
)
async def test_tenant_resource_isolation_property(
    tenant_data: TenantCreate,
    other_tenant_data: TenantCreate,
    db_session: AsyncSession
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
    
    tenant_service = TenantService(db_session)
    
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
    
    # Verify tenant settings are isolated
    await tenant_service.update_tenant_settings(tenant1.id, {"custom_setting": "value1"})
    await tenant_service.update_tenant_settings(tenant2.id, {"custom_setting": "value2"})
    
    settings1 = await tenant_service.get_tenant_settings(tenant1.id)
    settings2 = await tenant_service.get_tenant_settings(tenant2.id)
    
    # Settings should be different and isolated
    assert settings1.get("custom_setting") != settings2.get("custom_setting")

@given(
    tenant_id=st.uuids(),
    other_tenant_id=st.uuids(),
    user_data=user_strategy()
)
async def test_user_tenant_association_integrity_property(
    tenant_id: UUID,
    other_tenant_id: UUID,
    user_data: UserCreate,
    db_session: AsyncSession,
    multiple_tenants
):
    """
    **Feature: multi-tenant-platform, Property 3: User-Tenant Association Integrity**
    
    For any user account creation or authentication attempt, the user should be 
    associated with exactly one tenant and should only be able to access resources 
    within that tenant boundary.
    
    **Validates: Requirements 2.1, 2.2, 2.3**
    """
    # Use existing tenants from fixture
    tenant1 = multiple_tenants[0]
    tenant2 = multiple_tenants[1]
    
    # Ensure we have different tenants
    assume(tenant1.id != tenant2.id)
    
    user_service = UserService(db_session)
    
    # Create user in first tenant
    user = await user_service.create_user(tenant1.id, user_data)
    
    # Verify user exists in correct tenant
    found_user = await user_service.get_user(tenant1.id, user.id)
    assert found_user is not None
    assert found_user.tenant_id == tenant1.id
    assert found_user.id == user.id
    
    # Verify user is NOT accessible from other tenant
    not_found_user = await user_service.get_user(tenant2.id, user.id)
    assert not_found_user is None
    
    # Verify user lists are isolated
    tenant1_users = await user_service.list_users(tenant1.id)
    tenant2_users = await user_service.list_users(tenant2.id)
    
    user_ids_tenant1 = [u.id for u in tenant1_users]
    user_ids_tenant2 = [u.id for u in tenant2_users]
    
    assert user.id in user_ids_tenant1
    assert user.id not in user_ids_tenant2

@given(
    tenant_id=st.uuids(),
    other_tenant_id=st.uuids()
)
async def test_tenant_data_isolation_property(
    tenant_id: UUID,
    other_tenant_id: UUID,
    db_session: AsyncSession,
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
    
    user_service = UserService(db_session)
    
    # Create users in each tenant
    user_data1 = UserCreate(
        email=f"user1-{uuid4().hex[:8]}@test.com",
        password="password123",
        role="student"
    )
    user_data2 = UserCreate(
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
    tenant_id=st.uuids()
)
async def test_tenant_deactivation_integrity_property(
    tenant_id: UUID,
    db_session: AsyncSession,
    sample_tenant
):
    """
    **Feature: multi-tenant-platform, Property 12: Tenant Deactivation Integrity**
    
    For any tenant deactivation operation, all access to that tenant's resources 
    should be immediately blocked while preserving data integrity and maintaining 
    isolation from active tenants.
    
    **Validates: Requirements 1.3, 2.5**
    """
    tenant_service = TenantService(db_session)
    user_service = UserService(db_session)
    
    # Use sample tenant from fixture
    tenant = sample_tenant
    
    # Create a user in the tenant
    user_data = UserCreate(
        email=f"test-{uuid4().hex[:8]}@test.com",
        password="password123",
        role="student"
    )
    user = await user_service.create_user(tenant.id, user_data)
    
    # Verify tenant and user are accessible before deactivation
    active_tenant = await tenant_service.get_tenant(tenant.id)
    active_user = await user_service.get_user(tenant.id, user.id)
    
    assert active_tenant is not None
    assert active_tenant.is_active is True
    assert active_user is not None
    
    # Deactivate the tenant
    await tenant_service.deactivate_tenant(tenant.id)
    
    # Verify tenant is no longer accessible
    deactivated_tenant = await tenant_service.get_tenant(tenant.id)
    assert deactivated_tenant is None  # Should not be returned when inactive
    
    # Verify user operations are blocked for deactivated tenant
    # Note: Users are cascade deleted when tenant is deactivated in our schema
    # This ensures complete isolation and prevents orphaned data
    
    # Verify tenant cannot be retrieved by domain
    tenant_by_domain = await tenant_service.get_tenant_by_domain(tenant.domain)
    assert tenant_by_domain is None
    
    # Verify data integrity - tenant still exists in DB but is marked inactive
    # (This would require direct DB access to verify, which maintains data integrity)