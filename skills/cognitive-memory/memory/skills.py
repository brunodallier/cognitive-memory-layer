from pathlib import Path
from datetime import datetime
import re


class SkillManager:
    """Simple skill management without over-engineering.

    A skill is a reusable procedure that the agent has proven effective.
    """

    def __init__(self, vault_path="vault"):
        self.vault_path = Path(vault_path)
        self.skills_dir = self.vault_path / "skills"
        self.skills_dir.mkdir(parents=True, exist_ok=True)

    def create_skill(self, name: str, context: str, steps: list, tools: list = None,
                    patterns: list = None, limitations: str = None) -> dict:
        """Create a new skill (version 1).

        Args:
            name: Skill name (will be slugified)
            context: When/why to use this skill
            steps: List of steps to follow
            tools: Optional list of tools needed
            patterns: Optional list of patterns/approaches
            limitations: Known limitations or edge cases
        """
        if tools is None:
            tools = []
        if patterns is None:
            patterns = []

        # Find latest version of this skill
        latest_version = self._get_latest_version(name)
        new_version = latest_version + 1

        # Create skill content
        content = f"""---
title: {name}
type: skill
version: {new_version}
status: active
created: {datetime.now().isoformat()}
previous_version: null
improvements: []
---

# {name}

## Context

{context}

## Steps

"""
        for i, step in enumerate(steps, 1):
            content += f"{i}. {step}\n"

        if tools:
            content += "\n## Tools\n\n"
            for tool in tools:
                content += f"- {tool}\n"

        if patterns:
            content += "\n## Patterns & Approaches\n\n"
            for pattern in patterns:
                content += f"- {pattern}\n"

        if limitations:
            content += f"\n## Limitations\n\n{limitations}\n"

        # Save skill
        filename = self._name_to_filename(name, new_version)
        skill_path = self.skills_dir / f"{filename}.md"
        skill_path.write_text(content)

        return {
            "status": "created",
            "name": name,
            "version": new_version,
            "path": str(skill_path)
        }

    def improve_skill(self, name: str, improvements: str, new_steps: list = None,
                     new_patterns: list = None, new_limitations: str = None) -> dict:
        """Create a new version of an existing skill.

        Marks previous version as deprecated.
        """
        old_version = self._get_latest_version(name)
        if old_version == 0:
            return {"status": "error", "message": f"Skill '{name}' not found"}

        # Load old skill to preserve what wasn't changed
        old_skill = self._load_skill(name, old_version)

        # Use new data or keep old
        steps = new_steps or old_skill.get("steps", [])
        patterns = new_patterns or old_skill.get("patterns", [])
        limitations = new_limitations or old_skill.get("limitations", "")

        # Deprecate old version
        self._deprecate_version(name, old_version)

        # Create new version
        new_version = old_version + 1
        content = f"""---
title: {name}
type: skill
version: {new_version}
status: active
created: {datetime.now().isoformat()}
previous_version: {old_version}
improvements: ["{improvements}"]
---

# {name}

## Context

{old_skill.get('context', 'See previous version')}

## Steps

"""
        for i, step in enumerate(steps, 1):
            content += f"{i}. {step}\n"

        if patterns:
            content += "\n## Patterns & Approaches\n\n"
            for pattern in patterns:
                content += f"- {pattern}\n"

        if limitations:
            content += f"\n## Limitations\n\n{limitations}\n"

        # Save new version
        filename = self._name_to_filename(name, new_version)
        skill_path = self.skills_dir / f"{filename}.md"
        skill_path.write_text(content)

        return {
            "status": "improved",
            "name": name,
            "old_version": old_version,
            "new_version": new_version,
            "improvements": improvements,
            "path": str(skill_path)
        }

    def apply_skill(self, name: str) -> dict:
        """Get the current active version of a skill.

        Returns the skill content ready to use.
        """
        version = self._get_latest_version(name)
        if version == 0:
            return {"status": "error", "message": f"Skill '{name}' not found"}

        skill = self._load_skill(name, version)
        skill["version"] = version
        skill["status"] = "applied"
        return skill

    def list_skills(self) -> list:
        """List all active skills with their current version."""
        skills = {}

        # Group by skill name
        for skill_file in sorted(self.skills_dir.glob("*.md")):
            name_part = skill_file.stem.rsplit("_v", 1)[0]
            if name_part not in skills:
                skills[name_part] = []
            skills[name_part].append(skill_file)

        # Get latest version of each
        result = []
        for name, files in skills.items():
            latest_file = sorted(files)[-1]
            version = self._get_latest_version(name)
            readable_name = self._filename_to_name(name)
            result.append({
                "name": readable_name,
                "version": version,
                "file": latest_file.name
            })

        return sorted(result, key=lambda x: x["name"])

    def get_skill_history(self, name: str) -> list:
        """Get all versions of a skill (lineage)."""
        history = []
        version = 1

        while True:
            skill = self._load_skill(name, version)
            if not skill:
                break

            history.append({
                "version": version,
                "created": skill.get("created", "unknown"),
                "improvements": skill.get("improvements", []),
                "status": skill.get("status", "unknown")
            })
            version += 1

        return history

    # Helper methods

    def _get_latest_version(self, name: str) -> int:
        """Find the latest version number of a skill."""
        filename_pattern = self._name_to_filename(name, "*")
        matches = list(self.skills_dir.glob(f"{filename_pattern}.md"))

        if not matches:
            return 0

        # Extract version numbers
        versions = []
        for f in matches:
            match = re.search(r"_v(\d+)\.md$", f.name)
            if match:
                versions.append(int(match.group(1)))

        return max(versions) if versions else 0

    def _load_skill(self, name: str, version: int) -> dict:
        """Load skill content from file."""
        filename = self._name_to_filename(name, version)
        path = self.skills_dir / f"{filename}.md"

        if not path.exists():
            return {}

        content = path.read_text()

        # Parse YAML frontmatter (simple)
        if content.startswith("---"):
            _, frontmatter, body = content.split("---", 2)
            body = body.strip()
        else:
            body = content

        # Extract sections simply
        result = {
            "name": name,
            "version": version,
            "body": body
        }

        # Extract context, steps, etc
        if "## Context" in body:
            context_part = body.split("## Context")[1].split("##")[0].strip()
            result["context"] = context_part

        if "## Steps" in body:
            steps_part = body.split("## Steps")[1].split("##")[0].strip()
            steps = [s.strip() for s in steps_part.split("\n") if s.strip() and s[0].isdigit()]
            result["steps"] = steps

        if "## Patterns" in body:
            patterns_part = body.split("## Patterns")[1].split("##")[0].strip()
            patterns = [p.strip()[2:] for p in patterns_part.split("\n") if p.strip().startswith("- ")]
            result["patterns"] = patterns

        if "## Limitations" in body:
            limitations_part = body.split("## Limitations")[1].strip()
            result["limitations"] = limitations_part

        return result

    def _deprecate_version(self, name: str, version: int):
        """Mark a skill version as deprecated."""
        filename = self._name_to_filename(name, version)
        path = self.skills_dir / f"{filename}.md"

        if path.exists():
            content = path.read_text()
            # Replace status: active with status: deprecated
            content = content.replace("status: active", "status: deprecated")
            path.write_text(content)

    def _name_to_filename(self, name: str, version) -> str:
        """Convert skill name to filename."""
        slug = name.lower().replace(" ", "_").replace("/", "_")
        return f"{slug}_v{version}"

    def _filename_to_name(self, filename: str) -> str:
        """Convert filename back to readable name."""
        return filename.rsplit("_v", 1)[0].replace("_", " ").title()


