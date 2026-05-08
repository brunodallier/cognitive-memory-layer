"""Skill suggestion engine - detects patterns and recommends skill creation."""

from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
import json


class SkillSuggestionEngine:
    """Pattern detection for skill creation suggestions.

    Identifies repeated task patterns and suggests creating reusable skills.
    Uses simple execution logging without ML complexity.
    """

    def __init__(self, execution_log_file="execution_log.json"):
        self.log_file = Path(execution_log_file)
        self.min_repetitions = 3

    def log_execution(self, task: str, context: str, result: dict, success: bool = True):
        """Log an execution for pattern detection.

        Args:
            task: Task identifier
            context: What was done
            result: Result dictionary
            success: Whether execution succeeded
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "task": task,
            "context": context,
            "success": success,
            "result_summary": str(result)[:200]
        }

        logs = self._load_logs()
        logs.append(entry)
        logs = logs[-100:]  # Keep only last 100

        self.log_file.write_text(json.dumps(logs, indent=2))

    def get_suggestions(self, min_repetitions: int = None, time_window_days: int = 7) -> list:
        """Get skill creation suggestions based on repeated patterns.

        Args:
            min_repetitions: Minimum executions to suggest (uses 3 if not specified)
            time_window_days: Look back this many days

        Returns: List of skill suggestions
        """
        if min_repetitions is None:
            min_repetitions = self.min_repetitions

        logs = self._load_logs()

        if not logs:
            return []

        cutoff_time = datetime.now() - timedelta(days=time_window_days)
        recent_logs = []

        for log in logs:
            try:
                log_time = datetime.fromisoformat(log["timestamp"])
                if log_time > cutoff_time:
                    recent_logs.append(log)
            except:
                pass

        task_counts = Counter(log["task"] for log in recent_logs)
        suggestions = []

        for task, count in task_counts.most_common():
            if count >= min_repetitions:
                task_logs = [log for log in recent_logs if log["task"] == task]
                success_rate = sum(1 for log in task_logs if log["success"]) / len(task_logs)

                if success_rate >= 0.8:  # At least 80% success
                    suggestions.append({
                        "suggested_skill_name": self._task_to_skill_name(task),
                        "task_executed": task,
                        "repetitions": count,
                        "success_rate": f"{success_rate*100:.0f}%",
                        "recommendation": f"You've executed '{task}' {count} times with {success_rate*100:.0f}% success. Consider creating a skill!",
                        "contexts": [log["context"] for log in task_logs][:3]
                    })

        return sorted(suggestions, key=lambda x: x["repetitions"], reverse=True)

    def find_similar_patterns(self, query: str, similarity_threshold: float = 0.6) -> list:
        """Find past executions similar to a query.

        Uses simple keyword overlap (Jaccard similarity).

        Args:
            query: Query string
            similarity_threshold: Minimum similarity (0-1)

        Returns: List of similar past tasks
        """
        logs = self._load_logs()

        if not logs:
            return []

        current_words = set(query.lower().split())
        similar = []

        for log in logs[-20:]:  # Check last 20 only
            task_words = set(log["task"].lower().split())

            if task_words and current_words:
                overlap = len(current_words & task_words) / len(current_words | task_words)

                if overlap >= similarity_threshold:
                    similar.append({
                        "past_task": log["task"],
                        "when": log["timestamp"],
                        "success": log["success"],
                        "context": log["context"],
                        "similarity": f"{overlap*100:.0f}%"
                    })

        return similar

    def get_execution_summary(self) -> dict:
        """Get summary of executions and success rates."""
        logs = self._load_logs()

        if not logs:
            return {"total": 0, "by_task": {}}

        task_stats = {}
        total_success = 0
        total_tasks = len(logs)

        for log in logs:
            task = log["task"]
            if task not in task_stats:
                task_stats[task] = {"count": 0, "success": 0}

            task_stats[task]["count"] += 1
            if log["success"]:
                task_stats[task]["success"] += 1
                total_success += 1

        return {
            "total_executions": total_tasks,
            "successful": total_success,
            "failed": total_tasks - total_success,
            "success_rate": f"{(total_success/total_tasks*100):.1f}%" if total_tasks > 0 else "0%",
            "by_task": {
                task: {
                    "executed": stats["count"],
                    "success_rate": f"{(stats['success']/stats['count']*100):.0f}%"
                }
                for task, stats in sorted(task_stats.items(), key=lambda x: x[1]["count"], reverse=True)
            }
        }

    def find_duplicate_skills(self, skills: list, threshold: float = 0.85,
                             similarity_fn=None) -> list:
        """Find potentially duplicate skills in a list.

        Args:
            skills: List of skill dicts with 'name' and optionally 'steps'
            threshold: Similarity threshold
            similarity_fn: Optional callable(text, candidates, threshold) -> list.
                          When provided, delegates pairwise comparison.

        Returns: List of potential duplicates
        """
        if similarity_fn is not None:
            duplicates = []
            for i, skill1 in enumerate(skills):
                t1 = self._skill_text(skill1)
                others = [self._skill_text(s) for s in skills[i+1:]]
                matches = similarity_fn(t1, others, threshold)
                for m in matches:
                    j = others.index(m["candidate"])
                    duplicates.append({
                        "skill1": skill1.get("name"),
                        "skill2": skills[i+1+j].get("name"),
                        "similarity": f"{m['similarity']*100:.0f}%"
                    })
            return duplicates

        # Fallback: internal Jaccard
        duplicates = []
        for i, skill1 in enumerate(skills):
            for skill2 in skills[i+1:]:
                similarity = self._similarity_score(skill1, skill2)
                if similarity >= threshold:
                    duplicates.append({
                        "skill1": skill1.get("name"),
                        "skill2": skill2.get("name"),
                        "similarity": f"{similarity*100:.0f}%"
                    })
        return duplicates

    def _skill_text(self, skill: dict) -> str:
        return (skill.get("name", "") + " " + " ".join(skill.get("steps", []))).strip()

    # ============= HELPERS =============

    def _load_logs(self) -> list:
        """Load execution logs from file."""
        if self.log_file.exists():
            try:
                return json.loads(self.log_file.read_text())
            except (json.JSONDecodeError, IOError):
                return []
        return []

    def _task_to_skill_name(self, task: str) -> str:
        """Convert task name to skill name."""
        task = task.replace("_", " ").replace("-", " ")
        return task.title()

    def _similarity_score(self, skill1: dict, skill2: dict) -> float:
        """Calculate similarity between two skills (0-1)."""
        words1 = set((skill1.get("name", "") + " " + " ".join(skill1.get("steps", []))).lower().split())
        words2 = set((skill2.get("name", "") + " " + " ".join(skill2.get("steps", []))).lower().split())

        if not words1 or not words2:
            return 0.0

        overlap = len(words1 & words2) / len(words1 | words2)
        return overlap
