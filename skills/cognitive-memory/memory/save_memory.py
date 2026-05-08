from .api import CognitiveMemoryAPI


def save_memory_demo():
    """Demo: Save a memory using the API."""
    api = CognitiveMemoryAPI()

    content = """
Code refactoring workflow: when approaching legacy code, first map dependencies,
extract reusable units, write tests for each unit, then refactor incrementally.
This approach reduces risk and maintains code quality throughout.
"""

    result = api.save(
        content=content,
        memory_type="workflow",
        title="Incremental Code Refactoring",
        summary="Safe refactoring approach for legacy code",
        tags=["refactoring", "workflow", "code-quality"]
    )

    print(f"Result: {result}")


if __name__ == "__main__":
    save_memory_demo()
