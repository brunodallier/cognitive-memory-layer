"""Memory Orchestrator - thin public facade.

Delegates ALL decision-making to MemoryDecisionEngine. Keeps a stable API
for external agents while the brain (decision_engine) handles logic.
"""

from .memory import MemoryLayer
from .skills import SkillManager
from .knowledge import KnowledgeLayer
from .suggestion import SkillSuggestionEngine
from .decision_engine import MemoryDecisionEngine
from .metrics import MetricsDashboard
from .config import VAULT_PATH


class MemoryOrchestrator:
    """Public API for the cognitive memory system.

    Thin facade. All decisions delegated to decision_engine.
    External agents call this class.
    """

    def __init__(self, vault_path: str = VAULT_PATH):
        self.memory = MemoryLayer()
        # Share embed_model so skills + knowledge get cached embeddings
        embed_model = getattr(self.memory, "model", None)
        self.skills = SkillManager(vault_path, embed_model=embed_model)
        self.knowledge = KnowledgeLayer(vault_path, embed_model=embed_model)
        self.suggestion = SkillSuggestionEngine()
        self.decisions = MemoryDecisionEngine(
            memory=self.memory,
            skills=self.skills,
            knowledge=self.knowledge,
            suggestion=self.suggestion
        )
        self.metrics = MetricsDashboard(
            memory=self.memory,
            skills=self.skills,
            knowledge=self.knowledge,
            decision_engine=self.decisions
        )
        self.vault_path = vault_path

    # ============= HEALTH =============

    def get_health(self) -> dict:
        """Return system health snapshot (skills, memory, vault, decisions)."""
        return self.metrics.get_health()

    # ============= AUTONOMOUS PROCESSING =============

    def process_execution(self, task: str, context: str, result: dict, success: bool = True):
        """Log execution. System decides if a skill should be auto-created."""
        return self.decisions.process({
            "type": "execution",
            "task": task,
            "context": context,
            "result": result,
            "success": success
        })

    def process_reflection(self, input_text: str, output_text: str,
                          failure_points: str = None, reusable_pattern: str = None,
                          metadata: dict = None):
        """Process reflection. System decides quality, importance, storage, skill creation."""
        return self.decisions.process({
            "type": "reflection",
            "input": input_text,
            "output": output_text,
            "failure_points": failure_points,
            "reusable_pattern": reusable_pattern,
            "metadata": metadata or {}
        })

    def save(self, content: str, memory_type: str = "learning", title: str = None,
             tags: list = None, folder: str = "learnings", metadata: dict = None):
        """Save content. System decides storage tier based on importance."""
        return self.decisions.process({
            "type": "save",
            "content": content,
            "memory_type": memory_type,
            "title": title,
            "tags": tags or [],
            "folder": folder,
            "metadata": metadata or {}
        })

    # ============= RETRIEVAL =============

    def retrieve(self, query: str, limit: int = 5, memory_type: str = None):
        """Hybrid semantic + full-text search across memories."""
        return self.memory.retrieve(query, limit=limit, memory_type=memory_type)

    def find_similar_tasks(self, task: str):
        """Find past similar tasks from execution log."""
        return self.suggestion.find_similar_patterns(task)

    def find_similar_skills(self, query: str, threshold: float = 0.85):
        """Find skills similar to query (delegates to decision_engine)."""
        candidates = [s["name"] for s in self.skills.list_skills()]
        return self.decisions.find_similar(query, candidates, threshold)

    # ============= SKILL OPERATIONS =============

    def create_skill(self, name: str, context: str, steps: list, tags: list = None):
        """Manually create a skill (bypasses decision engine)."""
        return self.skills.create_skill(name, context, steps, tags=tags)

    def apply_skill(self, name: str, success: bool = True, log_application: bool = True):
        """Apply a skill. Updates metrics and optionally logs as execution.

        Args:
            name: Skill name
            success: Whether the application succeeded (updates metrics)
            log_application: Whether to log as execution event
        """
        skill = self.skills.apply_skill(name, success=success)

        if log_application and skill.get("status") != "error":
            self.process_execution(
                task=f"apply_skill_{name}",
                context=f"Applied skill: {name}",
                result={"steps": len(skill.get("steps", []))},
                success=success
            )

        return skill

    # ============= AUTO-EVOLUTION =============

    def auto_merge_skills(self, threshold: float = 0.85):
        """Detect and merge duplicate skills."""
        return self.decisions.auto_merge_skills(threshold)

    def auto_improve_skill(self, name: str, recent_execution: dict):
        """Record improvement insight; applies when convergence reached."""
        return self.decisions.auto_improve_skill(name, recent_execution)

    def delete_skill(self, name: str):
        return self.skills.delete_skill(name)

    def list_skills(self):
        return self.skills.list_skills()

    # ============= KNOWLEDGE OPERATIONS =============

    def save_to_knowledge(self, content: str, folder: str = "learnings",
                         title: str = None, tags: list = None):
        """Direct knowledge save (bypasses decision engine)."""
        return self.knowledge.save_note(content, folder, title, tags)

    def generate_index(self):
        """Generate Map of Content for vault."""
        return self.knowledge.generate_moc()

    # ============= INSPECTION =============

    def get_suggestions(self, min_repetitions: int = 3):
        """Get pending skill suggestions."""
        return self.suggestion.get_suggestions(min_repetitions)

    def get_execution_summary(self):
        """Stats on logged executions."""
        return self.suggestion.get_execution_summary()

    def get_recent_decisions(self, hours: int = 24):
        """Decisions taken by the engine in the last N hours."""
        return self.decisions._load_recent_decisions(hours=hours)
