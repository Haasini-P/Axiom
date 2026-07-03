"""
AXIOM — Cost Agent
Evaluates repair vs replace economics and budget boundaries.
Priority: 6 (lowest)
"""

from typing import Dict, List
from backend.reasoning.agents.base_agent import BaseAgent
from backend.models.reasoning import EvidenceBundle


class CostAgent(BaseAgent):
    """
    Cost domain agent. Evaluates evidence for:
    - Repair vs. replace cost analysis
    - Budget availability and constraints
    - Lifecycle cost implications
    - Downtime cost estimation
    """

    # Estimated costs per equipment class (simplified model)
    REPAIR_COST_ESTIMATES = {
        "pump": {"minor": 15000, "major": 75000, "replace": 450000},
        "valve": {"minor": 8000, "major": 35000, "replace": 120000},
        "compressor": {"minor": 25000, "major": 150000, "replace": 800000},
        "heat_exchanger": {"minor": 20000, "major": 100000, "replace": 350000},
        "column": {"minor": 50000, "major": 250000, "replace": 2000000},
        "instrument": {"minor": 5000, "major": 20000, "replace": 50000},
    }

    DOWNTIME_COST_PER_HOUR = {
        "critical": 50000,
        "high": 25000,
        "medium": 10000,
        "low": 2000,
    }

    def __init__(self):
        super().__init__(name="cost_agent", role="Cost", priority=6)

    def evaluate(self, evidence: EvidenceBundle) -> Dict:
        if not self._check_evidence_sufficiency(evidence):
            return self._build_base_response(
                "APPROVE", 0.4,
                "Insufficient data for cost assessment. No budget constraints identified.",
            )

        risks = []
        mitigations = []
        evidence_used = []
        confidence = 0.65
        recommendation = "APPROVE"

        eq_data = evidence.equipment_data
        eq_class = eq_data.get("equipment_class", "equipment")
        criticality = eq_data.get("criticality", "medium")

        # Estimate costs
        costs = self.REPAIR_COST_ESTIMATES.get(eq_class, {"minor": 10000, "major": 50000, "replace": 200000})
        downtime_cost = self.DOWNTIME_COST_PER_HOUR.get(criticality, 10000)

        evidence_used.append(f"Equipment class: {eq_class}, Criticality: {criticality}")

        # Determine maintenance scope from events
        failure_count = sum(
            1 for e in evidence.related_events
            if e.get("event_type") == "incident" and e.get("severity") in ("high", "critical")
        )

        if failure_count >= 2:
            # Multiple failures — may need major repair or replacement
            est_repair = costs["major"]
            est_replace = costs["replace"]
            repair_replace_ratio = est_repair / est_replace

            evidence_used.append(
                f"Cost analysis: Major repair ₹{est_repair:,} vs Replace ₹{est_replace:,} "
                f"(ratio: {repair_replace_ratio:.1%})"
            )

            if repair_replace_ratio > 0.6:
                risks.append(
                    f"Major repair cost (₹{est_repair:,}) is {repair_replace_ratio:.0%} of replacement cost "
                    f"(₹{est_replace:,}). Consider full replacement."
                )
                mitigations.append("Conduct detailed repair vs. replace analysis with OEM quotation")
            else:
                mitigations.append(f"Repair is cost-effective at ₹{est_repair:,}")

        elif failure_count == 1:
            est_cost = costs["minor"]
            evidence_used.append(f"Estimated minor repair cost: ₹{est_cost:,}")
        else:
            evidence_used.append("No cost-significant issues identified")

        # Estimate downtime cost impact
        if criticality in ("critical", "high"):
            est_downtime_hours = 8  # Assume 8-hour maintenance window
            total_downtime_cost = downtime_cost * est_downtime_hours
            evidence_used.append(f"Estimated downtime cost: ₹{total_downtime_cost:,} ({est_downtime_hours}h × ₹{downtime_cost:,}/h)")

            if total_downtime_cost > costs["minor"]:
                risks.append(f"Downtime cost (₹{total_downtime_cost:,}) exceeds repair cost — minimize outage duration")
                mitigations.append("Pre-stage all parts and tools to minimize maintenance window")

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

        # Cost never overrides safety or compliance
        for agent_name in ("safety_agent", "compliance_agent", "reliability_agent"):
            op = other_opinions.get(agent_name, {})
            if op.get("recommendation") == "REJECT":
                my_eval["reason"] += (
                    f" [Turn {turn}] Cost considerations are secondary to "
                    f"{agent_name}'s {op['recommendation']}."
                )

        return my_eval

    def _build_reason(self, recommendation: str, risks: List[str],
                      evidence: List[str]) -> str:
        base = "Cost assessment complete."
        if risks:
            base += f" Key findings: {'; '.join(risks[:2])}"
        if evidence:
            base += f" Data: {', '.join(evidence[:2])}"
        return base
