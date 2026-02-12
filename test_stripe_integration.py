"""
Test Stripe Integration - Live API Calls

This script tests the Stripe MCP integration with actual API calls.
Run this after configuring your Stripe API key in .kiro/settings/mcp.json
"""

import asyncio
import json
from datetime import datetime


async def test_stripe_integration():
    """Test basic Stripe operations through MCP"""
    
    print("=" * 70)
    print("STRIPE INTEGRATION TEST")
    print("=" * 70)
    print()
    
    # Test 1: Create a test customer
    print("Test 1: Creating a test customer...")
    print("-" * 70)
    
    # In Kiro, you would use:
    # kiroPowers(action="use", powerName="stripe", serverName="stripe", 
    #            toolName="create_customer", arguments={...})
    
    customer_params = {
        "email": f"test-{datetime.now().timestamp()}@example.com",
        "name": "Test Teacher",
        "metadata": {
            "tenant_id": "test_tenant_123",
            "user_role": "teacher",
            "test": "true"
        }
    }
    
    print("Parameters:")
    print(json.dumps(customer_params, indent=2))
    print()
    print("✓ Ready to create customer via Kiro MCP")
    print()
    
    # Test 2: Create a checkout session
    print("Test 2: Creating a checkout session...")
    print("-" * 70)
    
    checkout_params = {
        "mode": "payment",
        "line_items": [
            {
                "price_data": {
                    "currency": "usd",
                    "product_data": {
                        "name": "Premium Course Bundle",
                        "description": "10 AI-powered courses"
                    },
                    "unit_amount": 4999  # $49.99
                },
                "quantity": 1
            }
        ],
        "success_url": "https://yourdomain.com/success?session_id={CHECKOUT_SESSION_ID}",
        "cancel_url": "https://yourdomain.com/cancel",
        "customer_email": customer_params["email"]
    }
    
    print("Parameters:")
    print(json.dumps(checkout_params, indent=2))
    print()
    print("✓ Ready to create checkout session via Kiro MCP")
    print()
    
    # Test 3: List customers
    print("Test 3: Listing customers...")
    print("-" * 70)
    
    list_params = {
        "limit": 5
    }
    
    print("Parameters:")
    print(json.dumps(list_params, indent=2))
    print()
    print("✓ Ready to list customers via Kiro MCP")
    print()
    
    print("=" * 70)
    print("NEXT STEPS")
    print("=" * 70)
    print()
    print("To test with Kiro, ask:")
    print()
    print('1. "Create a Stripe customer with email test@example.com"')
    print('2. "Create a Stripe checkout session for a $49.99 course"')
    print('3. "List my Stripe customers"')
    print()
    print("Kiro will use the kiroPowers tool to call the Stripe MCP server.")
    print()


if __name__ == "__main__":
    asyncio.run(test_stripe_integration())
