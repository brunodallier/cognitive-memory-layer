"""Reflection system - consolidate learnings into knowledge and skills."""

from datetime import datetime
from pathlib import Path

from .yaml_utils import build_frontmatter


class ReflectionEngine:
    """Process reflections on completed work.

    Extracts learnings, identifies reusable patterns, and optionally creates skills.
    """

    def __init__(self, vault_path: str = "vault"):
        self.vault_path = Path(vault_path)
        self.learnings_dir = self.vault_path / "learnings"
        self.learnings_dir.mkdir(parents=True, exist_ok=True)

    def reflect(
        self,
        input_text: str,
        output_text: str,
        failure_points: str = None,
        reusable_pattern: str = None,
        candidate_skill: bool = False
    ) -> dict:
        """Process a reflection on completed work.

        Args:
            input_text: What was requested
            output_text: What was delivered
            failure_points: What went wrong or could improve
            reusable_pattern: Pattern that could become a skill
            candidate_skill: Should this become a skill?

        Returns: Reflection save result
        """
        frontmatter_data = {
            "type": "reflection",
            "created": datetime.now().isoformat(),
            "candidate_skill": candidate_skill,
            "pattern": reusable_pattern or "none"
        }

        frontmatter = build_frontmatter(frontmatter_data)

        # Build reflection content
        content = frontmatter + "\n"
        content += "## Input\n\n"
        content += f"{input_text}\n\n"

        content += "## Output\n\n"
        content += f"{output_text}\n\n"

        if failure_points:
            content += "## What Could Improve\n\n"
            content += f"{failure_points}\n\n"

        if reusable_pattern:
            content += "## Reusable Pattern\n\n"
            content += f"{reusable_pattern}\n\n"

            if candidate_skill:
                content += "## Suggested Skill\n\n"
                content += f"This could become a skill: **{reusable_pattern}**\n"

        # Save reflection
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"{timestamp}_reflection"

        file_path = self.learnings_dir / f"{filename}.md"
        file_path.write_text(content)

        result = {
            "status": "reflected",
            "path": str(file_path),
            "candidate_skill": candidate_skill
        }

        if candidate_skill and reusable_pattern:
            result["suggested_skill_name"] = reusable_pattern

        return result
