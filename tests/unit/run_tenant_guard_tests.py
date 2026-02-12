#!/usr/bin/env python
"""
Standalone test runner for Tenant Guard tests
Bypasses conftest.py mocking to test real implementation
"""
import sys
import os

# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, project_root)

# Now run pytest programmatically
import pytest

if __name__ == "__main__":
    # Run tests without loading conftest
    sys.exit(pytest.main([
        __file__.replace('run_tenant_guard_tests.py', 'test_tenant_guard.py'),
        '-v',
        '--tb=short',
        '-p', 'no:cacheprovider'
    ]))
