import os
import psycopg
from sentence_transformers import SentenceTransformer
from pathlib import Path
from datetime import datetime

from .config import (
    POSTGRES_HOST, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD,
    EMBEDDING_MODEL, HYBRID_SEMANTIC_WEIGHT, HYBRID_TEXT_WEIGHT,
    RETRIEVAL_LIMIT, SIMILARITY_THRESHOLD, VAULT_PATH
)
from .stats import MemoryStats
from .skills import SkillManager
from .pattern_detector import PatternDetector
from .obsidian_sync import ObsidianSync


class CognitiveMemoryAPI:
    def __init__(self):
        self.model = SentenceTransformer(EMBEDDING_MODEL)
        self.stats = MemoryStats()
        self.skills = SkillManager(VAULT_PATH)
        self.patterns = PatternDetector()
        self.obsidian = ObsidianSync(VAULT_PATH)

    def _get_connection(self):
        return psycopg.connect(
            host=POSTGRES_HOST,
            dbname=POSTGRES_DB,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD
        )

    def retrieve(self, query: str, limit: int = RETRIEVAL_LIMIT, memory_type: str = None):
        """Retrieve memories using hybrid search (semantic + full-text)."""
        query_embedding = self.model.encode(query).tolist()

        conn = self._get_connection()
        cur = conn.cursor()

        where_clause = "1=1"
        params = [query_embedding, query, query_embedding, query, limit]

        if memory_type:
            where_clause = "type = %s"
            params.insert(0, memory_type)

        cur.execute(
            f"""
            SELECT
                type,
                title,
                summary,
                1 - (embedding <=> %s::vector) AS semantic_score,
                ts_rank(
                    search_vector,
                    plainto_tsquery('english', %s)
                ) AS text_score
            FROM memories
            WHERE {where_clause}
            ORDER BY
                (
                    (1 - (embedding <=> %s::vector)) * {HYBRID_SEMANTIC_WEIGHT}
                    +
                    ts_rank(
                        search_vector,
                        plainto_tsquery('english', %s)
                    ) * {HYBRID_TEXT_WEIGHT}
                ) DESC
            LIMIT %s
            """,
            params
        )

        results = cur.fetchall()
        cur.close()
        conn.close()

        memories = []
        for row in results:
            memories.append({
                "type": row[0],
                "title": row[1],
                "summary": row[2],
                "semantic_score": float(row[3]),
                "text_score": float(row[4])
            })

        self.stats.record_retrieval(query, len(memories))
        return memories

    def save(self, content: str, memory_type: str, title: str, summary: str = None, tags: list = None):
        """Save a memory with semantic embedding and deduplication check."""
        if not summary:
            summary = content[:200]
        if not tags:
            tags = []

        embedding = self.model.encode(content).tolist()

        similar = self._check_similarity(embedding)
        if similar:
            self.stats.record_dedup()
            return {"status": "deduped", "similar_to": similar}

        conn = self._get_connection()
        cur = conn.cursor()

        cur.execute(
            """
            INSERT INTO memories (
                type,
                title,
                content,
                summary,
                tags,
                embedding
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (memory_type, title, content, summary, tags, embedding)
        )

        conn.commit()
        cur.close()
        conn.close()

        self.stats.record_save(memory_type, title)
        return {"status": "saved", "memory_type": memory_type, "title": title}

    def _check_similarity(self, embedding: list, threshold: float = SIMILARITY_THRESHOLD):
        """Check if similar memory already exists."""
        conn = self._get_connection()
        cur = conn.cursor()

        cur.execute(
            """
            SELECT title, 1 - (embedding <=> %s::vector) AS score
            FROM memories
            WHERE (1 - (embedding <=> %s::vector)) > %s
            ORDER BY score DESC
            LIMIT 1
            """,
            (embedding, embedding, threshold)
        )

        result = cur.fetchone()
        cur.close()
        conn.close()

        if result:
            return result[0]
        return None

    def reflect(self, workflow_summary: str, extraction: str, memory_type: str = "learning"):
        """Save a reflection with structured extraction."""
        vault_path = Path(VAULT_PATH) / "learnings"
        vault_path.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"{timestamp}_reflection.md"

        content = f"""# Reflection

## Workflow
{workflow_summary}

## Learning
{extraction}
"""

        file_path = vault_path / filename
        file_path.write_text(content)

        self.stats.record_reflection(filename)
        return {"status": "reflected", "file": str(file_path)}

    def save_to_vault(self, content: str, folder: str = "learnings", filename: str = None,
                      title: str = None, tags: list = None, links: list = None, memory_type: str = None):
        """Save content directly to vault with Obsidian formatting (bypass database).

        Args:
            content: Main markdown content
            folder: Vault subfolder (learnings, workflows, skills, etc)
            filename: Optional custom filename (without .md extension)
            title: Note title (for Obsidian frontmatter)
            tags: List of tags for organization
            links: List of related note titles to link to
            memory_type: Type of memory (workflow, learning, skill, style, failure)
        """
        from .obsidian import ObsidianFormatter

        if tags is None:
            tags = []
        if links is None:
            links = []

        # If title provided, use Obsidian formatter
        if title:
            return ObsidianFormatter.create_note(
                content=content,
                title=title,
                folder=folder,
                tags=tags,
                links=links,
                memory_type=memory_type or folder
            )

        # Otherwise, simple file save (legacy behavior)
        vault_path = Path(VAULT_PATH) / folder
        vault_path.mkdir(parents=True, exist_ok=True)

        if not filename:
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            filename = f"{timestamp}_{folder}.md"

        file_path = vault_path / filename
        file_path.write_text(content)

        return {"status": "saved_to_vault", "file": str(file_path)}

    def get_stats(self):
        """Get memory statistics."""
        return self.stats.summary()

    def generate_moc(self):
        """Generate Map of Content (index) for Obsidian vault."""
        from .obsidian import ObsidianFormatter
        return ObsidianFormatter.create_moc(VAULT_PATH)

    # ============= SKILLS SYSTEM =============

    def create_skill(self, name: str, context: str, steps: list, tools: list = None,
                     patterns: list = None, limitations: str = None):
        """Create a new reusable skill (version 1).

        Args:
            name: Skill name
            context: When/why to use this skill
            steps: List of steps to follow
            tools: Optional tools needed
            patterns: Optional patterns/approaches
            limitations: Known limitations

        Returns: Skill creation result
        """
        result = self.skills.create_skill(name, context, steps, tools, patterns, limitations)
        self.stats.record_skill_created(name)
        return result

    def improve_skill(self, name: str, improvements: str, new_steps: list = None,
                     new_patterns: list = None, new_limitations: str = None):
        """Create an improved version of an existing skill.

        Args:
            name: Skill name to improve
            improvements: What improved
            new_steps: Optional updated steps
            new_patterns: Optional updated patterns
            new_limitations: Optional updated limitations

        Returns: Improvement result
        """
        result = self.skills.improve_skill(name, improvements, new_steps, new_patterns, new_limitations)
        self.stats.record_skill_improved(name)
        return result

    def apply_skill(self, name: str, log_execution: bool = True):
        """Get and apply a skill.

        Args:
            name: Skill name to apply
            log_execution: Whether to log as execution for pattern detection

        Returns: Skill content ready to use
        """
        skill = self.skills.apply_skill(name)
        self.stats.record_skill_applied(name)

        if log_execution:
            self.patterns.log_execution(
                task_name=f"apply_skill_{name}",
                context=f"Applied skill: {name}",
                result={"steps": len(skill.get('steps', []))},
                success=True
            )

        return skill

    def list_skills(self):
        """List all active skills."""
        return self.skills.list_skills()

    def get_skill_history(self, name: str):
        """Get evolution history of a skill."""
        return self.skills.get_skill_history(name)

    def log_execution(self, task: str, context: str, result: dict, success: bool = True):
        """Log an execution for pattern detection.

        Args:
            task: Task name
            context: What was done
            result: The result
            success: Whether successful
        """
        self.patterns.log_execution(task, context, result, success)

    def suggest_skills(self):
        """Get suggestions for new skills based on patterns."""
        return self.patterns.suggest_skill_creation()

    def find_similar_tasks(self, task: str):
        """Find similar past tasks."""
        return self.patterns.find_similar_patterns(task)

    def get_execution_summary(self):
        """Get summary of all executions and patterns."""
        return self.patterns.get_execution_summary()

    # ============= OBSIDIAN INTEGRATION =============

    def open_vault(self):
        """Open Obsidian Desktop with the vault."""
        return self.obsidian.open_vault()

    def open_skill(self, name: str, version: int = None):
        """Open a specific skill in Obsidian Desktop.

        Args:
            name: Skill name
            version: Optional specific version (latest if not specified)
        """
        return self.obsidian.open_skill(name, version)

    def open_note(self, note_path: str):
        """Open a note file in Obsidian Desktop.

        Args:
            note_path: Relative path from vault (e.g., "learnings/my_note.md")
        """
        return self.obsidian.open_note(note_path)

    def open_moc(self):
        """Open Map of Content (index) in Obsidian Desktop."""
        return self.obsidian.open_moc()

    def sync_obsidian(self):
        """Detect and sync changes from Obsidian Desktop.

        Returns: Changed files (modified, new, deleted).
        """
        return self.obsidian.sync_from_obsidian()

    def setup_obsidian(self):
        """Setup Obsidian vault with proper configuration."""
        return self.obsidian.create_obsidian_config()

    def get_vault_graph(self):
        """Get graph visualization data of vault connections.

        Shows relationships between skills, learnings, etc.
        """
        return self.obsidian.get_vault_graph()

    def export_graph(self, output_file: str = "graph.json"):
        """Export vault graph for external visualization.

        Can be used with Obsidian plugins or other tools.
        """
        return self.obsidian.export_graph_json(output_file)
