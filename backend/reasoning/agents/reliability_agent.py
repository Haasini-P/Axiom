"""
AXIOM — Reliability Agent
Estimates probability of failure, wear characteristics, asset life impact.
Priority: 3
"""

from typing import Dict, List
from backend.reasoning.agents.base_agent import BaseAgent
from backend.models.reasoning import EvidenceBundle


class ReliabilityAgent(BaseAgent):
    """
    Reliability domain agent. Evaluates evidence for:
    - Probability of failure (PoF) from wear index and MTBF
    - Asset remaining useful life estimation
    - Failure mode frequency analysis
    - Inspection findings vs. expected degradation
    """

    # Wear thresholds
    WEAR_WARNING_PCT = 60.0
    WEAR_CRITICAL_PCT = 80.0

    def __init__(self):
        super().__init__(name="reliability_agent", role="Reliability", priority=3)

    def evaluate(self, evidence: EvidenceBundle) -> Dict:
        if not self._check_evidence_sufficiency(evidence):
            return self._build_base_response(
                "INSUFFICIENT_DATA", 0.3,
                "Insufficient reliability data. Need failure history, inspection records, and MTBF data.",
                risks=["Cannot assess reliability risk without historical failure data"]
            )

        risks = []
        mitigations = []
        evidence_used = []
        confidence = 0.70
        recommendation = "APPROVE"

        # Analyze failure modes
        failure_count = 0
        for fm in evidence.failure_modes:
            failure_count += 1
            category = fm.get("category", "")
            freq = fm.get("frequency", "rare")
            mtbf = fm.get("mtbf_hours")
            evidence_used.append(f"Failure mode {category}: {fm.get('description', '')}")

            if freq == "frequent":
                recommendation = "CAUTION"
                confidence = max(confidence, 0.80)
                risks.append(f"Frequent failure mode: {category} — {fm.get('description', '')}")
            elif freq == "occasional" and mtbf and mtbf < 20000:
                risks.append(f"Moderate reliability risk: {category} (MTBF: {mtbf}h)")

        # Analyze wear from inspection events
        for event in evidence.related_events:
            desc = str(event.get("description", "")).lower()
            if "wear" in desc or "deteriorat" in desc or "corrosion" in desc:
                evidence_used.append(f"Inspection: {event.get('description', '')[:80]}")

                # Try to extract wear percentage
                import re
                wear_match = re.search(r'(\d+)%\s*wear', desc)
                if wear_match:
                    wear_pct = float(wear_match.group(1))
                    if wear_pct >= self.WEAR_CRITICAL_PCT:
                        recommendation = "REJECT"
                        confidence = 0.88
                        risks.append(f"Critical wear level: {wear_pct}% (threshold: {self.WEAR_CRITICAL_PCT}%)")
                        mitigations.append("Immediate replacement required before continued operation")
                    elif wear_pct >= self.WEAR_WARNING_PCT:
                        recommendation = "CAUTION"
                        confidence = max(confidence, 0.78)
                        risks.append(f"Elevated wear: {wear_pct}% (warning: {self.WEAR_WARNING_PCT}%)")
                        mitigations.append("Schedule replacement at next available window")

            # Check for recurring trips/failures
            if event.get("severity") in ("high", "critical") and event.get("event_type") == "incident":
                failure_count += 1

        # Calculate simple PoF indicator
        if failure_count >= 3:
            recommendation = "REJECT"
            confidence = 0.85
            risks.append(f"High failure frequency: {failure_count} events. Asset reliability is degraded.")
            mitigations.append("Full RCA and engineering assessment before returning to service")
        elif failure_count >= 2:
            if recommendation == "APPROVE":
                recommendation = "CAUTION"
            risks.append(f"Moderate failure frequency: {failure_count} events. Monitor closely.")
            confidence = max(confidence, 0.75)

        # Check equipment operating state
        eq_state = evidence.equipment_data.get("operating_state", "")
        if eq_state == "failed":
            recommendation = "REJECT"
            confidence = 0.95
            risks.append("Equipment is currently in FAILED state")
        elif eq_state == "shutdown":
            risks.append("Equipment is currently shut down")

        reason = self._build_reason(recommendation, risks, evidence_used, failure_count)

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

        # If maintenance has relevant data, incorporate it
        maint_op = other_opinions.get("maintenance_agent", {})
        if maint_op.get("recommendation") == "CAUTION":
            maint_risks = maint_op.get("risks", [])
            for r in maint_risks[:1]:
                if r not in my_eval["risks"]:
                    my_eval["risks"].append(f"(from Maintenance) {r}")

        return my_eval

    def _build_reason(self, recommendation: str, risks: List[str],
                      evidence: List[str], failure_count: int) -> str:
        if recommendation == "REJECT":
            return f"RELIABILITY CONCERN: {'; '.join(risks[:2])}."
        elif recommendation == "CAUTION":
            return f"Reliability warning (PoF elevated): {'; '.join(risks[:2])}."
        else:
            return f"Reliability assessment satisfactory. {failure_count} failure modes reviewed. Low PoF."
