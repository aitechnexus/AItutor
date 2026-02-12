#!/usr/bin/env python3
"""
Databricks Workspace Setup Script
Sets up Unity Catalog, Delta Lake tables, and security policies for multi-tenant platform
"""
import os
import sys
import json
import asyncio
from typing import Dict, Any, List
from databricks import sql
from databricks.sdk import WorkspaceClient
from databricks.sdk.service import catalog, sql as sql_service
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabricksWorkspaceSetup:
    """Setup Databricks workspace with Unity Catalog and multi-tenant security"""
    
    def __init__(self):
        self.server_hostname = os.getenv("DATABRICKS_SERVER_HOSTNAME")
        self.access_token = os.getenv("DATABRICKS_ACCESS_TOKEN")
        self.http_path = os.getenv("DATABRICKS_HTTP_PATH")
        self.catalog_name = os.getenv("DATABRICKS_CATALOG", "momteach_platform")
        self.schema_name = os.getenv("DATABRICKS_SCHEMA", "production")
        
        if not all([self.server_hostname, self.access_token, self.http_path]):
            raise ValueError("Missing required Databricks environment variables")
        
        # Initialize clients
        self.workspace_client = WorkspaceClient(
            host=f"https://{self.server_hostname}",
            token=self.access_token
        )
        
        self.sql_connection = sql.connect(
            server_hostname=self.server_hostname,
            http_path=self.http_path,
            access_token=self.access_token
        )
    
    async def setup_complete_workspace(self):
        """Complete workspace setup including Unity Catalog, tables, and security"""
        logger.info("🚀 Starting Databricks workspace setup...")
        
        try:
            # Step 1: Setup Unity Catalog
            await self.setup_unity_catalog()
            
            # Step 2: Create Delta Lake tables
            await self.create_delta_lake_tables()
            
            # Step 3: Setup security policies
            await self.setup_security_policies()
            
            # Step 4: Create analytics views
            await self.create_analytics_views()
            
            # Step 5: Setup ML workflows
            await self.setup_ml_workflows()
            
            # Step 6: Create monitoring dashboards
            await self.create_monitoring_dashboards()
            
            logger.info("✅ Databricks workspace setup completed successfully!")
            
        except Exception as e:
            logger.error(f"❌ Workspace setup failed: {e}")
            raise
        finally:
            self.sql_connection.close()
    
    async def setup_unity_catalog(self):
        """Setup Unity Catalog with proper governance"""
        logger.info("📚 Setting up Unity Catalog...")
        
        try:
            # Create catalog if it doesn't exist
            cursor = self.sql_connection.cursor()
            
            cursor.execute(f"""
            CREATE CATALOG IF NOT EXISTS {self.catalog_name}
            COMMENT 'MomTeach AI Platform - Multi-tenant educational platform'
            """)
            
            # Create schema
            cursor.execute(f"""
            CREATE SCHEMA IF NOT EXISTS {self.catalog_name}.{self.schema_name}
            COMMENT 'Production schema for multi-tenant data'
            """)
            
            # Create development schema
            cursor.execute(f"""
            CREATE SCHEMA IF NOT EXISTS {self.catalog_name}.development
            COMMENT 'Development schema for testing'
            """)
            
            # Create analytics schema
            cursor.execute(f"""
            CREATE SCHEMA IF NOT EXISTS {self.catalog_name}.analytics
            COMMENT 'Analytics views and aggregated data'
            """)
            
            cursor.close()
            logger.info("✅ Unity Catalog setup completed")
            
        except Exception as e:
            logger.error(f"❌ Unity Catalog setup failed: {e}")
            raise
    
    async def create_delta_lake_tables(self):
        """Create all Delta Lake tables with proper partitioning"""
        logger.info("🏗️ Creating Delta Lake tables...")
        
        cursor = self.sql_connection.cursor()
        
        try:
            # Tenants table
            cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.catalog_name}.{self.schema_name}.tenants (
                id STRING NOT NULL,
                name STRING NOT NULL,
                domain STRING NOT NULL,
                subscription_plan STRING NOT NULL,
                settings STRING,
                billing_email STRING,
                is_active BOOLEAN NOT NULL DEFAULT true,
                created_at TIMESTAMP NOT NULL,
                updated_at TIMESTAMP NOT NULL,
                CONSTRAINT tenants_pk PRIMARY KEY (id)
            ) USING DELTA
            PARTITIONED BY (subscription_plan)
            TBLPROPERTIES (
                'delta.autoOptimize.optimizeWrite' = 'true',
                'delta.autoOptimize.autoCompact' = 'true'
            )
            """)
            
            # Users table
            cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.catalog_name}.{self.schema_name}.users (
                id STRING NOT NULL,
                tenant_id STRING NOT NULL,
                email STRING NOT NULL,
                password_hash STRING NOT NULL,
                role STRING NOT NULL,
                first_name STRING,
                last_name STRING,
                is_active BOOLEAN NOT NULL DEFAULT true,
                last_login TIMESTAMP,
                created_at TIMESTAMP NOT NULL,
                updated_at TIMESTAMP NOT NULL,
                CONSTRAINT users_pk PRIMARY KEY (id),
                CONSTRAINT users_tenant_fk FOREIGN KEY (tenant_id) REFERENCES {self.catalog_name}.{self.schema_name}.tenants(id)
            ) USING DELTA
            PARTITIONED BY (tenant_id)
            TBLPROPERTIES (
                'delta.autoOptimize.optimizeWrite' = 'true',
                'delta.autoOptimize.autoCompact' = 'true'
            )
            """)
            
            # Usage metrics table (partitioned by tenant and date for optimal performance)
            cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.catalog_name}.{self.schema_name}.usage_metrics (
                id STRING NOT NULL,
                tenant_id STRING NOT NULL,
                user_id STRING,
                service STRING NOT NULL,
                operation STRING NOT NULL,
                metric_type STRING NOT NULL,
                value DOUBLE NOT NULL,
                tokens_used BIGINT DEFAULT 0,
                duration_seconds DOUBLE DEFAULT 0,
                cost DECIMAL(10,4) DEFAULT 0,
                success BOOLEAN NOT NULL DEFAULT true,
                error_message STRING,
                meta_data STRING,
                recorded_at TIMESTAMP NOT NULL,
                CONSTRAINT usage_metrics_pk PRIMARY KEY (id),
                CONSTRAINT usage_tenant_fk FOREIGN KEY (tenant_id) REFERENCES {self.catalog_name}.{self.schema_name}.tenants(id)
            ) USING DELTA
            PARTITIONED BY (tenant_id, DATE(recorded_at))
            TBLPROPERTIES (
                'delta.autoOptimize.optimizeWrite' = 'true',
                'delta.autoOptimize.autoCompact' = 'true',
                'delta.deletedFileRetentionDuration' = 'interval 7 days'
            )
            """)
            
            # AI configurations table
            cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.catalog_name}.{self.schema_name}.ai_configs (
                id STRING NOT NULL,
                tenant_id STRING NOT NULL,
                gemini_model STRING NOT NULL DEFAULT 'gemini-2.0-flash',
                gemini_temperature DOUBLE NOT NULL DEFAULT 0.7,
                gemini_max_tokens INT NOT NULL DEFAULT 4000,
                deepgram_model STRING NOT NULL DEFAULT 'nova-2',
                deepgram_language STRING NOT NULL DEFAULT 'en-US',
                cartesia_voice_id STRING,
                hedra_character_id STRING,
                avatar_name STRING DEFAULT 'AITutor',
                max_ai_calls_per_hour INT NOT NULL DEFAULT 100,
                max_tokens_per_month BIGINT NOT NULL DEFAULT 1000000,
                monthly_ai_budget DECIMAL(10,2) NOT NULL DEFAULT 100.00,
                custom_settings STRING,
                is_active BOOLEAN NOT NULL DEFAULT true,
                created_at TIMESTAMP NOT NULL,
                updated_at TIMESTAMP NOT NULL,
                CONSTRAINT ai_configs_pk PRIMARY KEY (id),
                CONSTRAINT ai_configs_tenant_fk FOREIGN KEY (tenant_id) REFERENCES {self.catalog_name}.{self.schema_name}.tenants(id)
            ) USING DELTA
            PARTITIONED BY (tenant_id)
            TBLPROPERTIES (
                'delta.autoOptimize.optimizeWrite' = 'true',
                'delta.autoOptimize.autoCompact' = 'true'
            )
            """)
            
            # Courses table
            cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.catalog_name}.{self.schema_name}.courses (
                id STRING NOT NULL,
                tenant_id STRING NOT NULL,
                created_by STRING NOT NULL,
                title STRING NOT NULL,
                subject STRING NOT NULL,
                grade_level STRING NOT NULL,
                content STRING,
                status STRING NOT NULL DEFAULT 'draft',
                generation_status STRING DEFAULT 'pending',
                total_slides INT DEFAULT 0,
                estimated_duration_minutes INT DEFAULT 0,
                is_active BOOLEAN NOT NULL DEFAULT true,
                created_at TIMESTAMP NOT NULL,
                updated_at TIMESTAMP NOT NULL,
                CONSTRAINT courses_pk PRIMARY KEY (id),
                CONSTRAINT courses_tenant_fk FOREIGN KEY (tenant_id) REFERENCES {self.catalog_name}.{self.schema_name}.tenants(id),
                CONSTRAINT courses_user_fk FOREIGN KEY (created_by) REFERENCES {self.catalog_name}.{self.schema_name}.users(id)
            ) USING DELTA
            PARTITIONED BY (tenant_id)
            TBLPROPERTIES (
                'delta.autoOptimize.optimizeWrite' = 'true',
                'delta.autoOptimize.autoCompact' = 'true'
            )
            """)
            
            # Tutoring sessions table
            cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.catalog_name}.{self.schema_name}.tutoring_sessions (
                id STRING NOT NULL,
                tenant_id STRING NOT NULL,
                user_id STRING NOT NULL,
                course_id STRING,
                room_name STRING NOT NULL,
                session_type STRING NOT NULL DEFAULT 'tutoring',
                status STRING NOT NULL DEFAULT 'active',
                started_at TIMESTAMP NOT NULL,
                ended_at TIMESTAMP,
                duration_seconds INT,
                total_interactions INT DEFAULT 0,
                ai_responses_count INT DEFAULT 0,
                student_questions_count INT DEFAULT 0,
                session_metadata STRING,
                CONSTRAINT sessions_pk PRIMARY KEY (id),
                CONSTRAINT sessions_tenant_fk FOREIGN KEY (tenant_id) REFERENCES {self.catalog_name}.{self.schema_name}.tenants(id),
                CONSTRAINT sessions_user_fk FOREIGN KEY (user_id) REFERENCES {self.catalog_name}.{self.schema_name}.users(id)
            ) USING DELTA
            PARTITIONED BY (tenant_id, DATE(started_at))
            TBLPROPERTIES (
                'delta.autoOptimize.optimizeWrite' = 'true',
                'delta.autoOptimize.autoCompact' = 'true'
            )
            """)
            
            # Billing records table
            cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.catalog_name}.{self.schema_name}.billing_records (
                id STRING NOT NULL,
                tenant_id STRING NOT NULL,
                billing_period_start DATE NOT NULL,
                billing_period_end DATE NOT NULL,
                total_amount DECIMAL(10,2) NOT NULL,
                ai_services_cost DECIMAL(10,2) DEFAULT 0,
                storage_cost DECIMAL(10,2) DEFAULT 0,
                compute_cost DECIMAL(10,2) DEFAULT 0,
                total_api_calls BIGINT DEFAULT 0,
                total_ai_tokens BIGINT DEFAULT 0,
                total_storage_gb DECIMAL(10,2) DEFAULT 0,
                status STRING NOT NULL DEFAULT 'pending',
                invoice_url STRING,
                paid_at TIMESTAMP,
                created_at TIMESTAMP NOT NULL,
                CONSTRAINT billing_pk PRIMARY KEY (id),
                CONSTRAINT billing_tenant_fk FOREIGN KEY (tenant_id) REFERENCES {self.catalog_name}.{self.schema_name}.tenants(id)
            ) USING DELTA
            PARTITIONED BY (tenant_id, billing_period_start)
            TBLPROPERTIES (
                'delta.autoOptimize.optimizeWrite' = 'true',
                'delta.autoOptimize.autoCompact' = 'true'
            )
            """)
            
            cursor.close()
            logger.info("✅ Delta Lake tables created successfully")
            
        except Exception as e:
            logger.error(f"❌ Table creation failed: {e}")
            raise
    
    async def setup_security_policies(self):
        """Setup row-level security and access policies"""
        logger.info("🔒 Setting up security policies...")
        
        cursor = self.sql_connection.cursor()
        
        try:
            # Create tenant isolation function
            cursor.execute(f"""
            CREATE OR REPLACE FUNCTION {self.catalog_name}.{self.schema_name}.tenant_filter(tenant_id STRING)
            RETURNS BOOLEAN
            RETURN current_user() LIKE 'tenant_%' AND 
                   SUBSTRING(current_user(), 8) = tenant_id OR 
                   is_member('admin_group') OR
                   is_member('super_admin_group')
            """)
            
            # Apply row-level security to users table
            cursor.execute(f"""
            ALTER TABLE {self.catalog_name}.{self.schema_name}.users 
            SET ROW FILTER {self.catalog_name}.{self.schema_name}.tenant_filter(tenant_id)
            """)
            
            # Apply row-level security to usage_metrics table
            cursor.execute(f"""
            ALTER TABLE {self.catalog_name}.{self.schema_name}.usage_metrics 
            SET ROW FILTER {self.catalog_name}.{self.schema_name}.tenant_filter(tenant_id)
            """)
            
            # Apply row-level security to courses table
            cursor.execute(f"""
            ALTER TABLE {self.catalog_name}.{self.schema_name}.courses 
            SET ROW FILTER {self.catalog_name}.{self.schema_name}.tenant_filter(tenant_id)
            """)
            
            # Apply row-level security to tutoring_sessions table
            cursor.execute(f"""
            ALTER TABLE {self.catalog_name}.{self.schema_name}.tutoring_sessions 
            SET ROW FILTER {self.catalog_name}.{self.schema_name}.tenant_filter(tenant_id)
            """)
            
            cursor.close()
            logger.info("✅ Security policies applied successfully")
            
        except Exception as e:
            logger.error(f"❌ Security policy setup failed: {e}")
            raise
    
    async def create_analytics_views(self):
        """Create analytics views for reporting and dashboards"""
        logger.info("📊 Creating analytics views...")
        
        cursor = self.sql_connection.cursor()
        
        try:
            # Tenant usage summary view
            cursor.execute(f"""
            CREATE OR REPLACE VIEW {self.catalog_name}.analytics.tenant_usage_summary AS
            SELECT 
                t.id as tenant_id,
                t.name as tenant_name,
                t.subscription_plan,
                COUNT(DISTINCT u.id) as total_users,
                COUNT(DISTINCT CASE WHEN u.last_login >= current_date() - INTERVAL 30 DAYS THEN u.id END) as active_users_30d,
                COUNT(DISTINCT c.id) as total_courses,
                COUNT(DISTINCT s.id) as total_sessions,
                SUM(um.cost) as total_cost_30d,
                SUM(um.tokens_used) as total_tokens_30d,
                COUNT(um.id) as total_api_calls_30d
            FROM {self.catalog_name}.{self.schema_name}.tenants t
            LEFT JOIN {self.catalog_name}.{self.schema_name}.users u ON t.id = u.tenant_id
            LEFT JOIN {self.catalog_name}.{self.schema_name}.courses c ON t.id = c.tenant_id
            LEFT JOIN {self.catalog_name}.{self.schema_name}.tutoring_sessions s ON t.id = s.tenant_id
            LEFT JOIN {self.catalog_name}.{self.schema_name}.usage_metrics um ON t.id = um.tenant_id 
                AND um.recorded_at >= current_date() - INTERVAL 30 DAYS
            WHERE t.is_active = true
            GROUP BY t.id, t.name, t.subscription_plan
            """)
            
            # Daily usage metrics view
            cursor.execute(f"""
            CREATE OR REPLACE VIEW {self.catalog_name}.analytics.daily_usage_metrics AS
            SELECT 
                tenant_id,
                DATE(recorded_at) as usage_date,
                service,
                operation,
                COUNT(*) as total_calls,
                SUM(tokens_used) as total_tokens,
                SUM(cost) as total_cost,
                AVG(duration_seconds) as avg_duration,
                SUM(CASE WHEN success = true THEN 1 ELSE 0 END) as successful_calls,
                SUM(CASE WHEN success = false THEN 1 ELSE 0 END) as failed_calls
            FROM {self.catalog_name}.{self.schema_name}.usage_metrics
            WHERE recorded_at >= current_date() - INTERVAL 90 DAYS
            GROUP BY tenant_id, DATE(recorded_at), service, operation
            """)
            
            # AI service performance view
            cursor.execute(f"""
            CREATE OR REPLACE VIEW {self.catalog_name}.analytics.ai_service_performance AS
            SELECT 
                service,
                operation,
                DATE(recorded_at) as performance_date,
                COUNT(*) as total_requests,
                AVG(duration_seconds) as avg_response_time,
                PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY duration_seconds) as p95_response_time,
                SUM(CASE WHEN success = true THEN 1 ELSE 0 END) / COUNT(*) * 100 as success_rate,
                AVG(tokens_used) as avg_tokens_per_request,
                SUM(cost) as total_cost
            FROM {self.catalog_name}.{self.schema_name}.usage_metrics
            WHERE recorded_at >= current_date() - INTERVAL 30 DAYS
            AND service IN ('gemini', 'deepgram', 'cartesia', 'hedra')
            GROUP BY service, operation, DATE(recorded_at)
            """)
            
            # Tenant health score view
            cursor.execute(f"""
            CREATE OR REPLACE VIEW {self.catalog_name}.analytics.tenant_health_scores AS
            WITH tenant_metrics AS (
                SELECT 
                    t.id as tenant_id,
                    t.name as tenant_name,
                    COUNT(DISTINCT u.id) as user_count,
                    COUNT(DISTINCT CASE WHEN u.last_login >= current_date() - INTERVAL 7 DAYS THEN u.id END) as weekly_active_users,
                    COUNT(DISTINCT c.id) as course_count,
                    COUNT(DISTINCT s.id) as session_count_30d,
                    AVG(s.duration_seconds) as avg_session_duration,
                    SUM(um.cost) as monthly_spend,
                    COUNT(CASE WHEN um.success = false THEN 1 END) as error_count
                FROM {self.catalog_name}.{self.schema_name}.tenants t
                LEFT JOIN {self.catalog_name}.{self.schema_name}.users u ON t.id = u.tenant_id
                LEFT JOIN {self.catalog_name}.{self.schema_name}.courses c ON t.id = c.tenant_id
                LEFT JOIN {self.catalog_name}.{self.schema_name}.tutoring_sessions s ON t.id = s.tenant_id 
                    AND s.started_at >= current_date() - INTERVAL 30 DAYS
                LEFT JOIN {self.catalog_name}.{self.schema_name}.usage_metrics um ON t.id = um.tenant_id 
                    AND um.recorded_at >= current_date() - INTERVAL 30 DAYS
                WHERE t.is_active = true
                GROUP BY t.id, t.name
            )
            SELECT 
                tenant_id,
                tenant_name,
                user_count,
                weekly_active_users,
                course_count,
                session_count_30d,
                avg_session_duration,
                monthly_spend,
                error_count,
                -- Health score calculation (0-100)
                LEAST(100, GREATEST(0, 
                    (CASE WHEN user_count > 0 THEN 20 ELSE 0 END) +
                    (CASE WHEN weekly_active_users > 0 THEN 25 ELSE 0 END) +
                    (CASE WHEN course_count > 0 THEN 20 ELSE 0 END) +
                    (CASE WHEN session_count_30d > 0 THEN 25 ELSE 0 END) +
                    (CASE WHEN avg_session_duration > 60 THEN 10 ELSE 0 END) -
                    (CASE WHEN error_count > 10 THEN 20 ELSE 0 END)
                )) as health_score
            FROM tenant_metrics
            """)
            
            cursor.close()
            logger.info("✅ Analytics views created successfully")
            
        except Exception as e:
            logger.error(f"❌ Analytics views creation failed: {e}")
            raise
    
    async def setup_ml_workflows(self):
        """Setup MLflow and ML workflows for personalized learning"""
        logger.info("🤖 Setting up ML workflows...")
        
        try:
            # This would typically involve setting up MLflow experiments
            # and registering models, but for now we'll create the foundation
            
            cursor = self.sql_connection.cursor()
            
            # Create ML features table for student learning patterns
            cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.catalog_name}.{self.schema_name}.ml_features (
                id STRING NOT NULL,
                tenant_id STRING NOT NULL,
                user_id STRING NOT NULL,
                feature_type STRING NOT NULL,
                feature_name STRING NOT NULL,
                feature_value DOUBLE NOT NULL,
                computed_at TIMESTAMP NOT NULL,
                CONSTRAINT ml_features_pk PRIMARY KEY (id),
                CONSTRAINT ml_features_tenant_fk FOREIGN KEY (tenant_id) REFERENCES {self.catalog_name}.{self.schema_name}.tenants(id)
            ) USING DELTA
            PARTITIONED BY (tenant_id, feature_type)
            TBLPROPERTIES (
                'delta.autoOptimize.optimizeWrite' = 'true',
                'delta.autoOptimize.autoCompact' = 'true'
            )
            """)
            
            # Create model predictions table
            cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.catalog_name}.{self.schema_name}.ml_predictions (
                id STRING NOT NULL,
                tenant_id STRING NOT NULL,
                user_id STRING NOT NULL,
                model_name STRING NOT NULL,
                model_version STRING NOT NULL,
                prediction_type STRING NOT NULL,
                prediction_value DOUBLE NOT NULL,
                confidence_score DOUBLE,
                predicted_at TIMESTAMP NOT NULL,
                CONSTRAINT ml_predictions_pk PRIMARY KEY (id),
                CONSTRAINT ml_predictions_tenant_fk FOREIGN KEY (tenant_id) REFERENCES {self.catalog_name}.{self.schema_name}.tenants(id)
            ) USING DELTA
            PARTITIONED BY (tenant_id, prediction_type)
            TBLPROPERTIES (
                'delta.autoOptimize.optimizeWrite' = 'true',
                'delta.autoOptimize.autoCompact' = 'true'
            )
            """)
            
            cursor.close()
            logger.info("✅ ML workflow foundation created successfully")
            
        except Exception as e:
            logger.error(f"❌ ML workflow setup failed: {e}")
            raise
    
    async def create_monitoring_dashboards(self):
        """Create monitoring dashboards and alerts"""
        logger.info("📈 Creating monitoring dashboards...")
        
        try:
            # Create system health monitoring view
            cursor = self.sql_connection.cursor()
            
            cursor.execute(f"""
            CREATE OR REPLACE VIEW {self.catalog_name}.analytics.system_health_monitoring AS
            SELECT 
                'platform_overview' as metric_category,
                COUNT(DISTINCT t.id) as total_tenants,
                COUNT(DISTINCT u.id) as total_users,
                COUNT(DISTINCT CASE WHEN u.last_login >= current_date() - INTERVAL 1 DAYS THEN u.id END) as daily_active_users,
                COUNT(DISTINCT s.id) as active_sessions_today,
                SUM(um.cost) as total_cost_today,
                AVG(um.duration_seconds) as avg_response_time_today,
                SUM(CASE WHEN um.success = false THEN 1 ELSE 0 END) as total_errors_today
            FROM {self.catalog_name}.{self.schema_name}.tenants t
            LEFT JOIN {self.catalog_name}.{self.schema_name}.users u ON t.id = u.tenant_id
            LEFT JOIN {self.catalog_name}.{self.schema_name}.tutoring_sessions s ON t.id = s.tenant_id 
                AND DATE(s.started_at) = current_date()
            LEFT JOIN {self.catalog_name}.{self.schema_name}.usage_metrics um ON t.id = um.tenant_id 
                AND DATE(um.recorded_at) = current_date()
            WHERE t.is_active = true
            """)
            
            cursor.close()
            logger.info("✅ Monitoring dashboards created successfully")
            
        except Exception as e:
            logger.error(f"❌ Monitoring dashboard creation failed: {e}")
            raise
    
    async def validate_setup(self):
        """Validate the complete setup"""
        logger.info("🔍 Validating Databricks setup...")
        
        cursor = self.sql_connection.cursor()
        
        try:
            # Check all tables exist
            cursor.execute(f"""
            SHOW TABLES IN {self.catalog_name}.{self.schema_name}
            """)
            
            tables = cursor.fetchall()
            expected_tables = [
                'tenants', 'users', 'usage_metrics', 'ai_configs', 
                'courses', 'tutoring_sessions', 'billing_records',
                'ml_features', 'ml_predictions'
            ]
            
            existing_tables = [row[1] for row in tables]  # Table name is in second column
            
            for table in expected_tables:
                if table in existing_tables:
                    logger.info(f"✅ Table {table} exists")
                else:
                    logger.error(f"❌ Table {table} missing")
            
            # Check views exist
            cursor.execute(f"""
            SHOW VIEWS IN {self.catalog_name}.analytics
            """)
            
            views = cursor.fetchall()
            logger.info(f"✅ Created {len(views)} analytics views")
            
            cursor.close()
            logger.info("✅ Databricks setup validation completed")
            
        except Exception as e:
            logger.error(f"❌ Setup validation failed: {e}")
            raise


async def main():
    """Main setup function"""
    try:
        setup = DatabricksWorkspaceSetup()
        await setup.setup_complete_workspace()
        await setup.validate_setup()
        
        print("\n🎉 Databricks workspace setup completed successfully!")
        print("\nNext steps:")
        print("1. Configure your application to use the new Databricks tables")
        print("2. Run data migration scripts if needed")
        print("3. Set up monitoring and alerting")
        print("4. Configure ML workflows for personalized learning")
        
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())