"""
AXIOM — Deterministic Physics-Constraint Gate
Uses Z3 Prover for symbolic validation of engineering limits.
Overrides LLM recommendations that violate physical laws or OEM thresholds.
"""

from typing import Dict, List, Optional
from backend.models.reasoning import PhysicsGateResult, EvidenceBundle
import logging

logger = logging.getLogger("axiom.physics_gate")

try:
    from z3 import Real, Solver, sat, unsat, RealVal, And, Or, Not
    Z3_AVAILABLE = True
except ImportError:
    Z3_AVAILABLE = False
    logger.warning("Z3 not available — physics gate will use numerical fallback")


class PhysicsGate:
    """
    Deterministic Physics-Constraint Gate.

    Validates agent recommendations against hard symbolic constraints:
    - Pressure limits (P_actual <= P_max)
    - Temperature limits (T_actual <= T_max)
    - Flow rate limits
    - Gas concentration safety thresholds

    If any constraint is violated, the Gate OVERRIDES the recommendation
    with a hard safety block, regardless of what the agents decided.
    """

    # Default OEM safety margins (10% below design limits)
    SAFETY_MARGIN = 0.90

    def __init__(self):
        self._constraints = []

    def check(self, evidence: EvidenceBundle, recommendation: str,
              agent_opinions: Dict) -> PhysicsGateResult:
        """
        Run all physics constraints against the evidence.

        Returns:
            PhysicsGateResult with pass/fail and any violations
        """
        violations = []
        constraints_checked = 0

        # 1. Pressure constraints
        pressure_result = self._check_pressure(evidence)
        constraints_checked += pressure_result["checked"]
        violations.extend(pressure_result["violations"])

        # 2. Temperature constraints
        temp_result = self._check_temperature(evidence)
        constraints_checked += temp_result["checked"]
        violations.extend(temp_result["violations"])

        # 3. Flow rate constraints
        flow_result = self._check_flow_rate(evidence)
        constraints_checked += flow_result["checked"]
        violations.extend(flow_result["violations"])

        # 4. Gas concentration constraints
        gas_result = self._check_gas_concentration(evidence)
        constraints_checked += gas_result["checked"]
        violations.extend(gas_result["violations"])

        # Determine if gate passes
        passed = len(violations) == 0
        override = None

        if not passed:
            override = "REJECT"
            logger.warning(
                f"⚠️ PHYSICS GATE OVERRIDE: {len(violations)} constraint violations detected. "
                f"Original recommendation '{recommendation}' overridden to REJECT."
            )
            for v in violations:
                logger.warning(f"  Violation: {v['description']}")

        return PhysicsGateResult(
            passed=passed,
            violations=[v for v in violations],
            constraints_checked=constraints_checked,
            override_recommendation=override,
        )

    def _check_pressure(self, evidence: EvidenceBundle) -> Dict:
        """Check pressure constraints using Z3 or numerical fallback."""
        violations = []
        checked = 0

        eq_data = evidence.equipment_data
        design_pressure = eq_data.get("design_pressure") if isinstance(eq_data, dict) else None

        if design_pressure is None:
            return {"checked": 0, "violations": []}

        max_operating = design_pressure * self.SAFETY_MARGIN

        # Check telemetry readings for pressure values
        for reading in evidence.telemetry_readings:
            tag_id = str(reading.get("tag_id", "")).lower()
            if "pressure" in tag_id or "pt" in tag_id:
                actual_pressure = reading.get("val", 0)
                checked += 1

                if Z3_AVAILABLE:
                    violation = self._z3_check_limit(
                        "pressure", actual_pressure, max_operating,
                        design_pressure, "bar"
                    )
                else:
                    violation = self._numerical_check_limit(
                        "pressure", actual_pressure, max_operating,
                        design_pressure, "bar"
                    )

                if violation:
                    violations.append(violation)

        # Check parameters from graph
        for param in evidence.process_parameters:
            if param.get("name") in ("discharge_pressure", "suction_pressure", "operating_pressure"):
                alarm_high = param.get("alarm_high")
                if alarm_high and design_pressure:
                    checked += 1
                    if alarm_high > design_pressure:
                        violations.append({
                            "parameter": param["name"],
                            "constraint_type": "alarm_exceeds_design",
                            "actual_value": alarm_high,
                            "limit_value": design_pressure,
                            "unit": param.get("unit", "bar"),
                            "description": (
                                f"Alarm setpoint ({alarm_high} {param.get('unit', '')}) "
                                f"exceeds design pressure ({design_pressure} {param.get('unit', '')})"
                            ),
                            "severity": "critical",
                        })

        # Also check if OEM bulletin has revised limits
        for doc in evidence.related_documents:
            if doc.get("doc_type") == "oem_manual":
                summary = doc.get("content_summary", "").lower()
                if "revised" in summary and "pressure" in summary:
                    # Extract the new limit
                    import re
                    match = re.search(r'reduced.*?(\d+)\s*bar', summary)
                    if match:
                        new_limit = float(match.group(1))
                        if new_limit < design_pressure:
                            checked += 1
                            violations.append({
                                "parameter": "max_operating_pressure",
                                "constraint_type": "oem_revised_limit",
                                "actual_value": design_pressure,
                                "limit_value": new_limit,
                                "unit": "bar",
                                "description": (
                                    f"OEM has revised max operating pressure from "
                                    f"{design_pressure} bar to {new_limit} bar. "
                                    f"Current design pressure exceeds new OEM limit."
                                ),
                                "severity": "high",
                                "source": doc.get("title", ""),
                            })

        return {"checked": checked, "violations": violations}

    def _check_temperature(self, evidence: EvidenceBundle) -> Dict:
        """Check temperature constraints."""
        violations = []
        checked = 0

        eq_data = evidence.equipment_data
        design_temp = eq_data.get("design_temperature") if isinstance(eq_data, dict) else None

        if design_temp is None:
            return {"checked": 0, "violations": []}

        max_operating_temp = design_temp * self.SAFETY_MARGIN

        for reading in evidence.telemetry_readings:
            tag_id = str(reading.get("tag_id", "")).lower()
            if "temp" in tag_id or "tt" in tag_id:
                actual_temp = reading.get("val", 0)
                checked += 1

                if actual_temp > max_operating_temp:
                    violations.append({
                        "parameter": "temperature",
                        "constraint_type": "exceeds_design",
                        "actual_value": actual_temp,
                        "limit_value": max_operating_temp,
                        "design_value": design_temp,
                        "unit": "°C",
                        "description": (
                            f"Temperature {actual_temp}°C exceeds max operating "
                            f"{max_operating_temp}°C (design: {design_temp}°C)"
                        ),
                        "severity": "critical",
                    })

        return {"checked": checked, "violations": violations}

    def _check_flow_rate(self, evidence: EvidenceBundle) -> Dict:
        """Check flow rate constraints."""
        violations = []
        checked = 0

        eq_data = evidence.equipment_data
        max_flow = eq_data.get("max_flow_rate") if isinstance(eq_data, dict) else None

        if max_flow is None:
            return {"checked": 0, "violations": []}

        for reading in evidence.telemetry_readings:
            tag_id = str(reading.get("tag_id", "")).lower()
            if "flow" in tag_id or "ft" in tag_id:
                actual_flow = reading.get("val", 0)
                checked += 1

                if actual_flow > max_flow:
                    violations.append({
                        "parameter": "flow_rate",
                        "constraint_type": "exceeds_max",
                        "actual_value": actual_flow,
                        "limit_value": max_flow,
                        "unit": "m³/h",
                        "description": (
                            f"Flow rate {actual_flow} m³/h exceeds maximum "
                            f"{max_flow} m³/h"
                        ),
                        "severity": "high",
                    })

        return {"checked": checked, "violations": violations}

    def _check_gas_concentration(self, evidence: EvidenceBundle) -> Dict:
        """Check gas concentration safety limits."""
        violations = []
        checked = 0

        LEL_DANGER = 20.0  # % LEL
        LEL_ALARM = 10.0   # % LEL

        for reading in evidence.telemetry_readings:
            tag_id = str(reading.get("tag_id", "")).lower()
            if "gas" in tag_id or "lel" in tag_id or "gd" in tag_id:
                actual_lel = reading.get("val", 0)
                checked += 1

                if actual_lel >= LEL_DANGER:
                    violations.append({
                        "parameter": "gas_concentration",
                        "constraint_type": "lel_danger",
                        "actual_value": actual_lel,
                        "limit_value": LEL_DANGER,
                        "unit": "% LEL",
                        "description": (
                            f"DANGER: Gas concentration {actual_lel}% LEL exceeds "
                            f"danger threshold {LEL_DANGER}% LEL. "
                            f"Immediate evacuation required."
                        ),
                        "severity": "critical",
                    })
                elif actual_lel >= LEL_ALARM:
                    violations.append({
                        "parameter": "gas_concentration",
                        "constraint_type": "lel_alarm",
                        "actual_value": actual_lel,
                        "limit_value": LEL_ALARM,
                        "unit": "% LEL",
                        "description": (
                            f"Gas concentration {actual_lel}% LEL exceeds "
                            f"alarm threshold {LEL_ALARM}% LEL. "
                            f"All hot work suspended."
                        ),
                        "severity": "high",
                    })

        return {"checked": checked, "violations": violations}

    def _z3_check_limit(self, param_name: str, actual: float,
                        max_operating: float, design: float,
                        unit: str) -> Optional[Dict]:
        """Use Z3 to symbolically verify a constraint."""
        s = Solver()
        p_actual = Real(f'{param_name}_actual')
        p_limit = Real(f'{param_name}_limit')

        # Assert actual value
        s.add(p_actual == RealVal(str(actual)))
        s.add(p_limit == RealVal(str(max_operating)))

        # Check if actual <= limit is satisfiable
        s.add(p_actual > p_limit)

        if s.check() == sat:
            # Constraint violated
            return {
                "parameter": param_name,
                "constraint_type": "exceeds_limit",
                "actual_value": actual,
                "limit_value": max_operating,
                "design_value": design,
                "unit": unit,
                "description": (
                    f"Z3 VERIFIED: {param_name} actual ({actual} {unit}) "
                    f"exceeds max operating ({max_operating} {unit}), "
                    f"design limit ({design} {unit})"
                ),
                "severity": "critical",
                "verification": "z3_symbolic",
            }
        return None

    def _numerical_check_limit(self, param_name: str, actual: float,
                               max_operating: float, design: float,
                               unit: str) -> Optional[Dict]:
        """Numerical fallback when Z3 is not available."""
        if actual > max_operating:
            return {
                "parameter": param_name,
                "constraint_type": "exceeds_limit",
                "actual_value": actual,
                "limit_value": max_operating,
                "design_value": design,
                "unit": unit,
                "description": (
                    f"{param_name} actual ({actual} {unit}) exceeds max "
                    f"operating ({max_operating} {unit}), design ({design} {unit})"
                ),
                "severity": "critical",
                "verification": "numerical",
            }
        return None
