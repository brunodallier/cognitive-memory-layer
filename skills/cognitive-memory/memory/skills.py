"""Skill management - store and retrieve reusable procedures.

Skills carry embedded metrics (applications, successes, quality_score) and
cached embeddings for semantic similarity.
"""

from pathlib import Path
from datetime import datetime
import json
import math

from .yaml_utils import parse_frontmatter, build_frontmatter, extract_body


class SkillManager:
    """Manage reusable skills stored as Markdown files.

    Each skill has embedded metrics (applications, successes, quality_score)
    that update on use. Embeddings cached in .embeddings.json for fast
    semantic comparison.
    """

    EMBEDDINGS_FILE = ".embeddings.json"

    def __init__(self, vault_path: str = "vault", embed_model=None):
        """
        Args:
            vault_path: Path to vault root
            embed_model: Optional sentence-transformer model. When provided,
                        skills get cached embeddings for semantic search.
        """
        self.vault_path = Path(vault_path)
        self.skills_dir = self.vault_path / "skills"
        self.skills_dir.mkdir(parents=True, exist_ok=True)
        self.merged_dir = self.skills_dir / ".merged"
        self.embed_model = embed_model
        self._embeddings_cache = None

    # ============= CRUD =============

    def create_skill(self, name: str, context: str, steps: list, tools: list = None,
                    tags: list = None) -> dict:
        """Create a new skill with embedded metrics.

        Returns: Creation result with path
        """
        if tools is None:
            tools = []
        if tags is None:
            tags = []

        now = datetime.now().isoformat()
        frontmatter_data = {
            "title": name,
            "type": "skill",
            "created": now,
            "tags": tags if tags else [],
            "applications": 0,
            "successes": 0,
            "last_used": "never",
            "quality_score": 0.0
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

        # Cache embedding if model available
        if self.embed_model is not None:
            self._save_embedding(filename, self._embed_text(name, context, steps))

        return {
            "status": "created",
            "name": name,
            "path": str(skill_path),
            "steps": len(steps)
        }

    def apply_skill(self, name: str, success: bool = None) -> dict:
        """Get a skill ready to use. Increments metrics if success specified.

        Args:
            name: Skill name
            success: If provided, records the application outcome (updates metrics).
                    If None, just retrieves without updating.

        Returns: Skill content with steps and current metrics
        """
        skill = self._load_skill(name)
        if not skill:
            return {"status": "error", "message": f"Skill '{name}' not found"}

        if success is not None:
            self._record_application(name, success)
            skill = self._load_skill(name)  # reload with updated metrics

        skill["status"] = "applied"
        return skill

    def delete_skill(self, name: str) -> dict:
        """Delete a skill and its cached embedding."""
        filename = self._name_to_filename(name)
        skill_path = self.skills_dir / f"{filename}.md"

        if not skill_path.exists():
            return {"status": "error", "message": f"Skill '{name}' not found"}

        skill_path.unlink()
        self._delete_embedding(filename)

        return {"status": "deleted", "name": name}

    def list_skills(self) -> list:
        """List all skills with metrics."""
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
                    "tags": skill.get("tags", []),
                    "applications": skill.get("applications", 0),
                    "successes": skill.get("successes", 0),
                    "quality_score": skill.get("quality_score", 0.0),
                    "last_used": skill.get("last_used", "never")
                })

        return sorted(skills, key=lambda x: x["name"])

    # ============= EVOLUTION =============

    def merge_skills(self, names: list, merged_name: str, merged_context: str = None,
                     merged_steps: list = None, merged_tags: list = None) -> dict:
        """Merge multiple skills into one. Originals moved to .merged/.

        Args:
            names: List of skill names to merge
            merged_name: Name of resulting skill
            merged_context: Optional explicit context (else union of originals)
            merged_steps: Optional explicit steps (else dedup-union preserving order)
            merged_tags: Optional explicit tags (else union)

        Returns: Merge result
        """
        originals = []
        for n in names:
            s = self._load_skill(n)
            if s:
                originals.append((n, s))

        if not originals:
            return {"status": "error", "message": "No skills found to merge"}

        # Build merged content
        if merged_context is None:
            contexts = [s.get("context", "") for _, s in originals if s.get("context")]
            merged_context = " | ".join(contexts) if contexts else "Merged skill"

        if merged_steps is None:
            seen = set()
            merged_steps = []
            for _, s in originals:
                for step in s.get("steps", []):
                    norm = step.strip().lower()
                    if norm and norm not in seen:
                        seen.add(norm)
                        merged_steps.append(step.strip())

        if merged_tags is None:
            tag_set = set()
            for _, s in originals:
                for t in s.get("tags", []) or []:
                    tag_set.add(t)
            tag_set.add("merged")
            merged_tags = sorted(tag_set)

        # Aggregate metrics
        total_applications = sum(s.get("applications", 0) for _, s in originals)
        total_successes = sum(s.get("successes", 0) for _, s in originals)
        max_quality = max((s.get("quality_score", 0.0) for _, s in originals), default=0.0)

        # Move originals to .merged/
        self.merged_dir.mkdir(parents=True, exist_ok=True)
        moved = []
        for n, _ in originals:
            filename = self._name_to_filename(n)
            src = self.skills_dir / f"{filename}.md"
            if src.exists():
                dest = self.merged_dir / f"{filename}.md"
                src.rename(dest)
                moved.append(str(dest))
            self._delete_embedding(filename)

        # Create merged skill
        result = self.create_skill(merged_name, merged_context, merged_steps, tags=merged_tags)

        # Inject aggregated metrics
        merged_filename = self._name_to_filename(merged_name)
        merged_path = self.skills_dir / f"{merged_filename}.md"
        if merged_path.exists():
            self._update_frontmatter(merged_path, {
                "applications": total_applications,
                "successes": total_successes,
                "quality_score": max_quality
            })

        return {
            "status": "merged",
            "merged_name": merged_name,
            "originals": [n for n, _ in originals],
            "moved_to": moved,
            "path": result.get("path")
        }

    def get_embedding(self, name: str) -> list:
        """Return cached embedding for a skill, or None."""
        filename = self._name_to_filename(name)
        cache = self._load_embeddings_cache()
        return cache.get(filename)

    def get_all_embeddings(self) -> dict:
        """Return all cached skill embeddings keyed by filename."""
        return self._load_embeddings_cache()

    def find_similar_skills(self, query: str, threshold: float = 0.85,
                           similarity_fn=None) -> list:
        """Find skills similar to a query.

        Args:
            query: Search query
            threshold: Similarity threshold (0-1)
            similarity_fn: Optional callable(text, candidates, threshold) -> list

        Returns: List of similar skills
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

        # Fallback: Jaccard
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
        """Load skill from file."""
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
            "applications": int(frontmatter.get("applications", 0) or 0),
            "successes": int(frontmatter.get("successes", 0) or 0),
            "last_used": frontmatter.get("last_used", "never"),
            "quality_score": float(frontmatter.get("quality_score", 0.0) or 0.0),
            "body": body
        }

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

    def _record_application(self, name: str, success: bool):
        """Increment metrics and recompute quality_score."""
        filename = self._name_to_filename(name)
        path = self.skills_dir / f"{filename}.md"

        if not path.exists():
            return

        content = path.read_text()
        fm = parse_frontmatter(content)

        applications = int(fm.get("applications", 0) or 0) + 1
        successes = int(fm.get("successes", 0) or 0) + (1 if success else 0)
        success_rate = successes / applications if applications > 0 else 0.0
        # quality_score: success_rate weighted by usage (more uses = more confidence)
        # uses sqrt to avoid runaway growth
        quality_score = success_rate * min(1.0, math.sqrt(applications) / math.sqrt(10))

        self._update_frontmatter(path, {
            "applications": applications,
            "successes": successes,
            "last_used": datetime.now().isoformat(),
            "quality_score": round(quality_score, 3)
        })

    def _update_frontmatter(self, path: Path, updates: dict):
        """Update specific frontmatter fields, preserving body."""
        content = path.read_text()
        fm = parse_frontmatter(content)
        body = extract_body(content)

        fm.update(updates)
        new_frontmatter = build_frontmatter(fm)
        path.write_text(new_frontmatter + "\n\n" + body + "\n")

    def _embed_text(self, name: str, context: str, steps: list) -> list:
        """Compute embedding from skill components."""
        text = f"{name}. {context}. {' '.join(steps)}"
        emb = self.embed_model.encode(text)
        if hasattr(emb, "tolist"):
            return emb.tolist()
        return list(emb)

    def _load_embeddings_cache(self) -> dict:
        if self._embeddings_cache is not None:
            return self._embeddings_cache

        cache_file = self.skills_dir / self.EMBEDDINGS_FILE
        if cache_file.exists():
            try:
                self._embeddings_cache = json.loads(cache_file.read_text())
            except (json.JSONDecodeError, IOError):
                self._embeddings_cache = {}
        else:
            self._embeddings_cache = {}

        return self._embeddings_cache

    def _save_embedding(self, filename: str, embedding: list):
        cache = self._load_embeddings_cache()
        cache[filename] = embedding
        self._persist_embeddings_cache(cache)

    def _delete_embedding(self, filename: str):
        cache = self._load_embeddings_cache()
        if filename in cache:
            del cache[filename]
            self._persist_embeddings_cache(cache)

    def _persist_embeddings_cache(self, cache: dict):
        cache_file = self.skills_dir / self.EMBEDDINGS_FILE
        cache_file.write_text(json.dumps(cache))
        self._embeddings_cache = cache

    def _name_to_filename(self, name: str) -> str:
        return name.lower().replace(" ", "_").replace("/", "_")
