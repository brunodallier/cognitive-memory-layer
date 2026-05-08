-- Migration 001: v3 schema additions for 4-factor ranking + importance triage
-- Idempotent: safe to run multiple times.
-- Also auto-applied by MemoryLayer._ensure_schema() on startup.

ALTER TABLE memories ADD COLUMN IF NOT EXISTS access_count INT DEFAULT 0;
ALTER TABLE memories ADD COLUMN IF NOT EXISTS last_accessed TIMESTAMPTZ;
ALTER TABLE memories ADD COLUMN IF NOT EXISTS importance FLOAT DEFAULT 0.5;

-- Optional indexes for performance (uncomment for production scale):
-- CREATE INDEX IF NOT EXISTS idx_memories_last_accessed ON memories (last_accessed);
-- CREATE INDEX IF NOT EXISTS idx_memories_importance ON memories (importance);
