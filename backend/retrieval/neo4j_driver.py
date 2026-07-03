"""
AXIOM — Neo4j Driver & Graph Queries
Handles all graph traversals for equipment topology, timelines, and document retrieval.
"""

from neo4j import GraphDatabase, AsyncGraphDatabase
from typing import List, Dict, Optional
import logging

logger = logging.getLogger("axiom.neo4j")


class Neo4jDriver:
    """Synchronous Neo4j driver for AXIOM knowledge graph queries."""

    def __init__(self, uri: str, user: str, password: str):
        self._driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self._driver.close()

    def verify_connectivity(self) -> bool:
        try:
            self._driver.verify_connectivity()
            return True
        except Exception as e:
            logger.error(f"Neo4j connectivity failed: {e}")
            return False

    def get_equipment(self, tag: str) -> Optional[Dict]:
        """Get full equipment node with all properties."""
        with self._driver.session() as session:
            result = session.run("""
                MATCH (e:Equipment {tag: $tag})
                RETURN e {.*} AS equipment
            """, tag=tag)
            record = result.single()
            return dict(record["equipment"]) if record else None

    def get_equipment_topology(self, tag: str, depth: int = 2) -> Dict:
        """Get equipment and its connected topology up to N hops."""
        with self._driver.session() as session:
            result = session.run("""
                MATCH (e:Equipment {tag: $tag})
                OPTIONAL MATCH (e)-[r]-(connected)
                RETURN e {.*} AS equipment,
                       collect(DISTINCT {
                           node: connected {.*},
                           labels: labels(connected),
                           rel_type: type(r),
                           rel_props: properties(r)
                       }) AS connections
            """, tag=tag)
            record = result.single()
            if not record:
                return {"equipment": None, "connections": []}
            return {
                "equipment": dict(record["equipment"]),
                "connections": [dict(c) for c in record["connections"]]
            }

    def get_equipment_timeline(self, tag: str, limit: int = 50) -> List[Dict]:
        """Get the Dynamic Equipment Timeline for an asset."""
        with self._driver.session() as session:
            result = session.run("""
                MATCH (e:Equipment {tag: $tag})-[:HAS_EVENT]->(ev:Event)
                OPTIONAL MATCH (ev)-[:DOCUMENTED_IN]->(d:Document)
                RETURN ev {.*,
                    document_title: d.title,
                    document_id: d.doc_id
                } AS event
                ORDER BY ev.timestamp DESC
                LIMIT $limit
            """, tag=tag, limit=limit)
            return [dict(record["event"]) for record in result]

    def get_related_documents(self, tag: str) -> List[Dict]:
        """Get all documents related to an equipment tag."""
        with self._driver.session() as session:
            result = session.run("""
                MATCH (e:Equipment {tag: $tag})-[r:MENTIONED_IN]->(d:Document)
                RETURN d {.*, confidence: r.confidence, snippet: r.snippet} AS doc
                ORDER BY r.confidence DESC
            """, tag=tag)
            return [dict(record["doc"]) for record in result]

    def get_equipment_parameters(self, tag: str) -> List[Dict]:
        """Get process parameters for an equipment tag."""
        with self._driver.session() as session:
            result = session.run("""
                MATCH (e:Equipment {tag: $tag})-[:HAS_PARAMETER]->(p:ProcessParameter)
                RETURN p {.*} AS param
            """, tag=tag)
            return [dict(record["param"]) for record in result]

    def get_equipment_failure_modes(self, tag: str) -> List[Dict]:
        """Get failure modes associated with equipment events."""
        with self._driver.session() as session:
            result = session.run("""
                MATCH (e:Equipment {tag: $tag})-[:HAS_EVENT]->(ev:Event)-[:FAILURE_MODE]->(fm:FailureMode)
                RETURN fm {.*, event_id: ev.event_id, event_description: ev.description} AS failure_mode
            """, tag=tag)
            return [dict(record["failure_mode"]) for record in result]

    def get_applicable_regulations(self, tag: str) -> List[Dict]:
        """Get regulations governing an equipment tag."""
        with self._driver.session() as session:
            result = session.run("""
                MATCH (e:Equipment {tag: $tag})-[r:GOVERNED_BY]->(reg:Regulation)
                RETURN reg {.*, compliance_status: r.compliance_status, last_audit: r.last_audit} AS regulation
            """, tag=tag)
            return [dict(record["regulation"]) for record in result]

    def get_contradictions(self) -> List[Dict]:
        """Find all SUPERSEDES relationships that indicate contradictions."""
        with self._driver.session() as session:
            result = session.run("""
                MATCH (newer:Document)-[s:SUPERSEDES]->(older:Document)
                RETURN {
                    newer_doc_id: newer.doc_id,
                    newer_title: newer.title,
                    older_doc_id: older.doc_id,
                    older_title: older.title,
                    field: s.field,
                    old_value: s.old_value,
                    new_value: s.new_value,
                    reason: s.reason,
                    effective_date: s.effective_date
                } AS contradiction
            """)
            return [dict(record["contradiction"]) for record in result]

    def search_equipment_fulltext(self, query: str, limit: int = 10) -> List[Dict]:
        """Full-text search across equipment nodes."""
        with self._driver.session() as session:
            try:
                result = session.run("""
                    CALL db.index.fulltext.queryNodes('equipment_fulltext', $query)
                    YIELD node, score
                    RETURN node {.*, search_score: score} AS equipment
                    LIMIT $limit
                """, query=query, limit=limit)
                return [dict(record["equipment"]) for record in result]
            except Exception:
                # Fallback to CONTAINS if full-text index not ready
                result = session.run("""
                    MATCH (e:Equipment)
                    WHERE e.tag CONTAINS $query OR e.name CONTAINS $query OR e.description CONTAINS $query
                    RETURN e {.*, search_score: 1.0} AS equipment
                    LIMIT $limit
                """, query=query, limit=limit)
                return [dict(record["equipment"]) for record in result]

    def search_documents_fulltext(self, query: str, limit: int = 10) -> List[Dict]:
        """Full-text search across document nodes."""
        with self._driver.session() as session:
            try:
                result = session.run("""
                    CALL db.index.fulltext.queryNodes('document_fulltext', $query)
                    YIELD node, score
                    RETURN node {.*, search_score: score} AS doc
                    LIMIT $limit
                """, query=query, limit=limit)
                return [dict(record["doc"]) for record in result]
            except Exception:
                result = session.run("""
                    MATCH (d:Document)
                    WHERE d.title CONTAINS $query OR d.content_summary CONTAINS $query
                    RETURN d {.*, search_score: 1.0} AS doc
                    LIMIT $limit
                """, query=query, limit=limit)
                return [dict(record["doc"]) for record in result]

    def create_equipment(self, data: Dict) -> Dict:
        """Create or merge an equipment node."""
        with self._driver.session() as session:
            result = session.run("""
                MERGE (e:Equipment {tag: $tag})
                SET e += $props
                SET e.last_reviewed = datetime()
                RETURN e {.*} AS equipment
            """, tag=data["tag"], props=data)
            record = result.single()
            return dict(record["equipment"]) if record else {}

    def create_document(self, data: Dict) -> Dict:
        """Create or merge a document node."""
        with self._driver.session() as session:
            result = session.run("""
                MERGE (d:Document {doc_id: $doc_id})
                SET d += $props
                SET d.ingested_date = datetime()
                RETURN d {.*} AS document
            """, doc_id=data["doc_id"], props=data)
            record = result.single()
            return dict(record["document"]) if record else {}

    def create_event(self, data: Dict) -> str:
        """Create a new event and link it to equipment."""
        with self._driver.session() as session:
            session.run("""
                CREATE (ev:Event $props)
            """, props=data)

            if data.get("linked_equipment"):
                session.run("""
                    MATCH (ev:Event {event_id: $event_id}), (e:Equipment {tag: $tag})
                    CREATE (e)-[:HAS_EVENT]->(ev)
                """, event_id=data["event_id"], tag=data["linked_equipment"])

            return data["event_id"]

    def link_document_to_equipment(self, doc_id: str, tag: str, confidence: float = 0.8, snippet: str = ""):
        """Create MENTIONED_IN relationship."""
        with self._driver.session() as session:
            session.run("""
                MATCH (e:Equipment {tag: $tag}), (d:Document {doc_id: $doc_id})
                MERGE (e)-[r:MENTIONED_IN]->(d)
                SET r.confidence = $confidence, r.snippet = $snippet
            """, tag=tag, doc_id=doc_id, confidence=confidence, snippet=snippet)

    def get_all_equipment(self) -> List[Dict]:
        """Get all equipment nodes."""
        with self._driver.session() as session:
            result = session.run("""
                MATCH (e:Equipment)
                RETURN e {.*} AS equipment
                ORDER BY e.tag
            """)
            return [dict(record["equipment"]) for record in result]

    def get_graph_stats(self) -> Dict:
        """Get knowledge graph statistics."""
        with self._driver.session() as session:
            stats = {}
            for label in ["Equipment", "Document", "Event", "Person", "Regulation", "ProcessParameter", "FailureMode"]:
                result = session.run(f"MATCH (n:{label}) RETURN count(n) AS count")
                record = result.single()
                stats[label.lower()] = record["count"] if record else 0

            result = session.run("MATCH ()-[r]->() RETURN count(r) AS count")
            record = result.single()
            stats["relationships"] = record["count"] if record else 0

            return stats
