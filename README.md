# cognitive-memory-layer

> Installable cognitive memory skill for AI agents.

Adds semantic retrieval, reflection loops, procedural learning, contextual reuse, and persistent cognitive accumulation to any AI runtime.

---

# What This Is

This is not a framework, not an agent, and not a runtime.

It is a **cognitive memory skill** that can be plugged into existing AI systems to provide long-term memory capabilities.

It enhances agents with:

- semantic memory
- procedural memory
- reflection loops
- contextual retrieval
- workflow reuse
- long-term learning accumulation

---

# Core Idea

Most AI systems only operate on short-term context.

This skill enables:

> persistent cognitive evolution through memory.

The system improves over time by storing and reusing:

- workflows
- decisions
- patterns
- failures
- successful strategies

---

# Features

## Semantic Memory

Stores and retrieves meaning-based information using embeddings.

- semantic search
- contextual recall
- similarity matching

---

## Procedural Memory

Stores reusable execution patterns:

- workflows
- strategies
- processes
- solutions

---

## Reflection Loop

After execution, the system can:

- analyze output
- extract patterns
- store improvements
- save failures
- refine future behavior

---

## Contextual Retrieval

Before execution, the system retrieves:

- similar past tasks
- relevant workflows
- prior decisions
- related failures

---

## Agent Agnostic Design

This skill works with any AI runtime:

- Claude Code
- Goose
- Codex
- Aider
- custom agents

No vendor lock-in.

---

# Installation

Clone the repository:

```bash
git clone https://github.com/brunodallier/cognitive-memory-layer.git
```

---

Install dependencies:

```bash
pip install -r requirements.txt
```

---

Install the cognitive memory skill:

```bash
python skills/cognitive-memory/install.py
```

This will automatically:

- create vault structure
- initialize memory folders
- install cognitive system prompt
- prepare procedural memory system

---

# Skill Structure

```text
skills/
└── cognitive-memory/
    ├── SKILL.md
    ├── install.py
    ├── memory/
    │   ├── embed.py
    │   ├── reflection.py
    │   ├── retrieval_engine.py
    │   ├── retrieve_hybrid.py
    │   ├── save_memory.py
    │   └── save_to_vault.py
    └── prompts/
        └── cognitive-system-prompt.md
```

---

# Cognitive Flow

```text
retrieve → execute → reflect → store → reuse
```

---

# Behavior Model

The system continuously improves by:

1. retrieving relevant memory
2. executing with context
3. reflecting on outcome
4. storing improvements
5. reusing knowledge in future tasks

---

# Philosophy

This project is built on:

- long-term memory over short-term context
- procedural intelligence over raw responses
- reuse over recomputation
- reflection over repetition
- simplicity over complexity

---

# What This Is NOT

This is NOT:

- a chatbot framework
- an agent runtime
- a multi-agent system
- a workflow engine
- a product backend

---

# What This IS

This IS:

> a cognitive enhancement layer for AI agents.

---

# Output of Installation

After installation, the system creates:

```text
vault/
├── workflows/
├── learnings/
├── failures/
├── styles/
└── prompts/
```

These folders represent persistent cognitive memory.

---

# License

MIT