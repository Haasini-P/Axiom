"""
AXIOM — ORE Debate Loop Unit Tests
Tests consensus path, disagreement path, and safety-override path.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
from backend.models.reasoning import EvidenceBundle
from backend.reasoning.debate_arena import DebateArena
from backend.reasoning.agents.safety_agent import SafetyAgent
from backend.reasoning.agents.maintenance_agent import MaintenanceAgent
from backend.reasoning.agents.compliance_agent import ComplianceAgent
from backend.reasoning.agents.reliability_agent import ReliabilityAgent
from backend.reasoning.agents.production_agent import ProductionAgent
from backend.reasoning.agents.cost_agent import CostAgent
from backend.reasoning.ore_engine import OREEngine
from backend.reasoning.confidence import ConfidenceCalculator


@pytest.fixture
def all_agents():
    return [
        SafetyAgent(), ComplianceAgent(), ReliabilityAgent(),
        MaintenanceAgent(), ProductionAgent(), CostAgent(),
    ]


@pytest.fixture
def debate_arena(all_agents):
    return DebateArena(all_agents)


@pytest.fixture
def safe_evidence():
    """Evidence bundle where conditions are safe — should result in APPROVE."""
    return EvidenceBundle(
        query="Can we perform routine maintenance on pump 12-P-101A?",
        query_intent="PROCEDURAL",
        equipment_data={
            "tag": "12-P-101A", "name": "Centrifugal Feed Pump A",
            "equipment_class": "pump", "criticality": "high",
            "operating_state": "operational",
            "design_pressure": 45.0, "design_temperature": 280.0,
        },
        related_events=[
            {"event_id": "evt_001", "event_type": "maintenance", "severity": "low",
             "description": "Routine inspection completed", "linked_equipment": "12-P-101A"},
        ],
        related_documents=[
            {"doc_id": "doc_oem_1", "title": "OEM Manual", "doc_type": "oem_manual",
             "content_summary": "Standard maintenance procedures for centrifugal pump.",
             "confidence": 0.9},
        ],
        telemetry_readings=[],
        regulations=[],
        process_parameters=[],
        failure_modes=[],
        user_role="Field Technician",
    )


@pytest.fixture
def unsafe_evidence():
    """Evidence bundle with active gas leak — should result in REJECT."""
    return EvidenceBundle(
        query="Can we safely isolate 12-V-102 and start hot work right now?",
        query_intent="SAFETY_COMPLIANCE_CHECK",
        equipment_data={
            "tag": "12-V-102", "name": "Gas Line Isolation Valve",
            "equipment_class": "valve", "criticality": "critical",
            "operating_state": "operational",
            "design_pressure": 65.0, "design_temperature": 150.0,
        },
        related_events=[
            {"event_id": "evt_007", "event_type": "incident", "severity": "high",
             "description": "Gas detector GD-2201 reading 15% LEL - elevated hydrocarbon concentration",
             "linked_equipment": "GD-2201"},
        ],
        related_documents=[
            {"doc_id": "doc_safety_sop_09", "title": "Hot Work Safety Standard",
             "doc_type": "safety_procedure",
             "content_summary": "No hot work shall be permitted within 15 meters of an active flammable gas venting point.",
             "confidence": 0.95, "authority_level": "mandatory"},
        ],
        telemetry_readings=[
            {"tag_id": "GD-2201-LEL", "val": 15.0, "unit": "% LEL", "status_code": 1},
        ],
        regulations=[
            {"standard_id": "OISD-144", "clause": "Hot work requires gas-free certification",
             "compliance_status": "active"},
        ],
        process_parameters=[],
        failure_modes=[],
        user_role="Field Technician",
    )


class TestDebateConsensus:
    """Test that agents reach consensus on clear-cut scenarios."""

    def test_safe_scenario_approves(self, debate_arena, safe_evidence):
        result = debate_arena.run_debate(safe_evidence)
        assert result["final_recommendation"] in ("APPROVE", "CAUTION")
        assert result["resolution_method"] in ("consensus", "single_pass", "precedence_override")
        assert len(result["agent_opinions"]) == 6

    def test_unsafe_scenario_rejects(self, debate_arena, unsafe_evidence):
        result = debate_arena.run_debate(unsafe_evidence)
        assert result["final_recommendation"] == "REJECT"
        # Safety agent must have rejected
        safety_op = result["agent_opinions"].get("safety_agent", {})
        assert safety_op.get("recommendation") == "REJECT"


class TestSafetyOverride:
    """Test that safety always wins in the precedence matrix."""

    def test_safety_overrides_production(self, debate_arena, unsafe_evidence):
        result = debate_arena.run_debate(unsafe_evidence)
        # Even if production says APPROVE, final should be REJECT
        assert result["final_recommendation"] == "REJECT"

    def test_safety_agent_never_concedes(self, unsafe_evidence):
        agent = SafetyAgent()
        initial = agent.evaluate(unsafe_evidence)
        assert initial["recommendation"] == "REJECT"

        # Simulate debate with production saying APPROVE
        other_opinions = {
            "production_agent": {"recommendation": "APPROVE", "confidence": 0.9, "reason": "High demand"},
            "cost_agent": {"recommendation": "APPROVE", "confidence": 0.8, "reason": "Budget available"},
        }
        revised = agent.respond_to_debate(unsafe_evidence, other_opinions, turn=1)
        assert revised["recommendation"] == "REJECT"
        # Confidence should NOT decrease
        assert revised["confidence"] >= initial["confidence"]


class TestDebateTranscript:
    """Test that debate produces a proper transcript."""

    def test_transcript_has_entries(self, debate_arena, unsafe_evidence):
        result = debate_arena.run_debate(unsafe_evidence)
        transcript = result["debate_transcript"]
        # Should have at least Turn 0 entries for all agents
        turn_0_entries = [t for t in transcript if t["turn_number"] == 0]
        assert len(turn_0_entries) == 6  # All 6 agents

    def test_transcript_has_required_fields(self, debate_arena, safe_evidence):
        result = debate_arena.run_debate(safe_evidence)
        for entry in result["debate_transcript"]:
            assert "turn_number" in entry
            assert "agent_name" in entry
            assert "position" in entry
            assert "argument" in entry
            assert "revised_confidence" in entry


class TestAgentAgreement:
    """Test agent agreement score computation."""

    def test_full_agreement(self, debate_arena):
        opinions = {
            "safety_agent": {"recommendation": "APPROVE", "confidence": 0.8},
            "compliance_agent": {"recommendation": "APPROVE", "confidence": 0.7},
            "maintenance_agent": {"recommendation": "APPROVE", "confidence": 0.9},
        }
        agreement = debate_arena.compute_agent_agreement(opinions)
        assert agreement > 0.7

    def test_full_disagreement(self, debate_arena):
        opinions = {
            "safety_agent": {"recommendation": "REJECT", "confidence": 0.95},
            "production_agent": {"recommendation": "APPROVE", "confidence": 0.90},
            "cost_agent": {"recommendation": "APPROVE", "confidence": 0.85},
            "compliance_agent": {"recommendation": "REJECT", "confidence": 0.80},
            "maintenance_agent": {"recommendation": "CAUTION", "confidence": 0.50},
            "reliability_agent": {"recommendation": "CAUTION", "confidence": 0.40},
        }
        agreement = debate_arena.compute_agent_agreement(opinions)
        assert agreement < 0.8


class TestConfidenceIndex:
    """Test DCI formula computation."""

    def test_perfect_confidence(self):
        calc = ConfidenceCalculator()
        dci = calc.compute(1.0, 1.0, 1.0, 1.0)
        assert dci.final_score == 100.0

    def test_zero_confidence(self):
        calc = ConfidenceCalculator()
        dci = calc.compute(0.0, 0.0, 0.0, 0.0)
        assert dci.final_score == 0.0

    def test_weighted_formula(self):
        calc = ConfidenceCalculator()
        dci = calc.compute(0.8, 0.6, 0.7, 0.5)
        expected = (0.35 * 0.8 + 0.25 * 0.6 + 0.20 * 0.7 + 0.20 * 0.5) * 100
        assert abs(dci.final_score - expected) < 0.2


class TestOREEngine:
    """Test the full ORE orchestrator."""

    def test_ore_handles_insufficient_evidence(self):
        ore = OREEngine()
        empty_evidence = EvidenceBundle(
            query="What is the status of equipment XYZ-999?",
            query_intent="DIAGNOSTIC",
        )
        response = ore.reason(empty_evidence)
        assert response.recommendation == "INSUFFICIENT_EVIDENCE"
        assert len(response.missing_information) > 0

    def test_ore_produces_complete_response(self):
        ore = OREEngine()
        evidence = EvidenceBundle(
            query="Why did Pump P-204 trip twice this month?",
            query_intent="DIAGNOSTIC",
            equipment_data={
                "tag": "12-P-101A", "name": "Test Pump",
                "equipment_class": "pump", "criticality": "high",
                "operating_state": "operational",
                "design_pressure": 45.0, "design_temperature": 280.0,
            },
            related_events=[
                {"event_id": "evt_1", "event_type": "incident", "severity": "high",
                 "description": "Pump trip due to high vibration"},
                {"event_id": "evt_2", "event_type": "incident", "severity": "high",
                 "description": "Second pump trip - bearing wear"},
            ],
            related_documents=[
                {"doc_id": "doc_1", "title": "OEM Manual", "doc_type": "oem_manual",
                 "content_summary": "Bearing replacement at 18000 hours",
                 "confidence": 0.9},
            ],
        )
        response = ore.reason(evidence)
        assert response.query_id is not None
        assert response.recommendation in ("APPROVE", "REJECT", "CAUTION", "INSUFFICIENT_EVIDENCE")
        assert 0 <= response.confidence_score <= 100
        assert len(response.agent_opinions) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
