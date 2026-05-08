# Cognitive Memory Skill - Usage Guide

## Quick Start

### 1. Installation

```bash
cd cognitive-memory-layer
pip install -r requirements.txt
python skills/cognitive-memory/install.py
```

This sets up the vault structure and creates the system prompt.

---

### 2. Basic Retrieval

```python
from skills.cognitive_memory.memory.api import CognitiveMemoryAPI

api = CognitiveMemoryAPI()

# Retrieve similar memories
memories = api.retrieve("how to optimize database queries", limit=5)

for memory in memories:
    print(f"[{memory['type']}] {memory['title']}")
    print(f"  {memory['summary']}")
    print()
```

---

### 3. Save a Memory

```python
# Save a workflow after completing a task
result = api.save(
    content="Step 1: Identify N+1 queries with pg_stat_statements. Step 2: Add indexes. Step 3: Use batch queries.",
    memory_type="workflow",
    title="Query Optimization Workflow",
    summary="How to optimize slow database queries",
    tags=["performance", "database", "optimization"]
)

print(result)
# Output: {"status": "saved", "memory_type": "workflow", "title": "Query Optimization Workflow"}
```

---

### 4. Reflect After Execution

```python
# Save learnings after completing a task
result = api.reflect(
    workflow_summary="Completed code review of 5 PRs, found N+1 query issues in 2 of them.",
    extraction="Always check SQL queries in code review. N+1 queries are the #1 performance issue.",
    memory_type="learning"
)

print(result)
```

---

### 5. Save to Vault (Direct File Storage)

```python
# Save content directly to vault without database
result = api.save_to_vault(
    content="# Database Optimization Checklist\n\n- Identify slow queries\n- Check indexes\n- etc.",
    folder="learnings",
    filename="db_optimization_checklist.md"
)

print(result)
```

---

### 6. Check Memory Statistics

```python
stats = api.get_stats()

print(f"Total Retrievals: {stats['retrievals']}")
print(f"Total Saves: {stats['saves']}")
print(f"Deduped: {stats['deduped']}")
print(f"By Type: {stats['memory_types']}")
print(f"Last Activity: {stats['last_retrieval']}")
```

---

## Advanced Usage

### Retrieval by Type

```python
# Retrieve only workflows
workflows = api.retrieve("code review", memory_type="workflow")

# Retrieve only failures/lessons
failures = api.retrieve("what can go wrong", memory_type="failures")
```

### Configuration

Environment variables control behavior:

```bash
export POSTGRES_HOST=localhost
export POSTGRES_DB=my_memory_db
export HYBRID_SEMANTIC_WEIGHT=0.8  # More semantic, less text
export SIMILARITY_THRESHOLD=0.85   # Higher = stricter dedup
```

### Deduplication

The system automatically skips memories similar to existing ones (>75% by default).

Check `.memory_stats.json`:

```json
{
  "retrievals": 10,
  "saves": 5,
  "deduped": 2,
  "memory_types": {
    "workflow": 3,
    "learning": 2
  }
}
```

---

## Integration with Agents

### For Claude Code / AI Agent

Use in your agent system prompt:

```
Before important tasks:
1. Call api.retrieve("task description")
2. Use results to inform execution

After completing tasks:
1. Call api.reflect(what_happened, what_learned)
2. Focus on reusable patterns
```

### Example Integration

```python
from skills.cognitive_memory.memory.api import CognitiveMemoryAPI

class AgentWithMemory:
    def __init__(self):
        self.memory = CognitiveMemoryAPI()

    def execute_task(self, task_description):
        # Retrieval phase
        context = self.memory.retrieve(task_description)
        print(f"Retrieved {len(context)} relevant memories")

        # Execution phase
        result = self.do_task(task_description, context)

        # Reflection phase
        if result['success']:
            self.memory.reflect(
                workflow_summary=f"Completed: {task_description}",
                extraction=result['learnings'],
                memory_type="learning"
            )

        return result

    def do_task(self, task, context):
        # Your task logic here
        pass
```

---

## Vault Structure

After installation, you have:

```
vault/
├── learnings/        # Extracted insights
├── workflows/        # Reusable procedures
├── failures/         # Lessons learned
├── styles/          # Conventions
├── skills/          # Techniques
└── prompts/         # Instructions
```

### Manually Add to Vault

```python
api.save_to_vault(
    content="# My Custom Note\n\nContent here",
    folder="learnings",
    filename="my_note.md"
)
```

The vault is git-friendly — commit and track your memories!

---

## Troubleshooting

### "No module named 'sentence_transformers'"

```bash
pip install sentence-transformers torch
```

### "Connection refused" to Postgres

Make sure Postgres is running:

```bash
docker-compose up -d postgres  # if using Docker
# or check your POSTGRES_HOST env var
```

### Stats file not created

The stats file is created on first use. Just run a retrieval or save.

---

## Philosophy

> The goal is not to complete one task, but to become incrementally more intelligent.

Each memory you save compounds future improvements. Over weeks and months, the vault becomes a personalized knowledge base of your successful patterns, learned lessons, and proven workflows.

---

## Next Steps

1. Run the demo scripts to see it in action
2. Integrate into your agent system
3. Customize the prompt system for your style
4. Watch `.memory_stats.json` grow
5. Review `vault/learnings/` to see patterns emerge
