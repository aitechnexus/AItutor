"""
Initial multi-tenant database schema migration
"""
import asyncpg
import asyncio
from pathlib import Path

async def migrate_up(connection):
    """Apply the initial schema migration"""
    schema_path = Path(__file__).parent.parent / "schema.sql"
    
    with open(schema_path, 'r') as f:
        schema_sql = f.read()
    
    # Execute the schema creation
    await connection.execute(schema_sql)
    
    print("✅ Initial schema migration completed successfully")

async def migrate_down(connection):
    """Rollback the initial schema migration"""
    tables = [
        'rate_limits', 'api_keys', 'billing_records', 'usage_metrics',
        'tutoring_sessions', 'courses', 'users', 'tenants'
    ]
    
    for table in tables:
        await connection.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
    
    await connection.execute("DROP FUNCTION IF EXISTS update_updated_at_column() CASCADE")
    
    print("✅ Initial schema rollback completed successfully")

if __name__ == "__main__":
    import os
    
    database_url = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost/aitutor")
    
    async def run_migration():
        conn = await asyncpg.connect(database_url)
        try:
            await migrate_up(conn)
        finally:
            await conn.close()
    
    asyncio.run(run_migration())