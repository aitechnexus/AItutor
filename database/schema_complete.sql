-- MomTeach AI Platform - Complete Database Schema
-- Databricks Unity Catalog with Row-Level Security (RLS)
-- 
-- Run this script in your Databricks SQL workspace to create all tables

-- ============================================================================
-- 1. COURSES TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS courses (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    title STRING NOT NULL,
    description STRING,
    grade_level STRING NOT NULL,
    subject STRING NOT NULL,
    status STRING DEFAULT 'draft',  -- draft, pending_approval, approved, published, deleted
    content STRING,
    outline STRING,
    created_at TIMESTAMP DEFAULT current_timestamp(),
    updated_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id)
COMMENT 'Courses created by teachers';

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_courses_tenant ON courses(tenant_id);
CREATE INDEX IF NOT EXISTS idx_courses_status ON courses(status);
CREATE INDEX IF NOT EXISTS idx_courses_user ON courses(user_id);
CREATE INDEX IF NOT EXISTS idx_courses_subject ON courses(subject);

-- ============================================================================
-- 2. COURSE VERSIONS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS course_versions (
    id STRING PRIMARY KEY,
    course_id STRING NOT NULL,
    tenant_id STRING NOT NULL,
    version_number INT NOT NULL,
    content STRING,
    changes STRING,
    created_by STRING NOT NULL,
    created_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id)
COMMENT 'Version history for courses';

CREATE INDEX IF NOT EXISTS idx_course_versions_course ON course_versions(course_id);
CREATE INDEX IF NOT EXISTS idx_course_versions_tenant ON course_versions(tenant_id);

-- ============================================================================
-- 3. AVATARS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS avatars (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    name STRING NOT NULL,
    description STRING,
    character_id STRING,  -- Hedra character ID
    voice_id STRING,      -- Cartesia voice ID
    status STRING DEFAULT 'draft',  -- draft, ready, processing, failed
    created_at TIMESTAMP DEFAULT current_timestamp(),
    updated_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id)
COMMENT 'AI avatars for tutoring';

CREATE INDEX IF NOT EXISTS idx_avatars_tenant ON avatars(tenant_id);
CREATE INDEX IF NOT EXISTS idx_avatars_user ON avatars(user_id);
CREATE INDEX IF NOT EXISTS idx_avatars_status ON avatars(status);

-- ============================================================================
-- 4. AVATAR PHOTOS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS avatar_photos (
    id STRING PRIMARY KEY,
    avatar_id STRING NOT NULL,
    tenant_id STRING NOT NULL,
    s3_key STRING NOT NULL,
    file_size BIGINT,
    mime_type STRING,
    uploaded_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id)
COMMENT 'Photos for avatar generation';

CREATE INDEX IF NOT EXISTS idx_avatar_photos_avatar ON avatar_photos(avatar_id);
CREATE INDEX IF NOT EXISTS idx_avatar_photos_tenant ON avatar_photos(tenant_id);

-- ============================================================================
-- 5. AVATAR VOICES TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS avatar_voices (
    id STRING PRIMARY KEY,
    avatar_id STRING NOT NULL,
    tenant_id STRING NOT NULL,
    s3_key STRING NOT NULL,
    file_size BIGINT,
    duration_seconds INT,
    uploaded_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id)
COMMENT 'Voice samples for avatar generation';

CREATE INDEX IF NOT EXISTS idx_avatar_voices_avatar ON avatar_voices(avatar_id);
CREATE INDEX IF NOT EXISTS idx_avatar_voices_tenant ON avatar_voices(tenant_id);

-- ============================================================================
-- 6. AVATAR VIDEOS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS avatar_videos (
    id STRING PRIMARY KEY,
    avatar_id STRING NOT NULL,
    tenant_id STRING NOT NULL,
    s3_key STRING NOT NULL,
    file_size BIGINT,
    duration_seconds INT,
    script STRING,
    status STRING DEFAULT 'processing',  -- processing, ready, failed
    created_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id)
COMMENT 'Generated avatar videos';

CREATE INDEX IF NOT EXISTS idx_avatar_videos_avatar ON avatar_videos(avatar_id);
CREATE INDEX IF NOT EXISTS idx_avatar_videos_tenant ON avatar_videos(tenant_id);
CREATE INDEX IF NOT EXISTS idx_avatar_videos_status ON avatar_videos(status);

