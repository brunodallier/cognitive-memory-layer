from sentence_transformers import SentenceTransformer
import psycopg

model = SentenceTransformer("all-MiniLM-L6-v2")

query = "neon cinematic animation"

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

    LIMIT 5
    """,
    (
        query_embedding,
        query,
        query_embedding,
        query
    )
)

results = cur.fetchall()

print("\nHybrid Retrieval Results:\n")

for row in results:
    print(f"Title: {row[0]}")
    print(f"Summary: {row[1]}")
    print(f"Semantic Score: {row[2]:.4f}")
    print(f"Text Score: {row[3]:.4f}")
    print("-" * 40)

cur.close()
conn.close()
