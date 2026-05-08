from .api import CognitiveMemoryAPI


def save_reflection_demo():
    """Demo: Save a reflection after task completion."""
    api = CognitiveMemoryAPI()

    workflow_summary = """
Completed a code review session with focus on performance optimization.
Reviewed 3 pull requests, identified bottlenecks in database queries,
and documented best practices for team.
"""

    extraction = """
Pattern: When reviewing code, always check database query complexity first.
N+1 queries are the most common performance issue in modern applications.
Adding indexes and query optimization can yield 10-100x improvements.
Recommendation: Create a checklist for future code reviews.
"""

    result = api.reflect(workflow_summary, extraction, memory_type="learning")

    print(f"Reflection saved: {result}")

    stats = api.get_stats()
    print(f"Memory Stats: {stats}")


if __name__ == "__main__":
    save_reflection_demo()