-- ============================================================================
-- 7. TUTORING SESSIONS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS tutoring_sessions (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    student_id STRING NOT NULL,
    course_id STRING,
    avatar_id STRING,
    livekit_room_name STRING NOT NULL,
    status STRING DEFAULT 'scheduled',  -- scheduled, active, completed, cancelled
    started_at TIMESTAMP,
    ended_at TIMESTAMP,
    duration_minutes INT,
    recording_s3_key STRING,
    summary STRING,
    created_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id)
COMMENT 'Live tutoring sessions';

CREATE INDEX IF NOT EXISTS idx_tutoring_sessions_tenant ON tutoring_sessions(tenant_id);
CREATE INDEX IF NOT EXISTS idx_tutoring_sessions_user ON tutoring_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_tutoring_sessions_student ON tutoring_sessions(student_id);
CREATE INDEX IF NOT EXISTS idx_tutoring_sessions_status ON tutoring_sessions(status);

-- ============================================================================
-- 8. WORKFLOWS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS workflows (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    workflow_type STRING NOT NULL,  -- course_generate, video_generate, pii_scan
    resource_type STRING,
    resource_id STRING,
    status STRING DEFAULT 'pending',  -- pending, running, completed, failed
    progress INT DEFAULT 0,
    estimated_time INT,
    estimated_cost INT,
    actual_cost INT,
    result STRING,  -- JSON result
    error STRING,
    created_at TIMESTAMP DEFAULT current_timestamp(),
    updated_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id)
COMMENT 'MCP workflow execution tracking';

CREATE INDEX IF NOT EXISTS idx_workflows_tenant ON workflows(tenant_id);
CREATE INDEX IF NOT EXISTS idx_workflows_user ON workflows(user_id);
CREATE INDEX IF NOT EXISTS idx_workflows_status ON workflows(status);
CREATE INDEX IF NOT EXISTS idx_workflows_type ON workflows(workflow_type);

-- ============================================================================
-- 9. APPROVAL REQUESTS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS approval_requests (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    resource_type STRING NOT NULL,  -- course, avatar
    resource_id STRING NOT NULL,
    status STRING DEFAULT 'pending',  -- pending, approved, rejected
    reason STRING,
    reviewed_by STRING,
    reviewed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id)
COMMENT 'Approval workflow requests';

CREATE INDEX IF NOT EXISTS idx_approval_requests_tenant ON approval_requests(tenant_id);
CREATE INDEX IF NOT EXISTS idx_approval_requests_status ON approval_requests(status);
CREATE INDEX IF NOT EXISTS idx_approval_requests_resource ON approval_requests(resource_type, resource_id);

-- ============================================================================
-- 10. USAGE LEDGER TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS usage_ledger (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    feature STRING NOT NULL,  -- credits, video_minutes, tutoring_minutes, storage_gb
    units DECIMAL(10, 2) NOT NULL,
    status STRING DEFAULT 'committed',  -- reserved, committed, released
    workflow_id STRING,
    recorded_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id, recorded_at)
COMMENT 'Usage tracking for billing';

CREATE INDEX IF NOT EXISTS idx_usage_ledger_tenant ON usage_ledger(tenant_id);
CREATE INDEX IF NOT EXISTS idx_usage_ledger_feature ON usage_ledger(feature);
CREATE INDEX IF NOT EXISTS idx_usage_ledger_status ON usage_ledger(status);
CREATE INDEX IF NOT EXISTS idx_usage_ledger_recorded ON usage_ledger(recorded_at);

-- ============================================================================
-- 11. ENTITLEMENTS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS entitlements (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    plan_tier STRING NOT NULL,  -- free, starter, professional, enterprise
    max_credits INT DEFAULT 0,
    max_video_minutes INT DEFAULT 0,
    max_tutoring_minutes INT DEFAULT 0,
    max_storage_gb INT DEFAULT 0,
    max_avatars_per_user INT DEFAULT 0,
    max_courses_per_user INT DEFAULT 0,
    features STRING,  -- JSON array of enabled features
    valid_from TIMESTAMP DEFAULT current_timestamp(),
    valid_until TIMESTAMP,
    created_at TIMESTAMP DEFAULT current_timestamp(),
    updated_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id)
COMMENT 'Tenant entitlements and quotas';

CREATE INDEX IF NOT EXISTS idx_entitlements_tenant ON entitlements(tenant_id);
CREATE INDEX IF NOT EXISTS idx_entitlements_plan ON entitlements(plan_tier);

