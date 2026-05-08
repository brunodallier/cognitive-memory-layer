# Cognitive Memory System Architecture

Complete overview of how all components work together.

---

## 🏗️ System Layers

```
┌─────────────────────────────────────────────────────────┐
│                    AI AGENT                             │
│         (Claude Code / Custom Agent)                    │
└────────────────────┬────────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        │                         │
        ▼                         ▼
┌──────────────────┐      ┌──────────────────┐
│   RETRIEVAL      │      │   EXECUTION      │
│  (Before Task)   │      │   (During Task)  │
└────────┬─────────┘      └────────┬─────────┘
         │                        │
         │ Vector DB              │
         │ + Semantic Search       │
         │                        │
         ▼                         ▼
    ┌─────────────────────────────────────┐
    │   REFLECTION & EXTRACTION           │
    │   (After Task)                      │
    └──────────┬──────────────────────────┘
               │
               ▼
    ┌─────────────────────────────────────┐
    │  OBSIDIAN KNOWLEDGE LAYER           │
    │  ├── skills/                        │
    │  ├── workflows/                     │
    │  ├── learnings/                     │
    │  ├── prompts/                       │
    │  ├── styles/                        │
    │  └── failures/                      │
    └─────────────────────────────────────┘
```

---

## 🔄 Complete Data Flow

### 1. Before Execution: Retrieval Phase

```
User Query
    ↓
Generate Embedding (sentence-transformers)
    ↓
Vector DB Search (PostgreSQL + pgvector)
    ↓
Hybrid Search:
  ├─ 70% Semantic Score (cosine similarity)
  └─ 30% Full-Text Score (BM25)
    ↓
Ranked Results
    ↓
Inject into LLM Context
    ↓
Agent Executes with Knowledge
```

**Files Involved:**
- `retrieval_engine.py` — Core retrieval logic
- `api.py` — Main interface
- `config.py` — Search parameters

---

### 2. During Execution: Task Execution

Agent uses:
- Retrieved context from Obsidian
- Original user query
- Current LLM capabilities

Produces:
- Task output
- Execution logs (optional)
- Side effects

---

### 3. After Execution: Reflection & Extraction

```
Task Completed
    ↓
Analyze Results
    ↓
Extract Patterns:
  ├─ What worked?
  ├─ What could be reused?
  ├─ What failed?
  └─ What did we learn?
    ↓
Generate Knowledge Note
    ↓
Check for Duplicates (Deduplication)
    ├─ If >75% similar: Skip (record dedup)
    └─ If unique: Save
    ↓
Store to Obsidian
    ↓
Update Statistics
```

**Files Involved:**
- `reflection.py` — Reflection demo
- `obsidian.py` — Note formatting with metadata
- `stats.py` — Tracking usage
- `api.py` — Main interface

---

### 4. Storage: Obsidian Knowledge Base

Each note includes:

```yaml
---
title: Database Query Optimization
created: 2026-05-08T14:23:45.123456
type: skill
tags: [performance, database, optimization]
links: [SQL Analysis, Testing Strategy, Monitoring]
summary: How to identify and fix slow queries
---

## Content Here

### Steps
1. Identify slow queries
2. Analyze execution plans
3. Add indexes
4. Test with realistic data

## Related
- [[SQL Analysis]]
- [[Testing Strategy]]
```

This creates a **semantic graph** of interconnected knowledge.

---

## 🗄️ Data Stores

### PostgreSQL (Vector Database)

**Table: memories**
```sql
CREATE TABLE memories (
    id SERIAL PRIMARY KEY,
    type VARCHAR(50),           -- workflow, learning, skill, etc
    title VARCHAR(255),
    content TEXT,
    summary TEXT,
    tags TEXT[],
    embedding vector(384),      -- from sentence-transformers
    search_vector tsvector,     -- for full-text search
    created_at TIMESTAMP
);
```

**Purpose:**
- Fast semantic search (cosine similarity)
- Full-text search (BM25)
- Historical retrieval (all memories indexed)
- Hybrid ranking (70% semantic + 30% text)

### Obsidian Vault (Filesystem)

**Structure:**
```
vault/
├── MOC.md                 # Auto-generated index
├── skills/                # Reusable procedures
├── workflows/             # Step-by-step sequences
├── learnings/             # Insights and patterns
├── prompts/               # Effective instructions
├── styles/                # Stylistic conventions
└── failures/              # Important mistakes
```

**Purpose:**
- Human-readable knowledge base
- Git version control
- Direct inspection
- Markdown tools integration
- Portable backup

### Statistics File

**.memory_stats.json**
```json
{
  "retrievals": 42,
  "saves": 15,
  "reflections": 8,
  "deduped": 3,
  "memory_types": {
    "workflow": 5,
    "learning": 7,
    "skill": 2,
    "failure": 1
  },
  "last_retrieval": "2026-05-08T14:23:45.123456",
  "last_save": "2026-05-08T14:22:30.987654"
}
```

**Purpose:**
- Track memory growth
- Observe system behavior
- Measure effectiveness
- Debug retrieval patterns

---

## 🔌 Core API

### Main Entry Point: `CognitiveMemoryAPI`

```python
from memory.api import CognitiveMemoryAPI

api = CognitiveMemoryAPI()

# Retrieval
memories = api.retrieve(query, limit=5, memory_type="workflow")

# Storage
api.save(content, memory_type, title, summary, tags)

# Vault Storage
api.save_to_vault(content, title=title, folder="learnings", tags=tags, links=links)

# Reflection
api.reflect(workflow_summary, extraction, memory_type="learning")

# Statistics
stats = api.get_stats()

# Index Generation
api.generate_moc()
```

