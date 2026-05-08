# Skill System - Complete Guide

The Skill System transforms repeated actions into **reusable procedures** that improve over time.

---

## 🎯 Core Concept

```
TASK EXECUTION
    ↓
PATTERN DETECTED ("You did this 3 times")
    ↓
SKILL CREATED
    ↓
SKILL APPLIED (saves time, improves quality)
    ↓
SKILL IMPROVED (v2, v3, ...)
```

A **Skill** = "Recipe for how to do something well"

---

## 📚 Quick Start

### 1. Create a Skill

```python
from memory.api import CognitiveMemoryAPI

api = CognitiveMemoryAPI()

# Create a skill (version 1)
result = api.create_skill(
    name="Database Query Optimization",
    context="When you encounter slow database queries",
    steps=[
        "Use pg_stat_statements to identify slow queries",
        "Analyze execution plan with EXPLAIN",
        "Look for N+1 query patterns first",
        "Add indexes to frequently filtered columns",
        "Use batch loading instead of loops",
        "Test with realistic data volume"
    ],
    tools=["pg_stat_statements", "EXPLAIN", "pgAdmin"],
    patterns=["Batch Loading", "Index Strategy"],
    limitations="Works best for <10M row tables"
)

print(result)
# {"status": "created", "name": "Database Query Optimization", "version": 1}
```

### 2. Apply a Skill

```python
# When you're about to do something similar, apply the skill
skill = api.apply_skill("Database Query Optimization")

print(skill["steps"])
# Now you have the procedure ready!
```

### 3. Improve a Skill

```python
# After discovering a better approach, improve the skill
result = api.improve_skill(
    name="Database Query Optimization",
    improvements="Added connection pooling recommendation",
    new_steps=[
        "Use pg_stat_statements to identify slow queries",
        "Analyze execution plan with EXPLAIN",
        "Look for N+1 query patterns first",
        "Add indexes to frequently filtered columns",
        "Use batch loading instead of loops",
        "Implement connection pooling (pgBouncer)",  # NEW
        "Test with realistic data volume"
    ]
)

print(result)
# {"status": "improved", "old_version": 1, "new_version": 2}
```

### 4. Automatic Skill Suggestions

```python
# System suggests new skills based on what you repeat

# First, log executions
api.log_execution(
    task="optimize_queries",
    context="Found N+1 pattern in dashboard",
    result={"improvement": "50x faster"},
    success=True
)

# After 3+ repetitions, system suggests
suggestions = api.suggest_skills()
print(suggestions)
# [{"suggested_skill_name": "Optimize Queries", "repetitions": 3, ...}]
```

---

## 🔄 Skill Lifecycle

### Phase 1: Creation (v1)

```
You discover a useful procedure
    ↓
Create skill with steps, tools, patterns
    ↓
Skill version 1 created
```

### Phase 2: Application

```
Next time similar task comes up
    ↓
Apply skill (api.apply_skill)
    ↓
Follow the steps
    ↓
Get better results faster
```

### Phase 3: Improvement

```
Discover better approach
    ↓
Improve skill with new version
    ↓
Version 1 marked as deprecated
    ↓
Version 2 becomes active
```

### Phase 4: Reuse

```
Skill v2 applied to similar tasks
    ↓
Better results than v1
    ↓
Metrics show improvement
    ↓
System becomes smarter
```

---

## 📊 Tracking Skill Effectiveness

### Get Skill Metrics

```python
# View statistics on skill usage
stats = api.get_stats()

print(stats["skill_metrics"])
# {
#   "Database Query Optimization": {
#     "created": "2026-05-08T14:23:45",
#     "times_applied": 12,
#     "success_count": 11,
#     "versions": 2
#   }
# }
```

### Get Skill History

```python
# See how a skill evolved
history = api.get_skill_history("Database Query Optimization")

# [
#   {"version": 1, "created": "2026-05-08T...", "improvements": []},
#   {"version": 2, "created": "2026-05-09T...", "improvements": ["Added connection pooling"]},
# ]
```

