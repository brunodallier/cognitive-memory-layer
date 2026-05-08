import os
import json
from pathlib import Path
from datetime import datetime
import subprocess
import platform
from hashlib import md5


class ObsidianSync:
    """Bi-directional sync with Obsidian Desktop.

    Keeps vault in sync between Python API and Obsidian app.
    No heavy dependencies - just file watching and JSON.
    """

    def __init__(self, vault_path="vault"):
        self.vault_path = Path(vault_path)
        self.sync_log_file = self.vault_path / ".obsidian_sync.json"
        self.file_hashes = self._load_file_hashes()

    def open_vault(self):
        """Open Obsidian vault in Obsidian Desktop app."""
        vault_abs_path = self.vault_path.resolve()

        system = platform.system()

        try:
            if system == "Darwin":  # macOS
                os.system(f'open "obsidian://open?path={vault_abs_path}"')
            elif system == "Windows":
                os.system(f'start obsidian://open?path={vault_abs_path}')
            elif system == "Linux":
                os.system(f'obsidian "obsidian://open?path={vault_abs_path}"')

            return {
                "status": "opened",
                "vault": str(vault_abs_path),
                "message": "Obsidian vault opened in Desktop app"
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Could not open Obsidian: {str(e)}",
                "hint": "Make sure Obsidian is installed and vault path is correct"
            }

    def open_skill(self, skill_name: str, version: int = None):
        """Open a specific skill note in Obsidian.

        Args:
            skill_name: Name of the skill
            version: Optional version number (latest if not specified)
        """
        from .skills import SkillManager

        manager = SkillManager(str(self.vault_path))

        if version is None:
            version = manager._get_latest_version(skill_name)

        filename = manager._name_to_filename(skill_name, version)
        skill_path = self.vault_path / "skills" / f"{filename}.md"

        if not skill_path.exists():
            return {
                "status": "error",
                "message": f"Skill not found: {skill_name} v{version}"
            }

        return self._open_file(skill_path)

    def open_note(self, note_path: str):
        """Open any note file in Obsidian.

        Args:
            note_path: Relative path from vault root (e.g., "learnings/my_note.md")
        """
        full_path = self.vault_path / note_path

        if not full_path.exists():
            return {
                "status": "error",
                "message": f"Note not found: {note_path}"
            }

        return self._open_file(full_path)

    def open_moc(self):
        """Open Map of Content (index) in Obsidian."""
        moc_path = self.vault_path / "MOC.md"

        if not moc_path.exists():
            return {
                "status": "error",
                "message": "MOC.md not found. Generate with api.generate_moc()"
            }

        return self._open_file(moc_path)

    def detect_changes(self) -> dict:
        """Detect which files have been modified in Obsidian.

        Returns: Dict of changed files with before/after content.
        """
        changes = {
            "modified": [],
            "new": [],
            "deleted": []
        }

        current_files = list(self.vault_path.glob("**/*.md"))

        for file_path in current_files:
            rel_path = str(file_path.relative_to(self.vault_path))

            current_hash = self._hash_file(file_path)
            old_hash = self.file_hashes.get(rel_path)

            if old_hash is None:
                # New file
                changes["new"].append({
                    "file": rel_path,
                    "created": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                })
            elif current_hash != old_hash:
                # Modified file
                changes["modified"].append({
                    "file": rel_path,
                    "modified": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                })

        # Check for deleted files
        for old_path in self.file_hashes.keys():
            if not (self.vault_path / old_path).exists():
                changes["deleted"].append(old_path)

        if any(changes.values()):
            self._update_file_hashes()

        return changes

    def sync_from_obsidian(self) -> dict:
        """Sync changes from Obsidian back to system.

        Reads files modified in Obsidian and processes them.
        """
        changes = self.detect_changes()

        result = {
            "status": "synced",
            "changes": changes,
            "timestamp": datetime.now().isoformat()
        }

        # Process new files (could be new skills created in Obsidian)
        for new_file in changes["new"]:
            path = self.vault_path / new_file["file"]
            if path.name.startswith("_"):  # Skip Obsidian temp files
                continue

            result["note"] = f"Detected new file: {new_file['file']}"

        # Process modified files
        for modified_file in changes["modified"]:
            path = self.vault_path / modified_file["file"]
            if path.name.startswith("_"):
                continue

            result["note"] = f"Detected modified file: {modified_file['file']}"

        return result

    def create_obsidian_config(self) -> dict:
        """Create minimal Obsidian config if not exists.

        Sets up Obsidian vault to work with this system.
        """
        obsidian_dir = self.vault_path / ".obsidian"
        obsidian_dir.mkdir(exist_ok=True)

        # Create vault.json
        vault_config = {
            "id": self._generate_vault_id(),
            "encryption": "off",
            "insideEncryptedFolder": False
        }

        vault_json = obsidian_dir / "vault.json"
        if not vault_json.exists():
            vault_json.write_text(json.dumps(vault_config, indent=2))

        # Create app.json with basic settings
        app_config = {
            "baseFontSize": 16,
            "useTab": True,
            "tabSize": 2,
            "showUnsupportedFiles": True,
            "showFrontmatter": True,
            "strictLineBreaks": True,
            "showLineNumber": True,
            "useMarkdownLinks": True
        }

        app_json = obsidian_dir / "app.json"
        if not app_json.exists():
            app_json.write_text(json.dumps(app_config, indent=2))

        # Create community-plugins.json
        plugins_json = obsidian_dir / "community-plugins.json"
        if not plugins_json.exists():
            plugins_json.write_text(json.dumps([], indent=2))

        return {
            "status": "configured",
            "vault_id": vault_config["id"],
            "config_files": ["vault.json", "app.json", "community-plugins.json"]
        }

    def get_vault_graph(self) -> dict:
        """Get graph data showing skill/note relationships.

        Reads frontmatter links and builds a simple graph.
        """
        import re

        nodes = []
        edges = []
        processed = set()

        for md_file in self.vault_path.glob("**/*.md"):
            if md_file.name.startswith("MOC"):
                continue

            rel_path = str(md_file.relative_to(self.vault_path))

            if rel_path in processed:
                continue
            processed.add(rel_path)

            # Parse frontmatter
            content = md_file.read_text()
            title = self._extract_frontmatter(content, "title") or md_file.stem

            folder = md_file.parent.name
            node_type = folder if folder != "vault" else "note"

            nodes.append({
                "id": rel_path,
                "label": title,
                "type": node_type,
                "file": rel_path
            })

            # Extract links from frontmatter
            links_str = self._extract_frontmatter(content, "links")
            if links_str:
                # Parse links: "[title1, title2, title3]" or similar
                link_titles = re.findall(r'\[\[([^\]]+)\]\]', content)

                for link_title in link_titles:
                    edges.append({
                        "from": rel_path,
                        "to": link_title,
                        "label": "references"
                    })

        return {
            "nodes": nodes,
            "edges": edges,
            "total_nodes": len(nodes),
            "total_connections": len(edges)
        }

    def export_graph_json(self, output_file: str = "graph.json") -> dict:
        """Export graph data for visualization.

        Can be imported into Obsidian plugins or external tools.
        """
        graph = self.get_vault_graph()

        output_path = Path(output_file)
        output_path.write_text(json.dumps(graph, indent=2))

        return {
            "status": "exported",
            "file": str(output_path.resolve()),
            "nodes": len(graph["nodes"]),
            "edges": len(graph["edges"])
        }

    # Helper methods

    def _open_file(self, file_path: Path) -> dict:
        """Open file in Obsidian using URI scheme."""
        try:
            vault_abs = self.vault_path.resolve()
            file_abs = file_path.resolve()
            rel_path = file_abs.relative_to(vault_abs)

            uri = f"obsidian://open?path={vault_abs}/{rel_path}"

            system = platform.system()
            if system == "Darwin":
                os.system(f'open "{uri}"')
            elif system == "Windows":
                os.system(f'start {uri}')
            elif system == "Linux":
                os.system(f'xdg-open "{uri}"')

            return {
                "status": "opened",
                "file": str(rel_path),
                "in_obsidian": True
            }
        except Exception as e:
            return {
                "status": "error",
                "message": str(e)
            }

    def _hash_file(self, file_path: Path) -> str:
        """Get hash of file content."""
        try:
            content = file_path.read_bytes()
            return md5(content).hexdigest()
        except:
            return ""

    def _load_file_hashes(self) -> dict:
        """Load cached file hashes."""
        if self.sync_log_file.exists():
            try:
                data = json.loads(self.sync_log_file.read_text())
                return data.get("file_hashes", {})
            except:
                return {}
        return {}

    def _update_file_hashes(self):
        """Update and save file hashes."""
        hashes = {}

        for file_path in self.vault_path.glob("**/*.md"):
            rel_path = str(file_path.relative_to(self.vault_path))
            if not rel_path.startswith("."):
                hashes[rel_path] = self._hash_file(file_path)

        self.file_hashes = hashes

        sync_data = {
            "last_sync": datetime.now().isoformat(),
            "file_hashes": hashes
        }

        self.sync_log_file.write_text(json.dumps(sync_data, indent=2))

    def _extract_frontmatter(self, content: str, key: str) -> str:
        """Extract value from YAML frontmatter."""
        if not content.startswith("---"):
            return None

        try:
            _, frontmatter, _ = content.split("---", 2)
            for line in frontmatter.split("\n"):
                if f"{key}:" in line:
                    return line.split(":", 1)[1].strip()
        except:
            pass

        return None

    def _generate_vault_id(self) -> str:
        """Generate unique vault ID."""
        import uuid
        return str(uuid.uuid4())


if __name__ == "__main__":
    sync = ObsidianSync()

    # Demo: Configure Obsidian
    result = sync.create_obsidian_config()
    print(f"Configured: {result}")

    # Demo: Open vault
    result = sync.open_vault()
    print(f"Open vault: {result}")

    # Demo: Detect changes
    changes = sync.detect_changes()
    print(f"Changes: {changes}")

    # Demo: Get graph
    graph = sync.get_vault_graph()
    print(f"Graph nodes: {graph['total_nodes']}, edges: {graph['total_connections']}")

    # Demo: Export graph
    result = sync.export_graph_json("vault_graph.json")
    print(f"Exported: {result}")
