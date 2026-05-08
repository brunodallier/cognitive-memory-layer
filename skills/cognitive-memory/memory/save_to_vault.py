from .api import CognitiveMemoryAPI


def save_to_vault_demo():
    """Demo: Save content directly to Obsidian vault with metadata."""
    api = CognitiveMemoryAPI()

    # Example 1: Save as a skill with Obsidian formatting
    content = """## What It Is

A systematic approach to code review that catches bugs, improves quality, and shares knowledge.

## Checklist

- [ ] Database queries for N+1 problems
- [ ] Error handling and logging
- [ ] Function complexity (cyclomatic)
- [ ] Security vulnerabilities
- [ ] Test coverage for edge cases

## Priority Order

1. Correctness — does it work?
2. Performance — is it fast?
3. Maintainability — can others understand it?
4. Security — are there vulnerabilities?
5. Style — is it consistent?

## When to Use

Use this workflow for:
- Pull request reviews
- Code refactoring
- Architecture changes
"""

    result = api.save_to_vault(
        content=content,
        title="Code Review Workflow",
        folder="workflows",
        tags=["code-review", "quality", "process"],
        links=["Query Optimization", "Security Patterns"],
        memory_type="workflow"
    )

    print(f"Saved workflow: {result}")

    # Example 2: Save a learning with Obsidian formatting
    learning_content = """## The Pattern

80% of performance issues come from 20% of queries. Specifically, N+1 queries.

## Why It Matters

- N+1: 1 query for parent, N queries for each child = slow
- Batch: 1 query for parent, 1 query for all children = fast
- 10-100x performance improvement common

## How to Detect

```sql
-- Look for patterns like:
SELECT * FROM users;  -- 1 query
for each user:
  SELECT * FROM posts WHERE user_id = ?  -- N queries
```

Use `pg_stat_statements` to find worst offenders.

## Solution

- Use JOIN for simple cases
- Use batch loading for complex cases
- Use lazy loading only as last resort

## Remember

Always test with realistic data volume. Small data hides N+1 issues.
"""

    result2 = api.save_to_vault(
        content=learning_content,
        title="N Plus One Query Pattern",
        folder="learnings",
        tags=["performance", "database", "patterns"],
        links=["Database Optimization", "Performance Monitoring"],
        memory_type="learning"
    )

    print(f"Saved learning: {result2}")

    # Generate Map of Content
    moc_path = api.generate_moc()
    print(f"Generated MOC: {moc_path}")


if __name__ == "__main__":
    save_to_vault_demo()