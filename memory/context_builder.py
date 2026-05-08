from retrieval_engine import retrieve_memories


def build_context(query):

    memories = retrieve_memories(query)

    context = "\n=== RELEVANT MEMORIES ===\n\n"

    for memory in memories:

        context += f"""
Type: {memory['type']}
Title: {memory['title']}
Summary: {memory['summary']}

Semantic Score: {memory['semantic_score']:.4f}
Text Score: {memory['text_score']:.4f}

------------------------
"""

    return context


if __name__ == "__main__":

    query = "Create a cinematic cyberpunk neon animation"

    context = build_context(query)

    print(context)