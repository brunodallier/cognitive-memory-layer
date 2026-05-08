# Obsidian Integration Guide

Complete guide for using Obsidian Desktop with the Cognitive Memory system.

---

## 🎯 Quick Start

### 1. Setup Obsidian Vault

```python
from memory.api import CognitiveMemoryAPI

api = CognitiveMemoryAPI()

# First time only: setup Obsidian configuration
api.setup_obsidian()
# Creates: .obsidian/vault.json, app.json, community-plugins.json
```

### 2. Open Vault in Obsidian Desktop

```python
# Open entire vault in Obsidian Desktop
api.open_vault()
```

A janela do Obsidian abre com seu vault!

### 3. Open Specific Skill

```python
# Open current version of a skill
api.open_skill("Query Optimization")

# Or open specific version
api.open_skill("Query Optimization", version=1)
```

---

## 🔄 Bi-Directional Workflow

### Scenario: Edit Skill in Obsidian, Sync Back

```python
# 1. Create skill via API
api.create_skill(
    name="Query Optimization",
    context="When queries are slow",
    steps=["Identify", "Analyze", "Optimize"],
    tools=["pg_stat_statements"]
)

# 2. Open in Obsidian to review/edit
api.open_skill("Query Optimization")

# 3. Edit the note in Obsidian
# (make any changes you want)

# 4. Back in Python, detect changes
changes = api.sync_obsidian()
print(changes)
# {
#   "status": "synced",
#   "changes": {
#     "modified": [{"file": "skills/query_optimization_v1.md"}],
#     "new": [],
#     "deleted": []
#   }
# }

# 5. If happy with changes, improve the skill
api.improve_skill(
    "Query Optimization",
    "Updated based on Obsidian review",
    new_steps=[...]  # from what you edited
)
```

---

## 📂 Vault Structure in Obsidian

```
your-vault/
├── MOC.md                      # Map of Content (index)
├── skills/
│   ├── query_optimization_v1.md
│   ├── query_optimization_v2.md
│   └── code_review_v1.md
├── workflows/
│   ├── refactoring_workflow_v1.md
│   └── testing_workflow_v1.md
├── learnings/
│   ├── example_note.md
│   └── database_patterns.md
├── prompts/
│   └── code_review_prompt.md
├── styles/
│   └── video_cinematography.md
├── failures/
│   └── schema_migration_disaster.md
└── .obsidian/
    ├── vault.json
    ├── app.json
    └── community-plugins.json
```

Everything in Markdown. Everything editable.

---

## 💡 Recommended Obsidian Plugins

While optional, these plugins enhance the experience:

### For Knowledge Management

| Plugin | Purpose | Why |
|--------|---------|-----|
| **Dataview** | Query notes like a database | See all skills by tag, type, etc. |
| **Graph View** | Visualize connections | See how skills/learnings relate |
| **Backlinks** | Show references | See what links to each skill |
| **Tag Wrangler** | Organize tags | Better tag management |
| **Calendar** | Timeline view | Track when skills were created |

### For Writing

| Plugin | Purpose |
|--------|---------|
| **Editing Toolbar** | Quick formatting |
| **Spell Checker** | Auto-spell check |
| **Copy Button** | Copy code blocks easily |

### Installation

In Obsidian:
1. Settings → Community Plugins → Browse
2. Search for plugin name
3. Install & Enable

---

## 🎨 Graph Visualization

### View Vault as a Graph

```python
# Get graph data
graph = api.get_vault_graph()

print(f"Nodes: {graph['total_nodes']}")
print(f"Connections: {graph['total_connections']}")

# In Obsidian: Graph View shows visually
# Each skill/note is a node, links are connections
```

### Export Graph for External Tools

```python
# Export graph as JSON
api.export_graph("vault_graph.json")

# Can be imported into:
# - Obsidian plugins
# - Visualization tools (D3.js, etc)
# - Graph databases
```

