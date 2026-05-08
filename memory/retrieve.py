from sentence_transformers import SentenceTransformer
import psycopg

model = SentenceTransformer("all-MiniLM-L6-v2")

query = """
neon cinematic animation
"""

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
        1 - (embedding <=> %s::vector) AS similarity
    FROM memories
    ORDER BY embedding <=> %s::vector
    LIMIT 5
    """,
    (query_embedding, query_embedding)
)

results = cur.fetchall()

print("\nSemantic Retrieval Results:\n")

for row in results:
    print(f"Title: {row[0]}")
    print(f"Summary: {row[1]}")
    print(f"Similarity: {row[2]:.4f}")
    print("-" * 40)

cur.close()
conn.close()