"""
AXIOM — Contradiction Detector
Compares evidence pairwise for direct conflicts and flags them.
"""

from typing import List, Dict, Tuple
from backend.models.reasoning import EvidenceBundle
import re
import logging

logger = logging.getLogger("axiom.contradiction_detector")


class ContradictionDetector:
    """
    Detects contradictions in evidence — e.g., two SOPs giving different
    torque values, or an OEM bulletin superseding a manual's limits.
    """

    def detect(self, evidence: EvidenceBundle,
               graph_contradictions: List[Dict] = None) -> List[Dict]:
        """
        Detect contradictions in the evidence bundle.

        Returns:
            List of contradiction dicts with details.
        """
        contradictions = []

        # 1. Check graph-level contradictions (SUPERSEDES relationships)
        if graph_contradictions:
            for gc in graph_contradictions:
                contradictions.append({
                    "type": "document_supersession",
                    "severity": "high",
                    "description": (
                        f"Document '{gc.get('newer_title', '')}' supersedes "
                        f"'{gc.get('older_title', '')}' on field '{gc.get('field', '')}': "
                        f"old value = {gc.get('old_value', '')} → new value = {gc.get('new_value', '')}"
                    ),
                    "field": gc.get("field", ""),
                    "old_value": gc.get("old_value", ""),
                    "new_value": gc.get("new_value", ""),
                    "newer_doc": gc.get("newer_doc_id", ""),
                    "older_doc": gc.get("older_doc_id", ""),
                    "resolution": f"Use the newer value from '{gc.get('newer_title', '')}'",
                })

        # 2. Check for parameter limit contradictions across documents
        param_limits = self._extract_parameter_limits(evidence)
        for param_name, limits in param_limits.items():
            if len(limits) >= 2:
                # Check if values differ significantly
                values = [l["value"] for l in limits]
                if max(values) - min(values) > 0.01 * max(values):
                    limit_strs = []
                    for l in limits:
                        limit_strs.append(
                            "{} {} (from {})".format(l["value"], l["unit"], l["source"])
                        )
                    contradictions.append({
                        "type": "parameter_mismatch",
                        "severity": "high" if "pressure" in param_name or "temperature" in param_name else "medium",
                        "description": (
                            f"Conflicting {param_name} values found: "
                            + ", ".join(limit_strs)
                        ),
                        "field": param_name,
                        "values": limits,
                        "resolution": "Use the most conservative (safest) value until discrepancy is resolved",
                    })

        # 3. Check for SOP vs. OEM contradictions
        sop_docs = [d for d in evidence.related_documents if d.get("doc_type") in ("sop", "safety_procedure")]
        oem_docs = [d for d in evidence.related_documents if d.get("doc_type") == "oem_manual"]

        for sop in sop_docs:
            for oem in oem_docs:
                conflict = self._check_doc_pair_conflict(sop, oem)
                if conflict:
                    contradictions.append(conflict)

        # 4. Check for event-based contradictions (conflicting root causes)
        root_causes = {}
        for event in evidence.related_events:
            rc = event.get("root_cause")
            eq = event.get("linked_equipment", "")
            if rc and eq:
                if eq not in root_causes:
                    root_causes[eq] = []
                root_causes[eq].append({
                    "event_id": event.get("event_id", ""),
                    "root_cause": rc,
                    "description": event.get("description", ""),
                })

        for eq_tag, causes in root_causes.items():
            if len(causes) >= 2:
                unique_causes = set(c["root_cause"] for c in causes)
                if len(unique_causes) > 1:
                    contradictions.append({
                        "type": "root_cause_conflict",
                        "severity": "medium",
                        "description": (
                            f"Equipment {eq_tag} has multiple attributed root causes: "
                            f"{'; '.join(unique_causes)}"
                        ),
                        "field": "root_cause",
                        "causes": causes,
                        "resolution": "Conduct comprehensive RCA to determine primary root cause",
                    })

        logger.info(f"Contradiction detection complete: {len(contradictions)} found")
        return contradictions

    def _extract_parameter_limits(self, evidence: EvidenceBundle) -> Dict[str, List]:
        """Extract parameter limit values from documents and process parameters."""
        limits = {}

        # From process parameters in graph
        for param in evidence.process_parameters:
            name = param.get("name", "")
            for field in ("alarm_high", "normal_max"):
                val = param.get(field)
                if val is not None:
                    if name not in limits:
                        limits[name] = []
                    limits[name].append({
                        "value": val,
                        "unit": param.get("unit", ""),
                        "source": "process_parameter_graph",
                        "field": field,
                    })

        # From document summaries (regex extraction)
        for doc in evidence.related_documents:
            summary = doc.get("content_summary", "")
            title = doc.get("title", "")

            # Extract pressure values
            pressure_matches = re.findall(r'(\d+\.?\d*)\s*(bar|psi|kPa)', summary, re.IGNORECASE)
            for val, unit in pressure_matches:
                key = "operating_pressure"
                if key not in limits:
                    limits[key] = []
                limits[key].append({
                    "value": float(val),
                    "unit": unit,
                    "source": title,
                })

        return limits

    def _check_doc_pair_conflict(self, doc_a: Dict, doc_b: Dict) -> Dict:
        """Check if two documents have conflicting information."""
        summary_a = doc_a.get("content_summary", "").lower()
        summary_b = doc_b.get("content_summary", "").lower()

        # Check for "revised" or "updated" language that might indicate supersession
        if ("revised" in summary_b or "reduced" in summary_b) and doc_b.get("doc_type") == "oem_manual":
            return {
                "type": "potential_supersession",
                "severity": "high",
                "description": (
                    f"OEM document '{doc_b.get('title', '')}' may supersede "
                    f"'{doc_a.get('title', '')}' — contains revised specifications"
                ),
                "doc_a": doc_a.get("doc_id", ""),
                "doc_b": doc_b.get("doc_id", ""),
                "resolution": "Verify which document is authoritative and update SOPs accordingly",
            }

        return None
