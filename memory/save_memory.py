from sentence_transformers import SentenceTransformer
import psycopg

model = SentenceTransformer("all-MiniLM-L6-v2")

text = """
Cyberpunk neon motion workflow with cinematic camera drift
"""

embedding = model.encode(text).tolist()

conn = psycopg.connect(
    host="ai-postgres",
    dbname="agent_memory",
    user="agent",
    password="agent"
)

cur = conn.cursor()

cur.execute(
    """
    INSERT INTO memories (
        type,
        title,
        content,
        summary,
        tags,
        embedding
    )
    VALUES (%s, %s, %s, %s, %s, %s)
    """,
    (
        "workflow",
        "Cyberpunk Workflow",
        text,
        "Cinematic neon motion workflow",
        ["cyberpunk", "motion", "neon"],
        embedding
    )
)

conn.commit()

print("Memory saved successfully!")

cur.close()
conn.close()
