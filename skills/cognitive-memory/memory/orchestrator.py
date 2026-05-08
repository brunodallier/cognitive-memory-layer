"""Central orchestrator for memory system.

Coordinates between Memory (PostgreSQL), Skills (vault), and Knowledge layers.
Single source of truth for routing data and making decisions.
"""

from .memory import MemoryLayer
from .skills import SkillManager
from .knowledge import KnowledgeLayer
from .suggestion import SkillSuggestionEngine
from .config import VAULT_PATH


class MemoryOrchestrator:
    """Central decision-maker for the cognitive memory system.

    Routes execution logs, reflections, and queries to appropriate layers.
    Makes unified decisions about skill creation, memory storage, and knowledge consolidation.
    """

    def __init__(self, vault_path: str = VAULT_PATH):
        self.memory = MemoryLayer()
        self.skills = SkillManager(vault_path)
        self.knowledge = KnowledgeLayer(vault_path)
        self.suggestion = SkillSuggestionEngine()
        self.vault_path = vault_path

    # ============= PRIMARY OPERATIONS =============

    def process_execution(self, task: str, context: str, result: dict, success: bool = True):
        """Process an execution for pattern detection and skill suggestion.

        Args:
            task: Task identifier (e.g., "optimize_queries")
            context: What was done
            result: Result of execution
            success: Whether execution succeeded

        Returns: Processing result with suggestions if applicable
        """
        self.suggestion.log_execution(task, context, result, success)

        response = {
            "status": "logged",
            "task": task,
            "success": success
        }

        if success:
            suggestions = self.suggestion.get_suggestions()
            if suggestions:
                response["suggestions"] = suggestions

        return response

    def process_reflection(self, input_text: str, output_text: str, failure_points: str = None,
                          reusable_pattern: str = None, candidate_skill: bool = False):
        """Process a reflection and optionally create a skill.

        Args:
            input_text: What was requested
            output_text: What was delivered
            failure_points: What went wrong (optional)
            reusable_pattern: Pattern that could be reused (optional)
            candidate_skill: Whether to create a skill from this

        Returns: Reflection processing result
        """
        reflection_data = {
            "input": input_text,
            "output": output_text
        }

        if failure_points:
            reflection_data["failure_points"] = failure_points
        if reusable_pattern:
            reflection_data["reusable_pattern"] = reusable_pattern

        # Save reflection to knowledge layer
        result = self.knowledge.save_note(
            content=str(reflection_data),
            folder="learnings",
            title="Reflection",
            memory_type="reflection"
        )

        # Save embedding to memory layer
        self.memory.save(
            content=output_text,
            memory_type="reflection",
            title=f"Reflection: {input_text[:50]}",
            summary=output_text[:200]
        )

        if candidate_skill and reusable_pattern:
            skill_result = self.skills.create_skill(
                name=reusable_pattern,
                context=input_text,
                steps=self._extract_steps_from_output(output_text),
                tags=["auto-suggested"]
            )
            result["skill_created"] = skill_result

        return result

    def retrieve(self, query: str, limit: int = 5, memory_type: str = None):
        """Unified retrieval across all layers.

        Searches semantic memory in PostgreSQL.

        Args:
            query: Search query
            limit: Number of results
            memory_type: Optional filter by type

        Returns: List of memories with scores
        """
        return self.memory.retrieve(query, limit=limit, memory_type=memory_type)

    def apply_skill(self, name: str, log_application: bool = True):
        """Apply a skill and optionally log the application.

        Args:
            name: Skill name
            log_application: Whether to log this as an execution

        Returns: Skill content ready to use
        """
        skill = self.skills.apply_skill(name)

        if log_application:
            self.process_execution(
                task=f"apply_skill_{name}",
                context=f"Applied skill: {name}",
                result={"steps": len(skill.get("steps", []))},
                success=True
            )

        return skill

    # ============= SKILL MANAGEMENT =============

    def create_skill(self, name: str, context: str, steps: list, tags: list = None):
        """Create a new skill.

        Args:
            name: Skill name
            context: When/why to use
            steps: List of steps
            tags: Optional tags

        Returns: Skill creation result
        """
        return self.skills.create_skill(name, context, steps, tags=tags)

    def delete_skill(self, name: str):
        """Delete a skill.

        Args:
            name: Skill name

        Returns: Deletion result
        """
        return self.skills.delete_skill(name)

    def list_skills(self):
        """List all available skills."""
        return self.skills.list_skills()

    def find_similar_skills(self, query: str, threshold: float = 0.85):
        """Find skills similar to a query.

        Args:
            query: Search query
            threshold: Similarity threshold

        Returns: List of similar skills
        """
        return self.skills.find_similar_skills(query, threshold)

    # ============= KNOWLEDGE MANAGEMENT =============

    def save_to_knowledge(self, content: str, folder: str = "learnings",
                         title: str = None, tags: list = None):
        """Save content to the knowledge base.

        Args:
            content: Markdown content
            folder: Vault subfolder
            title: Note title
            tags: Optional tags

        Returns: Save result
        """
        return self.knowledge.save_note(content, folder, title, tags)

    def generate_index(self):
        """Generate Map of Content index for vault."""
        return self.knowledge.generate_moc()

    # ============= PATTERN & SUGGESTION MANAGEMENT =============

    def get_suggestions(self, min_repetitions: int = 3):
        """Get skill creation suggestions based on patterns.

        Args:
            min_repetitions: Minimum repetitions to suggest

        Returns: List of skill suggestions
        """
        return self.suggestion.get_suggestions(min_repetitions)

    def find_similar_tasks(self, task: str):
        """Find similar past tasks.

        Args:
            task: Task description

        Returns: List of similar past tasks
        """
        return self.suggestion.find_similar_patterns(task)

    def get_execution_summary(self):
        """Get summary of all executions and success rates."""
        return self.suggestion.get_execution_summary()

    # ============= HELPERS =============

    def _extract_steps_from_output(self, output: str) -> list:
        """Extract steps from output text for skill creation.

        Simple heuristic: split by lines that look like steps.

        Args:
            output: Output text

        Returns: List of step strings
        """
        lines = output.split("\n")
        steps = []

        for line in lines:
            line = line.strip()
            if line and (line.startswith("-") or line.startswith("*") or
                        (line[0].isdigit() and line[1] == ".")):
                clean_line = line.lstrip("-*0123456789. ").strip()
                if clean_line:
                    steps.append(clean_line)

        return steps if steps else ["Follow the output provided"]