if __name__ == "__main__":
    manager = SkillManager()

    # Demo: Create a skill
    result = manager.create_skill(
        name="Query Optimization",
        context="When you encounter slow database queries",
        steps=[
            "Use pg_stat_statements to identify slow queries",
            "Analyze execution plan with EXPLAIN",
            "Look for N+1 query patterns first",
            "Add indexes to frequently filtered columns",
            "Use batch loading instead of loops",
            "Test with realistic data volume",
            "Measure improvement with benchmarks"
        ],
        tools=["pg_stat_statements", "EXPLAIN", "pgAdmin"],
        patterns=["Batch Loading", "Query Caching", "Index Strategy"],
        limitations="Works best for <10M row tables. For larger datasets, consider partitioning."
    )
    print(f"Created: {result}")

    # Demo: List skills
    skills = manager.list_skills()
    print(f"\nAll Skills:\n{skills}")

    # Demo: Improve the skill
    result2 = manager.improve_skill(
        name="Query Optimization",
        improvements="Added connection pooling recommendation",
        new_steps=[
            "Use pg_stat_statements to identify slow queries",
            "Analyze execution plan with EXPLAIN",
            "Look for N+1 query patterns first",
            "Add indexes to frequently filtered columns",
            "Use batch loading instead of loops",
            "Implement connection pooling (pgBouncer)",
            "Test with realistic data volume",
            "Measure improvement with benchmarks"
        ]
    )
    print(f"\nImproved: {result2}")

    # Demo: Apply skill
    skill = manager.apply_skill("Query Optimization")
    print(f"\nApplied Skill:\n{skill}")

    # Demo: Get history
    history = manager.get_skill_history("Query Optimization")
    print(f"\nSkill History:\n{history}")
