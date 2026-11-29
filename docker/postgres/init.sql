-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create misinfo database if not exists (handled by POSTGRES_DB env var)
-- Additional setup
