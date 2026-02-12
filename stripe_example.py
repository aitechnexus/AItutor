"""
Stripe Power Example - Getting Started

This example demonstrates basic Stripe operations using the Stripe MCP power.
Make sure you've configured your STRIPE_API_KEY in .kiro/settings/mcp.json

Prerequisites:
1. Get your Stripe test API key from https://dashboard.stripe.com/test/apikeys
2. Update STRIPE_API_KEY in .kiro/settings/mcp.json
3. Restart the MCP server to load the new configuration
"""

# Example 1: Create a Customer
# This is typically the first step - create a customer record in Stripe
def example_create_customer():
    """
    Create a new customer in Stripe.
    Customers represent your users and can have multiple payment methods.
    """
    print("Example 1: Creating a customer...")
    print("Tool: create_customer")
    print("Parameters:")
    print({
        "email": "teacher@example.com",
        "name": "Jane Teacher",
        "metadata": {
            "tenant_id": "tenant_123",
            "user_role": "teacher"
        }
    })
    print("\nExpected Response:")
    print("- customer_id: cus_xxxxx")
    print("- email: teacher@example.com")
    print("- created timestamp")
    print()


# Example 2: Create a Checkout Session for One-Time Payment
# This is the recommended way to accept payments
def example_create_checkout_session():
    """
    Create a Checkout Session for a one-time payment.
    This generates a hosted payment page URL that you redirect customers to.
    """
    print("Example 2: Creating a checkout session for one-time payment...")
    print("Tool: create_checkout_session")
    print("Parameters:")
    print({
        "mode": "payment",
        "line_items": [
            {
                "price_data": {
                    "currency": "usd",
                    "product_data": {
                        "name": "Premium Course Bundle",
                        "description": "Access to 10 premium courses"
                    },
                    "unit_amount": 4999  # $49.99 in cents
                },
                "quantity": 1
            }
        ],
        "success_url": "https://yourdomain.com/success?session_id={CHECKOUT_SESSION_ID}",
        "cancel_url": "https://yourdomain.com/cancel",
        "customer_email": "teacher@example.com"
    })
    print("\nExpected Response:")
    print("- session_id: cs_test_xxxxx")
    print("- url: https://checkout.stripe.com/c/pay/cs_test_xxxxx")
    print("\nNext Steps:")
    print("1. Redirect customer to the 'url'")
    print("2. Customer completes payment")
    print("3. Stripe redirects to success_url")
    print("4. Listen for 'checkout.session.completed' webhook")
    print()


# Example 3: Create a Subscription Checkout Session
# For recurring billing (perfect for SaaS platforms)
def example_create_subscription():
    """
    Create a Checkout Session for a subscription.
    This is ideal for recurring billing like monthly/annual plans.
    """
    print("Example 3: Creating a subscription checkout session...")
    print("Tool: create_checkout_session")
    print("Parameters:")
    print({
        "mode": "subscription",
        "customer": "cus_xxxxx",  # From Example 1
        "line_items": [
            {
                "price": "price_monthly_premium",  # Create this in Stripe Dashboard first
                "quantity": 1
            }
        ],
        "success_url": "https://yourdomain.com/subscription/success",
        "cancel_url": "https://yourdomain.com/subscription/cancel"
    })
    print("\nExpected Response:")
    print("- session_id: cs_test_xxxxx")
    print("- url: https://checkout.stripe.com/c/pay/cs_test_xxxxx")
    print("\nNext Steps:")
    print("1. Create a Price in Stripe Dashboard (Products → Add Product)")
    print("2. Use the price_id in line_items")
    print("3. Listen for 'customer.subscription.created' webhook")
    print()


# Example 4: List Customers
# Retrieve existing customers
def example_list_customers():
    """
    List customers with optional filtering.
    Useful for admin dashboards or customer management.
    """
    print("Example 4: Listing customers...")
    print("Tool: list_customers")
    print("Parameters:")
    print({
        "limit": 10,
        "email": "teacher@example.com"  # Optional filter
    })
    print("\nExpected Response:")
    print("- data: [array of customer objects]")
    print("- has_more: boolean")
    print()


# Example 5: Integration with Your Platform
def example_platform_integration():
    """
    How to integrate Stripe with your multi-tenant SaaS platform.
    """
    print("Example 5: Platform Integration Pattern...")
    print("\nRecommended Flow:")
    print("1. User signs up → Create Stripe Customer")
    print("2. User selects plan → Create Checkout Session")
    print("3. Payment succeeds → Webhook updates your database")
    print("4. Grant access based on subscription status")
    print("\nDatabase Schema:")
    print({
        "tenants": {
            "stripe_customer_id": "cus_xxxxx",
            "subscription_status": "active",
            "plan_tier": "premium"
        }
    })
    print("\nWebhook Events to Handle:")
    print("- checkout.session.completed: Payment succeeded")
    print("- customer.subscription.created: New subscription")
    print("- customer.subscription.updated: Plan changed")
    print("- customer.subscription.deleted: Subscription cancelled")
    print("- invoice.payment_failed: Payment failed")
    print()


if __name__ == "__main__":
    print("=" * 70)
    print("STRIPE POWER - GETTING STARTED EXAMPLES")
    print("=" * 70)
    print()
    
    example_create_customer()
    print("-" * 70)
    
    example_create_checkout_session()
    print("-" * 70)
    
    example_create_subscription()
    print("-" * 70)
    
    example_list_customers()
    print("-" * 70)
    
    example_platform_integration()
    print("-" * 70)
    
    print("\nNext Steps:")
    print("1. Get your Stripe test key: https://dashboard.stripe.com/test/apikeys")
    print("2. Update .kiro/settings/mcp.json with your key")
    print("3. Use Kiro to call these MCP tools with actual parameters")
    print("4. Test with Stripe test cards: https://docs.stripe.com/testing")
    print("5. Set up webhooks: https://dashboard.stripe.com/test/webhooks")
    print()
    print("Test Cards:")
    print("- Success: 4242 4242 4242 4242")
    print("- Decline: 4000 0000 0000 0002")
    print("- Requires Auth: 4000 0025 0000 3155")
