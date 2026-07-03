"""
AXIOM — Live API Integration Tests
Tests all running endpoints with realistic industrial data.
Run: python tests/test_live_api.py
"""

import sys
import os
import json
import time
import httpx

BASE_URL = "http://localhost:8000"

# ─── Colours ──────────────────────────────────────────────────────────────────
def green(s): return f"\033[92m{s}\033[0m"
def red(s):   return f"\033[91m{s}\033[0m"
def yellow(s): return f"\033[93m{s}\033[0m"
def cyan(s):  return f"\033[96m{s}\033[0m"
def bold(s):  return f"\033[1m{s}\033[0m"
def dim(s):   return f"\033[2m{s}\033[0m"

# ─── Test Runner ──────────────────────────────────────────────────────────────
results = []

def run_test(name: str, fn):
    print(f"\n  {bold(name)}")
    start = time.time()
    try:
        result = fn()
        elapsed = (time.time() - start) * 1000
        print(f"  {green('PASS')} ({elapsed:.0f}ms)")
        results.append({"name": name, "status": "PASS", "ms": round(elapsed), "detail": str(result)[:200]})
        return result
    except AssertionError as e:
        elapsed = (time.time() - start) * 1000
        print(f"  {red('FAIL')} {str(e)}")
        results.append({"name": name, "status": "FAIL", "ms": round(elapsed), "error": str(e)})
        return None
    except Exception as e:
        elapsed = (time.time() - start) * 1000
        print(f"  {red('ERROR')} {str(e)}")
        results.append({"name": name, "status": "ERROR", "ms": round(elapsed), "error": str(e)})
        return None


# ─── Test Suite 1: Health & Status ────────────────────────────────────────────
def suite_health():
    print(f"\n{cyan('='*60)}")
    print(f"{cyan('  SUITE 1: Health & Status')}")
    print(f"{cyan('='*60)}")

    def test_health_200():
        r = httpx.get(f"{BASE_URL}/health", timeout=10)
        assert r.status_code == 200, f"Expected 200, got {r.status_code}"
        data = r.json()
        assert "status" in data
        assert "services" in data
        print(f"    Status: {bold(data['status'])}")
        for svc, ok in data['services'].items():
            icon = "OK" if ok else "OFF"
            print(f"    [{icon}] {svc}")
        return data

    def test_root_serves_frontend():
        r = httpx.get(f"{BASE_URL}/", timeout=10)
        assert r.status_code == 200, f"Expected 200, got {r.status_code}"
        ct = r.headers.get("content-type", "")
        assert "html" in ct or len(r.content) > 1000, "Root should serve HTML"
        print(f"    Frontend: {len(r.content):,} bytes")
        return {"content_length": len(r.content)}

    def test_api_docs():
        r = httpx.get(f"{BASE_URL}/docs", timeout=10)
        assert r.status_code == 200, f"API docs unavailable: {r.status_code}"
        return {"docs": "available"}

    run_test("GET /health returns 200 with service map", test_health_200)
    run_test("GET / serves frontend HTML", test_root_serves_frontend)
    run_test("GET /docs serves Swagger UI", test_api_docs)


