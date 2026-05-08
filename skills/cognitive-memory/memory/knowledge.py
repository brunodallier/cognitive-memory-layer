"""Knowledge layer - manages vault storage with auto-linking."""

from pathlib import Path
from datetime import datetime
from typing import List
import json

from .yaml_utils import parse_frontmatter, build_frontmatter, extract_body
from .config import VAULT_PATH


class KnowledgeLayer:
    """Manages knowledge vault for learning notes, failures, and prompts.

    Auto-links new notes to similar existing notes (when embed_model provided).
    Embeddings cached in vault/.note_embeddings.json (LRU-capped).
    """

    NOTE_EMBEDDINGS_FILE = ".note_embeddings.json"
    AUTO_LINK_THRESHOLD = 0.75
    AUTO_LINK_TOP_K = 5
    EMBEDDINGS_CACHE_CAP = 1000

    def __init__(self, vault_path: str = VAULT_PATH, embed_model=None):
        self.vault_path = Path(vault_path)
        self.embed_model = embed_model
        self._note_embeddings_cache = None

    def save_note(
        self,
        content: str,
        folder: str = "learnings",
        title: str = None,
        tags: List[str] = None,
        links: List[str] = None,
        memory_type: str = None,
        summary: str = None,
        filename: str = None,
        auto_link: bool = True
    ) -> dict:
        """Save a note to the vault. Auto-links to similar notes if embed_model is set.

        Args:
            content: Main content (markdown)
            folder: Vault subfolder
            title: Note title
            tags, links, memory_type, summary, filename: usual fields
            auto_link: Auto-add links to similar notes (default True)

        Returns: Save result with path and detected links
        """
        if tags is None:
            tags = []
        if links is None:
            links = []

        folder_path = self.vault_path / folder
        folder_path.mkdir(parents=True, exist_ok=True)

        # Auto-linking (best-effort)
        auto_links = []
        if auto_link and self.embed_model is not None:
            try:
                auto_links = self._find_similar_notes(content, exclude_filename=filename)
                for al in auto_links:
                    if al not in links:
                        links.append(al)
            except Exception:
                pass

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
        full_content = frontmatter + "\n" + content

        if links:
            full_content += "\n\n## Related\n\n"
            for link in links:
                full_content += f"- [[{link}]]\n"

        if not filename:
            if title:
                filename = self._title_to_filename(title)
            else:
                timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                filename = f"{timestamp}_{folder}"

        file_path = folder_path / f"{filename}.md"
        file_path.write_text(full_content)

        # Cache embedding for future auto-linking
        if self.embed_model is not None:
            try:
                key = f"{folder}/{filename}"
                self._save_note_embedding(key, content, title or filename)
            except Exception:
                pass

        # Add backlinks to target notes
        if auto_link and auto_links:
            self._add_backlinks(target_titles=auto_links, source_title=title or filename)

        return {
            "title": title or "Untitled",
            "path": str(file_path),
            "folder": folder,
            "type": memory_type or folder,
            "created": datetime.now().isoformat(),
            "auto_links": auto_links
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

    # ============= AUTO-LINKING =============

    def _find_similar_notes(self, content: str, exclude_filename: str = None) -> List[str]:
        """Find titles of top-K similar notes (cosine >= AUTO_LINK_THRESHOLD)."""
        try:
            import numpy as np
        except ImportError:
            return []

        emb = self._encode(content)
        if emb is None:
            return []

        cache = self._load_note_embeddings_cache()
        if not cache:
            return []

        candidates = []
        v1 = np.array(emb)
        n1 = float(np.linalg.norm(v1))
        if n1 == 0:
            return []

        for key, entry in cache.items():
            if exclude_filename and key.endswith(exclude_filename):
                continue
            v2 = np.array(entry["embedding"])
            n2 = float(np.linalg.norm(v2))
            if n2 == 0:
                continue
            cos = float(np.dot(v1, v2)) / (n1 * n2)
            if cos >= self.AUTO_LINK_THRESHOLD:
                candidates.append((entry.get("title", key), cos))

        candidates.sort(key=lambda x: x[1], reverse=True)
        return [t for t, _ in candidates[:self.AUTO_LINK_TOP_K]]

    def _add_backlinks(self, target_titles: List[str], source_title: str):
        """Add backlinks to target notes."""
        for target in target_titles:
            target_path = self._find_note_by_title(target)
            if not target_path:
                continue
            try:
                content = target_path.read_text()
                fm = parse_frontmatter(content)
                body = extract_body(content)

                links = fm.get("links", []) or []
                if not isinstance(links, list):
                    links = [links]
                if source_title not in links:
                    links.append(source_title)
                    fm["links"] = links
                    target_path.write_text(build_frontmatter(fm) + "\n\n" + body + "\n")
            except Exception:
                continue

    def _find_note_by_title(self, title: str):
        """Find note file by title across all folders."""
        target_filename = self._title_to_filename(title)
        for md_file in self.vault_path.glob("**/*.md"):
            if md_file.stem == target_filename:
                return md_file
        return None

    def _encode(self, text: str):
        if self.embed_model is None:
            return None
        emb = self.embed_model.encode(text)
        if hasattr(emb, "tolist"):
            return emb.tolist()
        return list(emb)

    def _load_note_embeddings_cache(self) -> dict:
        if self._note_embeddings_cache is not None:
            return self._note_embeddings_cache

        cache_file = self.vault_path / self.NOTE_EMBEDDINGS_FILE
        if cache_file.exists():
            try:
                self._note_embeddings_cache = json.loads(cache_file.read_text())
            except (json.JSONDecodeError, IOError):
                self._note_embeddings_cache = {}
        else:
            self._note_embeddings_cache = {}
        return self._note_embeddings_cache

    def _save_note_embedding(self, key: str, content: str, title: str):
        cache = self._load_note_embeddings_cache()
        emb = self._encode(content)
        if emb is None:
            return

        cache[key] = {
            "title": title,
            "embedding": emb,
            "saved_at": datetime.now().isoformat()
        }

        # LRU-ish eviction by saved_at
        if len(cache) > self.EMBEDDINGS_CACHE_CAP:
            sorted_items = sorted(cache.items(), key=lambda x: x[1].get("saved_at", ""))
            cache = dict(sorted_items[-self.EMBEDDINGS_CACHE_CAP:])

        cache_file = self.vault_path / self.NOTE_EMBEDDINGS_FILE
        cache_file.write_text(json.dumps(cache))
        self._note_embeddings_cache = cache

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
