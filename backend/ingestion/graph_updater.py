"""
AXIOM — Graph Updater
Incremental graph write operations: MERGE equipment/document nodes,
create Event nodes on Dynamic Equipment Timelines.
"""

from typing import List, Dict, Optional
from datetime import datetime
import uuid
import logging

logger = logging.getLogger("axiom.graph_updater")


class GraphUpdater:
    """Manages incremental updates to the AXIOM Knowledge Graph."""

    def __init__(self, neo4j_driver):
        self._neo4j = neo4j_driver

    def process_ingestion_result(self, doc_id: str, doc_data: Dict,
                                  entities: Dict, doc_type: str) -> Dict:
        """
        Process extraction results and update the knowledge graph.

        Returns:
            Dict with counts of created/updated nodes and edges.
        """
        stats = {
            "nodes_created": 0,
            "edges_created": 0,
            "events_created": 0,
            "tags_resolved": 0,
        }

        # 1. Create/update Document node
        doc_node = {
            "doc_id": doc_id,
            "title": doc_data.get("metadata", {}).get("title", doc_data.get("filename", "")),
            "filename": doc_data.get("filename", ""),
            "hash": doc_data.get("hash", ""),
            "doc_type": doc_type,
            "source_system": "upload",
            "version": "1.0",
            "authority_level": "standard",
            "content_summary": self._generate_summary(doc_data.get("full_text", "")),
            "page_count": doc_data.get("page_count", 0),
        }
        self._neo4j.create_document(doc_node)
        stats["nodes_created"] += 1

        # 2. Link extracted equipment tags to document
        for tag_entity in entities.get("equipment_tags", []):
            tag = tag_entity["tag"]

            # Try to find existing equipment node
            existing = self._neo4j.get_equipment(tag)
            if existing:
                # Link document to equipment
                self._neo4j.link_document_to_equipment(
                    doc_id=doc_id,
                    tag=tag,
                    confidence=0.85,
                    snippet=tag_entity.get("context", ""),
                )
                stats["edges_created"] += 1
                stats["tags_resolved"] += 1

                # Create a document_update event on the equipment timeline
                event_data = {
                    "event_id": f"evt_ingest_{doc_id}_{tag}_{uuid.uuid4().hex[:6]}",
                    "event_type": "document_update",
                    "timestamp": datetime.utcnow().isoformat(),
                    "severity": "info",
                    "description": f"New document ingested: {doc_data.get('filename', '')}",
                    "linked_equipment": tag,
                    "linked_document": doc_id,
                    "performed_by": "AXIOM Ingestion",
                }
                self._neo4j.create_event(event_data)
                stats["events_created"] += 1

        # 3. Process extracted parameters — link to equipment if relevant
        for param in entities.get("parameters", []):
            if param.get("is_limit"):
                # Check for contradictions with existing parameters
                for tag_entity in entities.get("equipment_tags", []):
                    tag = tag_entity["tag"]
                    existing_params = self._neo4j.get_equipment_parameters(tag)
                    for ep in existing_params:
                        if ep.get("unit", "").lower() == param.get("unit", "").lower():
                            existing_max = ep.get("alarm_high") or ep.get("normal_max")
                            if existing_max and abs(existing_max - param["value"]) > 0.01:
                                logger.warning(
                                    f"Potential contradiction: {tag} {param['type']} "
                                    f"existing={existing_max} vs new={param['value']} {param['unit']}"
                                )

        # 4. Process failure modes
        for fm in entities.get("failure_modes", []):
            logger.info(f"Failure mode detected: {fm['code']} - {fm['description']}")

        # 5. Process regulations
        for reg in entities.get("regulations", []):
            logger.info(f"Regulation referenced: {reg['standard_id']}")

        return stats

    def add_event_to_timeline(self, equipment_tag: str, event_type: str,
                               description: str, severity: str = "info",
                               performed_by: str = None,
                               linked_document: str = None) -> str:
        """Add a new event to an equipment's Dynamic Timeline."""
        event_id = f"evt_{uuid.uuid4().hex[:8]}"
        event_data = {
            "event_id": event_id,
            "event_type": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "severity": severity,
            "description": description,
            "linked_equipment": equipment_tag,
            "performed_by": performed_by or "System",
            "linked_document": linked_document,
        }
        self._neo4j.create_event(event_data)
        return event_id

    def _generate_summary(self, text: str, max_length: int = 300) -> str:
        """Generate a simple text summary (first N chars of meaningful text)."""
        if not text:
            return ""
        # Clean up whitespace
        clean = " ".join(text.split())
        if len(clean) <= max_length:
            return clean
        # Cut at last word boundary
        truncated = clean[:max_length]
        last_space = truncated.rfind(" ")
        if last_space > 0:
            truncated = truncated[:last_space]
        return truncated + "..."