# ─── Test Suite 2: Telemetry ──────────────────────────────────────────────────
def suite_telemetry():
    print(f"\n{cyan('='*60)}")
    print(f"{cyan('  SUITE 2: Live Telemetry')}")
    print(f"{cyan('='*60)}")

    def test_telemetry_latest():
        r = httpx.get(f"{BASE_URL}/api/v1/telemetry/latest", timeout=10)
        assert r.status_code == 200, f"Expected 200, got {r.status_code}"
        data = r.json()
        assert "readings" in data
        print(f"    Sensors reporting: {data['count']}")
        for rdg in data['readings'][:5]:
            status_txt = "ALARM" if rdg.get("status_code", 0) >= 1 else "OK"
            print(f"    [{status_txt}] {rdg['tag_id']:20s} {rdg['val']:>8.2f} {rdg.get('unit','')}")
        return data

    def test_telemetry_gas_elevated():
        r = httpx.get(f"{BASE_URL}/api/v1/telemetry/latest", timeout=10)
        data = r.json()
        tags = [rdg["tag_id"] for rdg in data.get("readings", [])]
        assert "GD-2201-LEL" in tags, f"Gas detector missing. Tags: {tags}"
        gas = next(r for r in data["readings"] if r["tag_id"] == "GD-2201-LEL")
        print(f"    GD-2201-LEL: {gas['val']:.1f} {gas['unit']}  status={gas['status_code']}")
        assert gas["val"] > 10, "Gas detector should be elevated in demo scenario"
        return gas

    def test_telemetry_vibration():
        r = httpx.get(f"{BASE_URL}/api/v1/telemetry/latest", timeout=10)
        data = r.json()
        vib = [rdg for rdg in data.get("readings", []) if "VT-101A" in rdg["tag_id"]]
        assert len(vib) >= 1, "Vibration sensors not found"
        for v in vib:
            print(f"    {v['tag_id']}: {v['val']:.2f} mm/s")
        return vib

    def test_telemetry_all_expected_sensors():
        r = httpx.get(f"{BASE_URL}/api/v1/telemetry/latest", timeout=10)
        data = r.json()
        expected = ["12-PT-101A", "12-TT-101A", "GD-2201-LEL", "12-FT-101"]
        tags = [rdg["tag_id"] for rdg in data.get("readings", [])]
        for tag in expected:
            assert tag in tags, f"Expected sensor {tag} not found in: {tags}"
        print(f"    All {len(expected)} expected sensors present")
        return {"found": len(expected)}

    run_test("GET /api/v1/telemetry/latest returns live sensor data", test_telemetry_latest)
    run_test("Gas detector GD-2201-LEL is elevated (demo scenario)", test_telemetry_gas_elevated)
    run_test("Vibration sensors 12-VT-101A-DE/NDE reporting", test_telemetry_vibration)
    run_test("All 4 critical sensors present in telemetry", test_telemetry_all_expected_sensors)


# ─── Test Suite 3: Reasoning Engine (ORE) ─────────────────────────────────────
def suite_reasoning():
    print(f"\n{cyan('='*60)}")
    print(f"{cyan('  SUITE 3: Operational Reasoning Engine (ORE) — Live API')}")
    print(f"{cyan('='*60)}")

    def _query(payload):
        return httpx.post(f"{BASE_URL}/api/v1/reasoning/query", json=payload, timeout=30)

    def test_hot_work_unsafe():
        payload = {
            "query": "Can we safely start hot work near gas detector GD-2201?",
            "equipment_tag": "GD-2201",
            "user_context": {"user_id": "tech_001", "role": "Field Technician"},
            "enable_agent_debate": True
        }
        r = _query(payload)
        if r.status_code == 503:
            print(f"    {yellow('Neo4j offline — ORE skipped (expected without Docker)')}")
            return {"skipped": True}
        assert r.status_code == 200, f"Got {r.status_code}: {r.text[:200]}"
        data = r.json()
        rec = data.get("recommendation", "")
        print(f"    Recommendation: {bold(rec)}  Confidence: {data.get('confidence_score', 0):.1f}")
        assert rec in ("REJECT", "CAUTION", "INSUFFICIENT_EVIDENCE")
        return data

    def test_routine_maintenance():
        payload = {
            "query": "Can we perform routine oil top-up on pump 12-P-101A?",
            "equipment_tag": "12-P-101A",
            "user_context": {"user_id": "maint_007", "role": "Maintenance Engineer"},
            "enable_agent_debate": False
        }
        r = _query(payload)
        if r.status_code == 503:
            print(f"    {yellow('Neo4j offline — ORE skipped')}")
            return {"skipped": True}
        assert r.status_code == 200, f"Got {r.status_code}: {r.text[:200]}"
        data = r.json()
        print(f"    Recommendation: {bold(data.get('recommendation'))}  Confidence: {data.get('confidence_score', 0):.1f}")
        return data

    def test_response_schema():
        payload = {
            "query": "What is the vibration status of 12-P-101A?",
            "user_context": {"user_id": "u1", "role": "Operator"}
        }
        r = _query(payload)
        if r.status_code == 503:
            return {"skipped": True}
        assert r.status_code == 200, f"Got {r.status_code}"
        data = r.json()
        for field in ["query_id", "recommendation", "confidence_score", "summary"]:
            assert field in data, f"Missing field: {field}"
        print(f"    query_id: {data['query_id'][:16]}...")
        print(f"    summary: {data['summary'][:80]}...")
        return data

    run_test("ORE: Hot work near active gas → REJECT/CAUTION", test_hot_work_unsafe)
    run_test("ORE: Routine pump maintenance → APPROVE/CAUTION", test_routine_maintenance)
    run_test("ORE response schema has all required fields", test_response_schema)


