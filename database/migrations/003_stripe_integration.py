"""
Stripe Integration Migration
Adds tables for Stripe payment processing, subscription management, and webhook logging
"""
from sqlalchemy import text

def upgrade(connection):
    """Add Stripe integration tables"""
    
    # Stripe Configuration Table
    connection.execute(text("""
        CREATE TABLE stripe_configs (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            stripe_publishable_key VARCHAR(255) NOT NULL,
            stripe_secret_key_encrypted TEXT NOT NULL,
            stripe_webhook_secret_encrypted TEXT,
            environment VARCHAR(20) NOT NULL DEFAULT 'sandbox',
            is_active BOOLEAN NOT NULL DEFAULT true,
            webhook_endpoint_url VARCHAR(500),
            webhook_events TEXT,
            default_currency VARCHAR(3) NOT NULL DEFAULT 'USD',
            payment_methods_enabled TEXT,
            trial_period_days INTEGER NOT NULL DEFAULT 14,
            grace_period_days INTEGER NOT NULL DEFAULT 3,
            tax_calculation_enabled BOOLEAN NOT NULL DEFAULT false,
            tax_inclusive_pricing BOOLEAN NOT NULL DEFAULT false,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by UUID NOT NULL,
            
            CONSTRAINT stripe_configs_environment_check CHECK (environment IN ('sandbox', 'production')),
            CONSTRAINT stripe_configs_currency_check CHECK (LENGTH(default_currency) = 3),
            CONSTRAINT stripe_configs_trial_period_check CHECK (trial_period_days >= 0 AND trial_period_days <= 365),
            CONSTRAINT stripe_configs_grace_period_check CHECK (grace_period_days >= 0 AND grace_period_days <= 30)
        );
    """))
    
    # Stripe Products Table
    connection.execute(text("""
        CREATE TABLE stripe_products (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            stripe_product_id VARCHAR(255) NOT NULL UNIQUE,
            name VARCHAR(255) NOT NULL,
            description TEXT,
            product_type VARCHAR(50) NOT NULL,
            is_active BOOLEAN NOT NULL DEFAULT true,
            default_price_amount DECIMAL(10, 2),
            default_price_currency VARCHAR(3) NOT NULL DEFAULT 'USD',
            billing_interval VARCHAR(20),
            features TEXT,
            limits TEXT,
            stripe_metadata TEXT,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            synced_at TIMESTAMP,
            
            CONSTRAINT stripe_products_type_check CHECK (product_type IN ('subscription', 'one_time')),
            CONSTRAINT stripe_products_currency_check CHECK (LENGTH(default_price_currency) = 3)
        );
    """))
    
    # Stripe Prices Table
    connection.execute(text("""
        CREATE TABLE stripe_prices (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            stripe_price_id VARCHAR(255) NOT NULL UNIQUE,
            stripe_product_id VARCHAR(255) NOT NULL,
            amount DECIMAL(10, 2) NOT NULL,
            currency VARCHAR(3) NOT NULL DEFAULT 'USD',
            billing_interval VARCHAR(20),
            billing_interval_count INTEGER NOT NULL DEFAULT 1,
            price_type VARCHAR(20) NOT NULL,
            usage_type VARCHAR(20),
            is_active BOOLEAN NOT NULL DEFAULT true,
            stripe_metadata TEXT,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            synced_at TIMESTAMP,
            
            CONSTRAINT stripe_prices_type_check CHECK (price_type IN ('recurring', 'one_time')),
            CONSTRAINT stripe_prices_usage_check CHECK (usage_type IS NULL OR usage_type IN ('licensed', 'metered')),
            CONSTRAINT stripe_prices_currency_check CHECK (LENGTH(currency) = 3),
            CONSTRAINT stripe_prices_amount_check CHECK (amount >= 0)
        );
    """))
    
    # Stripe Webhook Logs Table
    connection.execute(text("""
        CREATE TABLE stripe_webhook_logs (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            stripe_event_id VARCHAR(255) NOT NULL,
            event_type VARCHAR(100) NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'received',
            processing_attempts INTEGER NOT NULL DEFAULT 0,
            event_data TEXT,
            error_message TEXT,
            received_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            processed_at TIMESTAMP,
            
            CONSTRAINT stripe_webhook_logs_status_check CHECK (status IN ('received', 'processed', 'failed'))
        );
    """))
    
    # Create indexes for performance
    connection.execute(text("""
        CREATE INDEX idx_stripe_configs_active ON stripe_configs(is_active) WHERE is_active = true;
        CREATE INDEX idx_stripe_products_active ON stripe_products(is_active, stripe_product_id);
        CREATE INDEX idx_stripe_prices_product ON stripe_prices(stripe_product_id, is_active);
        CREATE INDEX idx_stripe_webhook_logs_event ON stripe_webhook_logs(stripe_event_id);
        CREATE INDEX idx_stripe_webhook_logs_type_status ON stripe_webhook_logs(event_type, status);
        CREATE INDEX idx_stripe_webhook_logs_received_at ON stripe_webhook_logs(received_at);
    """))
    
    # Add foreign key constraints
    connection.execute(text("""
        ALTER TABLE stripe_configs 
        ADD CONSTRAINT fk_stripe_configs_created_by 
        FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE RESTRICT;
    """))
    
    # Add updated_at trigger for stripe_configs
    connection.execute(text("""
        CREATE OR REPLACE FUNCTION update_stripe_configs_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        
        CREATE TRIGGER trigger_stripe_configs_updated_at
            BEFORE UPDATE ON stripe_configs
            FOR EACH ROW
            EXECUTE FUNCTION update_stripe_configs_updated_at();
    """))
    
    # Add updated_at trigger for stripe_products
    connection.execute(text("""
        CREATE OR REPLACE FUNCTION update_stripe_products_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        
        CREATE TRIGGER trigger_stripe_products_updated_at
            BEFORE UPDATE ON stripe_products
            FOR EACH ROW
            EXECUTE FUNCTION update_stripe_products_updated_at();
    """))
    
    # Add updated_at trigger for stripe_prices
    connection.execute(text("""
        CREATE OR REPLACE FUNCTION update_stripe_prices_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        
        CREATE TRIGGER trigger_stripe_prices_updated_at
            BEFORE UPDATE ON stripe_prices
            FOR EACH ROW
            EXECUTE FUNCTION update_stripe_prices_updated_at();
    """))


def downgrade(connection):
    """Remove Stripe integration tables"""
    
    # Drop triggers first
    connection.execute(text("DROP TRIGGER IF EXISTS trigger_stripe_configs_updated_at ON stripe_configs;"))
    connection.execute(text("DROP TRIGGER IF EXISTS trigger_stripe_products_updated_at ON stripe_products;"))
    connection.execute(text("DROP TRIGGER IF EXISTS trigger_stripe_prices_updated_at ON stripe_prices;"))
    
    # Drop functions
    connection.execute(text("DROP FUNCTION IF EXISTS update_stripe_configs_updated_at();"))
    connection.execute(text("DROP FUNCTION IF EXISTS update_stripe_products_updated_at();"))
    connection.execute(text("DROP FUNCTION IF EXISTS update_stripe_prices_updated_at();"))
    
    # Drop tables in reverse order
    connection.execute(text("DROP TABLE IF EXISTS stripe_webhook_logs;"))
    connection.execute(text("DROP TABLE IF EXISTS stripe_prices;"))
    connection.execute(text("DROP TABLE IF EXISTS stripe_products;"))
    connection.execute(text("DROP TABLE IF EXISTS stripe_configs;"))