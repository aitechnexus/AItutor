"""
Migration: Add AWS credentials table for super admin management

This migration adds the aws_credentials table for secure storage of AWS credentials
with encryption support for the secret access key.
"""

import asyncio
import asyncpg
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:password@localhost:5432/aitutor")

async def upgrade():
    """Apply the migration"""
    engine = create_async_engine(DATABASE_URL)
    
    async with engine.begin() as conn:
        # Create aws_credentials table
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS aws_credentials (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                access_key_id VARCHAR(32) NOT NULL UNIQUE,
                encrypted_secret_key TEXT NOT NULL,
                region VARCHAR(20) NOT NULL DEFAULT 'us-east-1',
                description VARCHAR(255),
                is_active BOOLEAN NOT NULL DEFAULT true,
                created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
                last_used_at TIMESTAMP WITH TIME ZONE,
                created_by UUID NOT NULL
            );
        """))
        
        # Create indexes for performance
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_aws_credentials_active 
            ON aws_credentials(is_active) WHERE is_active = true;
        """))
        
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_aws_credentials_created_by 
            ON aws_credentials(created_by);
        """))
        
        # Create updated_at trigger
        await conn.execute(text("""
            CREATE OR REPLACE FUNCTION update_updated_at_column()
            RETURNS TRIGGER AS $$
            BEGIN
                NEW.updated_at = NOW();
                RETURN NEW;
            END;
            $$ language 'plpgsql';
        """))
        
        await conn.execute(text("""
            DROP TRIGGER IF EXISTS update_aws_credentials_updated_at ON aws_credentials;
            CREATE TRIGGER update_aws_credentials_updated_at
                BEFORE UPDATE ON aws_credentials
                FOR EACH ROW
                EXECUTE FUNCTION update_updated_at_column();
        """))
        
        print("✅ AWS credentials table created successfully")

async def downgrade():
    """Rollback the migration"""
    engine = create_async_engine(DATABASE_URL)
    
    async with engine.begin() as conn:
        # Drop triggers and functions
        await conn.execute(text("DROP TRIGGER IF EXISTS update_aws_credentials_updated_at ON aws_credentials;"))
        await conn.execute(text("DROP FUNCTION IF EXISTS update_updated_at_column();"))
        
        # Drop table
        await conn.execute(text("DROP TABLE IF EXISTS aws_credentials;"))
        
        print("✅ AWS credentials table dropped successfully")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "downgrade":
        asyncio.run(downgrade())
    else:
        asyncio.run(upgrade())