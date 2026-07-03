"""
AXIOM — Ingestion Worker
Orchestrates the full document ingestion pipeline:
parse → classify → extract entities → resolve → update graph → embed
"""

import hashlib
import uuid
import os
from typing import Dict, Optional
import logging

from backend.ingestion.pdf_parser import PDFParser
from backend.ingestion.entity_extractor import EntityExtractor
from backend.ingestion.entity_resolver import EntityResolver
from backend.ingestion.graph_updater import GraphUpdater
from backend.ingestion.redline_detector import RedlineDetector

logger = logging.getLogger("axiom.ingestion_worker")


class IngestionWorker:
    """
    Orchestrates the complete document ingestion pipeline.
    Separates parsing, extraction, resolution, and graph update steps.
    """

    def __init__(self, neo4j_driver, vector_store):
        self._neo4j = neo4j_driver
        self._vector_store = vector_store
        self._pdf_parser = PDFParser()
        self._entity_extractor = EntityExtractor()
        self._entity_resolver = EntityResolver()
        self._graph_updater = GraphUpdater(neo4j_driver)
        self._redline_detector = RedlineDetector()

        # Load known tags for entity resolution
        self._load_known_tags()

    def _load_known_tags(self):
        """Load existing equipment tags from Neo4j for entity resolution."""
        try:
            tags = self._neo4j.get_all_equipment()
            self._entity_resolver.load_known_tags(tags)
        except Exception as e:
            logger.warning(f"Could not load known tags: {e}")

    def ingest_file(self, file_bytes: bytes, filename: str,
                    source_system: str = "upload") -> Dict:
        """
        Ingest a file through the complete pipeline.

        Returns:
            Dict with ingestion results including doc_id, status, stats
        """
        doc_id = f"doc_{uuid.uuid4().hex[:8]}"
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        # Log ingestion start
        try:
            self._vector_store.log_ingestion(
                doc_id=doc_id, filename=filename,
                file_hash=file_hash, file_size=len(file_bytes),
                status="processing"
            )
        except Exception as e:
            logger.warning(f"Could not log ingestion: {e}")

        try:
            # Step 1: Parse document
            ext = os.path.splitext(filename)[1].lower()

            if ext == ".pdf":
                parsed = self._pdf_parser.parse_bytes(file_bytes, filename)
            elif ext in (".png", ".jpg", ".jpeg", ".bmp", ".tiff"):
                # Image file — run redline detection
                return self._ingest_image(file_bytes, filename, doc_id, file_hash)
            elif ext in (".txt", ".csv", ".md"):
                parsed = self._pdf_parser.parse_text_file(file_bytes, filename)
            else:
                # Try as text
                parsed = self._pdf_parser.parse_text_file(file_bytes, filename)

            # Step 2: Classify document type
            doc_type = PDFParser.classify_document(
                parsed.get("full_text", ""), filename
            )

            # Step 3: Extract entities
            entities = self._entity_extractor.extract_all(parsed.get("full_text", ""))

            # Step 4: Resolve entity tags
            raw_tags = [t["tag"] for t in entities.get("equipment_tags", [])]
            resolved = self._entity_resolver.resolve_tags_batch(raw_tags)

            # Update entity tags with resolved versions
            for i, res in enumerate(resolved):
                if res.get("resolved_tag"):
                    entities["equipment_tags"][i]["tag"] = res["resolved_tag"]
                    entities["equipment_tags"][i]["resolution"] = res

            # Step 5: Update knowledge graph
            graph_stats = self._graph_updater.process_ingestion_result(
                doc_id=doc_id,
                doc_data=parsed,
                entities=entities,
                doc_type=doc_type,
            )

            # Step 6: Generate and store embeddings
            chunks_stored = 0
            for chunk in parsed.get("chunks", []):
                try:
                    embedding = self._vector_store.generate_simple_embedding(chunk["text"])
                    self._vector_store.store_chunk(
                        doc_id=doc_id,
                        chunk_index=chunk["chunk_index"],
                        chunk_text=chunk["text"],
                        embedding=embedding,
                        metadata={
                            "doc_type": doc_type,
                            "page": chunk.get("page_number", 0),
                            "filename": filename,
                        }
                    )
                    chunks_stored += 1
                except Exception as e:
                    logger.warning(f"Failed to store chunk embedding: {e}")

            # Update ingestion status
            try:
                self._vector_store.update_ingestion_status(
                    doc_id=doc_id, status="completed",
                    entities_found=sum(len(v) for v in entities.values() if isinstance(v, list)),
                    graph_nodes=graph_stats.get("nodes_created", 0),
                )
            except Exception as e:
                logger.warning(f"Could not update ingestion status: {e}")

            result = {
                "doc_id": doc_id,
                "filename": filename,
                "hash": file_hash,
                "doc_type": doc_type,
                "status": "completed",
                "page_count": parsed.get("page_count", 0),
                "chunks_created": len(parsed.get("chunks", [])),
                "chunks_embedded": chunks_stored,
                "entities": {k: len(v) if isinstance(v, list) else 0 for k, v in entities.items()},
                "graph_stats": graph_stats,
                "entity_details": entities,
            }

            logger.info(
                f"✅ Ingestion complete: {filename} → {doc_id} "
                f"({doc_type}, {graph_stats['nodes_created']} nodes, "
                f"{graph_stats['edges_created']} edges)"
            )

            return result

        except Exception as e:
            logger.error(f"Ingestion failed for {filename}: {e}")
            try:
                self._vector_store.update_ingestion_status(
                    doc_id=doc_id, status="failed", error=str(e)
                )
            except Exception:
                pass
            return {
                "doc_id": doc_id,
                "filename": filename,
                "hash": file_hash,
                "doc_type": "unknown",
                "status": "failed",
                "error": str(e),
            }

    def _ingest_image(self, file_bytes: bytes, filename: str,
                      doc_id: str, file_hash: str) -> Dict:
        """Handle image file ingestion — P&ID redline detection."""
        try:
            redline_result = self._redline_detector.detect_redlines_from_bytes(
                file_bytes, filename
            )

            # Create document node for the image
            doc_data = {
                "filename": filename,
                "hash": file_hash,
                "full_text": "",
                "page_count": 1,
                "metadata": {"title": filename},
            }

            doc_type = "P&ID"
            entities = {"equipment_tags": [], "parameters": []}

            graph_stats = self._graph_updater.process_ingestion_result(
                doc_id=doc_id, doc_data=doc_data,
                entities=entities, doc_type=doc_type,
            )

            try:
                self._vector_store.update_ingestion_status(
                    doc_id=doc_id, status="completed",
                    entities_found=redline_result.get("significant_regions", 0),
                    graph_nodes=graph_stats.get("nodes_created", 0),
                )
            except Exception:
                pass

            return {
                "doc_id": doc_id,
                "filename": filename,
                "hash": file_hash,
                "doc_type": "P&ID",
                "status": "completed",
                "redline_analysis": redline_result,
                "graph_stats": graph_stats,
            }

        except Exception as e:
            logger.error(f"Image ingestion failed: {e}")
            return {
                "doc_id": doc_id,
                "filename": filename,
                "hash": file_hash,
                "doc_type": "P&ID",
                "status": "failed",
                "error": str(e),
            }
