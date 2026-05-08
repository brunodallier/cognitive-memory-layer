from .api import CognitiveMemoryAPI


def save_to_vault_demo():
    """Demo: Save content directly to vault (bypass database)."""
    api = CognitiveMemoryAPI()

    content = """# Code Review Best Practices

## Checklist

- Review database queries for N+1 problems
- Check error handling and logging
- Verify function complexity (cyclomatic)
- Look for security vulnerabilities
- Ensure tests cover edge cases

## Pattern

When reviewing code, prioritize:
1. Correctness
2. Performance
3. Maintainability
4. Security
5. Style consistency
"""

    result = api.save_to_vault(
        content=content,
        folder="learnings",
        filename="code_review_checklist.md"
    )

    print(f"Saved to vault: {result}")


if __name__ == "__main__":
    save_to_vault_demo()