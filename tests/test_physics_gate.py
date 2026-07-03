"""
AXIOM — Physics Gate Unit Tests
Tests that the Z3 constraint gate correctly blocks unsafe recommendations.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
from backend.models.reasoning import EvidenceBundle
from backend.reasoning.physics_gate import PhysicsGate


@pytest.fixture
def gate():
    return PhysicsGate()


@pytest.fixture
def normal_evidence():
    """Evidence with normal operating conditions."""
    return EvidenceBundle(
        query="Check pump status",
        query_intent="DIAGNOSTIC",
        equipment_data={
            "tag": "12-P-101A",
            "design_pressure": 45.0,
            "design_temperature": 280.0,
            "max_flow_rate": 380.0,
        },
        telemetry_readings=[
            {"tag_id": "12-PT-101A", "val": 35.0, "unit": "bar", "status_code": 0},
            {"tag_id": "12-TT-101A", "val": 75.0, "unit": "°C", "status_code": 0},
            {"tag_id": "12-FT-101", "val": 340.0, "unit": "m3/h", "status_code": 0},
        ],
        process_parameters=[
            {"name": "discharge_pressure", "alarm_high": 42.0, "unit": "bar"},
        ],
    )


@pytest.fixture
def overpressure_evidence():
    """Evidence where pressure exceeds design limits."""
    return EvidenceBundle(
        query="Check pump status",
        query_intent="DIAGNOSTIC",
        equipment_data={
            "tag": "12-P-101A",
            "design_pressure": 45.0,
            "design_temperature": 280.0,
            "max_flow_rate": 380.0,
        },
        telemetry_readings=[
            {"tag_id": "12-PT-101A", "val": 48.0, "unit": "bar", "status_code": 2},  # Over design!
            {"tag_id": "12-TT-101A", "val": 75.0, "unit": "°C", "status_code": 0},
        ],
        process_parameters=[],
    )


@pytest.fixture
def gas_danger_evidence():
    """Evidence with dangerous gas concentration."""
    return EvidenceBundle(
        query="Can we start hot work?",
        query_intent="SAFETY_COMPLIANCE_CHECK",
        equipment_data={
            "tag": "12-V-102",
            "design_pressure": 65.0,
        },
        telemetry_readings=[
            {"tag_id": "GD-2201-LEL", "val": 25.0, "unit": "% LEL", "status_code": 2},
        ],
        process_parameters=[],
    )


@pytest.fixture
def oem_revised_evidence():
    """Evidence where OEM has revised pressure limits downward."""
    return EvidenceBundle(
        query="Check pump compliance",
        query_intent="COMPLIANCE_CHECK",
        equipment_data={
            "tag": "12-P-101A",
            "design_pressure": 45.0,
            "design_temperature": 280.0,
        },
        telemetry_readings=[],
        related_documents=[
            {
                "doc_id": "doc_oem_bulletin_2024_03",
                "title": "Sulzer Technical Bulletin TB-2024-03",
                "doc_type": "oem_manual",
                "content_summary": "URGENT: Revised maximum operating pressure for CPE 350 series pumps reduced from 42 bar to 38 bar following field failure analysis.",
            },
        ],
        process_parameters=[],
    )


class TestPhysicsGateNormal:
    """Test that normal conditions pass the gate."""

    def test_normal_passes(self, gate, normal_evidence):
        result = gate.check(normal_evidence, "APPROVE", {})
        assert result.passed is True
        assert len(result.violations) == 0
        assert result.override_recommendation is None


class TestPhysicsGatePressure:
    """Test pressure constraint enforcement."""

    def test_overpressure_blocks(self, gate, overpressure_evidence):
        result = gate.check(overpressure_evidence, "APPROVE", {})
        assert result.passed is False
        assert len(result.violations) > 0
        assert result.override_recommendation == "REJECT"

        # Check violation details
        violation = result.violations[0]
        assert violation["parameter"] == "pressure"
        assert violation["actual_value"] == 48.0
        assert violation["severity"] == "critical"

    def test_oem_revised_limit_detected(self, gate, oem_revised_evidence):
        result = gate.check(oem_revised_evidence, "APPROVE", {})
        assert result.passed is False
        # Should detect that OEM revised the limit
        has_oem_violation = any(
            v.get("constraint_type") == "oem_revised_limit"
            for v in result.violations
        )
        assert has_oem_violation


class TestPhysicsGateGas:
    """Test gas concentration constraint enforcement."""

    def test_gas_danger_blocks(self, gate, gas_danger_evidence):
        result = gate.check(gas_danger_evidence, "APPROVE", {})
        assert result.passed is False
        assert result.override_recommendation == "REJECT"

        gas_violations = [
            v for v in result.violations
            if v["parameter"] == "gas_concentration"
        ]
        assert len(gas_violations) > 0
        assert gas_violations[0]["severity"] == "critical"


class TestPhysicsGateOverride:
    """Test that the gate overrides LLM/agent recommendations."""

    def test_overrides_approve_to_reject(self, gate, overpressure_evidence):
        # Even if agents say APPROVE, physics gate should override to REJECT
        result = gate.check(overpressure_evidence, "APPROVE", {
            "safety_agent": {"recommendation": "APPROVE"},
            "production_agent": {"recommendation": "APPROVE"},
        })
        assert result.override_recommendation == "REJECT"

    def test_does_not_override_when_safe(self, gate, normal_evidence):
        result = gate.check(normal_evidence, "REJECT", {
            "safety_agent": {"recommendation": "REJECT"},
        })
        # Gate passes, so it doesn't override — the REJECT stands on its own merit
        assert result.passed is True
        assert result.override_recommendation is None


class TestPhysicsGateConstraintCount:
    """Test that constraints are being counted."""

    def test_counts_checked_constraints(self, gate, normal_evidence):
        result = gate.check(normal_evidence, "APPROVE", {})
        assert result.constraints_checked > 0

    def test_empty_evidence_zero_checks(self, gate):
        empty = EvidenceBundle(query="test", equipment_data={})
        result = gate.check(empty, "APPROVE", {})
        assert result.constraints_checked == 0
        assert result.passed is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