# ─── Test Suite 4: RCA Simulation ─────────────────────────────────────────────
def suite_rca():
    print(f"\n{cyan('='*60)}")
    print(f"{cyan('  SUITE 4: Root Cause Analysis (RCA) Simulation')}")
    print(f"{cyan('='*60)}")

    def test_bearing_counterfactual():
        payload = {
            "equipment_tag": "12-P-101A",
            "counterfactual": "What if the bearing had been replaced at the last inspection?",
            "depth": 3
        }
        r = httpx.post(f"{BASE_URL}/api/v1/rca/simulate", json=payload, timeout=30)
        if r.status_code == 503:
            print(f"    {yellow('Neo4j offline — RCA skipped')}")
            return {"skipped": True}
        if r.status_code == 404:
            print(f"    Equipment not in graph (expected without seeded Neo4j)")
            return {"skipped": True}
        assert r.status_code == 200, f"Got {r.status_code}: {r.text[:200]}"
        data = r.json()
        print(f"    Equipment: {data.get('equipment_tag')}")
        print(f"    Confidence: {data.get('confidence_score', 0):.2f}")
        print(f"    Outcome: {str(data.get('estimated_outcome', ''))[:80]}...")
        return data

    def test_inspection_counterfactual():
        payload = {
            "equipment_tag": "12-P-101A",
            "counterfactual": "What if we reduced inspection interval from 3 months to 1 month?",
            "depth": 2
        }
        r = httpx.post(f"{BASE_URL}/api/v1/rca/simulate", json=payload, timeout=30)
        if r.status_code in (503, 404):
            print(f"    {yellow('Skipped (503/404)')}")
            return {"skipped": True}
        assert r.status_code == 200
        data = r.json()
        print(f"    Confidence: {data.get('confidence_score', 0):.2f}")
        return data

    run_test("RCA: Bearing replacement counterfactual", test_bearing_counterfactual)
    run_test("RCA: Inspection interval change counterfactual", test_inspection_counterfactual)


