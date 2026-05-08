# Cognitive Memory Skill

Persistent cognitive memory system for AI agents with semantic search, procedural learning, and reflection loops.

---

## Capabilities

✓ Semantic memory retrieval (embeddings + full-text hybrid search)  
✓ Procedural memory storage (workflows, strategies, patterns)  
✓ Reflection loops (extract learnings after execution)  
✓ Contextual reuse (apply past knowledge to current tasks)  
✓ Automatic deduplication (avoid storing redundant memories)  
✓ Memory statistics tracking (observability)  
✓ Configurable retrieval behavior  
✓ Vault filesystem integration  

---

## Cognitive Workflow

### 1. Retrieval Phase
Before important tasks:
```python
from memory.api import CognitiveMemoryAPI
api = CognitiveMemoryAPI()
memories = api.retrieve("your task description", limit=5)
```

### 2. Execution Phase
Use retrieved context to improve task execution.

### 3. Reflection Phase
After completion:
```python
api.reflect("what was done", "what was learned", memory_type="learning")
```

### 4. Storage Phase
Save successful workflows:
```python
api.save(content, memory_type="workflow", title="...", tags=[...])
```

---

## API Reference

### `retrieve(query, limit=5, memory_type=None)`
Hybrid semantic + full-text search.

**Returns:** List of memories with semantic_score and text_score.

### `save(content, memory_type, title, summary=None, tags=None)`
Save memory with deduplication check.

**Returns:** Status dict with dedup info if applicable.

### `reflect(workflow_summary, extraction, memory_type="learning")`
Save reflection to vault.

**Returns:** File path.

### `save_to_vault(content, folder="learnings", filename=None)`
Direct vault storage (bypass database).

**Returns:** File path.

### `get_stats()`
Get memory usage statistics.

**Returns:** Dict with retrievals, saves, deduped count, etc.

---

## Memory Types

- **workflows**: Reusable step-by-step procedures
- **learnings**: Insights and accumulated knowledge  
- **failures**: Important mistakes and lessons
- **styles**: Conventions and patterns
- **skills**: Specific techniques
- **prompts**: Effective instructions

---

## Vault Structure

```
vault/
├── learnings/      # Extracted insights and patterns
├── workflows/      # Saved procedures
├── failures/       # Important failures to avoid
├── styles/         # Conventions and style guides
├── skills/         # Specific techniques
└── prompts/        # Useful prompts and instructions
```

---

## Configuration

Set environment variables to customize behavior:

```bash
export POSTGRES_HOST=ai-postgres
export POSTGRES_DB=agent_memory
export POSTGRES_USER=agent
export POSTGRES_PASSWORD=agent

export EMBEDDING_MODEL=all-MiniLM-L6-v2
export HYBRID_SEMANTIC_WEIGHT=0.7
export HYBRID_TEXT_WEIGHT=0.3
export RETRIEVAL_LIMIT=5
export SIMILARITY_THRESHOLD=0.75
export VAULT_PATH=vault
```

---

## Memory Statistics

The system tracks:
- Total retrievals
- Total saves by type
- Deduplication events
- Last retrieval/save timestamps
- Memory breakdown by type

View stats:
```python
api.get_stats()
```

Output: `.memory_stats.json`

---

## Deduplication Strategy

Before saving, the system checks for similar memories (>75% semantic similarity).

If found, the save is skipped and marked as "deduped" in stats.

This keeps the vault focused and prevents redundancy.

---

## Cognitive Goal

Transform agent behavior from:

**"One-time task executor"**

to:

**"Persistent procedural intelligence system"**

Over time, memories accumulate and compound, improving execution quality on each iteration.