### Configuration

Environment variables control behavior:

```bash
# Database
export POSTGRES_HOST=ai-postgres
export POSTGRES_DB=agent_memory
export POSTGRES_USER=agent
export POSTGRES_PASSWORD=agent

# Embeddings
export EMBEDDING_MODEL=all-MiniLM-L6-v2

# Search Balance
export HYBRID_SEMANTIC_WEIGHT=0.7        # Semantic importance
export HYBRID_TEXT_WEIGHT=0.3            # Full-text importance

# Thresholds
export SIMILARITY_THRESHOLD=0.75         # Dedup threshold
export RETRIEVAL_LIMIT=5                 # Results per query

# Paths
export VAULT_PATH=vault
```

All configured in `config.py`.

---

## 🔗 Integration Points

### With AI Agents

Add to **system prompt**:

```markdown
You are an agent with persistent cognitive memory.

RETRIEVAL PHASE:
- Before complex tasks, call api.retrieve() for relevant context
- Use retrieved knowledge to improve execution

REFLECTION PHASE:
- After important tasks, call api.reflect()
- Extract learnings and save to Obsidian
- Focus on reusable patterns
```

### With Application Code

```python
from memory.api import CognitiveMemoryAPI

class MyAgent:
    def __init__(self):
        self.memory = CognitiveMemoryAPI()
    
    def execute_task(self, task_description):
        # Retrieval
        context = self.memory.retrieve(task_description)
        
        # Execute
        result = self.do_work(task_description, context)
        
        # Reflection
        if result['success']:
            self.memory.reflect(
                workflow_summary=f"Completed: {task_description}",
                extraction=result['learnings'],
                memory_type="learning"
            )
        
        return result
```

---

## 📊 Key Design Decisions

### 1. Hybrid Search (70/30)

Why combine semantic + full-text?
- **Semantic**: Good for conceptual queries ("how to optimize?")
- **Full-text**: Good for keyword queries ("N+1 queries")
- **Hybrid**: Best of both worlds

### 2. Obsidian as Knowledge, Not Operational Data

Why separate vault from DB?
- **PostgreSQL**: Fast, queryable, indexed (operational)
- **Obsidian**: Human-readable, versionable, portable (knowledge)

### 3. Automatic Deduplication

Why prevent duplicate memories?
- Keeps vault focused and navigable
- Prevents redundancy
- Maintains knowledge quality

### 4. Stats Tracking

Why track retrievals and saves?
- Observe system behavior
- Identify most-used knowledge
- Debug what's working
- Measure learning rate

---

## 🚀 Workflow Example

```
1. User: "How should I optimize database queries?"

2. System retrieves from Obsidian:
   - [Skill] Database Query Optimization
   - [Workflow] Query Performance Investigation
   - [Learning] N+1 Query Pattern
   - [Failure] Schema Migration Without Rollback

3. Agent uses context to generate response

4. User: "I found an N+1 bug. Fixed it with batch loading."

5. System reflects:
   - What: Found and fixed N+1 query
   - Learning: Batch loading more effective than ORM lazy load
   - Extract: "N+1 Pattern - Batch Loading Solution"
   - Save: New note to Obsidian learnings/

6. Next time someone asks about performance:
   - Retrieval finds new learning
   - System is smarter
```

---

## 📈 Knowledge Growth Timeline

### Week 1: Foundation
- Initial workflows documented
- First learnings recorded
- Failure patterns identified

### Week 2: Refinement
- Workflows improved based on use
- Learnings consolidated
- Patterns emerge

### Week 3: Consolidation
- 3-5 key workflows documented
- 5-10 learnings captured
- Clear failure prevention guide

### Week 4+: Compound Growth
- New tasks reference existing knowledge
- Patterns repeat and strengthen
- Agent capability improves measurably
- Vault becomes invaluable reference

---

## 🔐 Operational Considerations

### Backup Strategy
- `vault/` is git-tracked → automatic version control
- PostgreSQL data → run backups separately
- `.memory_stats.json` → git-tracked

### Privacy/Security
- Obsidian vault contains sensitive knowledge? → git ignore or encrypt
- PostgreSQL credentials → use env vars, never commit
- `.env.example` → template for setup

### Scalability
- PostgreSQL scales to millions of memories
- Vector search still O(log n) with indexing
- Obsidian vault: files at 10K+ notes still manageable
- MOC generation: O(number of notes)

### Maintenance
- Run `api.generate_moc()` periodically to update index
- Review `.memory_stats.json` to understand growth
- Manually audit vault occasionally for quality
- Use git history to track knowledge evolution

---

## 🎯 Success Metrics

**System is working well if:**

✓ `stats['retrievals']` > `stats['saves']` (retrieving more than saving)  
✓ `stats['deduped']` > 0 (finding similar memories)  
✓ Vault is organized by type and discoverable  
✓ Agent responses improve over time  
✓ Repeated patterns are detected and saved  
✓ Failures are documented and prevented  

---

## 🏁 Summary

```
PostgreSQL          Obsidian           Agent
(Vector DB)         (Knowledge)        (Execution)
    ↑                   ↑                  ↑
    └───────┬───────────┴───────────────┬─┘
            │   Bidirectional Data Flow │
            │                           │
    ┌───────▼───────────────────────────▼─┐
    │  Cognitive Memory API                │
    │  (api.py)                            │
    │                                      │
    │  - retrieve()                        │
    │  - save()                            │
    │  - reflect()                         │
    │  - get_stats()                       │
    │  - generate_moc()                    │
    └──────────────────────────────────────┘
```

All components work together to transform the agent from **stateless executor** into **persistent intelligent system**.
