"""
AXIOM — Operational Reasoning Engine (ORE) Orchestrator
Central coordinator: evidence → agents → debate → physics gate → DCI → trace.
"""

from typing import Dict, List, Optional
from backend.models.reasoning import EvidenceBundle
from backend.models.query import QueryResponse, EvidenceItem, AgentOpinion, DebateTurn
from backend.reasoning.evidence_aggregator import EvidenceAggregator
from backend.reasoning.contradiction_detector import ContradictionDetector
from backend.reasoning.debate_arena import DebateArena
from backend.reasoning.physics_gate import PhysicsGate
from backend.reasoning.confidence import ConfidenceCalculator
from backend.reasoning.agents.safety_agent import SafetyAgent
from backend.reasoning.agents.maintenance_agent import MaintenanceAgent
from backend.reasoning.agents.compliance_agent import ComplianceAgent
from backend.reasoning.agents.reliability_agent import ReliabilityAgent
from backend.reasoning.agents.production_agent import ProductionAgent
from backend.reasoning.agents.cost_agent import CostAgent
import uuid
import logging

logger = logging.getLogger("axiom.ore")


class OREEngine:
    """
    Operational Reasoning Engine — the core intelligence of AXIOM.

    Pipeline:
    1. Aggregate evidence
    2. Detect contradictions
    3. Dispatch to domain agents via debate arena
    4. Validate through physics-constraint gate
    5. Compute Decision Confidence Index
    6. Build explainable evidence trace
    """

    def __init__(self):
        # Initialize all six domain agents
        self.agents = [
            SafetyAgent(),
            ComplianceAgent(),
            ReliabilityAgent(),
            MaintenanceAgent(),
            ProductionAgent(),
            CostAgent(),
        ]

        self.evidence_aggregator = EvidenceAggregator()
        self.contradiction_detector = ContradictionDetector()
        self.debate_arena = DebateArena(self.agents)
        self.physics_gate = PhysicsGate()
        self.confidence_calculator = ConfidenceCalculator()

    def reason(self, evidence_bundle: EvidenceBundle,
               graph_contradictions: List[Dict] = None,
               enable_debate: bool = True) -> QueryResponse:
        """
        Run the complete ORE reasoning pipeline.

        Args:
            evidence_bundle: Aggregated evidence from retrieval
            graph_contradictions: Known contradictions from the graph
            enable_debate: Whether to run the multi-agent debate

        Returns:
            Fully structured QueryResponse
        """
        query_id = f"q_{uuid.uuid4().hex[:8]}"

        # Step 1: Assess evidence quality
        evidence_quality = self.evidence_aggregator.assess_evidence_quality(evidence_bundle)
        evidence_completeness = self.evidence_aggregator.assess_evidence_completeness(evidence_bundle)
        missing_info = self.evidence_aggregator.identify_missing_information(evidence_bundle)

        # Step 2: Check if we have enough evidence to reason
        if evidence_quality < 0.15:
            logger.info("Insufficient evidence — returning early")
            dci = self.confidence_calculator.compute(
                evidence_quality, 0.0, 0.0, evidence_completeness
            )
            return QueryResponse(
                query_id=query_id,
                query_intent=evidence_bundle.query_intent,
                recommendation="INSUFFICIENT_EVIDENCE",
                summary=(
                    "I don't have enough evidence to make a recommendation. "
                    "The knowledge graph has insufficient data for this equipment or query."
                ),
                confidence_score=dci.final_score,
                missing_information=missing_info,
                assumptions=["No reliable data sources available for this query"],
            )

        # Step 3: Detect contradictions
        contradictions = self.contradiction_detector.detect(
            evidence_bundle, graph_contradictions or []
        )

        # Step 4: Run multi-agent debate
        if enable_debate:
            debate_result = self.debate_arena.run_debate(evidence_bundle)
        else:
            # Single-pass evaluation without debate
            debate_result = self._single_pass_evaluation(evidence_bundle)

        # Step 5: Physics constraint gate
        recommendation = debate_result["final_recommendation"]
        physics_result = self.physics_gate.check(
            evidence_bundle, recommendation, debate_result["agent_opinions"]
        )

        # Override recommendation if physics gate fails
        if not physics_result.passed and physics_result.override_recommendation:
            original_rec = recommendation
            recommendation = physics_result.override_recommendation
            logger.warning(
                f"Physics gate overrode {original_rec} → {recommendation}"
            )

        # Step 6: Compute DCI
        agent_agreement = self.debate_arena.compute_agent_agreement(
            debate_result["agent_opinions"]
        )
        source_recency = self.confidence_calculator.compute_source_recency(
            evidence_bundle.related_documents, evidence_bundle.related_events
        )

        dci = self.confidence_calculator.compute(
            evidence_quality=evidence_quality,
            agent_agreement=agent_agreement,
            source_recency=source_recency,
            evidence_completeness=evidence_completeness,
        )

        # Penalize confidence if there are unresolved contradictions
        if contradictions:
            penalty = min(0.15 * len(contradictions), 0.3)
            dci.final_score = max(0, dci.final_score - penalty * 100)

        # Penalize if physics gate failed
        if not physics_result.passed:
            dci.final_score = max(0, dci.final_score - 10)

        # Step 7: Build response
        response = self._build_response(
            query_id=query_id,
            evidence_bundle=evidence_bundle,
            recommendation=recommendation,
            debate_result=debate_result,
            physics_result=physics_result,
            dci=dci,
            contradictions=contradictions,
            missing_info=missing_info,
        )

        return response

    def _single_pass_evaluation(self, evidence: EvidenceBundle) -> Dict:
        """Run agents without debate (single pass)."""
        opinions = {}
        for agent in self.agents:
            try:
                opinion = agent.evaluate(evidence)
                opinions[agent.name] = opinion
            except Exception as e:
                logger.error(f"Agent {agent.name} failed: {e}")

        # Determine recommendation by priority
        from collections import Counter
        recs = [op.get("recommendation", "") for op in opinions.values()
                if op.get("recommendation") != "INSUFFICIENT_DATA"]
        final_rec = Counter(recs).most_common(1)[0][0] if recs else "INSUFFICIENT_DATA"

        return {
            "final_recommendation": final_rec,
            "agent_opinions": opinions,
            "debate_transcript": [],
            "debate_state": None,
            "resolution_method": "single_pass",
        }

    def _build_response(self, query_id: str, evidence_bundle: EvidenceBundle,
                        recommendation: str, debate_result: Dict,
                        physics_result, dci, contradictions: List,
                        missing_info: List) -> QueryResponse:
        """Build the complete QueryResponse with all trace information."""

        # Build evidence trace from documents
        evidence_trace = []
        for doc in evidence_bundle.related_documents[:5]:
            evidence_trace.append(EvidenceItem(
                source_id=doc.get("doc_id", ""),
                source_title=doc.get("title", ""),
                exact_quote=doc.get("content_summary", "")[:200],
                page=doc.get("page_count"),
                relevance_score=doc.get("confidence", doc.get("rerank_score", 0.5)),
                source_date=doc.get("version", ""),
            ))

        # Build agent opinions
        agent_opinions = {}
        for name, opinion in debate_result.get("agent_opinions", {}).items():
            agent_opinions[name] = AgentOpinion(
                agent_name=name,
                recommendation=opinion.get("recommendation", "INSUFFICIENT_DATA"),
                confidence=opinion.get("confidence", 0.0),
                reason=opinion.get("reason", ""),
                evidence_used=opinion.get("evidence_used", []),
            )

        # Build debate transcript
        debate_transcript = []
        for entry in debate_result.get("debate_transcript", []):
            debate_transcript.append(DebateTurn(
                turn_number=entry["turn_number"],
                agent_name=entry["agent_name"],
                position=entry["position"],
                argument=entry["argument"],
                revised_confidence=entry["revised_confidence"],
            ))

        # Build summary
        summary = self._generate_summary(
            recommendation, evidence_bundle, debate_result,
            physics_result, contradictions
        )

        # Build alternative hypotheses
        alternatives = self._generate_alternatives(debate_result)

        # Build assumptions
        assumptions = self._generate_assumptions(evidence_bundle)

        # Physics gate result dict
        pg_dict = None
        if physics_result:
            pg_dict = {
                "passed": physics_result.passed,
                "violations": physics_result.violations,
                "constraints_checked": physics_result.constraints_checked,
                "override": physics_result.override_recommendation,
            }

        return QueryResponse(
            query_id=query_id,
            query_intent=evidence_bundle.query_intent,
            recommendation=recommendation,
            summary=summary,
            confidence_score=dci.final_score,
            evidence_trace=evidence_trace,
            agent_opinions=agent_opinions,
            debate_transcript=debate_transcript,
            contradictions_found=[
                {"description": c["description"], "severity": c["severity"],
                 "type": c["type"]}
                for c in contradictions
            ],
            physics_gate_result=pg_dict,
            alternative_hypotheses=alternatives,
            missing_information=missing_info,
            assumptions=assumptions,
        )

    def _generate_summary(self, recommendation: str, evidence: EvidenceBundle,
                          debate_result: Dict, physics_result,
                          contradictions: List) -> str:
        """Generate a human-readable summary of the reasoning outcome."""
        parts = []

        # Recommendation headline
        rec_map = {
            "APPROVE": "Recommendation: PROCEED — conditions are within acceptable limits.",
            "REJECT": "Recommendation: DO NOT PROCEED — safety or compliance concerns identified.",
            "CAUTION": "Recommendation: PROCEED WITH CAUTION — mitigations required.",
            "INSUFFICIENT_EVIDENCE": "Unable to provide recommendation — insufficient evidence.",
        }
        parts.append(rec_map.get(recommendation, f"Recommendation: {recommendation}"))

        # Key findings
        opinions = debate_result.get("agent_opinions", {})
        rejecting = [n for n, o in opinions.items() if o.get("recommendation") == "REJECT"]
        if rejecting:
            reasons = [opinions[n].get("reason", "")[:100] for n in rejecting[:2]]
            parts.append(f"Key concerns from {', '.join(rejecting)}: {'; '.join(reasons)}")

        # Physics gate
        if physics_result and not physics_result.passed:
            violations = physics_result.violations
            if violations:
                parts.append(f"⚠️ Physics constraint violated: {violations[0].get('description', '')}")

        # Contradictions
        if contradictions:
            parts.append(f"⚠️ {len(contradictions)} knowledge contradiction(s) detected in evidence base.")

        # Resolution method
        method = debate_result.get("resolution_method", "")
        if method == "precedence_override":
            parts.append("Note: Agent debate did not reach consensus. Safety-first precedence applied.")

        return " ".join(parts)

    def _generate_alternatives(self, debate_result: Dict) -> List[str]:
        """Generate alternative hypotheses from dissenting agents."""
        alternatives = []
        opinions = debate_result.get("agent_opinions", {})

        final_rec = debate_result.get("final_recommendation", "")
        for name, opinion in opinions.items():
            if opinion.get("recommendation") != final_rec:
                alt = (
                    f"{name.replace('_', ' ').title()} suggests '{opinion['recommendation']}': "
                    f"{opinion.get('reason', '')[:150]}"
                )
                alternatives.append(alt)

        return alternatives[:3]

    def _generate_assumptions(self, evidence: EvidenceBundle) -> List[str]:
        """List assumptions made during reasoning."""
        assumptions = []

        if not evidence.telemetry_readings:
            assumptions.append("Assumed current sensor readings are unavailable; used last known values")
        if not evidence.regulations:
            assumptions.append("No specific regulations were linked to this equipment in the graph")
        if evidence.equipment_data:
            state = evidence.equipment_data.get("operating_state", "")
            if state == "operational":
                assumptions.append(f"Assumed equipment is currently in '{state}' state")

        return assumptions
