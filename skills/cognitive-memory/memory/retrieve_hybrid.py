from .api import CognitiveMemoryAPI


def retrieve_hybrid_demo():
    """Demo: Retrieve memories using hybrid search."""
    api = CognitiveMemoryAPI()

    query = "how to refactor legacy code safely"

    results = api.retrieve(query, limit=5)

    print("\nHybrid Retrieval Results:\n")

    if not results:
        print("No memories found.")
        return

    for memory in results:
        print(f"Type: {memory['type']}")
        print(f"Title: {memory['title']}")
        print(f"Summary: {memory['summary']}")
        print(f"Semantic Score: {memory['semantic_score']:.4f}")
        print(f"Text Score: {memory['text_score']:.4f}")
        print("-" * 40)

    stats = api.get_stats()
    print(f"\nMemory Stats: {stats['retrievals']} retrievals total")


if __name__ == "__main__":
    retrieve_hybrid_demo()
