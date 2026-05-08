from sentence_transformers import SentenceTransformer
import psycopg

model = SentenceTransformer("all-MiniLM-L6-v2")


def retrieve_memories(query, limit=5):

    query_embedding = model.encode(query).tolist()

    conn = psycopg.connect(
        host="ai-postgres",
        dbname="agent_memory",
        user="agent",
        password="agent"
    )

    cur = conn.cursor()

    cur.execute(
        """
        SELECT
            type,
            title,
            summary,

            1 - (embedding <=> %s::vector) AS semantic_score,

            ts_rank(
                search_vector,
                plainto_tsquery('english', %s)
            ) AS text_score

        FROM memories

        ORDER BY
            (
                (1 - (embedding <=> %s::vector)) * 0.7
                +
                ts_rank(
                    search_vector,
                    plainto_tsquery('english', %s)
                ) * 0.3
            ) DESC

        LIMIT %s
        """,
        (
            query_embedding,
            query,
            query_embedding,
            query,
            limit
        )
    )

    results = cur.fetchall()

    cur.close()
    conn.close()

    memories = []

    for row in results:

        memories.append({
            "type": row[0],
            "title": row[1],
            "summary": row[2],
            "semantic_score": float(row[3]),
            "text_score": float(row[4])
        })

    return memories


if __name__ == "__main__":

    results = retrieve_memories(
        "cinematic neon cyberpunk animation"
    )

    print("\nRetrieved Memories:\n")

    for memory in results:

        print(memory)