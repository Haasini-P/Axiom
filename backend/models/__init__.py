"""
AXIOM Pydantic Models — Document schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class DocumentType(str, Enum):
    PID = "P&ID"
    WORK_ORDER = "work_order"
    SOP = "sop"
    INSPECTION_REPORT = "inspection_report"
    OEM_MANUAL = "oem_manual"
    SAFETY_PROCEDURE = "safety_procedure"
    REGULATION = "regulation"
    EMAIL = "email"
    UNKNOWN = "unknown"


class IngestResponse(BaseModel):
    document_id: str = Field(..., description="Unique document identifier")
    status: str = Field(default="processing", description="Processing status")
    hash: str = Field(..., description="SHA-256 file hash")
    filename: str = Field(..., description="Original filename")
    doc_type: str = Field(default="unknown", description="Classified document type")
    estimated_processing_time_sec: int = Field(default=10)
    entities_found: int = Field(default=0)
    graph_nodes_created: int = Field(default=0)


class DocumentNode(BaseModel):
    doc_id: str
    title: str = ""
    filename: str = ""
    hash: str = ""
    doc_type: str = "unknown"
    source_system: str = "upload"
    ingested_date: datetime = Field(default_factory=datetime.utcnow)
    version: str = "1.0"
    authority_level: str = "standard"
    content_summary: str = ""
    page_count: int = 0


class ParsedChunk(BaseModel):
    chunk_index: int
    text: str
    page_number: int = 0
    metadata: dict = Field(default_factory=dict)


class IngestionResult(BaseModel):
    doc_id: str
    filename: str
    doc_type: str
    chunks: List[ParsedChunk] = []
    entities: List[dict] = []
    graph_updates: int = 0
    contradictions: List[dict] = []
    status: str = "completed"
    error: Optional[str] = None