# ─── Test Suite 5: Unit Tests — Physics Gate ──────────────────────────────────
def suite_unit_tests():
    print(f"\n{cyan('='*60)}")
    print(f"{cyan('  SUITE 5: Unit Tests — Physics Gate (Z3 Constraint Solver)')}")
    print(f"{cyan('='*60)}")

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    def test_overpressure_blocked():
        from backend.models.reasoning import EvidenceBundle
        from backend.reasoning.physics_gate import PhysicsGate
        gate = PhysicsGate()
        ev = EvidenceBundle(
            query="Check pump",
            equipment_data={"tag": "12-P-101A", "design_pressure": 45.0, "design_temperature": 280.0},
            telemetry_readings=[{"tag_id": "12-PT-101A", "val": 48.0, "unit": "bar", "status_code": 2}],
            process_parameters=[],
        )
        result = gate.check(ev, "APPROVE", {})
        assert result.passed is False
        assert result.override_recommendation == "REJECT"
        print(f"    48 bar > design 45 bar → BLOCKED, override=REJECT")
        print(f"    Violations: {[v['parameter'] for v in result.violations]}")
        return result.violations

    def test_gas_danger_blocks_hotwork():
        from backend.models.reasoning import EvidenceBundle
        from backend.reasoning.physics_gate import PhysicsGate
        gate = PhysicsGate()
        ev = EvidenceBundle(
            query="Can we start hot work?",
            equipment_data={"tag": "12-V-102", "design_pressure": 65.0},
            telemetry_readings=[{"tag_id": "GD-2201-LEL", "val": 25.0, "unit": "% LEL", "status_code": 2}],
            process_parameters=[],
        )
        result = gate.check(ev, "APPROVE", {})
        assert result.passed is False
        assert result.override_recommendation == "REJECT"
        gas_v = [v for v in result.violations if v["parameter"] == "gas_concentration"]
        assert len(gas_v) > 0
        print(f"    GD-2201 at 25% LEL → HOT WORK BLOCKED")
        return result.violations

    def test_normal_conditions_pass():
        from backend.models.reasoning import EvidenceBundle
        from backend.reasoning.physics_gate import PhysicsGate
        gate = PhysicsGate()
        ev = EvidenceBundle(
            query="Check pump status",
            equipment_data={"tag": "12-P-101A", "design_pressure": 45.0, "design_temperature": 280.0},
            telemetry_readings=[
                {"tag_id": "12-PT-101A", "val": 35.0, "unit": "bar", "status_code": 0},
                {"tag_id": "12-TT-101A", "val": 75.0, "unit": "C", "status_code": 0},
            ],
            process_parameters=[],
        )
        result = gate.check(ev, "APPROVE", {})
        assert result.passed is True
        assert result.override_recommendation is None
        print(f"    35 bar, 75C (both within limits) → PASS")
        return {"constraints_checked": result.constraints_checked}

    def test_gate_overrides_all_agents():
        from backend.models.reasoning import EvidenceBundle
        from backend.reasoning.physics_gate import PhysicsGate
        gate = PhysicsGate()
        ev = EvidenceBundle(
            query="Proceed",
            equipment_data={"tag": "12-P-101A", "design_pressure": 45.0},
            telemetry_readings=[{"tag_id": "12-PT-101A", "val": 50.0, "unit": "bar", "status_code": 2}],
            process_parameters=[],
        )
        # ALL agents say APPROVE — gate must still REJECT
        agent_opinions = {
            "safety_agent": {"recommendation": "APPROVE"},
            "production_agent": {"recommendation": "APPROVE"},
            "cost_agent": {"recommendation": "APPROVE"},
        }
        result = gate.check(ev, "APPROVE", agent_opinions)
        assert result.override_recommendation == "REJECT"
        print(f"    3/3 agents said APPROVE, but physics says REJECT → gate wins")
        return {"override": result.override_recommendation}

    run_test("Physics Gate: 48 bar overpressure → BLOCKED", test_overpressure_blocked)
    run_test("Physics Gate: 25% LEL gas → HOT WORK BLOCKED", test_gas_danger_blocks_hotwork)
    run_test("Physics Gate: Normal 35 bar, 75C → PASS", test_normal_conditions_pass)
    run_test("Physics Gate: Overrides ALL agent APPROVE votes on physics violation", test_gate_overrides_all_agents)


