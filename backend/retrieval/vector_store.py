"""
AXIOM — Vector Store (pgvector)
Handles semantic similarity search over document chunks.
"""

import psycopg2
import psycopg2.extras
import json
import logging
from typing import List, Dict, Optional
import hashlib

logger = logging.getLogger("axiom.vector_store")


class VectorStore:
    """pgvector-based vector store for document chunk embeddings."""

    def __init__(self, dsn: str):
        self._dsn = dsn
        self._conn = None
        self._embedding_dim = 384  # all-MiniLM-L6-v2 dimension

    def _get_conn(self):
        if self._conn is None or self._conn.closed:
            self._conn = psycopg2.connect(self._dsn)
        return self._conn

    def close(self):
        if self._conn and not self._conn.closed:
            self._conn.close()

    def store_chunk(self, doc_id: str, chunk_index: int, chunk_text: str,
                    embedding: List[float], metadata: Dict = None):
        """Store a document chunk with its embedding."""
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO document_vectors (doc_id, chunk_index, chunk_text, embedding, metadata)
                    VALUES (%s, %s, %s, %s::vector, %s)
                    ON CONFLICT DO NOTHING
                """, (doc_id, chunk_index, chunk_text,
                      str(embedding), json.dumps(metadata or {})))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to store chunk: {e}")

    def store_chunks_batch(self, doc_id: str, chunks: List[Dict]):
        """Store multiple chunks at once."""
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                for chunk in chunks:
                    cur.execute("""
                        INSERT INTO document_vectors (doc_id, chunk_index, chunk_text, embedding, metadata)
                        VALUES (%s, %s, %s, %s::vector, %s)
                    """, (doc_id, chunk["chunk_index"], chunk["text"],
                          str(chunk.get("embedding", [0.0] * self._embedding_dim)),
                          json.dumps(chunk.get("metadata", {}))))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to store batch: {e}")

    def similarity_search(self, query_embedding: List[float], top_k: int = 5,
                          doc_type_filter: Optional[str] = None) -> List[Dict]:
        """Find most similar document chunks by cosine distance."""
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                if doc_type_filter:
                    cur.execute("""
                        SELECT doc_id, chunk_index, chunk_text, metadata,
                               1 - (embedding <=> %s::vector) AS similarity
                        FROM document_vectors
                        WHERE metadata->>'doc_type' = %s
                        ORDER BY embedding <=> %s::vector
                        LIMIT %s
                    """, (str(query_embedding), doc_type_filter,
                          str(query_embedding), top_k))
                else:
                    cur.execute("""
                        SELECT doc_id, chunk_index, chunk_text, metadata,
                               1 - (embedding <=> %s::vector) AS similarity
                        FROM document_vectors
                        ORDER BY embedding <=> %s::vector
                        LIMIT %s
                    """, (str(query_embedding), str(query_embedding), top_k))

                results = cur.fetchall()
                return [dict(r) for r in results]
        except Exception as e:
            logger.error(f"Similarity search failed: {e}")
            return []

    def get_chunks_by_doc(self, doc_id: str) -> List[Dict]:
        """Get all chunks for a document."""
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT doc_id, chunk_index, chunk_text, metadata
                    FROM document_vectors
                    WHERE doc_id = %s
                    ORDER BY chunk_index
                """, (doc_id,))
                return [dict(r) for r in cur.fetchall()]
        except Exception as e:
            logger.error(f"Get chunks failed: {e}")
            return []

    def get_ingestion_status(self, doc_id: str) -> Optional[Dict]:
        """Get ingestion status from log."""
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT * FROM ingestion_log WHERE doc_id = %s
                """, (doc_id,))
                result = cur.fetchone()
                return dict(result) if result else None
        except Exception as e:
            logger.error(f"Get status failed: {e}")
            return None

    def log_ingestion(self, doc_id: str, filename: str, file_hash: str,
                      file_size: int = 0, doc_type: str = "unknown",
                      status: str = "pending"):
        """Log an ingestion event."""
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO ingestion_log (doc_id, filename, file_hash, file_size_bytes, doc_type, status)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (doc_id) DO UPDATE
                    SET status = EXCLUDED.status, doc_type = EXCLUDED.doc_type
                """, (doc_id, filename, file_hash, file_size, doc_type, status))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Log ingestion failed: {e}")

    def update_ingestion_status(self, doc_id: str, status: str,
                                entities_found: int = 0, graph_nodes: int = 0,
                                error: str = None):
        """Update ingestion status."""
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE ingestion_log
                    SET status = %s, entities_found = %s, graph_nodes_created = %s,
                        error_message = %s, completed_at = NOW()
                    WHERE doc_id = %s
                """, (status, entities_found, graph_nodes, error, doc_id))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Update status failed: {e}")

    def log_audit(self, event_type: str, user_id: str = None, query_text: str = None,
                  response_summary: str = None, confidence: float = None,
                  agent_opinions: Dict = None, debate_transcript: Dict = None,
                  physics_gate: Dict = None):
        """Write to immutable audit log."""
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO audit_log (event_type, user_id, query_text, response_summary,
                                          confidence_score, agent_opinions, debate_transcript,
                                          physics_gate_result)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (event_type, user_id, query_text, response_summary,
                      confidence, json.dumps(agent_opinions) if agent_opinions else None,
                      json.dumps(debate_transcript) if debate_transcript else None,
                      json.dumps(physics_gate) if physics_gate else None))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Audit log failed: {e}")

    def generate_simple_embedding(self, text: str) -> List[float]:
        """Generate a deterministic pseudo-embedding from text (no model needed).
        Uses character-level hashing for reproducible vectors."""
        import struct

        text_lower = text.lower().strip()
        embedding = []
        for i in range(self._embedding_dim):
            chunk = f"{text_lower}_{i}"
            h = hashlib.md5(chunk.encode()).digest()
            val = struct.unpack('f', h[:4])[0]
            # Normalize to [-1, 1]
            val = (val % 2.0) - 1.0
            embedding.append(round(val, 6))
        return embedding
