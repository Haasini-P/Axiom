"""
AXIOM — Evidence Aggregator
Consolidates retrieval results into a structured, deduplicated evidence bundle.
"""

from typing import Dict, List
from backend.models.reasoning import EvidenceBundle
import logging

logger = logging.getLogger("axiom.evidence_aggregator")


class EvidenceAggregator:
    """
    Fuses raw retrieval results into a structured EvidenceBundle
    for consumption by the ORE and domain agents.
    """

    def aggregate(self, retrieval_results: Dict, query: str,
                  query_intent: str, user_role: str = "Field Technician",
                  user_location: List[float] = None) -> EvidenceBundle:
        """
        Aggregate retrieval results into an EvidenceBundle.

        Args:
            retrieval_results: Raw output from HybridRetriever
            query: Original user query
            query_intent: Classified intent
            user_role: User's role for context
            user_location: GPS coordinates

        Returns:
            Structured EvidenceBundle
        """
        bundle = EvidenceBundle(
            query=query,
            query_intent=query_intent,
            equipment_data=retrieval_results.get("equipment_data", {}),
            related_events=self._deduplicate_by_key(
                retrieval_results.get("related_events", []), "event_id"
            ),
            related_documents=self._deduplicate_by_key(
                retrieval_results.get("related_documents", []), "doc_id"
            ),
            telemetry_readings=retrieval_results.get("telemetry_readings", []),
            regulations=retrieval_results.get("regulations", []),
            process_parameters=retrieval_results.get("process_parameters", []),
            failure_modes=retrieval_results.get("failure_modes", []),
            user_role=user_role,
            user_location=user_location,
        )

        # Extract equipment tag
        eq_data = bundle.equipment_data
        if isinstance(eq_data, dict):
            bundle.equipment_tag = eq_data.get("tag")

        logger.info(
            f"Evidence aggregated: {len(bundle.related_documents)} docs, "
            f"{len(bundle.related_events)} events, "
            f"{len(bundle.regulations)} regulations, "
            f"{len(bundle.failure_modes)} failure modes"
        )

        return bundle

    def assess_evidence_quality(self, bundle: EvidenceBundle) -> float:
        """
        Score the overall quality of the evidence bundle (0.0 - 1.0).
        Used as one component of the DCI formula.
        """
        score = 0.0

        # Has equipment data?
        if bundle.equipment_data:
            score += 0.25

        # Has documents?
        doc_count = len(bundle.related_documents)
        if doc_count >= 3:
            score += 0.25
        elif doc_count >= 1:
            score += 0.15

        # Has events?
        event_count = len(bundle.related_events)
        if event_count >= 3:
            score += 0.20
        elif event_count >= 1:
            score += 0.10

        # Has regulatory context?
        if bundle.regulations:
            score += 0.15

        # Has failure mode data?
        if bundle.failure_modes:
            score += 0.10

        # Has telemetry?
        if bundle.telemetry_readings:
            score += 0.05

        return min(score, 1.0)

    def assess_evidence_completeness(self, bundle: EvidenceBundle) -> float:
        """
        Score how complete the evidence is (0.0 - 1.0).
        Checks for gaps that might affect recommendation quality.
        """
        completeness = 0.0
        total_checks = 6

        if bundle.equipment_data:
            completeness += 1
        if bundle.related_documents:
            completeness += 1
        if bundle.related_events:
            completeness += 1
        if bundle.process_parameters:
            completeness += 1
        if bundle.regulations:
            completeness += 1
        if bundle.failure_modes:
            completeness += 1

        return completeness / total_checks

    def identify_missing_information(self, bundle: EvidenceBundle) -> List[str]:
        """Identify what information is missing from the evidence bundle."""
        missing = []

        if not bundle.equipment_data:
            missing.append("Equipment details not found in knowledge graph")
        if not bundle.related_documents:
            missing.append("No related documents found — check document ingestion status")
        if not bundle.related_events:
            missing.append("No historical events found for this equipment")
        if not bundle.regulations:
            missing.append("No applicable regulations identified — manual compliance check recommended")
        if not bundle.telemetry_readings:
            missing.append("No real-time telemetry data available — sensor connectivity may be offline")
        if not bundle.process_parameters:
            missing.append("Process parameter limits not defined — check OEM specifications")
        if not bundle.failure_modes:
            missing.append("No failure mode data — ISO 14224 classification may be needed")

        return missing

    def _deduplicate_by_key(self, items: List[Dict], key: str) -> List[Dict]:
        """Deduplicate a list of dicts by a key field."""
        seen = set()
        unique = []
        for item in items:
            k = item.get(key, id(item))
            if k not in seen:
                seen.add(k)
                unique.append(item)
        return unique
