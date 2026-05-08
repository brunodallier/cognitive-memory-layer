from .api import CognitiveMemoryAPI


def retrieve_memories(query: str, limit: int = 5, memory_type: str = None):
    """Retrieve memories using the cognitive memory API.

    Args:
        query: The search query
        limit: Maximum number of results (default: 5)
        memory_type: Optional filter by memory type (workflow, learning, failure, etc)

    Returns:
        List of memories with scores
    """
    api = CognitiveMemoryAPI()
    return api.retrieve(query, limit=limit, memory_type=memory_type)


def get_memory_stats():
    """Get current memory statistics."""
    api = CognitiveMemoryAPI()
    return api.get_stats()


if __name__ == "__main__":
    results = retrieve_memories("best practices for code review")

    print("\nRetrieved Memories:\n")

    if not results:
        print("No memories found.")
    else:
        for memory in results:
            print(f"[{memory['type'].upper()}] {memory['title']}")
            print(f"  Summary: {memory['summary']}")
            print(f"  Scores: semantic={memory['semantic_score']:.3f}, text={memory['text_score']:.3f}")
            print()

    stats = get_memory_stats()
    print(f"Total Retrievals: {stats['retrievals']}")
    print(f"Total Saves: {stats['saves']}")
    print(f"Deduped: {stats['deduped']}")