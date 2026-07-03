"""
AXIOM — Safety Agent
Monitors gas levels, permits, isolation requirements, and safety procedures.
Priority: 1 (highest — Safety always overrides)
"""

from typing import Dict, List
from backend.reasoning.agents.base_agent import BaseAgent
from backend.models.reasoning import EvidenceBundle


class SafetyAgent(BaseAgent):
    """
    Safety domain agent. Evaluates evidence for:
    - Explosive/flammable gas levels (LEL readings)
    - Active safety permits and their validity
    - Isolation and lockout/tagout requirements
    - Proximity to hazardous sources
    - Safety procedure compliance
    """

    # Safety thresholds
    LEL_ALARM_THRESHOLD = 10.0   # % LEL
    LEL_DANGER_THRESHOLD = 20.0  # % LEL
    SAFE_DISTANCE_METERS = 15.0  # Hot work safe distance

    def __init__(self):
        super().__init__(name="safety_agent", role="Safety", priority=1)

    def evaluate(self, evidence: EvidenceBundle) -> Dict:
        if not self._check_evidence_sufficiency(evidence):
            return self._build_base_response(
                "INSUFFICIENT_DATA", 0.3,
                "Insufficient safety data to make a recommendation. "
                "Gas test results, permit status, and isolation records are needed.",
                risks=["Cannot confirm safe working conditions without data"]
            )

        risks = []
        mitigations = []
        evidence_used = []
        confidence = 0.8
        recommendation = "APPROVE"

        # Check gas detector readings in telemetry
        for reading in evidence.telemetry_readings:
            if "lel" in str(reading.get("tag_id", "")).lower() or \
               "gas" in str(reading.get("tag_id", "")).lower():
                val = reading.get("val", 0)
                evidence_used.append(f"Gas detector reading: {val}% LEL")
                if val >= self.LEL_DANGER_THRESHOLD:
                    recommendation = "REJECT"
                    confidence = 0.97
                    risks.append(f"CRITICAL: Gas concentration {val}% LEL exceeds danger threshold ({self.LEL_DANGER_THRESHOLD}%)")
                    mitigations.append("Evacuate area, activate emergency ventilation, do NOT proceed with any ignition sources")
                elif val >= self.LEL_ALARM_THRESHOLD:
                    recommendation = "REJECT"
                    confidence = 0.92
                    risks.append(f"Gas concentration {val}% LEL exceeds alarm threshold ({self.LEL_ALARM_THRESHOLD}%)")
                    mitigations.append("Suspend all hot work permits, investigate source, re-test after ventilation")

        # Check events for active safety incidents
        for event in evidence.related_events:
            desc = str(event.get("description", "")).lower()
            severity = event.get("severity", "")

            if any(kw in desc for kw in ["gas", "leak", "lel", "flammable", "fire", "explosion"]):
                if severity in ("high", "critical"):
                    recommendation = "REJECT"
                    confidence = max(confidence, 0.90)
                    risks.append(f"Active safety event: {event.get('description', '')}")
                    evidence_used.append(f"Event {event.get('event_id', '')}: {event.get('description', '')}")
                    mitigations.append("Resolve safety event before proceeding")

        # Check documents for safety procedure requirements
        for doc in evidence.related_documents:
            summary = str(doc.get("content_summary", "")).lower()
            if "hot work" in summary and "15 meter" in summary:
                evidence_used.append(f"Safety SOP: {doc.get('title', '')}")
                if any(kw in evidence.query.lower() for kw in ["hot work", "weld", "grind", "cut"]):
                    risks.append("Hot work requires gas-free certification within 15m radius (per safety SOP)")
                    mitigations.append("Complete gas testing, obtain hot work permit with safety signature")

        # Check for permit requirements in the query
        query_lower = evidence.query.lower()
        if any(kw in query_lower for kw in ["isolat", "hot work", "confined space", "maintenance"]):
            if not any("permit" in str(d.get("content_summary", "")).lower() for d in evidence.related_documents):
                risks.append("Work activity may require safety permits not found in evidence")
                mitigations.append("Verify all required permits are in place before proceeding")
                if recommendation == "APPROVE":
                    recommendation = "CAUTION"
                    confidence = min(confidence, 0.65)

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
        """Safety agent rarely concedes — only strengthens position or adds mitigations."""
        my_eval = self.evaluate(evidence)

        # If safety says REJECT, it does not concede to other agents
        if my_eval["recommendation"] == "REJECT":
            # Check if any agent is pushing APPROVE
            for agent_name, opinion in other_opinions.items():
                if opinion.get("recommendation") == "APPROVE":
                    my_eval["reason"] += (
                        f" [Debate Turn {turn}] Maintaining REJECT despite {agent_name}'s APPROVE. "
                        f"Safety concerns cannot be overridden by operational preferences."
                    )
            my_eval["confidence"] = min(1.0, my_eval["confidence"] + 0.02 * turn)
            return my_eval

        # If safety says CAUTION and others say REJECT, escalate to REJECT
        if my_eval["recommendation"] == "CAUTION":
            rejecting_agents = [
                name for name, op in other_opinions.items()
                if op.get("recommendation") == "REJECT" and name in ("compliance_agent",)
            ]
            if rejecting_agents:
                my_eval["recommendation"] = "REJECT"
                my_eval["reason"] += f" [Turn {turn}] Escalated to REJECT based on compliance concerns."
                my_eval["confidence"] = min(1.0, my_eval["confidence"] + 0.1)

        return my_eval

    def _build_reason(self, recommendation: str, risks: List[str],
                      evidence: List[str]) -> str:
        if recommendation == "REJECT":
            return f"SAFETY BLOCK: {'; '.join(risks[:3])}"
        elif recommendation == "CAUTION":
            return f"Safety concerns identified: {'; '.join(risks[:2])}. Proceed with mitigations."
        else:
            base = "No active safety hazards detected in available evidence."
            if evidence:
                base += f" Reviewed: {', '.join(evidence[:3])}."
            return base
