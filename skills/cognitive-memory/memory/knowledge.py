"""Knowledge layer - manages vault storage with Obsidian integration."""

from pathlib import Path
from datetime import datetime
from typing import List

from .yaml_utils import build_frontmatter, extract_body
from .config import VAULT_PATH


class KnowledgeLayer:
    """Manages knowledge vault for learning notes, failures, and prompts.

    Stores unstructured knowledge in Markdown with YAML frontmatter.
    """

    def __init__(self, vault_path: str = VAULT_PATH):
        self.vault_path = Path(vault_path)

    def save_note(
        self,
        content: str,
        folder: str = "learnings",
        title: str = None,
        tags: List[str] = None,
        links: List[str] = None,
        memory_type: str = None,
        summary: str = None,
        filename: str = None
    ) -> dict:
        """Save a note to the vault with Obsidian formatting.

        Args:
            content: Main content (markdown)
            folder: Vault subfolder (learnings, failures, prompts, etc)
            title: Note title (used for frontmatter)
            tags: List of tags
            links: List of related note titles
            memory_type: Type of memory
            summary: Brief summary
            filename: Custom filename (auto-generated if not provided)

        Returns: Save result with file path
        """
        if tags is None:
            tags = []
        if links is None:
            links = []

        folder_path = self.vault_path / folder
        folder_path.mkdir(parents=True, exist_ok=True)

        # Build frontmatter
        frontmatter_data = {
            "created": datetime.now().isoformat(),
            "type": memory_type or folder
        }

        if title:
            frontmatter_data["title"] = title
        if tags:
            frontmatter_data["tags"] = tags
        if links:
            frontmatter_data["links"] = links
        if summary:
            frontmatter_data["summary"] = summary

        frontmatter = build_frontmatter(frontmatter_data)

        # Add backlinks section if there are links
        full_content = frontmatter + "\n" + content

        if links:
            full_content += "\n\n## Related\n\n"
            for link in links:
                full_content += f"- [[{link}]]\n"

        # Generate filename
        if not filename:
            if title:
                filename = self._title_to_filename(title)
            else:
                timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                filename = f"{timestamp}_{folder}"

        file_path = folder_path / f"{filename}.md"
        file_path.write_text(full_content)

        return {
            "title": title or "Untitled",
            "path": str(file_path),
            "folder": folder,
            "type": memory_type or folder,
            "created": datetime.now().isoformat()
        }

    def generate_moc(self) -> str:
        """Generate Map of Content (index) for the vault."""
        moc = """# Knowledge Base - Map of Content

This is the index of all accumulated knowledge.

Updated: """ + datetime.now().isoformat() + """

---

## Skills
Reusable procedures and techniques.
"""

        if (self.vault_path / "skills").exists():
            skill_files = sorted((self.vault_path / "skills").glob("*.md"))
            for f in skill_files:
                if f.name != "MOC.md":
                    title = self._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n## Workflows\nStep-by-step execution procedures.\n"
        if (self.vault_path / "workflows").exists():
            workflow_files = sorted((self.vault_path / "workflows").glob("*.md"))
            for f in workflow_files:
                if f.name != "MOC.md":
                    title = self._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n## Learnings\nInsights and accumulated knowledge.\n"
        if (self.vault_path / "learnings").exists():
            learning_files = sorted((self.vault_path / "learnings").glob("*.md"))
            for f in learning_files:
                if f.name != "MOC.md":
                    title = self._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n## Styles\nDesign patterns and stylistic conventions.\n"
        if (self.vault_path / "styles").exists():
            style_files = sorted((self.vault_path / "styles").glob("*.md"))
            for f in style_files:
                if f.name != "MOC.md":
                    title = self._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n## Failures\nImportant mistakes and how to avoid them.\n"
        if (self.vault_path / "failures").exists():
            failure_files = sorted((self.vault_path / "failures").glob("*.md"))
            for f in failure_files:
                if f.name != "MOC.md":
                    title = self._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n## Prompts\nEffective prompts and instructions.\n"
        if (self.vault_path / "prompts").exists():
            prompt_files = sorted((self.vault_path / "prompts").glob("*.md"))
            for f in prompt_files:
                if f.name != "MOC.md":
                    title = self._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n---\n\n## Statistics\n\n"
        moc += self._count_notes()

        moc_path = self.vault_path / "MOC.md"
        moc_path.write_text(moc)

        return str(moc_path)

    # ============= HELPERS =============

    def _title_to_filename(self, title: str) -> str:
        """Convert title to valid filename."""
        return title.lower().replace(" ", "_").replace("/", "_")

    def _filename_to_title(self, filename: str) -> str:
        """Convert filename to readable title."""
        return filename.replace("_", " ").replace("-", " ").title()

    def _count_notes(self) -> str:
        """Count notes in each folder."""
        stats = ""
        for folder in ["skills", "workflows", "learnings", "styles", "failures", "prompts"]:
            folder_path = self.vault_path / folder
            if folder_path.exists():
                count = len(list(folder_path.glob("*.md")))
                stats += f"- {folder.capitalize()}: {count} notes\n"
        return stats
