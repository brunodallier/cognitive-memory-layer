"""Memory Decision Engine - the brain of the cognitive memory system.

Single point of decision-making. All routing, scoring, and skill-creation
logic lives here. Uses heuristics + embeddings (no LLM dependency).
"""

from datetime import datetime, timedelta
from pathlib import Path
import json


class MemoryDecisionEngine:
    """Central decision-maker. Heuristics + embeddings.

    Receives events from orchestrator, decides what to do, executes,
    returns log of decisions taken.
    """

    IMPORTANCE_KEYWORDS = {
        "decision", "decisao", "learned", "aprendi", "pattern", "padrao",
        "error", "erro", "success", "sucesso", "insight", "fix", "solution",
        "solucao", "important", "importante", "remember", "lembrar"
    }

    TRIVIAL_OUTPUTS = {"ok", "yes", "no", "done", "test", "hello", "hi", "sim", "nao"}

    IMPORTANCE_HIGH = 0.7
    IMPORTANCE_LOW = 0.3
    SKILL_DUPLICATE_THRESHOLD = 0.85
    MIN_REPETITIONS = 3
    AUTO_IMPROVE_MIN_APPLICATIONS = 5
    AUTO_IMPROVE_CONVERGENCE = 3

    def __init__(self, memory, skills, knowledge, suggestion, decision_log_file: str = "decision_log.json"):
        self.memory = memory
        self.skills = skills
        self.knowledge = knowledge
        self.suggestion = suggestion
        self.embed_model = memory.model if hasattr(memory, "model") else None
        self.decision_log_file = Path(decision_log_file)
        self.pending_improvements_file = Path("pending_improvements.json")

    # ============= ENTRY POINT =============

    def process(self, event: dict) -> dict:
        """Process an event. Returns decisions taken.

        Args:
            event: Dict with 'type' and event-specific fields

        Returns: Dict with status, decisions log, scores
        """
        event_type = event.get("type")

        if event_type == "reflection":
            return self._process_reflection(event)
        elif event_type == "execution":
            return self._process_execution(event)
        elif event_type == "save":
            return self._process_save(event)
        else:
            return {"status": "unknown_event_type", "decisions": []}

    # ============= SCORING =============

    def score_importance(self, content: str, metadata: dict = None) -> float:
        """Score content importance (0-1) using heuristics."""
        if metadata is None:
            metadata = {}

        if "importance_override" in metadata:
            return float(metadata["importance_override"])

        score = 0.0
        length = len(content)

        # Length sweet spot
        if 100 <= length <= 2000:
            score += 0.2
        elif 50 <= length < 100 or 2000 < length <= 5000:
            score += 0.1

        # Critical keywords
        content_lower = content.lower()
        if any(kw in content_lower for kw in self.IMPORTANCE_KEYWORDS):
            score += 0.3

        # Explicit importance tag
        tags = metadata.get("tags", []) or []
        if "importance:high" in tags or "important" in tags:
            score += 0.4

        # Novelty (best-effort - skips if DB unavailable)
        try:
            recent = self.memory.retrieve(content[:200], limit=5)
            if not recent or all(r.get("semantic_score", 0) < 0.7 for r in recent):
                score += 0.2
        except Exception:
            pass

        return min(1.0, max(0.0, score))

    def score_quality(self, reflection: dict) -> float:
        """Score reflection quality (0-1)."""
        input_text = (reflection.get("input") or "").strip()
        output_text = (reflection.get("output") or "").strip()

        if not input_text or not output_text:
            return 0.0

        if output_text.lower() in self.TRIVIAL_OUTPUTS:
            return 0.0

        score = 1.0

        if len(output_text) < 20:
            score -= 0.5

        # Penalize recent duplicates
        recent = self._load_recent_decisions(hours=24)
        for d in recent:
            if d.get("event_type") == "reflection" and d.get("input_preview") == input_text[:100]:
                score -= 0.3
                break

        return min(1.0, max(0.0, score))

    # ============= ROUTING =============

    def decide_storage(self, content: str, importance: float, type_hint: str = None) -> dict:
        """Decide where to persist content."""
        if importance < self.IMPORTANCE_LOW:
            return {"memory": False, "knowledge": False, "discard": True}

        if importance > self.IMPORTANCE_HIGH:
            return {"memory": True, "knowledge": True, "discard": False}

        # Medium importance: route by type
        if type_hint in ("reflection", "learning", "failure"):
            return {"memory": False, "knowledge": True, "discard": False}
        return {"memory": True, "knowledge": False, "discard": False}

    def decide_skill_creation(self) -> dict:
        """Decide if a new skill should be created."""
        suggestions = self.suggestion.get_suggestions(min_repetitions=self.MIN_REPETITIONS)

        if not suggestions:
            return {"action": "no_action"}

        top = suggestions[0]
        candidate_name = top["suggested_skill_name"]

        existing_names = self._all_skill_names()
        similar = self.find_similar(candidate_name, existing_names, threshold=self.SKILL_DUPLICATE_THRESHOLD)

        if similar:
            return {
                "action": "merge_candidate",
                "new_pattern": candidate_name,
                "existing": similar[0]["candidate"]
            }

        return {
            "action": "create",
            "name": candidate_name,
            "repetitions": top["repetitions"],
            "contexts": top.get("contexts", [])
        }

    # ============= SIMILARITY (consolidated) =============

    def find_similar(self, text: str, candidates: list, threshold: float = 0.85) -> list:
        """Find candidates similar to text. Single source of truth."""
        if not candidates or not text:
            return []

        if self.embed_model is not None:
            return self._find_similar_semantic(text, candidates, threshold)
        return self._find_similar_jaccard(text, candidates, threshold)

    def _find_similar_semantic(self, text: str, candidates: list, threshold: float) -> list:
        try:
            import numpy as np
        except ImportError:
            return self._find_similar_jaccard(text, candidates, threshold)

        text_emb = self.embed_model.encode(text)
        text_norm = float(np.linalg.norm(text_emb))
        if text_norm == 0:
            return []

        results = []
        for c in candidates:
            c_emb = self.embed_model.encode(c)
            c_norm = float(np.linalg.norm(c_emb))
            if c_norm == 0:
                continue
            cos = float(np.dot(text_emb, c_emb)) / (text_norm * c_norm)
            if cos >= threshold:
                results.append({"candidate": c, "similarity": cos})

        return sorted(results, key=lambda x: x["similarity"], reverse=True)

    def _find_similar_jaccard(self, text: str, candidates: list, threshold: float) -> list:
        text_words = set(text.lower().split())
        if not text_words:
            return []

        results = []
        for c in candidates:
            c_words = set(c.lower().split())
            if not c_words:
                continue
            jaccard = len(text_words & c_words) / len(text_words | c_words)
            if jaccard >= threshold:
                results.append({"candidate": c, "similarity": jaccard})

        return sorted(results, key=lambda x: x["similarity"], reverse=True)

    # ============= EVENT HANDLERS =============

    def _process_reflection(self, event: dict) -> dict:
        decisions = []

        reflection = {
            "input": event.get("input", ""),
            "output": event.get("output", ""),
            "failure_points": event.get("failure_points"),
            "reusable_pattern": event.get("reusable_pattern")
        }

        # Quality gate
        quality = self.score_quality(reflection)
        if quality < self.IMPORTANCE_LOW:
            decisions.append("filtered_low_quality")
            result = {"status": "filtered", "decisions": decisions, "quality": quality}
            self._log_decision({
                "event_type": "reflection",
                "input_preview": reflection["input"][:100],
                **result
            })
            return result

        # Importance + storage routing
        full_content = f"{reflection['input']}\n{reflection['output']}"
        importance = self.score_importance(full_content, event.get("metadata", {}))
        storage = self.decide_storage(full_content, importance, type_hint="reflection")

        if storage["knowledge"]:
            self.knowledge.save_note(
                content=self._build_reflection_markdown(reflection),
                folder="learnings",
                title=f"Reflection: {reflection['input'][:50]}",
                memory_type="reflection",
                tags=["auto"]
            )
            decisions.append("save_to_knowledge")

        if storage["memory"]:
            try:
                self.memory.save(
                    content=reflection["output"],
                    memory_type="reflection",
                    title=f"Reflection: {reflection['input'][:50]}",
                    summary=reflection["output"][:200],
                    importance=importance
                )
                decisions.append("save_to_memory")
            except Exception as e:
                decisions.append(f"memory_save_failed:{type(e).__name__}")

        if storage["discard"]:
            decisions.append("discarded_low_importance")

        # Skill creation from pattern
        pattern = reflection.get("reusable_pattern")
        if pattern:
            existing = self._all_skill_names()
            similar = self.find_similar(pattern, existing, threshold=self.SKILL_DUPLICATE_THRESHOLD)

            if similar:
                decisions.append(f"skill_merge_candidate:{similar[0]['candidate']}")
            else:
                steps = self._extract_steps(reflection["output"])
                self.skills.create_skill(
                    name=pattern,
                    context=reflection["input"],
                    steps=steps,
                    tags=["auto"]
                )
                decisions.append(f"skill_created:{pattern}")

        result = {
            "status": "processed",
            "decisions": decisions,
            "quality": quality,
            "importance": importance
        }
        self._log_decision({
            "event_type": "reflection",
            "input_preview": reflection["input"][:100],
            **result
        })
        return result

    def _process_execution(self, event: dict) -> dict:
        decisions = []

        self.suggestion.log_execution(
            task=event.get("task", ""),
            context=event.get("context", ""),
            result=event.get("result", {}),
            success=event.get("success", True)
        )
        decisions.append("execution_logged")

        # Auto-decide skill creation if successful
        if event.get("success", True):
            skill_decision = self.decide_skill_creation()

            if skill_decision["action"] == "create":
                steps = self._infer_steps_from_contexts(skill_decision.get("contexts", []))
                self.skills.create_skill(
                    name=skill_decision["name"],
                    context=f"Auto-created from {skill_decision['repetitions']} repetitions",
                    steps=steps,
                    tags=["auto"]
                )
                decisions.append(f"skill_auto_created:{skill_decision['name']}")

            elif skill_decision["action"] == "merge_candidate":
                decisions.append(f"skill_merge_pending:{skill_decision['existing']}")

        result = {"status": "processed", "decisions": decisions}
        self._log_decision({
            "event_type": "execution",
            "task": event.get("task", ""),
            **result
        })
        return result

    def _process_save(self, event: dict) -> dict:
        decisions = []
        content = event.get("content", "")
        type_hint = event.get("memory_type", "learning")

        importance = self.score_importance(content, event.get("metadata", {}))
        storage = self.decide_storage(content, importance, type_hint)

        if storage["discard"]:
            decisions.append("discarded_low_importance")
            return {"status": "filtered", "decisions": decisions, "importance": importance}

        if storage["memory"]:
            try:
                self.memory.save(
                    content=content,
                    memory_type=type_hint,
                    title=event.get("title", content[:50]),
                    summary=event.get("summary", content[:200]),
                    tags=event.get("tags", []),
                    importance=importance
                )
                decisions.append("save_to_memory")
            except Exception as e:
                decisions.append(f"memory_save_failed:{type(e).__name__}")

        if storage["knowledge"]:
            self.knowledge.save_note(
                content=content,
                folder=event.get("folder", "learnings"),
                title=event.get("title"),
                tags=event.get("tags", [])
            )
            decisions.append("save_to_knowledge")

        return {"status": "processed", "decisions": decisions, "importance": importance}

    # ============= AUTO-EVOLUTION =============

    def auto_merge_skills(self, threshold: float = None) -> list:
        """Detect duplicate skills and merge them.

        Uses cached embeddings if available (semantic), else Jaccard fallback.
        Originals moved to .merged/ (recoverable).

        Args:
            threshold: Cosine similarity threshold (default SKILL_DUPLICATE_THRESHOLD)

        Returns: List of merge results
        """
        if threshold is None:
            threshold = self.SKILL_DUPLICATE_THRESHOLD

        skills_list = self.skills.list_skills()
        if len(skills_list) < 2:
            return []

        # Build similarity pairs using embeddings if available
        embeddings = {}
        if hasattr(self.skills, "get_all_embeddings"):
            embeddings = self.skills.get_all_embeddings()

        clusters = self._cluster_similar_skills(skills_list, embeddings, threshold)
        merges = []

        for cluster in clusters:
            if len(cluster) < 2:
                continue

            # Pick name from highest-quality skill in cluster
            cluster_skills = [s for s in skills_list if s["name"] in cluster]
            best = max(cluster_skills, key=lambda s: s.get("quality_score", 0.0))

            result = self.skills.merge_skills(
                names=cluster,
                merged_name=best["name"]
            )
            merges.append(result)
            self._log_decision({
                "event_type": "auto_merge",
                "merged": cluster,
                "result_name": best["name"]
            })

        return merges

    def auto_improve_skill(self, name: str, recent_execution: dict) -> dict:
        """Record a potential improvement insight from a recent successful execution.

        When 3+ pending improvements converge (similar between themselves),
        the convergent improvement is applied to the skill.

        Args:
            name: Skill name
            recent_execution: Dict with task, context, result

        Returns: Action taken
        """
        skill = self.skills.apply_skill(name)
        if skill.get("status") == "error":
            return {"action": "no_action", "reason": "skill_not_found"}

        applications = skill.get("applications", 0)
        if applications < self.AUTO_IMPROVE_MIN_APPLICATIONS:
            return {"action": "wait", "applications": applications,
                    "needed": self.AUTO_IMPROVE_MIN_APPLICATIONS}

        # Extract candidate insight from execution context
        insight = self._extract_insight(recent_execution, skill)
        if not insight:
            return {"action": "no_insight"}

        # Record pending improvement
        pending = self._load_pending_improvements()
        pending.setdefault(name, []).append({
            "insight": insight,
            "context": recent_execution.get("context", ""),
            "timestamp": datetime.now().isoformat()
        })

        # Check for convergence
        skill_pendings = pending[name]
        convergent = self._find_convergent_insight(skill_pendings)

        if convergent and len(convergent) >= self.AUTO_IMPROVE_CONVERGENCE:
            # Apply: append insight as new step
            new_steps = list(skill.get("steps", []))
            new_step = convergent[0]["insight"]
            if new_step not in new_steps:
                new_steps.append(new_step)

                # Recreate skill with new step (preserves metrics via merge)
                self.skills.merge_skills(
                    names=[name],
                    merged_name=name,
                    merged_context=skill.get("context", ""),
                    merged_steps=new_steps,
                    merged_tags=skill.get("tags", []) + ["auto-improved"]
                )

                # Clear pendings for this skill
                pending[name] = []
                self._save_pending_improvements(pending)

                self._log_decision({
                    "event_type": "auto_improve",
                    "skill": name,
                    "added_step": new_step
                })

                return {"action": "improved", "skill": name, "new_step": new_step}

        self._save_pending_improvements(pending)
        return {"action": "pending", "count": len(skill_pendings)}

    def _cluster_similar_skills(self, skills_list: list, embeddings: dict, threshold: float) -> list:
        """Group skills into clusters of similar items.

        Returns list of clusters (each cluster is list of skill names).
        """
        try:
            import numpy as np
            has_numpy = True
        except ImportError:
            has_numpy = False

        clusters = []
        assigned = set()

        for i, s1 in enumerate(skills_list):
            if s1["name"] in assigned:
                continue

            cluster = [s1["name"]]
            for s2 in skills_list[i+1:]:
                if s2["name"] in assigned:
                    continue

                sim = self._skill_pair_similarity(s1, s2, embeddings, has_numpy)
                if sim >= threshold:
                    cluster.append(s2["name"])
                    assigned.add(s2["name"])

            if len(cluster) >= 2:
                assigned.add(s1["name"])
                clusters.append(cluster)

        return clusters

    def _skill_pair_similarity(self, s1: dict, s2: dict, embeddings: dict, has_numpy: bool) -> float:
        """Compute similarity between two skills."""
        f1 = self._name_to_filename(s1["name"])
        f2 = self._name_to_filename(s2["name"])

        e1 = embeddings.get(f1)
        e2 = embeddings.get(f2)

        if e1 and e2 and has_numpy:
            import numpy as np
            v1 = np.array(e1)
            v2 = np.array(e2)
            n1 = float(np.linalg.norm(v1))
            n2 = float(np.linalg.norm(v2))
            if n1 == 0 or n2 == 0:
                return 0.0
            return float(np.dot(v1, v2)) / (n1 * n2)

        # Jaccard fallback on names only (cheap)
        w1 = set(s1["name"].lower().split())
        w2 = set(s2["name"].lower().split())
        if not w1 or not w2:
            return 0.0
        return len(w1 & w2) / len(w1 | w2)

    def _extract_insight(self, execution: dict, skill: dict) -> str:
        """Extract a candidate new step from execution context.

        Heuristic: look for action-words in context not covered by existing steps.
        """
        context = (execution.get("context") or "").strip()
        if not context or len(context) < 20:
            return ""

        existing_steps_text = " ".join(skill.get("steps", [])).lower()
        existing_words = set(existing_steps_text.split())

        # Take first sentence of context
        for delim in [". ", "\n", "; "]:
            if delim in context:
                first = context.split(delim, 1)[0].strip()
                if first and len(first) > 15:
                    candidate_words = set(first.lower().split())
                    novelty = len(candidate_words - existing_words) / max(1, len(candidate_words))
                    if novelty > 0.5:
                        return first
        return ""

    def _find_convergent_insight(self, pendings: list) -> list:
        """Find pending insights that are similar to each other (convergence)."""
        if len(pendings) < self.AUTO_IMPROVE_CONVERGENCE:
            return []

        # Use Jaccard for cheap convergence detection
        for i, p1 in enumerate(pendings):
            similar_to_p1 = [p1]
            w1 = set(p1["insight"].lower().split())
            if not w1:
                continue
            for p2 in pendings[i+1:]:
                w2 = set(p2["insight"].lower().split())
                if not w2:
                    continue
                jaccard = len(w1 & w2) / len(w1 | w2)
                if jaccard >= 0.6:
                    similar_to_p1.append(p2)
            if len(similar_to_p1) >= self.AUTO_IMPROVE_CONVERGENCE:
                return similar_to_p1
        return []

    def _name_to_filename(self, name: str) -> str:
        return name.lower().replace(" ", "_").replace("/", "_")

    def _load_pending_improvements(self) -> dict:
        if not self.pending_improvements_file.exists():
            return {}
        try:
            return json.loads(self.pending_improvements_file.read_text())
        except (json.JSONDecodeError, IOError):
            return {}

    def _save_pending_improvements(self, pending: dict):
        self.pending_improvements_file.write_text(json.dumps(pending, indent=2))

    # ============= HELPERS =============

    def _all_skill_names(self) -> list:
        try:
            return [s["name"] for s in self.skills.list_skills()]
        except Exception:
            return []

    def _build_reflection_markdown(self, reflection: dict) -> str:
        parts = ["## Input\n\n", reflection["input"], "\n\n## Output\n\n", reflection["output"]]
        if reflection.get("failure_points"):
            parts.extend(["\n\n## What Could Improve\n\n", reflection["failure_points"]])
        if reflection.get("reusable_pattern"):
            parts.extend(["\n\n## Reusable Pattern\n\n", reflection["reusable_pattern"]])
        return "".join(parts)

    def _extract_steps(self, output: str) -> list:
        lines = output.split("\n")
        steps = []
        for line in lines:
            line = line.strip()
            is_bullet = line.startswith("-") or line.startswith("*")
            is_numbered = len(line) > 1 and line[0].isdigit() and line[1] in (".", ")")
            if line and (is_bullet or is_numbered):
                clean = line.lstrip("-*0123456789.) ").strip()
                if clean:
                    steps.append(clean)
        return steps if steps else [output[:200].strip() or "Follow output guidance"]

    def _infer_steps_from_contexts(self, contexts: list) -> list:
        if not contexts:
            return ["Auto-created skill - refine steps based on usage"]
        return [c for c in contexts[:5] if c]

    def _log_decision(self, decision: dict):
        decision["timestamp"] = datetime.now().isoformat()

        log = []
        if self.decision_log_file.exists():
            try:
                log = json.loads(self.decision_log_file.read_text())
            except (json.JSONDecodeError, IOError):
                log = []

        log.append(decision)
        log = log[-200:]
        self.decision_log_file.write_text(json.dumps(log, indent=2))

    def _load_recent_decisions(self, hours: int = 24) -> list:
        if not self.decision_log_file.exists():
            return []
        try:
            log = json.loads(self.decision_log_file.read_text())
        except (json.JSONDecodeError, IOError):
            return []

        cutoff = datetime.now() - timedelta(hours=hours)
        recent = []
        for entry in log:
            try:
                ts = datetime.fromisoformat(entry.get("timestamp", ""))
                if ts > cutoff:
                    recent.append(entry)
            except (ValueError, TypeError):
                pass
        return recent
