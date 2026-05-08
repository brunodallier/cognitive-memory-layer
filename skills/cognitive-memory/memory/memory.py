import psycopg
from sentence_transformers import SentenceTransformer

from .config import (
    POSTGRES_HOST, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD,
    EMBEDDING_MODEL, HYBRID_SEMANTIC_WEIGHT, HYBRID_TEXT_WEIGHT,
    RETRIEVAL_LIMIT, SIMILARITY_THRESHOLD
)


class MemoryLayer:
    """PostgreSQL memory store with semantic + full-text hybrid search."""

    def __init__(self):
        self.model = SentenceTransformer(EMBEDDING_MODEL)

    def _get_connection(self):
        """Get PostgreSQL connection."""
        return psycopg.connect(
            host=POSTGRES_HOST,
            dbname=POSTGRES_DB,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD
        )

    def retrieve(self, query: str, limit: int = RETRIEVAL_LIMIT, memory_type: str = None):
        """Retrieve memories using hybrid search (semantic + full-text).

        Args:
            query: Search query
            limit: Number of results
            memory_type: Optional filter by memory type

        Returns: List of memory objects with scores
        """
        query_embedding = self.model.encode(query).tolist()

        conn = self._get_connection()
        cur = conn.cursor()

        where_clause = "1=1"
        params = [query_embedding, query, query_embedding, query, limit]

        if memory_type:
            where_clause = "type = %s"
            params.insert(0, memory_type)

        cur.execute(
            f"""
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
            WHERE {where_clause}
            ORDER BY
                (
                    (1 - (embedding <=> %s::vector)) * {HYBRID_SEMANTIC_WEIGHT}
                    +
                    ts_rank(
                        search_vector,
                        plainto_tsquery('english', %s)
                    ) * {HYBRID_TEXT_WEIGHT}
                ) DESC
            LIMIT %s
            """,
            params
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

    def save(self, content: str, memory_type: str, title: str, summary: str = None, tags: list = None):
        """Save a memory with semantic embedding and deduplication check.

        Args:
            content: Full memory content
            memory_type: Type of memory (learning, failure, prompt, etc)
            title: Memory title
            summary: Optional summary (defaults to first 200 chars)
            tags: Optional list of tags

        Returns: Save result with status
        """
        if not summary:
            summary = content[:200]
        if not tags:
            tags = []

        embedding = self.model.encode(content).tolist()

        similar = self._check_similarity(embedding)
        if similar:
            return {"status": "deduped", "similar_to": similar}

        conn = self._get_connection()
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
            (memory_type, title, content, summary, tags, embedding)
        )

        conn.commit()
        cur.close()
        conn.close()

        return {"status": "saved", "memory_type": memory_type, "title": title}

    def _check_similarity(self, embedding: list, threshold: float = SIMILARITY_THRESHOLD):
        """Check if similar memory already exists.

        Args:
            embedding: Vector embedding to check
            threshold: Similarity threshold (0-1)

        Returns: Title of similar memory or None
        """
        conn = self._get_connection()
        cur = conn.cursor()

        cur.execute(
            """
            SELECT title, 1 - (embedding <=> %s::vector) AS score
            FROM memories
            WHERE (1 - (embedding <=> %s::vector)) > %s
            ORDER BY score DESC
            LIMIT 1
            """,
            (embedding, embedding, threshold)
        )

        result = cur.fetchone()
        cur.close()
        conn.close()

        if result:
            return result[0]
        return None
