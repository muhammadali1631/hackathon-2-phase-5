-- Phase V Migration: Add advanced task management columns
-- Feature: 001-advanced-task-features
-- Date: 2026-02-09
-- Run this migration on Neon PostgreSQL database

BEGIN;

-- Add new columns (all nullable for backward compatibility)
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS priority VARCHAR(20) CHECK (priority IN ('low', 'medium', 'high', 'urgent'));
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS tags JSONB;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS due_date TIMESTAMPTZ;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS remind_at TIMESTAMPTZ;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS recurrence_rule JSONB;

-- Add validation constraints only if they don't exist
DO $$ 
BEGIN
    BEGIN
        ALTER TABLE tasks ADD CONSTRAINT remind_before_due CHECK (remind_at IS NULL OR due_date IS NULL OR remind_at < due_date);
    EXCEPTION
        WHEN duplicate_object THEN
            -- Constraint already exists, do nothing
            RAISE NOTICE 'Constraint remind_before_due already exists';
    END;

    BEGIN
        ALTER TABLE tasks ADD CONSTRAINT recurrence_requires_due CHECK (recurrence_rule IS NULL OR recurrence_rule::text = 'null' OR due_date IS NOT NULL);
    EXCEPTION
        WHEN duplicate_object THEN
            -- Constraint already exists, do nothing
            RAISE NOTICE 'Constraint recurrence_requires_due already exists';
    END;
END $$;

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority) WHERE priority IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_tasks_tags ON tasks USING GIN (tags jsonb_path_ops) WHERE tags IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks(due_date) WHERE due_date IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_tasks_remind_at ON tasks(remind_at) WHERE remind_at IS NOT NULL;

-- Enable trigram extension and create search indexes
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX IF NOT EXISTS idx_tasks_title_trgm ON tasks USING GIN (title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_tasks_description_trgm ON tasks USING GIN (description gin_trgm_ops);

COMMIT;

-- Rollback script (if needed)
-- BEGIN;
-- DROP INDEX IF EXISTS idx_tasks_priority;
-- DROP INDEX IF EXISTS idx_tasks_tags;
-- DROP INDEX IF EXISTS idx_tasks_due_date;
-- DROP INDEX IF EXISTS idx_tasks_remind_at;
-- DROP INDEX IF EXISTS idx_tasks_title_trgm;
-- DROP INDEX IF EXISTS idx_tasks_description_trgm;
-- ALTER TABLE tasks DROP CONSTRAINT IF EXISTS remind_before_due;
-- ALTER TABLE tasks DROP CONSTRAINT IF EXISTS recurrence_requires_due;
-- ALTER TABLE tasks DROP COLUMN IF EXISTS priority;
-- ALTER TABLE tasks DROP COLUMN IF EXISTS tags;
-- ALTER TABLE tasks DROP COLUMN IF EXISTS due_date;
-- ALTER TABLE tasks DROP COLUMN IF EXISTS remind_at;
-- ALTER TABLE tasks DROP COLUMN IF EXISTS recurrence_rule;
-- COMMIT;