---

## 🔗 Linking Skills Together

### In the Markdown

When creating a skill, link to related ones:

```python
api.create_skill(
    name="Database Design",
    context="...",
    steps=[...],
    patterns=[...],
    links=[
        "Query Optimization",      # Skill it connects to
        "Schema Migration",
        "Performance Monitoring"
    ]
)
```

### In Obsidian

The generated markdown includes:

```markdown
---
title: Database Design
type: skill
links: [Query Optimization, Schema Migration, Performance Monitoring]
---

## Related

- [[Query Optimization]]
- [[Schema Migration]]
- [[Performance Monitoring]]
```

In Obsidian, click the links to navigate between skills!

---

## 🖥️ Typical Workflow

### Daily Usage

```python
# Morning: Check what skills exist
api.list_skills()

# During work: Apply relevant skill when needed
skill = api.open_skill("Query Optimization")
# Obsidian opens showing exact steps

# Follow steps...

# After completing: Log and check for suggestions
api.log_execution("optimize_queries", "Fixed N+1", {...}, success=True)
suggestions = api.suggest_skills()

# If suggestion matches what you did:
api.create_skill(...)
api.open_skill(name)  # Review in Obsidian before committing
```

### Weekly: Review & Improve

```python
# See all skills
skills = api.list_skills()

# Open each in Obsidian
for skill in skills:
    api.open_skill(skill["name"])
    # Review in Obsidian
    # Make any improvements

# Improve any outdated ones
api.improve_skill("Old Skill", "Updated approach...")

# Check effectiveness
api.get_execution_summary()
```

### Monthly: Refine Graph

```python
# View your knowledge graph
graph = api.get_vault_graph()

# Open in Obsidian to see visually
api.open_moc()  # See the index

# Export for analysis
api.export_graph("monthly_graph.json")
```

---

## 🔄 Sync Behavior

### What Gets Synced?

✅ **Synced (tracked)**
- Skill files (`.md` in vault/skills/)
- Learning notes (`.md` in vault/learnings/)
- All structured content

❌ **NOT synced** (ignored)
- Obsidian temp files (`._*`, `.obsidian/` settings)
- System files
- Plugins data

### How Sync Works

```python
# System tracks file hashes
# When you edit in Obsidian:
# 1. File content changes
# 2. Hash changes
# 3. sync_obsidian() detects this

changes = api.sync_obsidian()
# Returns: which files changed since last sync

# You decide what to do:
# - api.improve_skill() to save improvements
# - api.save_to_vault() to save new notes
# - etc.
```

---

## 📝 Example: Full Workflow

### Step 1: Create Initial Skill

```python
api.create_skill(
    name="API Design",
    context="When designing REST APIs",
    steps=[
        "Define resources (nouns, not verbs)",
        "Use HTTP verbs correctly (GET, POST, PUT, DELETE)",
        "Design URL structure logically",
        "Plan versioning strategy",
        "Document thoroughly",
        "Rate limiting & auth"
    ],
    tools=["Postman", "Swagger/OpenAPI"],
    patterns=["RESTful Architecture", "Hypermedia"],
    links=["Code Review", "Security Patterns"]
)
```

### Step 2: Review in Obsidian

```python
# Open to review
api.open_skill("API Design")
```

Obsidian opens showing the skill. You can:
- Read through the steps
- Add notes in the file
- Check the related links (can click them)
- See it in Graph View

### Step 3: Apply Next Time

```python
# Week later, designing another API
api.find_similar_tasks("design REST API")
# Shows past "API Design" task

# Apply the skill
api.open_skill("API Design")
# Opens in Obsidian - follow the steps!
```

### Step 4: Log & Improve

```python
# After successfully using it
api.log_execution(
    "design_api",
    "Designed user management API using skill",
    {"quality": "high", "time_saved": "2 hours"},
    success=True
)

# Discovered better approach
api.improve_skill(
    "API Design",
    "Added response pagination pattern",
    new_steps=[...updated...]
)

# View improvement in Obsidian
api.open_skill("API Design", version=2)
```

