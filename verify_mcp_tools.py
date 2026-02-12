#!/usr/bin/env python3
"""
Verification script for MCP Tool Adapters

This script verifies that all MCP tools can be imported and initialized correctly.
"""
import sys
from uuid import uuid4

def verify_imports():
    """Verify all MCP tools can be imported"""
    print("Verifying MCP Tool imports...")
    
    try:
        from backend.app.services.mcp_tools import (
            DatabricksTool,
            S3MediaTool,
            LiveKitTokenTool,
            VoiceCloneTool,
            VideoGenTool,
            ApprovalTool
        )
        print("✅ All MCP tools imported successfully")
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False


def verify_tool_registry():
    """Verify Tool Registry can be initialized"""
    print("\nVerifying Tool Registry...")
    
    try:
        from backend.app.services.tool_registry import ToolRegistry
        
        registry = ToolRegistry()
        tools = registry.list_tools()
        
        print(f"✅ Tool Registry initialized with {len(tools)} tools:")
        for tool_name, metadata in tools.items():
            print(f"   - {tool_name}: {metadata['description']}")
        
        return True
    except Exception as e:
        print(f"❌ Tool Registry error: {e}")
        return False


def verify_mcp_gateway():
    """Verify MCP Gateway integration"""
    print("\nVerifying MCP Gateway integration...")
    
    try:
        from backend.app.services.mcp_gateway import MCPGateway
        
        gateway = MCPGateway()
        
        if gateway.tool_registry:
            print("✅ MCP Gateway initialized with Tool Registry")
            return True
        else:
            print("❌ MCP Gateway missing Tool Registry")
            return False
    except Exception as e:
        print(f"❌ MCP Gateway error: {e}")
        return False


def verify_schemas():
    """Verify MCP schemas"""
    print("\nVerifying MCP schemas...")
    
    try:
        from backend.app.schemas.mcp import TenantContext, ToolResult, ToolResponse
        
        # Create test tenant context
        context = TenantContext(
            tenant_id=uuid4(),
            user_id=uuid4(),
            role="teacher",
            session_tags={}
        )
        
        # Create test tool result
        result = ToolResult(
            success=True,
            data={"test": "data"}
        )
        
        print("✅ MCP schemas verified")
        print(f"   - TenantContext: tenant_id={context.tenant_id}, role={context.role}")
        print(f"   - ToolResult: success={result.success}")
        
        return True
    except Exception as e:
        print(f"❌ Schema error: {e}")
        return False


def main():
    """Run all verifications"""
    print("=" * 60)
    print("MCP Tool Adapters Verification")
    print("=" * 60)
    
    results = []
    
    results.append(("Imports", verify_imports()))
    results.append(("Schemas", verify_schemas()))
    results.append(("Tool Registry", verify_tool_registry()))
    results.append(("MCP Gateway", verify_mcp_gateway()))
    
    print("\n" + "=" * 60)
    print("Verification Summary")
    print("=" * 60)
    
    for name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{name:20s}: {status}")
    
    all_passed = all(success for _, success in results)
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ All verifications passed!")
        print("=" * 60)
        return 0
    else:
        print("❌ Some verifications failed")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
