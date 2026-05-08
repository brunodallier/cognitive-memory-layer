import os

POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "ai-postgres")
POSTGRES_DB = os.environ.get("POSTGRES_DB", "agent_memory")
POSTGRES_USER = os.environ.get("POSTGRES_USER", "agent")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "agent")

EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

HYBRID_SEMANTIC_WEIGHT = float(os.environ.get("HYBRID_SEMANTIC_WEIGHT", "0.7"))
HYBRID_TEXT_WEIGHT = float(os.environ.get("HYBRID_TEXT_WEIGHT", "0.3"))

RETRIEVAL_LIMIT = int(os.environ.get("RETRIEVAL_LIMIT", "5"))

SIMILARITY_THRESHOLD = float(os.environ.get("SIMILARITY_THRESHOLD", "0.75"))

VAULT_PATH = os.environ.get("VAULT_PATH", "vault")
