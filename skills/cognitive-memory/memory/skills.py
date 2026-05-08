"""Skill management - store and retrieve reusable procedures."""

from pathlib import Path
from datetime import datetime

from .yaml_utils import parse_frontmatter, build_frontmatter, extract_body


class SkillManager:
    """Manage reusable skills stored as Markdown files.

    Skills are procedures proven effective in past executions.
    Simplified: no versioning, just create/apply/delete/list.
    """

    def __init__(self, vault_path: str = "vault"):
        self.vault_path = Path(vault_path)
        self.skills_dir = self.vault_path / "skills"
        self.skills_dir.mkdir(parents=True, exist_ok=True)

    def create_skill(self, name: str, context: str, steps: list, tools: list = None,
                    tags: list = None) -> dict:
        """Create a new skill.

        Args:
            name: Skill name
            context: When/why to use
            steps: List of steps
            tools: Optional list of tools
            tags: Optional tags for organization

        Returns: Creation result
        """
        if tools is None:
            tools = []
        if tags is None:
            tags = []

        frontmatter_data = {
            "title": name,
            "type": "skill",
            "created": datetime.now().isoformat(),
            "tags": tags if tags else []
        }

        frontmatter = build_frontmatter(frontmatter_data)

        content = frontmatter + f"\n# {name}\n\n## Context\n\n{context}\n\n## Steps\n\n"

        for i, step in enumerate(steps, 1):
            content += f"{i}. {step}\n"

        if tools:
            content += "\n## Tools\n\n"
            for tool in tools:
                content += f"- {tool}\n"

        filename = self._name_to_filename(name)
        skill_path = self.skills_dir / f"{filename}.md"
        skill_path.write_text(content)

        return {
            "status": "created",
            "name": name,
            "path": str(skill_path),
            "steps": len(steps)
        }

    def apply_skill(self, name: str) -> dict:
        """Get a skill ready to use.

        Args:
            name: Skill name

        Returns: Skill content with steps
        """
        skill = self._load_skill(name)

        if not skill:
            return {"status": "error", "message": f"Skill '{name}' not found"}

        skill["status"] = "applied"
        return skill

    def delete_skill(self, name: str) -> dict:
        """Delete a skill.

        Args:
            name: Skill name

        Returns: Deletion result
        """
        filename = self._name_to_filename(name)
        skill_path = self.skills_dir / f"{filename}.md"

        if not skill_path.exists():
            return {"status": "error", "message": f"Skill '{name}' not found"}

        skill_path.unlink()

        return {
            "status": "deleted",
            "name": name
        }

    def list_skills(self) -> list:
        """List all available skills."""
        skills = []

        for skill_file in sorted(self.skills_dir.glob("*.md")):
            if skill_file.name == "MOC.md":
                continue

            skill = self._load_skill(skill_file.stem)
            if skill:
                skills.append({
                    "name": skill.get("title", skill_file.stem),
                    "created": skill.get("created", "unknown"),
                    "steps": len(skill.get("steps", [])),
                    "tags": skill.get("tags", [])
                })

        return sorted(skills, key=lambda x: x["name"])

    def find_similar_skills(self, query: str, threshold: float = 0.85,
                           similarity_fn=None) -> list:
        """Find skills similar to a query.

        Args:
            query: Search query
            threshold: Similarity threshold (0-1)
            similarity_fn: Optional callable(text, candidates, threshold) -> list.
                          When provided, delegates similarity logic (e.g. to decision_engine).
                          When None, falls back to internal Jaccard.

        Returns: List of similar skills with name, similarity, steps
        """
        candidates = []
        for skill_file in self.skills_dir.glob("*.md"):
            if skill_file.name == "MOC.md":
                continue
            skill = self._load_skill(skill_file.stem)
            if skill:
                skill_text = (skill.get("title", "") + " " +
                             skill.get("context", "") + " " +
                             " ".join(skill.get("steps", [])))
                candidates.append((skill, skill_text))

        if similarity_fn is not None:
            texts = [t for _, t in candidates]
            matches = similarity_fn(query, texts, threshold)
            similar = []
            for m in matches:
                idx = texts.index(m["candidate"])
                skill = candidates[idx][0]
                similar.append({
                    "name": skill.get("title", "Unknown"),
                    "similarity": f"{m['similarity']*100:.0f}%",
                    "steps": len(skill.get("steps", []))
                })
            return similar

        # Fallback: internal Jaccard
        query_words = set(query.lower().split())
        similar = []
        for skill, skill_text in candidates:
            skill_words = set(skill_text.lower().split())
            if skill_words and query_words:
                overlap = len(query_words & skill_words) / len(query_words | skill_words)
                if overlap >= threshold:
                    similar.append({
                        "name": skill.get("title", "Unknown"),
                        "similarity": f"{overlap*100:.0f}%",
                        "steps": len(skill.get("steps", []))
                    })

        return sorted(similar, key=lambda x: float(x["similarity"].rstrip("%")), reverse=True)

    # ============= HELPERS =============

    def _load_skill(self, name_or_filename: str) -> dict:
        """Load skill from file.

        Args:
            name_or_filename: Skill name or filename stem

        Returns: Skill dict or empty dict if not found
        """
        filename = self._name_to_filename(name_or_filename)
        path = self.skills_dir / f"{filename}.md"

        if not path.exists():
            return {}

        content = path.read_text()
        frontmatter = parse_frontmatter(content)
        body = extract_body(content)

        result = {
            "title": frontmatter.get("title", name_or_filename),
            "created": frontmatter.get("created", "unknown"),
            "tags": frontmatter.get("tags", []),
            "body": body
        }

        # Extract context and steps from body
        if "## Context" in body:
            context_part = body.split("## Context")[1].split("##")[0].strip()
            result["context"] = context_part

        if "## Steps" in body:
            steps_part = body.split("## Steps")[1].split("##")[0].strip()
            steps = []
            for line in steps_part.split("\n"):
                line = line.strip()
                if line and line[0].isdigit() and "." in line[:3]:
                    step_text = line.split(".", 1)[1].strip()
                    if step_text:
                        steps.append(step_text)
            result["steps"] = steps

        return result

    def _name_to_filename(self, name: str) -> str:
        """Convert skill name to filename."""
        return name.lower().replace(" ", "_").replace("/", "_")
