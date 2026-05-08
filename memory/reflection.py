from sentence_transformers import SentenceTransformer
import psycopg

model = SentenceTransformer("all-MiniLM-L6-v2")

workflow_text = """
Created a cyberpunk cinematic animation
using neon lighting, slow camera drift,
and motion blur transitions.
"""

reflection = """
Neon lighting combined with cinematic camera drift
creates strong visual quality for cyberpunk scenes.
This pattern should be reused in future workflows.
"""

embedding = model.encode(reflection).tolist()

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
        "learning",
        "Cyberpunk Reflection",
        workflow_text,
        reflection,
        ["reflection", "cyberpunk", "cinematic"],
        embedding
    )
)

conn.commit()

print("Reflection saved successfully!")

cur.close()
conn.close()
