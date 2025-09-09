-- Database initialization script for AI Mentor Buddy
-- This script sets up the initial database schema and configuration

-- Create necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For text search optimization
CREATE EXTENSION IF NOT EXISTS "btree_gin"; -- For composite index optimization

-- Create schema for AI buddy (optional, using public for simplicity)
-- CREATE SCHEMA IF NOT EXISTS ai_mentor_buddy;

-- Grant necessary permissions
-- Note: In production, create specific users with limited permissions
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ai_mentor_user') THEN
        CREATE ROLE ai_mentor_user LOGIN PASSWORD 'secure_password_change_in_production';
    END IF;
END
$$;

-- Grant permissions to the application user
GRANT CONNECT ON DATABASE ai_mentor_buddy TO ai_mentor_user;
GRANT USAGE ON SCHEMA public TO ai_mentor_user;
GRANT CREATE ON SCHEMA public TO ai_mentor_user;

-- Create indexes for better performance (will be created after table creation by SQLAlchemy)
-- These are additional indexes for specific query patterns

-- Function to update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Insert default system configurations
-- These will be inserted after tables are created
-- INSERT INTO system_config (key, value, description) VALUES
-- ('default_daily_conversation_limit', '50', 'Default daily conversation limit per user'),
-- ('ai_model_preference', '"gpt-4"', 'Default AI model to use'),
-- ('max_message_length', '2000', 'Maximum length for user messages'),
-- ('conversation_timeout_minutes', '30', 'Minutes of inactivity before conversation is marked as inactive'),
-- ('document_max_size_mb', '10', 'Maximum document upload size in MB'),
-- ('enable_feedback_collection', 'true', 'Whether to collect user feedback on AI responses'),
-- ('mentor_recommendation_threshold', '0.7', 'Minimum similarity threshold for mentor recommendations');

-- Function to reset daily conversation counts (to be called by a cron job)
CREATE OR REPLACE FUNCTION reset_daily_conversation_counts()
RETURNS void AS $$
BEGIN
    UPDATE users 
    SET daily_conversation_count = 0 
    WHERE last_conversation_date < CURRENT_DATE;
END;
$$ LANGUAGE plpgsql;

-- Function to clean up old audit logs (retention policy)
CREATE OR REPLACE FUNCTION cleanup_old_audit_logs()
RETURNS void AS $$
BEGIN
    DELETE FROM audit_logs 
    WHERE created_at < NOW() - INTERVAL '90 days';
END;
$$ LANGUAGE plpgsql;
