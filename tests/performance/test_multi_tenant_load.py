"""
Performance tests for multi-tenant load scenarios
"""
import pytest
import asyncio
import time
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any

# Import mock services
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from conftest import MockTenantService, MockUserService, MockTenantCreate, MockUserCreate

pytestmark = [
    pytest.mark.asyncio,
    pytest.mark.performance
]

class MultiTenantLoadTester:
    """Load tester for multi-tenant scenarios"""
    
    def __init__(self, db_session):
        self.db_session = db_session
        self.tenant_service = MockTenantService(db_session)
        self.user_service = MockUserService(db_session)
        self.results = []
    
    async def create_tenant_load(self, num_tenants: int) -> Dict[str, Any]:
        """Create multiple tenants concurrently"""
        start_time = time.time()
        
        tasks = []
        for i in range(num_tenants):
            tenant_data = MockTenantCreate(
                name=f"Load Test Tenant {i}",
                domain=f"load-test-{i}-{uuid4().hex[:8]}",
                subscription_plan="basic"
            )
            tasks.append(self.tenant_service.create_tenant(tenant_data))
        
        tenants = await asyncio.gather(*tasks)
        
        end_time = time.time()
        duration = end_time - start_time
        
        return {
            "operation": "create_tenants",
            "count": num_tenants,
            "duration": duration,
            "throughput": num_tenants / duration,
            "tenants": tenants
        }
    
    async def create_users_per_tenant_load(self, tenants: List, users_per_tenant: int) -> Dict[str, Any]:
        """Create multiple users per tenant concurrently"""
        start_time = time.time()
        
        tasks = []
        total_users = 0
        
        for tenant in tenants:
            for i in range(users_per_tenant):
                user_data = MockUserCreate(
                    email=f"user-{i}-{uuid4().hex[:8]}@{tenant.domain}.com",
                    password="password123",
                    role="student"
                )
                tasks.append(self.user_service.create_user(tenant.id, user_data))
                total_users += 1
        
        users = await asyncio.gather(*tasks)
        
        end_time = time.time()
        duration = end_time - start_time
        
        return {
            "operation": "create_users",
            "tenant_count": len(tenants),
            "users_per_tenant": users_per_tenant,
            "total_users": total_users,
            "duration": duration,
            "throughput": total_users / duration,
            "users": users
        }
    
    async def concurrent_tenant_operations_load(self, tenants: List) -> Dict[str, Any]:
        """Perform concurrent operations across multiple tenants"""
        start_time = time.time()
        
        tasks = []
        operation_count = 0
        
        for tenant in tenants:
            # Get tenant info
            tasks.append(self.tenant_service.get_tenant(tenant.id))
            operation_count += 1
            
            # List users for tenant
            tasks.append(self.user_service.list_users(tenant.id))
            operation_count += 1
            
            # Get tenant by domain
            tasks.append(self.tenant_service.get_tenant_by_domain(tenant.domain))
            operation_count += 1
        
        results = await asyncio.gather(*tasks)
        
        end_time = time.time()
        duration = end_time - start_time
        
        return {
            "operation": "concurrent_operations",
            "tenant_count": len(tenants),
            "operation_count": operation_count,
            "duration": duration,
            "throughput": operation_count / duration,
            "results": len(results)
        }
    
    async def tenant_isolation_under_load(self, tenants: List) -> Dict[str, Any]:
        """Verify tenant isolation under concurrent load"""
        start_time = time.time()
        
        # Create users in each tenant concurrently
        user_creation_tasks = []
        tenant_user_map = {}
        
        for tenant in tenants:
            tenant_users = []
            for i in range(5):  # 5 users per tenant
                user_data = MockUserCreate(
                    email=f"isolation-test-{i}-{uuid4().hex[:8]}@{tenant.domain}.com",
                    password="password123",
                    role="student"
                )
                task = self.user_service.create_user(tenant.id, user_data)
                user_creation_tasks.append(task)
                tenant_users.append(task)
            tenant_user_map[tenant.id] = tenant_users
        
        # Wait for all user creation
        all_users = await asyncio.gather(*user_creation_tasks)
        
        # Verify isolation by checking cross-tenant access
        isolation_tasks = []
        isolation_violations = 0
        
        for i, tenant1 in enumerate(tenants):
            for j, tenant2 in enumerate(tenants):
                if i != j:  # Different tenants
                    # Try to access tenant1's users from tenant2's context
                    tenant1_users = await self.user_service.list_users(tenant1.id)
                    for user in tenant1_users:
                        # This should return None (no access)
                        cross_access = await self.user_service.get_user(tenant2.id, user.id)
                        if cross_access is not None:
                            isolation_violations += 1
        
        end_time = time.time()
        duration = end_time - start_time
        
        return {
            "operation": "isolation_under_load",
            "tenant_count": len(tenants),
            "total_users": len(all_users),
            "duration": duration,
            "isolation_violations": isolation_violations,
            "isolation_maintained": isolation_violations == 0
        }

