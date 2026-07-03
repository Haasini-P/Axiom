"""
AXIOM — Context Re-Ranker
Re-ranks retrieval results using role, location, and conversation context.
"""

from typing import List, Dict, Optional
import logging
from datetime import datetime

logger = logging.getLogger("axiom.reranker")


class ContextReranker:
    """Re-ranks retrieved evidence using contextual signals."""

    # Role-to-document-type relevance weights
    ROLE_WEIGHTS = {
        "Field Technician": {
            "work_order": 1.0, "oem_manual": 0.9, "sop": 0.85,
            "safety_procedure": 0.95, "inspection_report": 0.7,
            "P&ID": 0.6, "regulation": 0.4,
        },
        "Safety Officer": {
            "safety_procedure": 1.0, "regulation": 0.95, "inspection_report": 0.85,
            "sop": 0.8, "work_order": 0.5, "oem_manual": 0.4,
            "P&ID": 0.5,
        },
        "Reliability Engineer": {
            "inspection_report": 1.0, "oem_manual": 0.9, "work_order": 0.85,
            "P&ID": 0.7, "sop": 0.5, "regulation": 0.4,
            "safety_procedure": 0.6,
        },
        "Shift Supervisor": {
            "safety_procedure": 0.9, "sop": 0.9, "work_order": 0.85,
            "oem_manual": 0.7, "regulation": 0.6, "inspection_report": 0.7,
            "P&ID": 0.6,
        },
    }

    def rerank(self, documents: List[Dict], events: List[Dict],
               user_role: str = "Field Technician",
               user_location: Optional[List[float]] = None,
               query_intent: str = "DIAGNOSTIC") -> tuple:
        """
        Re-rank documents and events based on contextual signals.

        Returns:
            Tuple of (reranked_documents, reranked_events)
        """
        # Score documents
        scored_docs = []
        role_weights = self.ROLE_WEIGHTS.get(user_role, {})

        for doc in documents:
            score = doc.get("confidence", 0.5)
            doc_type = doc.get("doc_type", "unknown")

            # Role relevance boost
            role_boost = role_weights.get(doc_type, 0.5)
            score *= (0.5 + 0.5 * role_boost)

            # Intent relevance boost
            score *= self._intent_boost(query_intent, doc_type)

            # Recency boost
            score *= self._recency_boost(doc.get("version", "1.0"))

            # Authority level boost
            authority = doc.get("authority_level", "standard")
            authority_map = {"mandatory": 1.2, "controlled": 1.1, "advisory": 1.05, "standard": 1.0, "reference": 0.95}
            score *= authority_map.get(authority, 1.0)

            scored_docs.append({**doc, "rerank_score": round(score, 4)})

        # Sort documents by rerank score
        scored_docs.sort(key=lambda x: x["rerank_score"], reverse=True)

        # Score events
        scored_events = []
        for evt in events:
            score = 0.5
            severity_map = {"critical": 1.0, "high": 0.85, "medium": 0.6, "low": 0.4, "info": 0.2}
            score *= severity_map.get(evt.get("severity", "info"), 0.3)

            # Event type relevance
            if query_intent == "DIAGNOSTIC":
                type_boost = {"incident": 1.3, "maintenance": 1.1, "inspection": 0.9, "document_update": 0.7}
            elif query_intent in ("SAFETY_COMPLIANCE_CHECK", "COMPLIANCE_CHECK"):
                type_boost = {"incident": 1.3, "inspection": 1.2, "document_update": 1.0, "maintenance": 0.8}
            else:
                type_boost = {"incident": 1.0, "maintenance": 1.0, "inspection": 1.0, "document_update": 1.0}

            score *= type_boost.get(evt.get("event_type", ""), 0.8)
            scored_events.append({**evt, "rerank_score": round(score, 4)})

        scored_events.sort(key=lambda x: x["rerank_score"], reverse=True)

        return scored_docs, scored_events

    def _intent_boost(self, intent: str, doc_type: str) -> float:
        """Boost score based on query intent matching document type."""
        intent_doc_map = {
            "DIAGNOSTIC": {"work_order": 1.3, "inspection_report": 1.2, "oem_manual": 1.1},
            "PROCEDURAL": {"sop": 1.3, "oem_manual": 1.3, "safety_procedure": 1.1},
            "SAFETY_COMPLIANCE_CHECK": {"safety_procedure": 1.4, "regulation": 1.3, "sop": 1.1},
            "COMPLIANCE_CHECK": {"regulation": 1.4, "sop": 1.2, "safety_procedure": 1.1},
            "COMPARATIVE": {"inspection_report": 1.2, "work_order": 1.1},
            "ROOT_CAUSE_ANALYSIS": {"work_order": 1.3, "inspection_report": 1.2},
        }
        return intent_doc_map.get(intent, {}).get(doc_type, 1.0)

    def _recency_boost(self, version: str) -> float:
        """Newer versions get a slight boost."""
        try:
            # Try parsing version as a number
            v = float(version.replace("Rev ", "").strip())
            return 1.0 + min(v * 0.02, 0.1)
        except (ValueError, AttributeError):
            return 1.0
