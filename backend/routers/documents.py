"""
AXIOM — Document Ingestion Router
POST /api/v1/documents/ingest
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from backend.models.document import IngestResponse
from typing import Optional
import logging

logger = logging.getLogger("axiom.router.documents")
router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])


@router.post("/ingest", response_model=IngestResponse)
async def ingest_document(
    file: UploadFile = File(...),
    source_system: Optional[str] = Form(default="upload"),
):
    """
    Ingest a document into AXIOM.
    Triggers the full pipeline: parse → classify → extract → resolve → graph update → embed.
    """
    from backend.main import get_ingestion_worker

    try:
        file_bytes = await file.read()
        filename = file.filename or "unknown"

        worker = get_ingestion_worker()
        if worker is None:
            raise HTTPException(status_code=503, detail="Ingestion worker not initialized")

        result = worker.ingest_file(file_bytes, filename, source_system)

        return IngestResponse(
            document_id=result["doc_id"],
            status=result["status"],
            hash=result["hash"],
            filename=result["filename"],
            doc_type=result.get("doc_type", "unknown"),
            estimated_processing_time_sec=max(1, result.get("page_count", 1) * 2),
            entities_found=sum(result.get("entities", {}).values()) if isinstance(result.get("entities"), dict) else 0,
            graph_nodes_created=result.get("graph_stats", {}).get("nodes_created", 0),
        )

    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


@router.get("/status/{doc_id}")
async def get_ingestion_status(doc_id: str):
    """Get the processing status of a document."""
    from backend.main import get_vector_store

    vs = get_vector_store()
    if vs is None:
        raise HTTPException(status_code=503, detail="Vector store not initialized")

    status = vs.get_ingestion_status(doc_id)
    if not status:
        raise HTTPException(status_code=404, detail="Document not found")
    return status