### List All Skills

```python
# See all active skills
skills = api.list_skills()

# [
#   {"name": "Database Query Optimization", "version": 2, "file": "..."},
#   {"name": "Code Review Procedure", "version": 1, "file": "..."},
# ]
```

---

## 🤖 Automatic Pattern Detection

The system watches for patterns and suggests skills automatically.

### How It Works

```python
# You execute tasks normally and log them
api.log_execution("optimize_queries", "Fixed N+1 in dashboard", {...}, success=True)
api.log_execution("optimize_queries", "Added indexes to users table", {...}, success=True)
api.log_execution("optimize_queries", "Batch loaded posts for users", {...}, success=True)

# After 3+ similar successful executions, system suggests
suggestions = api.suggest_skills()
# [{"suggested_skill_name": "Optimize Queries", "repetitions": 3, "success_rate": "100%"}]
```

### Finding Similar Tasks

```python
# Before starting a task, find what you've done before
similar = api.find_similar_tasks("optimize database performance")

# Returns:
# [
#   {"past_task": "optimize_queries", "success": true, "context": "..."},
#   {"past_task": "add_database_indexes", "success": true, "context": "..."}
# ]

# Then apply relevant skills!
```

### Execution Summary

```python
# See overall patterns
summary = api.get_execution_summary()

# {
#   "total_executions": 42,
#   "successful": 38,
#   "failed": 4,
#   "success_rate": "90.5%",
#   "by_task": {
#     "optimize_queries": {"executed": 12, "success_rate": "91%"},
#     "code_review": {"executed": 8, "success_rate": "100%"},
#     ...
#   }
# }
```

---

## 📝 Example Skill Structure

### In Obsidian (vault/skills/)

```markdown
---
title: Database Query Optimization
type: skill
version: 2
status: active
created: 2026-05-08T14:23:45
previous_version: 1
improvements: ["Added connection pooling"]
---

# Database Query Optimization

## Context

When you encounter slow database queries, follow this skill.

## Steps

1. Use pg_stat_statements to identify slow queries
2. Analyze execution plan with EXPLAIN
3. Look for N+1 query patterns first
4. Add indexes to frequently filtered columns
5. Use batch loading instead of loops
6. Implement connection pooling (pgBouncer)
7. Test with realistic data volume

## Tools

- pg_stat_statements
- EXPLAIN
- pgAdmin
- pgBouncer

## Patterns & Approaches

- Batch Loading
- Query Caching
- Index Strategy
- Connection Pooling

## Limitations

Works best for <10M row tables. For larger datasets, consider partitioning.
```

---

## 🚀 Real-World Workflow

### Day 1: First Execution

```python
# Optimize a slow query manually
api.log_execution(
    task="optimize_queries",
    context="Dashboard was slow - found N+1 in user list",
    result={"before": "2s", "after": "0.1s", "improvement": "20x"},
    success=True
)
```

### Day 3: Second Execution

```python
# Another slow query issue
api.log_execution(
    task="optimize_queries",
    context="API endpoint slow - same N+1 pattern",
    result={"before": "5s", "after": "0.2s", "improvement": "25x"},
    success=True
)
```

### Day 5: Third Execution + Suggestion

```python
# Third time doing this
api.log_execution(
    task="optimize_queries",
    context="Report generation was slow",
    result={"before": "10s", "after": "0.5s", "improvement": "20x"},
    success=True
)

# System suggests creating a skill!
suggestions = api.suggest_skills()
# [{"suggested_skill_name": "Optimize Queries", "repetitions": 3, "success_rate": "100%"}]

# Create the skill
api.create_skill(
    name="Query Optimization",
    context="When you encounter N+1 queries or slow database operations",
    steps=[
        "Identify slow queries with monitoring",
        "Check for N+1 patterns first",
        "Use batch loading or JOIN",
        "Add indexes to filtered columns",
        "Test with realistic data volume"
    ],
    tools=["pg_stat_statements", "EXPLAIN"],
    patterns=["Batch Loading", "Query Optimization"]
)
```

