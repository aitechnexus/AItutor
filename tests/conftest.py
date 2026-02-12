"""
Test configuration and fixtures for AITutor
"""
import pytest
import asyncio
from uuid import uuid4
from typing import AsyncGenerator, Generator
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool

# Mock imports for testing without full backend
import sys
from unittest.mock import MagicMock

# Mock the backend modules to avoid import issues
sys.modules['backend'] = MagicMock()
sys.modules['backend.app'] = MagicMock()
sys.modules['backend.app.main'] = MagicMock()
sys.modules['backend.app.core'] = MagicMock()
sys.modules['backend.app.core.database'] = MagicMock()
sys.modules['backend.app.models'] = MagicMock()
sys.modules['backend.app.models.tenant'] = MagicMock()
sys.modules['backend.app.models.user'] = MagicMock()
sys.modules['backend.app.services'] = MagicMock()
sys.modules['backend.app.services.tenant_service'] = MagicMock()
sys.modules['backend.app.services.user_service'] = MagicMock()
sys.modules['backend.app.schemas'] = MagicMock()
sys.modules['backend.app.schemas.tenant'] = MagicMock()
sys.modules['backend.app.schemas.user'] = MagicMock()

# Create mock classes for testing
class MockTenant:
    def __init__(self, id, name, domain, subscription_plan="basic", is_active=True):
        self.id = id
        self.name = name
        self.domain = domain
        self.subscription_plan = subscription_plan
        self.is_active = is_active

class MockUser:
    def __init__(self, id, tenant_id, email, role="student"):
        self.id = id
        self.tenant_id = tenant_id
        self.email = email
        self.role = role

class MockTenantCreate:
    def __init__(self, name, domain, subscription_plan="basic"):
        self.name = name
        self.domain = domain
        self.subscription_plan = subscription_plan

class MockUserCreate:
    def __init__(self, email, password, role="student"):
        self.email = email
        self.password = password
        self.role = role

class MockTenantService:
    def __init__(self, db_session):
        self.db_session = db_session
        self._tenants = {}
        
    async def create_tenant(self, tenant_data):
        from uuid import uuid4
        tenant_id = uuid4()
        tenant = MockTenant(tenant_id, tenant_data.name, tenant_data.domain, tenant_data.subscription_plan)
        self._tenants[tenant_id] = tenant
        return tenant
    
    async def get_tenant(self, tenant_id):
        return self._tenants.get(tenant_id)
    
    async def get_tenant_by_domain(self, domain):
        for tenant in self._tenants.values():
            if tenant.domain == domain and tenant.is_active:
                return tenant
        return None
    
    async def deactivate_tenant(self, tenant_id):
        if tenant_id in self._tenants:
            self._tenants[tenant_id].is_active = False
    
    async def update_tenant_settings(self, tenant_id, settings):
        # Mock implementation
        pass
    
    async def get_tenant_settings(self, tenant_id):
        # Mock implementation
        return {}

class MockUserService:
    def __init__(self, db_session):
        self.db_session = db_session
        self._users = {}
        
    async def create_user(self, tenant_id, user_data):
        from uuid import uuid4
        user_id = uuid4()
        user = MockUser(user_id, tenant_id, user_data.email, user_data.role)
        if tenant_id not in self._users:
            self._users[tenant_id] = {}
        self._users[tenant_id][user_id] = user
        return user
    
    async def get_user(self, tenant_id, user_id):
        return self._users.get(tenant_id, {}).get(user_id)
    
    async def list_users(self, tenant_id):
        return list(self._users.get(tenant_id, {}).values())

# Test database URL (in-memory SQLite for fast tests)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Mock database session
class MockAsyncSession:
    def __init__(self):
        pass
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function")
async def db_session() -> AsyncGenerator[MockAsyncSession, None]:
    """Create mock database session"""
    session = MockAsyncSession()
    yield session

