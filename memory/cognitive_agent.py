from context_builder import build_context


def cognitive_workflow(user_request):

    print("\n=== USER REQUEST ===\n")
    print(user_request)

    context = build_context(user_request)

    print("\n=== GENERATED CONTEXT ===")
    print(context)

    final_prompt = f"""
You are an advanced AI video generation agent.

Use the following contextual memories
to improve your response quality.

{context}

=== USER REQUEST ===

{user_request}

Generate the best possible workflow,
style direction, and creative approach.
"""

    print("\n=== FINAL PROMPT TO AGENT ===\n")
    print(final_prompt)

    return final_prompt


if __name__ == "__main__":

    user_request = """
    Create a cinematic neon cyberpunk animation
    with strong motion and futuristic atmosphere.
    """

    cognitive_workflow(user_request)