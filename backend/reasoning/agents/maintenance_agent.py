"""
AXIOM — Maintenance Agent
Focuses on parts, work orders, OEM specs, and maintenance history.
Priority: 4
"""

from typing import Dict, List
from backend.reasoning.agents.base_agent import BaseAgent
from backend.models.reasoning import EvidenceBundle


class MaintenanceAgent(BaseAgent):
    """
    Maintenance domain agent. Evaluates evidence for:
    - Part availability and specifications
    - Work order history and patterns
    - OEM maintenance guidelines and intervals
    - Torque specs, tool lists, procedures
    - Historical failure recurrence
    """

    def __init__(self):
        super().__init__(name="maintenance_agent", role="Maintenance", priority=4)

    def evaluate(self, evidence: EvidenceBundle) -> Dict:
        if not self._check_evidence_sufficiency(evidence):
            return self._build_base_response(
                "INSUFFICIENT_DATA", 0.3,
                "No maintenance history or OEM data found for this equipment.",
                risks=["Cannot assess maintenance readiness without historical data"]
            )

        risks = []
        mitigations = []
        evidence_used = []
        confidence = 0.75
        recommendation = "APPROVE"

        # Analyze work order history for recurring failures
        wo_count = 0
        recent_failures = []
        for event in evidence.related_events:
            etype = event.get("event_type", "")
            if etype in ("maintenance", "incident"):
                wo_count += 1
                desc = event.get("description", "")
                evidence_used.append(f"WO/Event: {desc[:80]}")

                if event.get("severity") in ("high", "critical"):
                    recent_failures.append(event)

        if len(recent_failures) >= 2:
            recommendation = "CAUTION"
            confidence = 0.85
            risks.append(f"Recurring failure pattern: {len(recent_failures)} high-severity events detected")
            mitigations.append("Investigate root cause before routine maintenance — may need engineering review")

        # Check OEM documents for specifications
        for doc in evidence.related_documents:
            dtype = doc.get("doc_type", "")
            if dtype == "oem_manual":
                evidence_used.append(f"OEM: {doc.get('title', '')}")
                summary = doc.get("content_summary", "").lower()

                # Check for specific maintenance intervals
                if "bearing replacement" in summary:
                    risks.append("OEM specifies bearing replacement interval — verify compliance")

                # Check for revised limits
                if "revised" in summary or "reduced" in summary:
                    recommendation = "CAUTION"
                    risks.append("OEM has issued revised operating limits — verify current parameters comply")
                    mitigations.append("Cross-check current operating parameters against latest OEM bulletin")

        # Evaluate part and tool readiness
        query_lower = evidence.query.lower()
        if "maintenance" in query_lower or "repair" in query_lower or "replace" in query_lower:
            if wo_count > 0:
                confidence = min(confidence + 0.1, 0.95)
                evidence_used.append(f"Found {wo_count} historical maintenance records")
            else:
                risks.append("No prior maintenance records found — first-time maintenance may need extra preparation")

        reason = self._build_reason(recommendation, risks, evidence_used, wo_count)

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

        # Defer to safety if safety says REJECT
        safety_op = other_opinions.get("safety_agent", {})
        if safety_op.get("recommendation") == "REJECT":
            my_eval["reason"] += f" [Turn {turn}] Deferring to Safety Agent's REJECT recommendation."
            if my_eval["recommendation"] == "APPROVE":
                my_eval["recommendation"] = "CAUTION"

        # If reliability raises concerns, factor them in
        reliability_op = other_opinions.get("reliability_agent", {})
        if reliability_op.get("recommendation") in ("REJECT", "CAUTION"):
            rel_risks = reliability_op.get("risks", [])
            if rel_risks:
                my_eval["risks"].extend(rel_risks[:1])
                my_eval["reason"] += f" [Turn {turn}] Noting reliability concern: {rel_risks[0]}"

        return my_eval

    def _build_reason(self, recommendation: str, risks: List[str],
                      evidence: List[str], wo_count: int) -> str:
        if recommendation == "CAUTION":
            return f"Maintenance concerns: {'; '.join(risks[:2])}. Review recommended before proceeding."
        else:
            base = f"Maintenance assessment positive. {wo_count} historical records reviewed."
            if evidence:
                base += f" Sources: {', '.join(evidence[:2])}."
            return base