async def test_multi_tenant_creation_performance(db_session):
    """Test performance of creating multiple tenants"""
    load_tester = MultiTenantLoadTester(db_session)
    
    # Test creating 10 tenants
    result = await load_tester.create_tenant_load(10)
    
    # Performance assertions
    assert result["count"] == 10
    assert result["duration"] < 5.0  # Should complete within 5 seconds
    assert result["throughput"] > 1.0  # At least 1 tenant per second
    assert len(result["tenants"]) == 10
    
    # Verify all tenants have unique IDs and domains
    tenant_ids = {t.id for t in result["tenants"]}
    tenant_domains = {t.domain for t in result["tenants"]}
    
    assert len(tenant_ids) == 10  # All unique IDs
    assert len(tenant_domains) == 10  # All unique domains
    
    print(f"✅ Created {result['count']} tenants in {result['duration']:.2f}s "
          f"(throughput: {result['throughput']:.2f} tenants/sec)")

async def test_multi_tenant_user_creation_performance(db_session):
    """Test performance of creating users across multiple tenants"""
    load_tester = MultiTenantLoadTester(db_session)
    
    # First create tenants
    tenant_result = await load_tester.create_tenant_load(5)
    tenants = tenant_result["tenants"]
    
    # Then create users (10 per tenant)
    user_result = await load_tester.create_users_per_tenant_load(tenants, 10)
    
    # Performance assertions
    assert user_result["tenant_count"] == 5
    assert user_result["users_per_tenant"] == 10
    assert user_result["total_users"] == 50
    assert user_result["duration"] < 10.0  # Should complete within 10 seconds
    assert user_result["throughput"] > 3.0  # At least 3 users per second
    
    print(f"✅ Created {user_result['total_users']} users across "
          f"{user_result['tenant_count']} tenants in {user_result['duration']:.2f}s "
          f"(throughput: {user_result['throughput']:.2f} users/sec)")

async def test_concurrent_tenant_operations_performance(db_session):
    """Test performance of concurrent operations across tenants"""
    load_tester = MultiTenantLoadTester(db_session)
    
    # Create tenants and users
    tenant_result = await load_tester.create_tenant_load(8)
    tenants = tenant_result["tenants"]
    
    await load_tester.create_users_per_tenant_load(tenants, 5)
    
    # Perform concurrent operations
    ops_result = await load_tester.concurrent_tenant_operations_load(tenants)
    
    # Performance assertions
    assert ops_result["tenant_count"] == 8
    assert ops_result["operation_count"] == 24  # 3 operations per tenant
    assert ops_result["duration"] < 5.0  # Should complete within 5 seconds
    assert ops_result["throughput"] > 4.0  # At least 4 operations per second
    
    print(f"✅ Performed {ops_result['operation_count']} concurrent operations "
          f"across {ops_result['tenant_count']} tenants in {ops_result['duration']:.2f}s "
          f"(throughput: {ops_result['throughput']:.2f} ops/sec)")

