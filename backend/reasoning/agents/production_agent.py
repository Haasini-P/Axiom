"""
AXIOM — Production Agent
Tracks operational throughput, run rates, and downtime impact.
Priority: 5
"""

from typing import Dict, List
from backend.reasoning.agents.base_agent import BaseAgent
from backend.models.reasoning import EvidenceBundle


class ProductionAgent(BaseAgent):
    """
    Production domain agent. Evaluates evidence for:
    - Current production throughput and demand
    - Downtime cost and duration estimates
    - Standby equipment availability
    - Schedule impact of maintenance windows
    """

    def __init__(self):
        super().__init__(name="production_agent", role="Production", priority=5)

    def evaluate(self, evidence: EvidenceBundle) -> Dict:
        if not self._check_evidence_sufficiency(evidence):
            return self._build_base_response(
                "APPROVE", 0.5,
                "No specific production constraints identified. Default to operational readiness.",
            )

        risks = []
        mitigations = []
        evidence_used = []
        confidence = 0.75
        recommendation = "APPROVE"

        eq_data = evidence.equipment_data
        criticality = eq_data.get("criticality", "medium")
        operating_state = eq_data.get("operating_state", "operational")

        evidence_used.append(f"Equipment: {eq_data.get('tag', 'N/A')} ({criticality} criticality)")

        # High-criticality equipment — downtime is expensive
        if criticality in ("critical", "high"):
            risks.append(f"Equipment criticality is {criticality} — downtime directly impacts production")

            # Check for standby equipment
            has_standby = False
            tag = eq_data.get("tag", "")
            if tag.endswith("A"):
                standby_tag = tag[:-1] + "B"
                risks.append(f"Check standby {standby_tag} availability before taking {tag} offline")
                has_standby = True
            elif tag.endswith("B"):
                has_standby = True

            if not has_standby and criticality == "critical":
                recommendation = "CAUTION"
                confidence = 0.80
                risks.append("No standby equipment identified — outage will cause production loss")
                mitigations.append("Schedule maintenance during planned turnaround or low-demand period")

        # If equipment is already failed/shutdown, maintenance is needed
        if operating_state in ("failed", "shutdown"):
            recommendation = "APPROVE"
            confidence = 0.90
            evidence_used.append(f"Equipment currently {operating_state} — maintenance is necessary")
            mitigations.append("Expedite maintenance to restore production capacity")

        # Evaluate downtime impact from event history
        maintenance_events = [
            e for e in evidence.related_events
            if e.get("event_type") in ("maintenance", "incident")
        ]
        if len(maintenance_events) > 3:
            risks.append(f"Frequent maintenance ({len(maintenance_events)} events) suggests systemic issue")
            mitigations.append("Consider root cause engineering solution to reduce maintenance frequency")

        # Check process parameters for current load
        for param in evidence.process_parameters:
            if param.get("name") in ("flow_rate", "throughput"):
                evidence_used.append(f"Current {param['name']}: monitored")

        reason = self._build_reason(recommendation, risks, evidence_used, criticality)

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

        # Production concedes to safety and compliance
        for agent_name in ("safety_agent", "compliance_agent"):
            op = other_opinions.get(agent_name, {})
            if op.get("recommendation") == "REJECT":
                if my_eval["recommendation"] == "APPROVE":
                    my_eval["recommendation"] = "CAUTION"
                    my_eval["reason"] += (
                        f" [Turn {turn}] Acknowledged {agent_name}'s REJECT. "
                        f"Production impact accepted for safety/compliance."
                    )
                    my_eval["confidence"] = max(0.5, my_eval["confidence"] - 0.15)

        return my_eval

    def _build_reason(self, recommendation: str, risks: List[str],
                      evidence: List[str], criticality: str) -> str:
        if recommendation == "CAUTION":
            return f"Production impact concern ({criticality} criticality): {'; '.join(risks[:2])}"
        else:
            base = f"Production assessment: activity can proceed. Equipment criticality: {criticality}."
            if risks:
                base += f" Notes: {risks[0]}"
            return base
