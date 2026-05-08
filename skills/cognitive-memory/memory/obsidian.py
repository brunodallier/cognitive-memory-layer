from pathlib import Path
from datetime import datetime
from typing import List, Optional


class ObsidianFormatter:
    """Format notes for Obsidian with proper metadata and linking."""

    @staticmethod
    def create_note(
        content: str,
        title: str,
        folder: str = "learnings",
        tags: List[str] = None,
        links: List[str] = None,
        memory_type: str = None,
        summary: str = None
    ) -> dict:
        """Create an Obsidian-compatible note with frontmatter.

        Args:
            content: The main content (markdown)
            title: Note title
            folder: vault subfolder (learnings, workflows, skills, etc)
            tags: List of tags for organization
            links: List of related note titles to link to
            memory_type: Type of memory (workflow, learning, skill, style, failure)
            summary: Brief summary for metadata

        Returns:
            Dict with note path and formatted content
        """
        if tags is None:
            tags = []
        if links is None:
            links = []

        # Create frontmatter
        frontmatter = f"""---
title: {title}
created: {datetime.now().isoformat()}
type: {memory_type or 'learning'}
tags: {tags}
links: {links}
"""
        if summary:
            frontmatter += f"summary: {summary}\n"
        frontmatter += "---\n"

        # Format the full note
        full_content = frontmatter + "\n" + content

        # Add backlinks section if there are links
        if links:
            full_content += "\n\n## Related\n\n"
            for link in links:
                full_content += f"- [[{link}]]\n"

        vault_path = Path("vault") / folder
        vault_path.mkdir(parents=True, exist_ok=True)

        # Create filename from title
        filename = ObsidianFormatter._title_to_filename(title)
        file_path = vault_path / f"{filename}.md"

        file_path.write_text(full_content)

        return {
            "title": title,
            "path": str(file_path),
            "folder": folder,
            "type": memory_type or "learning",
            "tags": tags,
            "created": datetime.now().isoformat()
        }

    @staticmethod
    def _title_to_filename(title: str) -> str:
        """Convert title to valid filename."""
        return title.lower().replace(" ", "_").replace("/", "_")

    @staticmethod
    def create_moc(vault_path: str = "vault") -> str:
        """Create a Map of Content (index) for the entire vault.

        Scans all .md files and creates an organized index.
        """
        vault = Path(vault_path)

        moc = """# Knowledge Base - Map of Content

This is the index of all accumulated knowledge.

Updated: """ + datetime.now().isoformat() + """

---

## Skills
Reusable procedures and techniques.
"""

        # Scan each folder
        if (vault / "skills").exists():
            skill_files = sorted((vault / "skills").glob("*.md"))
            for f in skill_files:
                if f.name != "MOC.md":
                    title = ObsidianFormatter._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n## Workflows\nStep-by-step execution procedures.\n"
        if (vault / "workflows").exists():
            workflow_files = sorted((vault / "workflows").glob("*.md"))
            for f in workflow_files:
                if f.name != "MOC.md":
                    title = ObsidianFormatter._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n## Learnings\nInsights and accumulated knowledge.\n"
        if (vault / "learnings").exists():
            learning_files = sorted((vault / "learnings").glob("*.md"))
            for f in learning_files:
                if f.name != "MOC.md":
                    title = ObsidianFormatter._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n## Styles\nDesign patterns and stylistic conventions.\n"
        if (vault / "styles").exists():
            style_files = sorted((vault / "styles").glob("*.md"))
            for f in style_files:
                if f.name != "MOC.md":
                    title = ObsidianFormatter._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n## Failures\nImportant mistakes and how to avoid them.\n"
        if (vault / "failures").exists():
            failure_files = sorted((vault / "failures").glob("*.md"))
            for f in failure_files:
                if f.name != "MOC.md":
                    title = ObsidianFormatter._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n## Prompts\nEffective prompts and instructions.\n"
        if (vault / "prompts").exists():
            prompt_files = sorted((vault / "prompts").glob("*.md"))
            for f in prompt_files:
                if f.name != "MOC.md":
                    title = ObsidianFormatter._filename_to_title(f.stem)
                    moc += f"\n- [[{title}]]"

        moc += "\n\n---\n\n## Statistics\n\n"
        moc += ObsidianFormatter._count_notes(vault)

        # Save MOC
        moc_path = vault / "MOC.md"
        moc_path.write_text(moc)

        return str(moc_path)

    @staticmethod
    def _filename_to_title(filename: str) -> str:
        """Convert filename to readable title."""
        return filename.replace("_", " ").title()

    @staticmethod
    def _count_notes(vault_path: Path) -> str:
        """Count notes in each folder."""
        stats = ""
        for folder in ["skills", "workflows", "learnings", "styles", "failures", "prompts"]:
            folder_path = vault_path / folder
            if folder_path.exists():
                count = len(list(folder_path.glob("*.md")))
                stats += f"- {folder.capitalize()}: {count} notes\n"
        return stats


if __name__ == "__main__":
    # Demo: Create a sample note
    note = ObsidianFormatter.create_note(
        content="""## What is this?

This is a sample skill note demonstrating Obsidian integration.

## Steps

1. First step
2. Second step
3. Third step

## When to use

Use this when you need to do X.
""",
        title="Sample Skill",
        folder="skills",
        tags=["sample", "demo"],
        links=["Related Learning", "Best Practices"],
        memory_type="skill",
        summary="A sample skill for demonstration"
    )

    print(f"Created: {note}")

    # Create MOC
    moc_path = ObsidianFormatter.create_moc()
    print(f"Created MOC: {moc_path}")