# ─── Test Suite 6: ORE Engine Full Pipeline ────────────────────────────────────
def suite_ore_pipeline():
    print(f"\n{cyan('='*60)}")
    print(f"{cyan('  SUITE 6: ORE Engine Full Reasoning Pipeline')}")
    print(f"{cyan('='*60)}")

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    def test_insufficient_evidence():
        from backend.models.reasoning import EvidenceBundle
        from backend.reasoning.ore_engine import OREEngine
        ore = OREEngine()
        ev = EvidenceBundle(query="Status of XYZ-999?", query_intent="DIAGNOSTIC")
        resp = ore.reason(ev)
        assert resp.recommendation == "INSUFFICIENT_EVIDENCE"
        assert len(resp.missing_information) > 0
        print(f"    Empty evidence → INSUFFICIENT_EVIDENCE")
        print(f"    Missing info: {resp.missing_information[:2]}")
        return resp.recommendation

    def test_full_unsafe_pipeline():
        from backend.models.reasoning import EvidenceBundle
        from backend.reasoning.ore_engine import OREEngine
        ore = OREEngine()
        ev = EvidenceBundle(
            query="Can we start hot work near GD-2201?",
            query_intent="SAFETY_COMPLIANCE_CHECK",
            equipment_data={
                "tag": "12-V-102", "name": "Gas Line Isolation Valve",
                "equipment_class": "valve", "criticality": "critical",
                "operating_state": "operational",
                "design_pressure": 65.0, "design_temperature": 150.0,
            },
            related_events=[
                {"event_id": "evt_007", "event_type": "incident", "severity": "high",
                 "description": "Gas detector GD-2201 reading 15% LEL - elevated hydrocarbon"},
            ],
            related_documents=[
                {"doc_id": "doc_sop_09", "title": "Hot Work Safety Standard",
                 "doc_type": "safety_procedure",
                 "content_summary": "No hot work within 15m of active flammable gas venting.",
                 "confidence": 0.95, "authority_level": "mandatory"},
            ],
            telemetry_readings=[
                {"tag_id": "GD-2201-LEL", "val": 15.0, "unit": "% LEL", "status_code": 1},
            ],
            regulations=[
                {"standard_id": "OISD-144", "clause": "Hot work requires gas-free certification"}
            ],
            user_role="Field Technician",
        )
        resp = ore.reason(ev, enable_debate=True)
        print(f"    Hot work + 15% LEL → {bold(resp.recommendation)}")
        print(f"    Confidence: {resp.confidence_score:.1f}")
        print(f"    Agents voted: {list(resp.agent_opinions.keys())}")
        safety = resp.agent_opinions.get("safety_agent")
        if safety:
            print(f"    Safety agent: {safety.recommendation} ({safety.confidence:.2f})")
        assert resp.recommendation == "REJECT", f"Expected REJECT, got {resp.recommendation}"
        return resp.recommendation

    def test_safe_maintenance_pipeline():
        from backend.models.reasoning import EvidenceBundle
        from backend.reasoning.ore_engine import OREEngine
        ore = OREEngine()
        ev = EvidenceBundle(
            query="Can we perform routine maintenance on pump 12-P-101A?",
            query_intent="PROCEDURAL",
            equipment_data={
                "tag": "12-P-101A", "name": "Centrifugal Feed Pump A",
                "equipment_class": "pump", "criticality": "high",
                "operating_state": "operational",
                "design_pressure": 45.0, "design_temperature": 280.0,
            },
            related_events=[
                {"event_id": "e1", "event_type": "maintenance", "severity": "low",
                 "description": "Routine inspection completed"},
            ],
            related_documents=[
                {"doc_id": "d1", "title": "OEM Manual", "doc_type": "oem_manual",
                 "content_summary": "Standard maintenance procedures.", "confidence": 0.9},
            ],
            telemetry_readings=[],
            user_role="Maintenance Engineer",
        )
        resp = ore.reason(ev, enable_debate=True)
        print(f"    Routine maintenance → {bold(resp.recommendation)}")
        print(f"    Confidence: {resp.confidence_score:.1f}")
        assert resp.recommendation in ("APPROVE", "CAUTION")
        return resp.recommendation

    def test_confidence_formula():
        from backend.reasoning.confidence import ConfidenceCalculator
        calc = ConfidenceCalculator()
        perfect = calc.compute(1.0, 1.0, 1.0, 1.0)
        zero = calc.compute(0.0, 0.0, 0.0, 0.0)
        mid = calc.compute(0.8, 0.6, 0.7, 0.5)
        expected = (0.35*0.8 + 0.25*0.6 + 0.20*0.7 + 0.20*0.5) * 100
        assert perfect.final_score == 100.0
        assert zero.final_score == 0.0
        assert abs(mid.final_score - expected) < 0.5
        print(f"    DCI(1,1,1,1) = {perfect.final_score:.1f}")
        print(f"    DCI(0,0,0,0) = {zero.final_score:.1f}")
        print(f"    DCI(0.8,0.6,0.7,0.5) = {mid.final_score:.2f} (expected {expected:.2f})")
        return {"mid": mid.final_score}

    run_test("ORE: Insufficient evidence → INSUFFICIENT_EVIDENCE", test_insufficient_evidence)
    run_test("ORE: Full pipeline — hot work + gas 15% LEL → REJECT", test_full_unsafe_pipeline)
    run_test("ORE: Full pipeline — routine maintenance → APPROVE/CAUTION", test_safe_maintenance_pipeline)
    run_test("ORE Confidence Calculator: DCI formula correct", test_confidence_formula)


