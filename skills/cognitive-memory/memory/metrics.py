"""System health and evolution metrics."""

from datetime import datetime, timedelta
from pathlib import Path
import json


class MetricsDashboard:
    """Compute health metrics from logs, vault, and DB.

    Read-only inspection over the system state.
    """

    def __init__(self, memory, skills, knowledge, decision_engine,
                 metrics_file: str = ".memory_metrics.json"):
        self.memory = memory
        self.skills = skills
        self.knowledge = knowledge
        self.decisions = decision_engine
        self.metrics_file = Path(metrics_file)

    def get_health(self) -> dict:
        """Return current system health snapshot."""
        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "skills": self._skills_metrics(),
            "memory": self._memory_metrics(),
            "vault": self._vault_metrics(),
            "auto_decisions_24h": self._decisions_metrics(hours=24)
        }
        self._persist(snapshot)
        return snapshot

    def _skills_metrics(self) -> dict:
        try:
            skills_list = self.skills.list_skills()
        except Exception:
            return {"count": 0, "error": "skills_unavailable"}

        if not skills_list:
            return {"count": 0, "avg_quality": 0.0, "total_applications": 0}

        total_apps = sum(s.get("applications", 0) for s in skills_list)
        total_succ = sum(s.get("successes", 0) for s in skills_list)
        qualities = [s.get("quality_score", 0.0) for s in skills_list]
        avg_quality = sum(qualities) / len(qualities) if qualities else 0.0

        # Skills needing review: applied but low quality
        needs_review = [
            s["name"] for s in skills_list
            if s.get("applications", 0) >= 3 and s.get("quality_score", 0.0) < 0.4
        ]

        return {
            "count": len(skills_list),
            "avg_quality": round(avg_quality, 3),
            "total_applications": total_apps,
            "total_successes": total_succ,
            "needs_review": needs_review
        }

    def _memory_metrics(self) -> dict:
        if hasattr(self.memory, "get_stats"):
            return self.memory.get_stats()
        return {}

    def _vault_metrics(self) -> dict:
        vault = Path(self.knowledge.vault_path)
        counts = {}
        for folder in ["skills", "workflows", "learnings", "styles", "failures", "prompts"]:
            folder_path = vault / folder
            if folder_path.exists():
                counts[folder] = len(list(folder_path.glob("*.md")))
            else:
                counts[folder] = 0
        return counts

    def _decisions_metrics(self, hours: int = 24) -> dict:
        recent = self.decisions._load_recent_decisions(hours=hours)
        counters = {
            "total": len(recent),
            "saved": 0,
            "filtered": 0,
            "skills_created": 0,
            "skills_merged": 0,
            "skills_improved": 0
        }
        for d in recent:
            decisions = d.get("decisions", []) if isinstance(d.get("decisions"), list) else []

            event_type = d.get("event_type", "")
            if event_type == "auto_merge":
                counters["skills_merged"] += 1
            elif event_type == "auto_improve":
                counters["skills_improved"] += 1

            for entry in decisions:
                if "save_to_memory" in entry or "save_to_knowledge" in entry:
                    counters["saved"] += 1
                if "filtered" in entry:
                    counters["filtered"] += 1
                if entry.startswith("skill_created") or entry.startswith("skill_auto_created"):
                    counters["skills_created"] += 1

        return counters

    def _persist(self, snapshot: dict):
        try:
            self.metrics_file.write_text(json.dumps(snapshot, indent=2, default=str))
        except IOError:
            pass

    def history(self, snapshots_file: str = None) -> list:
        """Read persisted metrics history (best-effort)."""
        target = Path(snapshots_file) if snapshots_file else self.metrics_file
        if not target.exists():
            return []
        try:
            content = target.read_text()
            data = json.loads(content)
            return [data] if isinstance(data, dict) else data
        except (json.JSONDecodeError, IOError):
            return []
