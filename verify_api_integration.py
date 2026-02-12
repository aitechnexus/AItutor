#!/usr/bin/env python3
"""
Verification script for Phase 4 API integration
Tests that all new API endpoints are properly registered
"""
import sys
import importlib.util

def verify_imports():
    """Verify that all modules can be imported"""
    print("🔍 Verifying module imports...")
    
    modules = [
        "backend.app.main",
        "backend.app.api.v1.courses",
        "backend.app.api.v1.avatars",
        "backend.app.api.v1.tutoring"
    ]
    
    for module_name in modules:
        try:
            spec = importlib.util.find_spec(module_name)
            if spec is None:
                print(f"❌ Module not found: {module_name}")
                return False
            print(f"✅ {module_name}")
        except Exception as e:
            print(f"❌ Error importing {module_name}: {e}")
            return False
    
    return True

def verify_router_registration():
    """Verify that routers are registered in main.py"""
    print("\n🔍 Verifying router registration...")
    
    with open("backend/app/main.py", "r") as f:
        content = f.read()
    
    checks = [
        ("courses import", "from .api.v1 import auth, users, tenants, aws_config, stripe_admin, courses, avatars, tutoring, ai_services, ai_extended"),
        ("courses router", 'app.include_router(courses.router, prefix="/api/v1", tags=["courses"])'),
        ("avatars router", 'app.include_router(avatars.router, prefix="/api/v1", tags=["avatars"])'),
        ("tutoring router", 'app.include_router(tutoring.router, prefix="/api/v1", tags=["tutoring"])')
    ]
    
    all_passed = True
    for check_name, check_string in checks:
        if check_string in content:
            print(f"✅ {check_name}")
        else:
            print(f"❌ {check_name} - not found")
            all_passed = False
    
    return all_passed

def verify_api_endpoints():
    """Verify that API endpoints are defined"""
    print("\n🔍 Verifying API endpoint definitions...")
    
    endpoints = {
        "backend/app/api/v1/courses.py": [
            "@router.post",
            "@router.get",
            "@router.put",
            "@router.delete",
            "create_course",
            "list_courses",
            "generate_content",
            "check_pii",
            "request_approval"
        ],
        "backend/app/api/v1/avatars.py": [
            "@router.post",
            "@router.get",
            "create_avatar",
            "list_avatars",
            "upload_photo",
            "upload_voice",
            "generate_video"
        ],
        "backend/app/api/v1/tutoring.py": [
            "@router.post",
            "@router.get",
            "create_session",
            "list_sessions",
            "start_session",
            "end_session",
            "get_session_recording"
        ]
    }
    
    all_passed = True
    for file_path, expected_items in endpoints.items():
        print(f"\n  Checking {file_path}...")
        try:
            with open(file_path, "r") as f:
                content = f.read()
            
            for item in expected_items:
                if item in content:
                    print(f"    ✅ {item}")
                else:
                    print(f"    ❌ {item} - not found")
                    all_passed = False
        except FileNotFoundError:
            print(f"    ❌ File not found: {file_path}")
            all_passed = False
    
    return all_passed

def verify_mcp_integration():
    """Verify MCP Gateway integration"""
    print("\n🔍 Verifying MCP Gateway integration...")
    
    files_to_check = {
        "backend/app/api/v1/courses.py": ["MCPGateway", "mcp_gateway"],
        "backend/app/api/v1/avatars.py": ["MCPGateway", "mcp_gateway"],
        "backend/app/api/v1/tutoring.py": ["MCPGateway", "mcp_gateway"]
    }
    
    all_passed = True
    for file_path, expected_items in files_to_check.items():
        with open(file_path, "r") as f:
            content = f.read()
        
        for item in expected_items:
            if item in content:
                print(f"  ✅ {file_path}: {item}")
            else:
                print(f"  ❌ {file_path}: {item} - not found")
                all_passed = False
    
    return all_passed

def main():
    """Run all verification checks"""
    print("=" * 60)
    print("Phase 4 API Integration Verification")
    print("=" * 60)
    
    checks = [
        ("Module Imports", verify_imports),
        ("Router Registration", verify_router_registration),
        ("API Endpoints", verify_api_endpoints),
        ("MCP Integration", verify_mcp_integration)
    ]
    
    results = []
    for check_name, check_func in checks:
        try:
            result = check_func()
            results.append((check_name, result))
        except Exception as e:
            print(f"\n❌ Error during {check_name}: {e}")
            results.append((check_name, False))
    
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    
    all_passed = True
    for check_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {check_name}")
        if not result:
            all_passed = False
    
    print("=" * 60)
    
    if all_passed:
        print("\n🎉 All verification checks passed!")
        print("\n✅ Phase 4 API endpoints are properly integrated")
        print("\nNext steps:")
        print("  1. Implement database operations (replace TODO comments)")
        print("  2. Implement MCP workflow integrations")
        print("  3. Add quota service integration")
        print("  4. Create database migrations")
        print("  5. Add comprehensive tests")
        return 0
    else:
        print("\n⚠️  Some verification checks failed")
        print("Please review the errors above and fix them")
        return 1

if __name__ == "__main__":
    sys.exit(main())