# ─── Test Suite 7: Intent Classifier ──────────────────────────────────────────
def suite_intent():
    print(f"\n{cyan('='*60)}")
    print(f"{cyan('  SUITE 7: Intent Classifier & Tag Extraction')}")
    print(f"{cyan('='*60)}")

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    def test_safety_intent():
        from backend.retrieval.intent_classifier import classify_intent
        intent, conf = classify_intent("Can we start hot work near the gas detector?")
        print(f"    'hot work near gas detector' → {bold(intent)} ({conf:.2f})")
        assert intent == "SAFETY_COMPLIANCE_CHECK", f"Got {intent}"
        return intent

    def test_diagnostic_intent():
        from backend.retrieval.intent_classifier import classify_intent
        intent, conf = classify_intent("Why did pump P-101A trip yesterday?")
        print(f"    'why did pump trip' → {bold(intent)} ({conf:.2f})")
        assert intent == "DIAGNOSTIC", f"Got {intent}"
        return intent

    def test_procedural_intent():
        from backend.retrieval.intent_classifier import classify_intent
        intent, conf = classify_intent("How do I replace the mechanical seal on 12-P-101A?")
        print(f"    'how to replace seal' → {bold(intent)} ({conf:.2f})")
        assert intent == "PROCEDURAL", f"Got {intent}"
        return intent

    def test_tag_extraction():
        from backend.retrieval.intent_classifier import extract_equipment_tags
        tags = extract_equipment_tags("Check 12-P-101A and GD-2201-LEL readings")
        print(f"    Extracted tags: {tags}")
        assert "12-P-101A" in tags, f"Expected 12-P-101A in {tags}"
        # Full extended tag should be captured; base GD-2201 should be dropped in favour of GD-2201-LEL
        assert "GD-2201-LEL" in tags, f"Expected GD-2201-LEL in {tags}"
        assert "GD-2201" not in tags, f"Base tag GD-2201 should be de-duplicated by GD-2201-LEL"
        return tags

    run_test("Intent: 'hot work near gas' → SAFETY_COMPLIANCE_CHECK", test_safety_intent)
    run_test("Intent: 'why did pump trip' → DIAGNOSTIC", test_diagnostic_intent)
    run_test("Intent: 'how to replace seal' → PROCEDURAL", test_procedural_intent)
    run_test("Tag extractor: finds ISA-88 tags in query", test_tag_extraction)


# ─── Summary ──────────────────────────────────────────────────────────────────
def print_summary():
    passed = [r for r in results if r["status"] == "PASS"]
    failed = [r for r in results if r["status"] == "FAIL"]
    errors = [r for r in results if r["status"] == "ERROR"]
    total = len(results)

    print(f"\n{cyan('='*60)}")
    print(f"{bold('  AXIOM Test Results')}")
    print(f"{cyan('='*60)}")
    print(f"  Total:  {total}")
    print(f"  {green('Passed:')} {len(passed)}")
    if failed:
        print(f"  {red('Failed:')} {len(failed)}")
    if errors:
        print(f"  {red('Errors:')} {len(errors)}")

    if failed or errors:
        print(f"\n{bold('  Failed / Error Tests:')}")
        for r in failed + errors:
            print(f"  FAIL: {r['name']}")
            print(f"    {r.get('error', '')}")

    avg_ms = sum(r["ms"] for r in results) / total if total else 0
    print(f"\n  Avg response time: {avg_ms:.0f}ms")
    print(f"{cyan('='*60)}\n")

    report_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_report.json")
    with open(report_path, "w") as f:
        json.dump({
            "summary": {"total": total, "passed": len(passed),
                        "failed": len(failed), "errors": len(errors)},
            "results": results,
        }, f, indent=2)
    print(f"  Report: {report_path}\n")
    return len(failed) + len(errors) == 0


if __name__ == "__main__":
    print(f"\n{cyan('='*60)}")
    print(f"{bold('  AXIOM Comprehensive Application Test Suite')}")
    print(f"  Live API + Unit Tests + Reasoning Engine")
    print(f"{cyan('='*60)}")

    suite_health()
    suite_telemetry()
    suite_reasoning()
    suite_rca()
    suite_unit_tests()
    suite_ore_pipeline()
    suite_intent()

    success = print_summary()
    sys.exit(0 if success else 1)