---

## 🐛 Troubleshooting

### "Obsidian not found" error

**Windows/Mac:**
- Make sure Obsidian Desktop is installed
- Restart Obsidian

**Linux:**
```bash
# Install Obsidian first
snap install obsidian --classic
```

### Files not syncing

```python
# Force sync check
changes = api.sync_obsidian()

# If no changes detected but you edited in Obsidian:
# 1. Save the file (Ctrl+S / Cmd+S)
# 2. Return to Python
# 3. Call sync_obsidian() again
```

### Graph shows no connections

```python
# Make sure links are in frontmatter
# Example:
# ---
# links: [Skill Name 1, Skill Name 2]
# ---

# Then regenerate
api.generate_moc()
graph = api.get_vault_graph()
```

---

## 📊 Benefits of Obsidian Integration

### For Reading Knowledge

```
API            →  Obsidian
retrieve()         Visual browsing
search()           Graph exploration
list_skills()      Pretty formatting
```

### For Creating Knowledge

```
Obsidian       →  API
Edit notes         Log improvements
Add links          Create new skills
Organize tags      Update metadata
```

### For Evolving Knowledge

```
Both ways!
- Create in API, refine in Obsidian
- Create in Obsidian, organize with API
- View progress in both
```

---

## 🎯 Common Patterns

### Pattern 1: API-First (Programmatic)

```python
# Create everything via API
api.create_skill(...)
api.improve_skill(...)
api.apply_skill(...)

# Use Obsidian for:
# - Browsing
# - Visual exploration
# - Minor edits
```

### Pattern 2: Obsidian-First (Manual)

```python
# Create/edit in Obsidian
# (manually create .md files with proper frontmatter)

# Use API for:
# - Logging executions
# - Finding patterns
# - Getting suggestions
# - Exporting/analyzing
```

### Pattern 3: Hybrid (Mixed)

```python
# Create initial skill via API
api.create_skill("New Skill", ...)

# Open in Obsidian
api.open_skill("New Skill")

# Review/edit in Obsidian
# (make changes)

# Back in Python
changes = api.sync_obsidian()

# Approve and improve
api.improve_skill("New Skill", "Updated after review", ...)
```

---

## 🔒 Privacy & Safety

### What's Stored Where?

| Data | Location | Access |
|------|----------|--------|
| Skills (Markdown) | vault/skills/ | Both API & Obsidian |
| Learnings | vault/learnings/ | Both API & Obsidian |
| Metrics | .memory_stats.json | API only (hidden from Obsidian UI) |
| Execution log | execution_log.json | API only |
| Obsidian config | .obsidian/ | Obsidian only |

### Backup Strategy

```bash
# Vault is git-tracked, so:
git add vault/
git commit -m "Update knowledge"

# Everything is backed up + versioned!
```

---

## 🚀 Advanced: Obsidian Dataview Queries

If you install Dataview plugin, query your skills:

```markdown
# All Query Optimization Versions

```dataview
TABLE type, version, created
FROM "vault/skills"
WHERE contains(title, "Query Optimization")
SORT version DESC
```

# Latest Skills

```dataview
LIST created
FROM "vault/skills"
WHERE status = "active"
SORT created DESC
LIMIT 5
```

# High-Value Skills

```dataview
TABLE file.name AS Name, times_applied
FROM "vault/skills"
WHERE times_applied > 5
SORT times_applied DESC
```
```

---

## 📚 Related

- [Skills Guide](SKILLS_GUIDE.md) — How to use the skill system
- [Architecture](../../ARCHITECTURE.md) — System design
- [Obsidian Docs](https://help.obsidian.md/) — Official documentation

---

**Obsidian is your visual interface. API is your programmatic interface. Together they form a complete knowledge system.**
