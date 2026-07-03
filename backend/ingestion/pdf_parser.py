"""
AXIOM — PDF Parser
Extracts text and metadata from PDF documents using PyMuPDF.
"""

import fitz  # PyMuPDF
import hashlib
import os
from typing import List, Dict, Tuple
import logging

logger = logging.getLogger("axiom.pdf_parser")


class PDFParser:
    """Parses PDF files into structured text chunks with metadata."""

    CHUNK_SIZE = 500  # characters per chunk
    CHUNK_OVERLAP = 50  # overlap between chunks

    def parse(self, file_path: str) -> Dict:
        """
        Parse a PDF file into structured chunks.

        Returns:
            Dict with keys: filename, hash, page_count, chunks, tables, metadata
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found: {file_path}")

        # Compute file hash
        with open(file_path, "rb") as f:
            file_bytes = f.read()
            file_hash = hashlib.sha256(file_bytes).hexdigest()

        doc = fitz.open(file_path)
        filename = os.path.basename(file_path)

        result = {
            "filename": filename,
            "hash": file_hash,
            "file_size": len(file_bytes),
            "page_count": len(doc),
            "chunks": [],
            "full_text": "",
            "metadata": {
                "title": doc.metadata.get("title", filename),
                "author": doc.metadata.get("author", ""),
                "creation_date": doc.metadata.get("creationDate", ""),
            }
        }

        # Extract text page by page
        all_text = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            if text.strip():
                all_text.append(text)

                # Create page-level chunks
                page_chunks = self._chunk_text(text, page_num + 1)
                result["chunks"].extend(page_chunks)

        result["full_text"] = "\n\n".join(all_text)
        doc.close()

        logger.info(f"Parsed PDF: {filename}, {len(doc)} pages, {len(result['chunks'])} chunks")
        return result

    def parse_bytes(self, file_bytes: bytes, filename: str) -> Dict:
        """Parse PDF from bytes (for upload handling)."""
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        doc = fitz.open(stream=file_bytes, filetype="pdf")

        result = {
            "filename": filename,
            "hash": file_hash,
            "file_size": len(file_bytes),
            "page_count": len(doc),
            "chunks": [],
            "full_text": "",
            "metadata": {
                "title": doc.metadata.get("title", filename),
                "author": doc.metadata.get("author", ""),
                "creation_date": doc.metadata.get("creationDate", ""),
            }
        }

        all_text = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            if text.strip():
                all_text.append(text)
                page_chunks = self._chunk_text(text, page_num + 1)
                result["chunks"].extend(page_chunks)

        result["full_text"] = "\n\n".join(all_text)
        doc.close()

        return result

    def parse_text_file(self, file_bytes: bytes, filename: str) -> Dict:
        """Parse a plain text file."""
        text = file_bytes.decode("utf-8", errors="replace")
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        chunks = self._chunk_text(text, page_number=1)

        return {
            "filename": filename,
            "hash": file_hash,
            "file_size": len(file_bytes),
            "page_count": 1,
            "chunks": chunks,
            "full_text": text,
            "metadata": {"title": filename, "author": "", "creation_date": ""},
        }

    def _chunk_text(self, text: str, page_number: int) -> List[Dict]:
        """Split text into overlapping chunks."""
        chunks = []
        text = text.strip()
        if not text:
            return chunks

        # Split by paragraphs first, then by size
        paragraphs = text.split("\n\n")
        current_chunk = ""
        chunk_index = len(chunks)

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            if len(current_chunk) + len(para) <= self.CHUNK_SIZE:
                current_chunk += ("\n\n" if current_chunk else "") + para
            else:
                if current_chunk:
                    chunks.append({
                        "chunk_index": chunk_index,
                        "text": current_chunk,
                        "page_number": page_number,
                        "char_count": len(current_chunk),
                    })
                    chunk_index += 1
                current_chunk = para

        # Don't forget the last chunk
        if current_chunk:
            chunks.append({
                "chunk_index": chunk_index,
                "text": current_chunk,
                "page_number": page_number,
                "char_count": len(current_chunk),
            })

        return chunks

    @staticmethod
    def classify_document(text: str, filename: str) -> str:
        """Classify document type based on content and filename."""
        text_lower = text.lower()
        filename_lower = filename.lower()

        # Check filename patterns first
        if "p&id" in filename_lower or "pid" in filename_lower or "piping" in filename_lower:
            return "P&ID"
        if "sop" in filename_lower or "procedure" in filename_lower:
            return "sop"
        if "safety" in filename_lower:
            return "safety_procedure"
        if "work_order" in filename_lower or "wo_" in filename_lower or "wo-" in filename_lower:
            return "work_order"
        if "inspection" in filename_lower:
            return "inspection_report"
        if "oem" in filename_lower or "manual" in filename_lower or "bulletin" in filename_lower:
            return "oem_manual"
        if "oisd" in filename_lower or "regulation" in filename_lower or "standard" in filename_lower:
            return "regulation"

        # Check content patterns
        if "work order" in text_lower or "corrective action" in text_lower:
            return "work_order"
        if "safety" in text_lower and "procedure" in text_lower:
            return "safety_procedure"
        if "inspection" in text_lower and "report" in text_lower:
            return "inspection_report"
        if "operating manual" in text_lower or "maintenance manual" in text_lower:
            return "oem_manual"
        if "piping and instrumentation" in text_lower:
            return "P&ID"

        return "unknown"
