from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

text = """
Cyberpunk neon motion workflow with cinematic camera drift
"""

embedding = model.encode(text)

print(f"Embedding size: {len(embedding)}")
print(embedding[:10])