-- ============================================================================
-- 12. AUDIT LOGS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS audit_logs (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING,
    action STRING NOT NULL,
    resource_type STRING,
    resource_id STRING,
    details STRING,  -- JSON details
    ip_address STRING,
    user_agent STRING,
    timestamp TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id, timestamp)
COMMENT 'Audit trail for compliance';

CREATE INDEX IF NOT EXISTS idx_audit_logs_tenant ON audit_logs(tenant_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_user ON audit_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp);

-- ============================================================================
-- ROW-LEVEL SECURITY (RLS) FUNCTIONS
-- ============================================================================

-- Create RLS function for tenant isolation
CREATE OR REPLACE FUNCTION check_tenant_access(tenant_id STRING)
RETURNS BOOLEAN
RETURN current_user() = tenant_id OR is_member('admin');

-- Apply RLS to all tables
ALTER TABLE courses SET ROW FILTER check_tenant_access(tenant_id) ON;
ALTER TABLE course_versions SET ROW FILTER check_tenant_access(tenant_id) ON;
ALTER TABLE avatars SET ROW FILTER check_tenant_access(tenant_id) ON;
ALTER TABLE avatar_photos SET ROW FILTER check_tenant_access(tenant_id) ON;
ALTER TABLE avatar_voices SET ROW FILTER check_tenant_access(tenant_id) ON;
ALTER TABLE avatar_videos SET ROW FILTER check_tenant_access(tenant_id) ON;
ALTER TABLE tutoring_sessions SET ROW FILTER check_tenant_access(tenant_id) ON;
ALTER TABLE workflows SET ROW FILTER check_tenant_access(tenant_id) ON;
ALTER TABLE approval_requests SET ROW FILTER check_tenant_access(tenant_id) ON;
ALTER TABLE usage_ledger SET ROW FILTER check_tenant_access(tenant_id) ON;
ALTER TABLE entitlements SET ROW FILTER check_tenant_access(tenant_id) ON;
ALTER TABLE audit_logs SET ROW FILTER check_tenant_access(tenant_id) ON;

-- ============================================================================
-- VERIFICATION QUERIES
-- ============================================================================

-- Verify all tables created
SHOW TABLES;

-- Verify RLS is enabled
SHOW CREATE TABLE courses;
SHOW CREATE TABLE avatars;
SHOW CREATE TABLE tutoring_sessions;

-- Test RLS (should return empty if no data for current user)
SELECT COUNT(*) as course_count FROM courses;
SELECT COUNT(*) as avatar_count FROM avatars;
SELECT COUNT(*) as session_count FROM tutoring_sessions;

-- ============================================================================
-- SAMPLE DATA (Optional - for testing)
-- ============================================================================

-- Insert sample tenant entitlements
INSERT INTO entitlements (
    id, tenant_id, plan_tier,
    max_credits, max_video_minutes, max_tutoring_minutes,
    max_storage_gb, max_avatars_per_user, max_courses_per_user,
    features
) VALUES (
    'ent-test-001',
    'tenant-test-001',
    'professional',
    1000,  -- 1000 credits
    100,   -- 100 video minutes
    500,   -- 500 tutoring minutes
    10,    -- 10 GB storage
    5,     -- 5 avatars per user
    20,    -- 20 courses per user
    '["course_generation", "avatar_creation", "live_tutoring", "pii_scanning"]'
);

-- ============================================================================
-- MAINTENANCE QUERIES
-- ============================================================================

-- Optimize tables (run periodically)
OPTIMIZE courses;
OPTIMIZE avatars;
OPTIMIZE tutoring_sessions;
OPTIMIZE usage_ledger;
OPTIMIZE audit_logs;

-- Vacuum old data (run periodically, keeps 7 days of history)
VACUUM courses RETAIN 168 HOURS;
VACUUM avatars RETAIN 168 HOURS;
VACUUM tutoring_sessions RETAIN 168 HOURS;

-- Analyze tables for query optimization
ANALYZE TABLE courses COMPUTE STATISTICS;
ANALYZE TABLE avatars COMPUTE STATISTICS;
ANALYZE TABLE tutoring_sessions COMPUTE STATISTICS;

-- ============================================================================
-- SCHEMA COMPLETE
-- ============================================================================

SELECT 'Schema creation complete!' as status;
SELECT COUNT(*) as table_count FROM information_schema.tables WHERE table_schema = current_database();
