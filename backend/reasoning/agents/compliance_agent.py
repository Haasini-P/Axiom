"""
AXIOM — Compliance Agent
Evaluates regulatory requirements: OISD, OSHA, Indian Factory Act, permits.
Priority: 2
"""

from typing import Dict, List
from backend.reasoning.agents.base_agent import BaseAgent
from backend.models.reasoning import EvidenceBundle


class ComplianceAgent(BaseAgent):
    """
    Compliance domain agent. Evaluates evidence for:
    - Regulation applicability (OISD, OSHA, IS standards)
    - Permit validity and requirements
    - Audit compliance status
    - SOP currency and approval status
    """

    def __init__(self):
        super().__init__(name="compliance_agent", role="Compliance", priority=2)

    def evaluate(self, evidence: EvidenceBundle) -> Dict:
        if not self._check_evidence_sufficiency(evidence):
            return self._build_base_response(
                "INSUFFICIENT_DATA", 0.3,
                "Insufficient regulatory data to verify compliance.",
                risks=["Cannot confirm regulatory compliance without applicable standards and permits"]
            )

        risks = []
        mitigations = []
        evidence_used = []
        confidence = 0.70
        recommendation = "APPROVE"

        # Check applicable regulations
        for reg in evidence.regulations:
            std_id = reg.get("standard_id", "")
            clause = reg.get("clause", "")
            compliance_status = reg.get("compliance_status", "unknown")
            evidence_used.append(f"Regulation: {std_id}")

            if compliance_status == "expired" or compliance_status == "non-compliant":
                recommendation = "REJECT"
                confidence = 0.90
                risks.append(f"Non-compliant with {std_id}: {clause}")
                mitigations.append(f"Achieve compliance with {std_id} before proceeding")

            elif compliance_status == "unknown":
                if recommendation != "REJECT":
                    recommendation = "CAUTION"
                risks.append(f"Compliance status unknown for {std_id}")
                mitigations.append(f"Verify compliance with {std_id} before proceeding")

        # Check for safety-related regulations in documents
        for doc in evidence.related_documents:
            if doc.get("doc_type") == "regulation":
                evidence_used.append(f"Regulatory doc: {doc.get('title', '')}")
                summary = doc.get("content_summary", "").lower()

                # Check for specific regulatory requirements
                if "hot work" in summary and "permit" in summary:
                    query_lower = evidence.query.lower()
                    if any(kw in query_lower for kw in ["hot work", "weld", "maintenance", "isolat"]):
                        risks.append("Regulatory requirement: Hot work permit with gas-free certification required")
                        if recommendation == "APPROVE":
                            recommendation = "CAUTION"
                            confidence = max(confidence, 0.75)

                if "confined space" in summary:
                    if "confined" in evidence.query.lower():
                        risks.append("Confined space entry regulations apply — full permit system required")
                        recommendation = "CAUTION"

            # Check for superseded documents (contradictions)
            if doc.get("doc_type") in ("sop", "safety_procedure"):
                authority = doc.get("authority_level", "")
                if authority == "mandatory":
                    evidence_used.append(f"Mandatory SOP: {doc.get('title', '')}")

        # Check for permit references in the query
        query_lower = evidence.query.lower()
        if "permit" in query_lower:
            if not any("permit" in str(r.get("clause", "")).lower() for r in evidence.regulations):
                risks.append("Permit status could not be verified from available evidence")
                if recommendation == "APPROVE":
                    recommendation = "CAUTION"

        reason = self._build_reason(recommendation, risks, evidence_used)

        return self._build_base_response(
            recommendation=recommendation,
            confidence=confidence,
            reason=reason,
            evidence_used=evidence_used,
            risks=risks,
            mitigations=mitigations,
        )

    def respond_to_debate(self, evidence: EvidenceBundle,
                          other_opinions: Dict[str, Dict],
                          turn: int) -> Dict:
        my_eval = self.evaluate(evidence)

        # Compliance supports safety — if safety rejects, compliance escalates
        safety_op = other_opinions.get("safety_agent", {})
        if safety_op.get("recommendation") == "REJECT":
            if my_eval["recommendation"] != "REJECT":
                my_eval["recommendation"] = "REJECT"
                my_eval["reason"] += (
                    f" [Turn {turn}] Aligning with Safety Agent — "
                    f"safety violations are also compliance violations."
                )
                my_eval["confidence"] = max(my_eval["confidence"], 0.85)

        # If production pushes APPROVE but compliance has concerns, hold firm
        prod_op = other_opinions.get("production_agent", {})
        if prod_op.get("recommendation") == "APPROVE" and my_eval["recommendation"] in ("CAUTION", "REJECT"):
            my_eval["reason"] += (
                f" [Turn {turn}] Production pressure noted but compliance requirements "
                f"cannot be waived for operational convenience."
            )

        return my_eval

    def _build_reason(self, recommendation: str, risks: List[str],
                      evidence: List[str]) -> str:
        if recommendation == "REJECT":
            return f"COMPLIANCE BLOCK: {'; '.join(risks[:3])}"
        elif recommendation == "CAUTION":
            return f"Compliance concerns: {'; '.join(risks[:2])}. Verification required."
        else:
            base = "No compliance violations detected."
            if evidence:
                base += f" Checked: {', '.join(evidence[:3])}."
            return base
