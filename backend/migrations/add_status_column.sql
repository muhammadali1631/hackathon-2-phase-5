-- Migration: Add missing status column to tasks table
-- Feature: 001-advanced-task-features
-- Date: 2026-02-09
-- Run this migration on Neon PostgreSQL database

BEGIN;

-- Add status column if it doesn't exist
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'todo' CHECK (status IN ('todo', 'in-progress', 'completed'));

-- Create index for status column if it doesn't exist
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);

COMMIT;

-- Rollback script (if needed)
-- BEGIN;
-- DROP INDEX IF EXISTS idx_tasks_status;
-- ALTER TABLE tasks DROP COLUMN IF EXISTS status;
-- COMMIT;