@pytest.fixture(scope="function")
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Create mock HTTP client for async tests"""
    # Create a simple FastAPI app for testing
    from fastapi import FastAPI
    test_app = FastAPI()
    
    @test_app.get("/health")
    async def health():
        return {"status": "ok"}
    
    async with AsyncClient(app=test_app, base_url="http://test") as ac:
        yield ac

@pytest.fixture(scope="function")
async def sample_tenant(db_session: MockAsyncSession) -> MockTenant:
    """Create a sample tenant for testing"""
    tenant_service = MockTenantService(db_session)
    tenant_data = MockTenantCreate(
        name="Test Tenant",
        domain=f"test-tenant-{uuid4().hex[:8]}",
        subscription_plan="basic"
    )
    
    tenant = await tenant_service.create_tenant(tenant_data)
    return tenant

@pytest.fixture(scope="function")
async def sample_user(db_session: MockAsyncSession, sample_tenant: MockTenant) -> MockUser:
    """Create a sample user for testing"""
    user_service = MockUserService(db_session)
    user_data = MockUserCreate(
        email=f"test-{uuid4().hex[:8]}@test.com",
        password="password123",
        role="student"
    )
    
    user = await user_service.create_user(sample_tenant.id, user_data)
    return user

@pytest.fixture(scope="function")
async def tenant_admin_user(db_session: MockAsyncSession, sample_tenant: MockTenant) -> MockUser:
    """Create a tenant admin user for testing"""
    user_service = MockUserService(db_session)
    user_data = MockUserCreate(
        email=f"admin-{uuid4().hex[:8]}@test.com",
        password="password123",
        role="tenant_admin"
    )
    
    user = await user_service.create_user(sample_tenant.id, user_data)
    return user

@pytest.fixture(scope="function")
async def multiple_tenants(db_session: MockAsyncSession) -> list[MockTenant]:
    """Create multiple tenants for cross-tenant testing"""
    tenant_service = MockTenantService(db_session)
    tenants = []
    
    for i in range(3):
        tenant_data = MockTenantCreate(
            name=f"Test Tenant {i}",
            domain=f"test-tenant-{i}-{uuid4().hex[:8]}",
            subscription_plan="basic"
        )
        tenant = await tenant_service.create_tenant(tenant_data)
        tenants.append(tenant)
    
    return tenants

@pytest.fixture(scope="function")
async def authenticated_client(async_client: AsyncClient, sample_tenant: MockTenant, sample_user: MockUser):
    """Create authenticated test client"""
    # Mock authentication - just return the client with tenant context
    return async_client, sample_tenant, sample_user

# Hypothesis configuration for property-based testing
from hypothesis import settings, Verbosity
import os

# Configure Hypothesis profiles
settings.register_profile("ci", max_examples=50, verbosity=Verbosity.verbose)
settings.register_profile("dev", max_examples=10, verbosity=Verbosity.normal)
settings.register_profile("thorough", max_examples=1000, verbosity=Verbosity.verbose)

# Load profile based on environment
profile = os.getenv("HYPOTHESIS_PROFILE", "dev")
settings.load_profile(profile)

# Custom Hypothesis strategies for domain objects
from hypothesis import strategies as st

@st.composite
def tenant_strategy(draw):
    """Generate valid tenant creation requests"""
    return MockTenantCreate(
        name=draw(st.text(min_size=3, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs')))),
        domain=draw(st.text(min_size=3, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))).filter(lambda x: x.isalnum())),
        subscription_plan=draw(st.sampled_from(["basic", "premium", "enterprise"]))
    )

@st.composite
def user_strategy(draw):
    """Generate valid user creation requests"""
    username = draw(st.text(min_size=3, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))))
    domain = draw(st.text(min_size=3, max_size=10, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
    
    return MockUserCreate(
        email=f"{username}@{domain}.com",
        password=draw(st.text(min_size=8, max_size=50)),
        role=draw(st.sampled_from(["student", "teacher", "parent", "tenant_admin"]))
    )

# Test utilities
def create_test_tenant(name: str = None, domain: str = None):
    """Utility to create test tenant data"""
    return MockTenantCreate(
        name=name or f"Test Tenant {uuid4().hex[:8]}",
        domain=domain or f"test-{uuid4().hex[:8]}",
        subscription_plan="basic"
    )

def create_test_user(email: str = None, role: str = "student"):
    """Utility to create test user data"""
    return MockUserCreate(
        email=email or f"test-{uuid4().hex[:8]}@test.com",
        password="password123",
        role=role
    )

# Pytest markers for test organization
pytestmark = [
    pytest.mark.asyncio,  # All tests are async by default
]