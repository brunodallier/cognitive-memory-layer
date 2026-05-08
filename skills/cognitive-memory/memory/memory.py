"""PostgreSQL memory layer with 4-factor hybrid ranking."""

import psycopg
from sentence_transformers import SentenceTransformer

from .config import (
    POSTGRES_HOST, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD,
    EMBEDDING_MODEL, RETRIEVAL_LIMIT, SIMILARITY_THRESHOLD
)


class MemoryLayer:
    """PostgreSQL memory store.

    Hybrid 4-factor ranking: semantic (50%) + text (20%) + usage (15%) + recency (15%).
    Tracks importance, access_count, last_accessed for triage.
    """

    # 4-factor weights
    W_SEMANTIC = 0.50
    W_TEXT = 0.20
    W_USAGE = 0.15
    W_RECENCY = 0.15

    # Compression threshold
    COMPRESS_ABOVE_CHARS = 1000
    COMPRESS_KEEP_HEAD = 200
    COMPRESS_KEEP_TAIL = 200

    def __init__(self, ensure_schema: bool = True):
        self.model = SentenceTransformer(EMBEDDING_MODEL)
        if ensure_schema:
            try:
                self._ensure_schema()
            except Exception:
                pass  # DB may be unavailable; defer errors to actual use

    def _get_connection(self):
        return psycopg.connect(
            host=POSTGRES_HOST,
            dbname=POSTGRES_DB,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD
        )

    def _ensure_schema(self):
        """Idempotent schema migration: add v3 columns if missing."""
        conn = self._get_connection()
        cur = conn.cursor()
        cur.execute("""
            ALTER TABLE memories ADD COLUMN IF NOT EXISTS access_count INT DEFAULT 0;
            ALTER TABLE memories ADD COLUMN IF NOT EXISTS last_accessed TIMESTAMPTZ;
            ALTER TABLE memories ADD COLUMN IF NOT EXISTS importance FLOAT DEFAULT 0.5;
        """)
        conn.commit()
        cur.close()
        conn.close()

    def retrieve(self, query: str, limit: int = RETRIEVAL_LIMIT, memory_type: str = None):
        """Retrieve memories with 4-factor hybrid ranking.

        Score = 0.50 * semantic + 0.20 * text + 0.15 * usage + 0.15 * recency

        Side effect: increments access_count and updates last_accessed for returned rows.
        """
        query_embedding = self.model.encode(query).tolist()

        conn = self._get_connection()
        cur = conn.cursor()

        where_clause = "1=1"
        params = []

        if memory_type:
            where_clause = "type = %s"
            params.append(memory_type)

        # Params order matches placeholders in SELECT/ORDER BY
        params.extend([
            query_embedding,         # semantic_score select
            query,                   # text_score select
            query_embedding,         # ORDER semantic
            query,                   # ORDER text
            limit
        ])

        cur.execute(
            f"""
            SELECT
                id,
                type,
                title,
                summary,
                COALESCE(access_count, 0) AS access_count,
                COALESCE(importance, 0.5) AS importance,
                EXTRACT(EPOCH FROM (NOW() - COALESCE(last_accessed, created_at))) AS seconds_since_access,
                1 - (embedding <=> %s::vector) AS semantic_score,
                ts_rank(search_vector, plainto_tsquery('english', %s)) AS text_score
            FROM memories
            WHERE {where_clause}
            ORDER BY (
                (1 - (embedding <=> %s::vector)) * {self.W_SEMANTIC}
                + ts_rank(search_vector, plainto_tsquery('english', %s)) * {self.W_TEXT}
                + LEAST(1.0, COALESCE(access_count, 0)::float / 50.0) * {self.W_USAGE}
                + EXP(-EXTRACT(EPOCH FROM (NOW() - COALESCE(last_accessed, created_at))) / 604800.0) * {self.W_RECENCY}
            ) DESC
            LIMIT %s
            """,
            params
        )

        results = cur.fetchall()
        ids = [row[0] for row in results]

        # Update access tracking
        if ids:
            cur.execute(
                """
                UPDATE memories
                SET access_count = COALESCE(access_count, 0) + 1,
                    last_accessed = NOW()
                WHERE id = ANY(%s)
                """,
                (ids,)
            )
            conn.commit()

        cur.close()
        conn.close()

        memories = []
        for row in results:
            seconds = float(row[6]) if row[6] is not None else 0.0
            recency_score = pow(2.71828, -seconds / 604800.0)  # 1 week half-life
            memories.append({
                "id": row[0],
                "type": row[1],
                "title": row[2],
                "summary": row[3],
                "access_count": int(row[4]),
                "importance": float(row[5]),
                "semantic_score": float(row[7]),
                "text_score": float(row[8]),
                "recency_score": recency_score
            })

        return memories

    def save(self, content: str, memory_type: str, title: str, summary: str = None,
             tags: list = None, importance: float = 0.5, pre_compressed: bool = False):
        """Save a memory with embedding, dedup check, and importance.

        Args:
            content: Full content
            memory_type: Type tag
            title: Title
            summary: Optional summary
            tags: Optional tags
            importance: 0-1 score from decision_engine (default 0.5)
            pre_compressed: If True, skip heuristic compression
        """
        if not pre_compressed:
            content = self._compress(content)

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
            INSERT INTO memories (type, title, content, summary, tags, embedding, importance)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (memory_type, title, content, summary, tags, embedding, importance)
        )

        conn.commit()
        cur.close()
        conn.close()

        return {"status": "saved", "memory_type": memory_type, "title": title,
                "importance": importance}

    def _check_similarity(self, embedding: list, threshold: float = SIMILARITY_THRESHOLD):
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
        return result[0] if result else None

    def _compress(self, content: str) -> str:
        """Heuristic compression for content above threshold.

        - Keeps first KEEP_HEAD chars (intro)
        - Keeps last KEEP_TAIL chars (conclusion)
        - Middle: first sentence of each paragraph
        - No LLM. Cheap and deterministic.
        """
        if len(content) <= self.COMPRESS_ABOVE_CHARS:
            return content

        head = content[:self.COMPRESS_KEEP_HEAD]
        tail = content[-self.COMPRESS_KEEP_TAIL:]

        middle = content[self.COMPRESS_KEEP_HEAD:-self.COMPRESS_KEEP_TAIL]
        paragraphs = [p.strip() for p in middle.split("\n\n") if p.strip()]

        first_sentences = []
        for p in paragraphs:
            for delim in [". ", "! ", "? "]:
                if delim in p:
                    first_sentences.append(p.split(delim, 1)[0].strip() + delim.strip())
                    break
            else:
                first_sentences.append(p[:150])

        compressed_middle = " ".join(first_sentences[:10])

        return f"{head}\n\n[...compressed...]\n{compressed_middle}\n[...]\n\n{tail}"

    def get_stats(self) -> dict:
        """Lightweight DB stats for metrics dashboard."""
        try:
            conn = self._get_connection()
            cur = conn.cursor()
            cur.execute("""
                SELECT
                    COUNT(*) AS total,
                    AVG(COALESCE(importance, 0.5)) AS avg_importance,
                    SUM(COALESCE(access_count, 0)) AS total_accesses,
                    pg_total_relation_size('memories') AS bytes
                FROM memories
            """)
            row = cur.fetchone()
            cur.close()
            conn.close()
            return {
                "total_memories": int(row[0]) if row else 0,
                "avg_importance": float(row[1]) if row and row[1] else 0.0,
                "total_accesses": int(row[2]) if row and row[2] else 0,
                "size_mb": round((row[3] or 0) / (1024 * 1024), 2) if row else 0
            }
        except Exception as e:
            return {"error": type(e).__name__}