### Day 7+: Applying & Improving

```python
# New slow query issue
similar = api.find_similar_tasks("slow query")
# Sees we've done this before

# Apply the skill
skill = api.apply_skill("Query Optimization")
print(skill["steps"])
# Follows the steps - fixes it in 10 minutes instead of 1 hour

# After discovering connection pooling helps
api.improve_skill(
    name="Query Optimization",
    improvements="Added connection pooling for persistent connections",
    new_steps=[...with pooling...]
)

# Skill is now v2 - better than v1
# All future applications use v2
```

---

## 💡 Best Practices

### 1. **Keep Steps Clear & Actionable**

❌ Bad:
```
steps=["optimize database"]
```

✅ Good:
```
steps=[
    "Run: SELECT * FROM pg_stat_statements WHERE calls > 100",
    "Copy query from query column",
    "Run: EXPLAIN ANALYZE <query>",
    "Look for Seq Scan on large tables",
    "Add index: CREATE INDEX ON table(column)"
]
```

### 2. **List Real Tools & Patterns**

```python
tools=["psql", "EXPLAIN", "pgAdmin", "pg_stat_statements"]
patterns=["Batch Loading", "Connection Pooling", "Index Strategy"]
```

### 3. **Document Limitations**

```python
limitations="Works for <10M rows. Larger datasets need partitioning."
```

### 4. **Log Executions Consistently**

```python
# After applying a skill, log what happened
api.log_execution(
    task="optimize_queries",
    context="Applied batch loading to dashboard queries",
    result={"improvement": "50x", "before": "2s", "after": "40ms"},
    success=True
)
```

### 5. **Review Suggestions Regularly**

```python
# Once a week, check for suggested skills
suggestions = api.suggest_skills()
for suggestion in suggestions:
    print(f"Consider creating: {suggestion['suggested_skill_name']}")
    # You decide whether to create it
```

---

## 📈 Measuring Success

Your skill system is working when:

✓ `stats["skills_applied"] > stats["skills_created"]` — Using more than creating  
✓ You notice tasks getting done faster  
✓ Suggestions match what you actually repeat  
✓ Skills have v2, v3 (evolving based on experience)  
✓ Similar tasks are found before you start  

---

## 🎓 Advanced: Skill Composition

For complex tasks, combine multiple skills:

```python
# Complex task needs multiple skills
task = "Refactor legacy API"

similar = api.find_similar_tasks(task)
applicable_skills = [
    "Query Optimization",
    "Code Review Procedure",
    "Testing Strategy",
    "Database Schema Evolution"
]

# Apply all relevant skills in order
for skill_name in applicable_skills:
    skill = api.apply_skill(skill_name)
    print(f"\n=== {skill_name} ===")
    for step in skill["steps"]:
        print(f"  {step}")

# This becomes your complete procedure for the task
```

---

## 🔍 Troubleshooting

### "Skill not found" error

```python
# Check what skills exist
skills = api.list_skills()
print([s["name"] for s in skills])

# Spell must match exactly (case-sensitive)
```

### No suggestions appearing

```python
# Need at least 3 similar executions in last 7 days
summary = api.get_execution_summary()
print(summary["by_task"])

# Log more executions to reach threshold
```

### Skill v2 not being applied

```python
# Always applies the latest version automatically
# Check version:
skill = api.apply_skill("My Skill")
print(f"Applied version: {skill['version']}")
```

---

## 📚 Related

- [Full API Reference](SKILL.md)
- [Architecture](../../ARCHITECTURE.md)
- [Obsidian Integration](OBSIDIAN.md)

---

**Remember:** Skills are not fixed. They evolve as you learn better approaches.

The system is designed to make you **incrementally more effective** with every repetition.
