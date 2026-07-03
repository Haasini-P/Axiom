"""
AXIOM — Hybrid Graph-Vector Retriever
Fuses Neo4j graph traversal results with pgvector similarity search.
"""

from typing import List, Dict, Optional
from backend.retrieval.neo4j_driver import Neo4jDriver
from backend.retrieval.vector_store import VectorStore
from backend.retrieval.intent_classifier import extract_equipment_tags
import logging

logger = logging.getLogger("axiom.retriever")


class HybridRetriever:
    """Combines graph traversal and vector similarity for comprehensive retrieval."""

    def __init__(self, neo4j: Neo4jDriver, vector_store: VectorStore):
        self._neo4j = neo4j
        self._vector_store = vector_store

    def retrieve(self, query: str, equipment_tag: Optional[str] = None,
                 top_k: int = 10) -> Dict:
        """
        Run hybrid retrieval: graph traversal + vector search + keyword search.
        Results are merged and deduplicated.
        """
        results = {
            "equipment_data": {},
            "related_events": [],
            "related_documents": [],
            "telemetry_readings": [],
            "regulations": [],
            "process_parameters": [],
            "failure_modes": [],
            "vector_matches": [],
            "graph_contradictions": [],
        }

        # Extract equipment tags from query if not provided
        tags = [equipment_tag] if equipment_tag else extract_equipment_tags(query)

        # 1. Graph Traversal — equipment topology and relationships
        for tag in tags:
            try:
                # Get equipment details
                eq_data = self._neo4j.get_equipment(tag)
                if eq_data:
                    results["equipment_data"] = eq_data

                    # Get timeline events
                    events = self._neo4j.get_equipment_timeline(tag, limit=20)
                    results["related_events"].extend(events)

                    # Get related documents
                    docs = self._neo4j.get_related_documents(tag)
                    results["related_documents"].extend(docs)

                    # Get process parameters
                    params = self._neo4j.get_equipment_parameters(tag)
                    results["process_parameters"].extend(params)

                    # Get failure modes
                    fms = self._neo4j.get_equipment_failure_modes(tag)
                    results["failure_modes"].extend(fms)

                    # Get regulations
                    regs = self._neo4j.get_applicable_regulations(tag)
                    results["regulations"].extend(regs)
            except Exception as e:
                logger.error(f"Graph retrieval failed for {tag}: {e}")

        # 2. Full-text search in graph for broader results
        if not tags:
            try:
                # Search equipment by query text
                eq_results = self._neo4j.search_equipment_fulltext(query, limit=5)
                if eq_results:
                    results["equipment_data"] = eq_results[0]
                    tag = eq_results[0].get("tag")
                    if tag:
                        events = self._neo4j.get_equipment_timeline(tag)
                        results["related_events"].extend(events)
                        docs = self._neo4j.get_related_documents(tag)
                        results["related_documents"].extend(docs)

                # Search documents by query text
                doc_results = self._neo4j.search_documents_fulltext(query, limit=5)
                for doc in doc_results:
                    if doc not in results["related_documents"]:
                        results["related_documents"].append(doc)
            except Exception as e:
                logger.error(f"Full-text search failed: {e}")

        # 3. Vector Similarity Search
        try:
            query_embedding = self._vector_store.generate_simple_embedding(query)
            vector_results = self._vector_store.similarity_search(
                query_embedding, top_k=top_k
            )
            results["vector_matches"] = vector_results
        except Exception as e:
            logger.error(f"Vector search failed: {e}")

        # 4. Get graph contradictions
        try:
            contradictions = self._neo4j.get_contradictions()
            results["graph_contradictions"] = contradictions
        except Exception as e:
            logger.error(f"Contradiction query failed: {e}")

        # Deduplicate documents by doc_id
        seen_docs = set()
        unique_docs = []
        for doc in results["related_documents"]:
            doc_id = doc.get("doc_id", "")
            if doc_id not in seen_docs:
                seen_docs.add(doc_id)
                unique_docs.append(doc)
        results["related_documents"] = unique_docs

        return results