async def test_tenant_isolation_under_load_performance(db_session):
    """Test that tenant isolation is maintained under load"""
    load_tester = MultiTenantLoadTester(db_session)
    
    # Create tenants
    tenant_result = await load_tester.create_tenant_load(6)
    tenants = tenant_result["tenants"]
    
    # Test isolation under load
    isolation_result = await load_tester.tenant_isolation_under_load(tenants)
    
    # Isolation assertions
    assert isolation_result["tenant_count"] == 6
    assert isolation_result["total_users"] == 30  # 5 users per tenant
    assert isolation_result["isolation_violations"] == 0
    assert isolation_result["isolation_maintained"] is True
    assert isolation_result["duration"] < 15.0  # Should complete within 15 seconds
    
    print(f"✅ Verified tenant isolation under load: "
          f"{isolation_result['total_users']} users across "
          f"{isolation_result['tenant_count']} tenants in {isolation_result['duration']:.2f}s "
          f"(violations: {isolation_result['isolation_violations']})")

async def test_scalability_stress_test(db_session):
    """Stress test with larger numbers to verify scalability"""
    load_tester = MultiTenantLoadTester(db_session)
    
    # Create more tenants for stress testing
    start_time = time.time()
    
    tenant_result = await load_tester.create_tenant_load(20)
    tenants = tenant_result["tenants"]
    
    user_result = await load_tester.create_users_per_tenant_load(tenants, 15)
    
    ops_result = await load_tester.concurrent_tenant_operations_load(tenants)
    
    total_time = time.time() - start_time
    
    # Scalability assertions
    assert len(tenants) == 20
    assert user_result["total_users"] == 300  # 20 tenants * 15 users
    assert ops_result["operation_count"] == 60  # 20 tenants * 3 operations
    assert total_time < 30.0  # Complete stress test within 30 seconds
    
    # Verify tenant isolation at scale
    isolation_result = await load_tester.tenant_isolation_under_load(tenants[:10])  # Test subset
    assert isolation_result["isolation_maintained"] is True
    
    print(f"✅ Scalability stress test completed: "
          f"{len(tenants)} tenants, {user_result['total_users']} users, "
          f"{ops_result['operation_count']} operations in {total_time:.2f}s")

# Performance benchmarks
PERFORMANCE_BENCHMARKS = {
    "tenant_creation_throughput": 2.0,  # tenants per second
    "user_creation_throughput": 5.0,    # users per second
    "operation_throughput": 10.0,       # operations per second
    "max_tenant_creation_time": 3.0,    # seconds for 10 tenants
    "max_user_creation_time": 8.0,      # seconds for 50 users
    "max_concurrent_ops_time": 4.0,     # seconds for 24 operations
    "max_isolation_test_time": 12.0,    # seconds for isolation verification
}

async def test_performance_benchmarks(db_session):
    """Verify all performance benchmarks are met"""
    load_tester = MultiTenantLoadTester(db_session)
    
    # Tenant creation benchmark
    tenant_result = await load_tester.create_tenant_load(10)
    assert tenant_result["throughput"] >= PERFORMANCE_BENCHMARKS["tenant_creation_throughput"]
    assert tenant_result["duration"] <= PERFORMANCE_BENCHMARKS["max_tenant_creation_time"]
    
    # User creation benchmark
    user_result = await load_tester.create_users_per_tenant_load(tenant_result["tenants"], 5)
    assert user_result["throughput"] >= PERFORMANCE_BENCHMARKS["user_creation_throughput"]
    assert user_result["duration"] <= PERFORMANCE_BENCHMARKS["max_user_creation_time"]
    
    # Operations benchmark
    ops_result = await load_tester.concurrent_tenant_operations_load(tenant_result["tenants"])
    assert ops_result["throughput"] >= PERFORMANCE_BENCHMARKS["operation_throughput"]
    assert ops_result["duration"] <= PERFORMANCE_BENCHMARKS["max_concurrent_ops_time"]
    
    print("✅ All performance benchmarks met!")
    print(f"   Tenant creation: {tenant_result['throughput']:.2f} tenants/sec")
    print(f"   User creation: {user_result['throughput']:.2f} users/sec")
    print(f"   Operations: {ops_result['throughput']:.2f} ops/sec")