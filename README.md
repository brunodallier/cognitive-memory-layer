# cognitive-memory-layer

> Persistent cognitive memory skill for AI agents with semantic search, procedural learning, and reflection loops.

Enables AI systems to retrieve knowledge, reflect on outcomes, and improve over time through accumulated experience.

---

## ✨ What This Is

A **cognitive memory enhancement layer** that plugs into existing AI agents to provide:

✓ Semantic memory (embeddings-based retrieval)  
✓ Procedural memory (reusable workflows)  
✓ **Skills System** (transform experience into reusable procedures)  
✓ Reflection loops (extract learnings after tasks)  
✓ Hybrid search (70% semantic + 30% full-text)  
✓ Automatic deduplication (>75% similarity)  
✓ Pattern detection (suggest skill creation)  
✓ Memory statistics tracking  
✓ File-based vault (git-friendly)  
✓ API + direct vault access  

Not a framework, not a runtime — **just memory that makes you smarter**.

---

## 🎯 Core Idea

> Most AI systems only operate on short-term context.

This skill transforms agents from **"one-shot executors"** into **"persistent procedural intelligence systems"**.

The agent becomes smarter with each task through accumulated knowledge:
- Workflows you've proven effective
- Patterns you've discovered
- Failures you've learned from
- Strategies that worked

---

## 🚀 Quick Start

### Installation

```bash
git clone https://github.com/brunodallier/cognitive-memory-layer.git
cd cognitive-memory-layer
pip install -r requirements.txt
python skills/cognitive-memory/install.py
```

### Basic Usage

```python
from skills.cognitive_memory.memory.api import CognitiveMemoryAPI

api = CognitiveMemoryAPI()

# Retrieve relevant memories
memories = api.retrieve("how to optimize database queries")

# Execute your task using retrieved context...

# Save what you learned
api.save(
    content="...",
    memory_type="workflow",
    title="Query Optimization Steps",
    tags=["performance", "database"]
)
```

See [USAGE.md](skills/cognitive-memory/USAGE.md) for detailed examples.

---

## 📚 Features

### Semantic Retrieval
Hybrid search combining embeddings + full-text:
```python
memories = api.retrieve(query, limit=5, memory_type="workflow")
```

### Procedural Memory
Store reusable workflows and patterns:
```python
api.save(content, memory_type="workflow", title="...", tags=[...])
```

### Reflection & Learning
Extract insights after task completion:
```python
api.reflect(workflow_summary, extraction, memory_type="learning")
```

### Deduplication
Automatically skip similar memories (>75% semantic similarity).

### Statistics
Track memory usage and growth:
```python
stats = api.get_stats()
# {"retrievals": 42, "saves": 15, "deduped": 3, "memory_types": {...}}
```

---

## 🏗️ Architecture

```
skills/cognitive-memory/
├── SKILL.md              # Feature documentation
├── USAGE.md              # Usage guide with examples
├── install.py            # Setup script
├── prompts/
│   └── cognitive-system-prompt.md    # AI system prompt
└── memory/
    ├── api.py            # Main API (use this!)
    ├── config.py         # Configuration
    ├── stats.py          # Statistics tracking
    ├── retrieval_engine.py
    ├── save_memory.py
    ├── reflection.py
    ├── save_to_vault.py
    └── __init__.py

vault/                     # Persistent knowledge base (created by install)
├── learnings/
├── workflows/
├── failures/
├── styles/
├── skills/
└── prompts/
```

---

## 🔄 Cognitive Workflow

```
Before Task:  RETRIEVE → relevant memories
During Task:  EXECUTE → using context
After Task:   REFLECT → extract learnings
             STORE → save to vault
Next Task:    REUSE → knowledge compounds
```

---

## ⚙️ Configuration

Environment variables customize behavior:

```bash
export POSTGRES_HOST=ai-postgres              # DB host
export EMBEDDING_MODEL=all-MiniLM-L6-v2      # Embedding model
export HYBRID_SEMANTIC_WEIGHT=0.7            # Search balance
export SIMILARITY_THRESHOLD=0.75             # Dedup threshold
export RETRIEVAL_LIMIT=5                     # Results per query
```

See [config.py](skills/cognitive-memory/memory/config.py) for all options.

---

## 📊 Memory Statistics

The system tracks:
- Total retrievals
- Total saves by type
- Deduplication events
- Memory composition

Output: `.memory_stats.json`

```json
{
  "retrievals": 42,
  "saves": 15,
  "deduped": 3,
  "memory_types": {
    "workflow": 8,
    "learning": 5,
    "failure": 2
  },
  "last_retrieval": "2026-05-08T14:23:45.123456"
}
```

---

## 🎓 Philosophy

Built on:
- **Long-term memory** over short-term context
- **Procedural knowledge** over raw outputs
- **Reuse** over recomputation
- **Reflection** over repetition
- **Simplicity** over complexity

---

## 🔌 Integration

Works with any AI agent:
- Claude Code
- Goose
- Custom agents
- LLM applications

No vendor lock-in. Just memory.

---

## 📖 Documentation

- [SKILL.md](skills/cognitive-memory/SKILL.md) — Feature overview & API reference
- [USAGE.md](skills/cognitive-memory/USAGE.md) — Detailed usage examples
- [System Prompt](skills/cognitive-memory/prompts/cognitive-system-prompt.md) — AI instructions
- [API Source](skills/cognitive-memory/memory/api.py) — Implementation

---

## 💾 What You Get

After installation:

```
vault/                    # Your persistent knowledge base
├── learnings/           # Insights and patterns
├── workflows/           # Proven procedures
├── failures/            # Lessons learned
├── styles/              # Conventions & preferences
├── skills/              # Techniques
└── prompts/             # Useful instructions
```

All files are markdown — git-friendly, human-readable, versionable.

---

## 🚧 What This Is NOT

- Not a chatbot framework
- Not an agent runtime
- Not a multi-agent system
- Not a workflow engine
- Not a database product

It's a **memory layer** you control.

---

## 📈 Growth Over Time

Week 1: Build initial workflows  
Week 2: Apply and refine patterns  
Week 3: Accumulate learnings  
Week 4+: Compound improvements emerge  

The more you use it, the more intelligent your agent becomes.

---

## 📝 License

MIT

---

## 🔗 Inspired By

[Hermes Agent](https://hermes-agent.nousresearch.com/) — retrieve → reflect → act

---

## 🤝 For Personal Use

This is optimized for individual agent enhancement and personal knowledge accumulation.

Want to contribute or adapt? Open an issue or PR!