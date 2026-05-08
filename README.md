# cognitive-memory-layer

Persistent cognitive memory system for AI agents.

---

## Includes Cognitive Behavior System

This repository also provides:

- a reusable cognitive workflow
- reflection-loop architecture
- procedural memory patterns
- retrieval strategies
- a persistent cognition system prompt

See:

```text
vault/prompts/cognitive-system-prompt.md
```

For the full cognitive workflow specification.

A lightweight, modular, local-first architecture for building agents capable of:

- semantic memory
- hybrid retrieval
- procedural learning
- reflection loops
- reusable workflows
- contextual memory injection

Without heavy orchestration frameworks or unnecessary infrastructure.

---

# Philosophy

This project focuses on:

- simplicity
- modularity
- local-first architecture
- persistent cognition
- low coupling
- reproducibility
- lightweight infrastructure

The goal is NOT:

> "a chatbot with memory"

The goal is:

> persistent cognitive systems that accumulate reusable knowledge over time.

---

# Features

## Persistent Semantic Memory

- PostgreSQL
- pgvector
- semantic embeddings
- vector similarity search

---

## Hybrid Retrieval

Combines:

- semantic similarity
- PostgreSQL full-text search

---

## Reflection Loop

After important executions:

- summarize workflows
- extract reusable patterns
- consolidate learnings
- save procedural memory

---

## Procedural Memory

Stores:

- reusable workflows
- effective styles
- useful prompts
- procedural learnings
- important failures

---

## Obsidian Vault Integration

Human-readable persistent knowledge base.

```text
vault/
├── skills/
├── prompts/
├── workflows/
├── styles/
├── learnings/
└── failures/
```

---

# Architecture

```text
User Request
↓
Memory Retrieval
↓
Context Injection
↓
Agent Execution
↓
Reflection Loop
↓
Memory Save
↓
Vault Knowledge Base
```

---

# Project Structure

```text
cognitive-memory-layer/
├── memory/
├── vault/
├── postgres/
├── scripts/
├── examples/
├── compose.yml
├── requirements.txt
├── README.md
├── LICENSE
├── .gitignore
└── .env.example
```

---

# Quick Start

## Start PostgreSQL + pgvector

```bash
docker compose -f compose.yml up -d
```

---

## Create virtual environment

```bash
python3 -m venv .venv
```

---

## Activate environment

Linux/macOS:

```bash
source .venv/bin/activate
```

Windows:

```powershell
.venv\Scripts\activate
```

---

## Install dependencies

```bash
pip install -r requirements.txt
```

---

# Cognitive Workflow

```text
retrieve
→ reflect
→ learn
→ reuse
```

---

# Design Goals

This project intentionally avoids:

- giant frameworks
- heavy orchestration
- unnecessary microservices
- complex multi-agent systems
- vendor lock-in

---

# Agent Agnostic

This system is designed to integrate with:

- OpenClaude
- Claude Code
- Goose
- Codex
- Aider
- custom runtimes

---

# Security

The repository intentionally ignores:

- vault memory contents
- local databases
- embeddings data
- environment secrets
- local runtime artifacts

---

# License

MIT