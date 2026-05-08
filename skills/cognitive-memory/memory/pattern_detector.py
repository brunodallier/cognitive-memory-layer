from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
import json


class PatternDetector:
    """Simple pattern detection without ML complexity.

    Identifies when the agent repeats similar tasks -> suggests skill creation.
    """

    def __init__(self, execution_log_file="execution_log.json"):
        self.log_file = Path(execution_log_file)
        self.min_repetitions = 3  # Need 3+ similar executions to suggest skill

    def log_execution(self, task_name: str, context: str, result: dict, success: bool = True):
        """Log an agent execution.

        Args:
            task_name: Name of the task executed
            context: Description of what was done
            result: The result/output
            success: Whether execution was successful
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "task": task_name,
            "context": context,
            "success": success,
            "result_summary": str(result)[:200]  # Just summary
        }

        # Load existing log
        logs = self._load_logs()
        logs.append(entry)

        # Keep only last 100 executions (prevent unbounded growth)
        logs = logs[-100:]

        self.log_file.write_text(json.dumps(logs, indent=2))

    def suggest_skill_creation(self, time_window_days=7) -> list:
        """Detect repeated patterns and suggest skill creation.

        Returns: List of suggested skills with confidence.
        """
        logs = self._load_logs()

        if not logs:
            return []

        # Filter by time window
        cutoff_time = datetime.now() - timedelta(days=time_window_days)
        recent_logs = []

        for log in logs:
            try:
                log_time = datetime.fromisoformat(log["timestamp"])
                if log_time > cutoff_time:
                    recent_logs.append(log)
            except:
                pass

        # Count task occurrences
        task_counts = Counter(log["task"] for log in recent_logs)

        # Find candidates (executed 3+ times, all successful)
        suggestions = []

        for task, count in task_counts.most_common():
            if count >= self.min_repetitions:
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

    def find_similar_patterns(self, current_task: str, similarity_threshold=0.6) -> list:
        """Find past executions similar to current task.

        Simple text similarity - not ML, just keyword overlap.
        """
        logs = self._load_logs()

        if not logs:
            return []

        current_words = set(current_task.lower().split())
        similar = []

        for log in logs[-20:]:  # Check last 20 executions only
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
        """Get summary statistics of executions."""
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

    # Helper methods

    def _load_logs(self) -> list:
        """Load execution logs from file."""
        if self.log_file.exists():
            try:
                return json.loads(self.log_file.read_text())
            except (json.JSONDecodeError, IOError):
                return []
        return []

    def _task_to_skill_name(self, task: str) -> str:
        """Convert task name to potential skill name."""
        # Remove common prefixes and clean up
        task = task.replace("_", " ").replace("-", " ")
        return task.title()


if __name__ == "__main__":
    detector = PatternDetector()

    # Demo: Log some executions
    detector.log_execution(
        task_name="optimize_queries",
        context="Found N+1 query pattern in user list",
        result={"improvement": "10x faster", "queries": "from 101 to 2"},
        success=True
    )

    detector.log_execution(
        task_name="optimize_queries",
        context="Fixed slow dashboard query with batch loading",
        result={"improvement": "50x faster", "queries": "from 51 to 2"},
        success=True
    )

    detector.log_execution(
        task_name="optimize_queries",
        context="Added indexes to frequently filtered columns",
        result={"improvement": "8x faster", "queries": "optimized with index"},
        success=True
    )

    detector.log_execution(
        task_name="code_review",
        context="Reviewed pull request for performance issues",
        result={"approved": True, "comments": 3},
        success=True
    )

    # Demo: Get suggestions
    print("=== Suggestions ===")
    suggestions = detector.suggest_skill_creation()
    for suggestion in suggestions:
        print(f"\n{suggestion['recommendation']}")
        print(f"Suggested skill: {suggestion['suggested_skill_name']}")

    # Demo: Find similar patterns
    print("\n\n=== Similar Patterns ===")
    similar = detector.find_similar_patterns("optimize database")
    for pattern in similar:
        print(f"\n{pattern['past_task']} ({pattern['similarity']} similar)")
        print(f"  Success: {pattern['success']}")

    # Demo: Summary
    print("\n\n=== Summary ===")
    summary = detector.get_execution_summary()
    print(json.dumps(summary, indent=2))
