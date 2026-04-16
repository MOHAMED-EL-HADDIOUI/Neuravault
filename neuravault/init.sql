-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Performance tuning for production
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '128MB';
ALTER SYSTEM SET max_connections = 100;
ALTER SYSTEM SET work_mem = '16MB';

-- Apply settings
SELECT pg_reload_conf();

-- Create indexes for performance (run after tables are created)
-- These will be created by SQLAlchemy, but we add some additional ones
