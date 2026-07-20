"""
AXIOM — In-Memory Mock Graph Driver
Provides realistic demo data when Neo4j is unavailable.
Used as a drop-in replacement for Neo4jDriver during offline/demo mode.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import random

logger = logging.getLogger("axiom.mock_graph")


class MockNeo4jDriver:
    """
    In-memory knowledge graph with realistic industrial demo data.
    Mirrors the full Neo4jDriver interface.
    """

    def __init__(self):
        self._equipment = {
            "12-P-101A": {
                "tag": "12-P-101A", "name": "Crude Oil Transfer Pump A",
                "equipment_class": "pump", "criticality": "critical",
                "operating_state": "operational", "location": "Unit 12, Pump House A",
                "design_pressure": 45.0, "design_temperature": 280.0,
                "max_flow_rate": 380.0, "manufacturer": "Sulzer",
                "model": "CPE 350-500", "commissioned_date": "2019-03-15",
            },
            "12-P-101B": {
                "tag": "12-P-101B", "name": "Crude Oil Transfer Pump B (Standby)",
                "equipment_class": "pump", "criticality": "critical",
                "operating_state": "standby", "location": "Unit 12, Pump House A",
                "design_pressure": 45.0, "design_temperature": 280.0,
                "max_flow_rate": 380.0, "manufacturer": "Sulzer",
                "model": "CPE 350-500", "commissioned_date": "2019-03-15",
            },
            "12-V-102": {
                "tag": "12-V-102", "name": "Gas Line Isolation Valve",
                "equipment_class": "valve", "criticality": "critical",
                "operating_state": "operational", "location": "Unit 12, Pipe Rack",
                "design_pressure": 65.0, "design_temperature": 150.0,
            },
            "12-K-401": {
                "tag": "12-K-401", "name": "Process Air Compressor",
                "equipment_class": "compressor", "criticality": "high",
                "operating_state": "operational", "location": "Utility Block C",
                "design_pressure": 8.5, "design_temperature": 180.0,
                "manufacturer": "Atlas Copco", "model": "GA 160+ VSD",
            },
            "GD-2201": {
                "tag": "GD-2201", "name": "HC Gas Detector — Pipe Rack Level 2",
                "equipment_class": "instrument", "criticality": "critical",
                "operating_state": "operational", "location": "Unit 12, Pipe Rack Level 2",
            },
            "12-HE-301": {
                "tag": "12-HE-301", "name": "Crude Preheat Exchanger",
                "equipment_class": "heat_exchanger", "criticality": "high",
                "operating_state": "operational", "location": "Unit 12",
                "design_pressure": 35.0, "design_temperature": 320.0,
            },
            "12-TK-101": {
                "tag": "12-TK-101", "name": "Crude Oil Storage Tank",
                "equipment_class": "vessel", "criticality": "high",
                "operating_state": "operational", "location": "Tank Farm A",
                "design_pressure": 0.5, "design_temperature": 80.0,
            },
            "12-FV-201": {
                "tag": "12-FV-201", "name": "Flow Control Valve",
                "equipment_class": "control_valve", "criticality": "medium",
                "operating_state": "operational", "location": "Unit 12",
                "design_pressure": 45.0,
            },
        }

        now = datetime.utcnow()
        self._events = {
            "12-P-101A": [
                {
                    "event_id": "evt_001", "event_type": "incident", "severity": "high",
                    "description": "High vibration trip — DE bearing temperature 112°C. Pump tripped on VT-101A-DE reaching 14.2 mm/s. Oil analysis confirmed bearing lubrication failure.",
                    "root_cause": "Bearing lubrication failure — oil supply line restriction",
                    "corrective_action": "Replaced DE bearing assembly, flushed lubrication lines, replaced oil supply filter",
                    "performed_by": "Mohammed Al-Rashidi", "supervisor": "Vikram Singh",
                    "timestamp": (now - timedelta(days=45)).isoformat(),
                    "linked_equipment": "12-P-101A",
                },
                {
                    "event_id": "evt_002", "event_type": "incident", "severity": "high",
                    "description": "Second trip event — NDE bearing failure 30 days after first incident. Vibration reached 12.8 mm/s on NDE. Root cause analysis confirmed propagation from initial DE bearing failure.",
                    "root_cause": "NDE bearing wear — undetected during first corrective action",
                    "corrective_action": "Full bearing replacement both ends. Alignment check performed. Vibration monitoring interval reduced to weekly.",
                    "performed_by": "Ahmed Hassan", "supervisor": "Vikram Singh",
                    "timestamp": (now - timedelta(days=15)).isoformat(),
                    "linked_equipment": "12-P-101A",
                },
                {
                    "event_id": "evt_003", "event_type": "maintenance", "severity": "low",
                    "description": "Routine PM — lubrication top-up, coupling check, seal inspection. All parameters within limits.",
                    "corrective_action": "Lubrication topped up, coupling bolts retorqued to OEM spec 85 Nm",
                    "performed_by": "Sanjay Patel",
                    "timestamp": (now - timedelta(days=90)).isoformat(),
                    "linked_equipment": "12-P-101A",
                },
                {
                    "event_id": "evt_004", "event_type": "inspection", "severity": "low",
                    "description": "Annual statutory inspection — NDT thickness measurement, pressure test, seal integrity check. API 610 inspection checklist completed.",
                    "performed_by": "Third-party Inspector (Intertek)",
                    "timestamp": (now - timedelta(days=180)).isoformat(),
                    "linked_equipment": "12-P-101A",
                },
            ],
            "12-V-102": [
                {
                    "event_id": "evt_007", "event_type": "incident", "severity": "critical",
                    "description": "Gas detector GD-2201 reading 15% LEL — elevated hydrocarbon concentration in Pipe Rack Level 2. Hot work permit suspended. Area evacuated.",
                    "root_cause": "Suspected flange leak at 12-V-102 upstream connection",
                    "corrective_action": "Area barricaded. Portable gas monitors deployed. Maintenance standby awaiting safe condition.",
                    "performed_by": "Shift Supervisor",
                    "timestamp": (now - timedelta(hours=6)).isoformat(),
                    "linked_equipment": "12-V-102",
                },
            ],
            "12-K-401": [
                {
                    "event_id": "evt_010", "event_type": "maintenance", "severity": "medium",
                    "description": "Air filter replacement and intercooler cleaning. Compressor delivery pressure drop of 0.3 bar observed — traced to fouled intercooler tubes.",
                    "corrective_action": "Intercooler cleaned (hydrojet). Air intake filters replaced. Pressure drop resolved.",
                    "performed_by": "Rajesh Kumar",
                    "timestamp": (now - timedelta(days=30)).isoformat(),
                    "linked_equipment": "12-K-401",
                },
                {
                    "event_id": "evt_011", "event_type": "inspection", "severity": "low",
                    "description": "Vibration survey — all measurement points within ISO 10816-3 Band A limits. No corrective action required.",
                    "performed_by": "Condition Monitoring Team",
                    "timestamp": (now - timedelta(days=14)).isoformat(),
                    "linked_equipment": "12-K-401",
                },
            ],
        }

        self._documents = [
            {
                "doc_id": "doc_oem_pump_manual", "title": "Sulzer CPE 350 OEM Maintenance Manual",
                "doc_type": "oem_manual", "version": "Rev 3.1",
                "content_summary": "Bearing replacement interval: 18,000 operating hours or 36 months (whichever first). Max operating pressure 42 bar. Revised maximum operating pressure reduced from 42 bar to 38 bar following field failure analysis at similar installations.",
                "authority_level": "mandatory", "confidence": 0.95,
            },
            {
                "doc_id": "doc_safety_sop_09", "title": "Hot Work Safety Standard SOP-HSE-009",
                "doc_type": "safety_procedure", "version": "Rev 2.4",
                "content_summary": "No hot work shall be permitted within 15 meters of an active flammable gas venting point. Gas-free certificate mandatory before hot work commencement. Gas reading must be below 5% LEL for minimum 30 minutes.",
                "authority_level": "mandatory", "confidence": 0.98,
            },
            {
                "doc_id": "doc_oem_bulletin_2024_03", "title": "Sulzer Technical Bulletin TB-2024-03",
                "doc_type": "oem_manual", "version": "Rev 1.0",
                "content_summary": "URGENT: Revised maximum operating pressure for CPE 350 series pumps. Reduced from 42 bar to 38 bar following field failure analysis. All operators must update operating procedures immediately.",
                "authority_level": "mandatory", "confidence": 0.99,
            },
            {
                "doc_id": "doc_piping_spec_b31_3", "title": "ASME B31.3 Process Piping Compliance Checklist",
                "doc_type": "regulation", "version": "2022 Edition",
                "content_summary": "Pressure testing requirements: hydrostatic test at 1.5× design pressure. Minimum wall thickness calculations for elevated temperature service.",
                "authority_level": "regulatory", "confidence": 0.90,
            },
            {
                "doc_id": "doc_pm_schedule_2024", "title": "Preventive Maintenance Schedule 2024",
                "doc_type": "work_order", "version": "Rev 1",
                "content_summary": "PM schedule for all rotating equipment in Unit 12. Pump 12-P-101A: quarterly lubrication, bi-annual vibration analysis, annual statutory inspection.",
                "authority_level": "standard", "confidence": 0.85,
            },
        ]

        self._regulations = [
            {
                "standard_id": "OISD-144",
                "clause": "Hot work requires gas-free certificate. Gas level < 5% LEL for 30 min.",
                "compliance_status": "active",
            },
            {
                "standard_id": "IS-5572",
                "clause": "Minimum safe distance from hydrocarbon source: 15 meters for hot work.",
                "compliance_status": "active",
            },
        ]

        self._failure_modes = {
            "12-P-101A": [
                {"mode": "Bearing failure", "iso_code": "BRG", "probability": 0.35, "consequence": "pump_trip"},
                {"mode": "Seal leakage", "iso_code": "SL", "probability": 0.20, "consequence": "process_leak"},
                {"mode": "Impeller wear", "iso_code": "IMP", "probability": 0.15, "consequence": "reduced_flow"},
                {"mode": "Coupling failure", "iso_code": "CPL", "probability": 0.10, "consequence": "pump_trip"},
            ],
            "12-K-401": [
                {"mode": "Valve leakage", "iso_code": "VLV", "probability": 0.25, "consequence": "capacity_loss"},
                {"mode": "Intercooler fouling", "iso_code": "FLG", "probability": 0.30, "consequence": "reduced_pressure"},
                {"mode": "Motor overheating", "iso_code": "OHT", "probability": 0.15, "consequence": "trip"},
            ],
        }

        self._contradictions = [
            {
                "field": "max_operating_pressure",
                "older_title": "Sulzer CPE 350 OEM Maintenance Manual (Rev 3.1)",
                "newer_title": "Sulzer Technical Bulletin TB-2024-03",
                "old_value": "42 bar",
                "new_value": "38 bar",
                "older_doc_id": "doc_oem_pump_manual",
                "newer_doc_id": "doc_oem_bulletin_2024_03",
                "reason": "OEM revised limit after field failures",
            }
        ]

        self._parameters = {
            "12-P-101A": [
                {"name": "discharge_pressure", "normal_max": 40.0, "alarm_high": 42.0, "unit": "bar"},
                {"name": "suction_pressure", "normal_max": 3.5, "alarm_high": 4.0, "unit": "bar"},
                {"name": "vibration_DE", "normal_max": 7.1, "alarm_high": 11.0, "unit": "mm/s"},
                {"name": "bearing_temperature_DE", "normal_max": 85.0, "alarm_high": 100.0, "unit": "°C"},
            ],
        }

        logger.info("MockNeo4jDriver initialized with demo knowledge graph")

    def verify_connectivity(self) -> bool:
        return True

    def close(self):
        pass

    def get_equipment(self, tag: str) -> Optional[Dict]:
        return self._equipment.get(tag)

    def get_all_equipment(self) -> List[Dict]:
        return list(self._equipment.values())

    def get_equipment_topology(self, tag: str) -> Dict:
        eq = self._equipment.get(tag)
        if not eq:
            return {"equipment": None, "connections": []}
        connections = []
        for other_tag, other_eq in self._equipment.items():
            if other_tag != tag and other_eq.get("equipment_class") in ("pump", "valve", "control_valve"):
                connections.append({"tag": other_tag, "name": other_eq["name"], "relationship": "CONNECTED_TO"})
        return {"equipment": eq, "connections": connections[:3]}

    def get_equipment_timeline(self, tag: str, limit: int = 50) -> List[Dict]:
        events = self._events.get(tag, [])
        return sorted(events, key=lambda e: e.get("timestamp", ""), reverse=True)[:limit]

    def get_related_documents(self, tag: str) -> List[Dict]:
        return self._documents[:4]

    def get_equipment_parameters(self, tag: str) -> List[Dict]:
        return self._parameters.get(tag, [])

    def get_equipment_failure_modes(self, tag: str) -> List[Dict]:
        return self._failure_modes.get(tag, [])

    def get_applicable_regulations(self, tag: str) -> List[Dict]:
        """Get regulations applicable to an equipment tag."""
        return self._regulations

    def get_contradictions(self) -> List[Dict]:
        return self._contradictions

    def get_graph_stats(self) -> Dict:
        total_events = sum(len(v) for v in self._events.values())
        return {
            "equipment": len(self._equipment),
            "document": len(self._documents),
            "event": total_events,
            "regulation": len(self._regulations),
            "person": 6,
            "relationships": len(self._equipment) * 3 + len(self._documents) * 2 + total_events,
        }

    def search_equipment_fulltext(self, query: str, limit: int = 10) -> List[Dict]:
        """Full-text search across equipment nodes (mock)."""
        query_lower = query.lower()
        results = []
        for eq in self._equipment.values():
            tag = eq.get("tag", "").lower()
            name = eq.get("name", "").lower()
            desc = eq.get("description", "").lower()
            if query_lower in tag or query_lower in name or query_lower in desc:
                results.append({**eq, "search_score": 1.0})
        # Also partial match
        if not results:
            for eq in self._equipment.values():
                for word in query_lower.split():
                    if len(word) > 2 and (word in eq.get("name", "").lower() or word in eq.get("tag", "").lower()):
                        results.append({**eq, "search_score": 0.5})
                        break
        return results[:limit]

    def search_documents_fulltext(self, query: str, limit: int = 10) -> List[Dict]:
        """Full-text search across document nodes (mock)."""
        query_lower = query.lower()
        results = []
        for doc in self._documents:
            title = doc.get("title", "").lower()
            summary = doc.get("content_summary", "").lower()
            if any(word in title or word in summary for word in query_lower.split() if len(word) > 2):
                results.append({**doc, "search_score": 0.7})
        return results[:limit]

    def get_documents_for_query(self, query: str, tag: Optional[str] = None) -> List[Dict]:
        query_lower = query.lower()
        scored = []
        for doc in self._documents:
            score = 0.5
            summary = doc.get("content_summary", "").lower()
            title = doc.get("title", "").lower()
            for word in query_lower.split():
                if word in summary or word in title:
                    score += 0.1
            scored.append({**doc, "confidence": min(score, 0.99), "rerank_score": min(score, 0.99)})
        return sorted(scored, key=lambda d: d["confidence"], reverse=True)[:4]

    def get_events_for_tag(self, tag: str) -> List[Dict]:
        return self._events.get(tag, [])

    def get_regulations_for_query(self, query: str) -> List[Dict]:
        query_lower = query.lower()
        if any(w in query_lower for w in ["hot work", "gas", "fire", "permit", "isolat"]):
            return self._regulations
        return []

    def run_cypher(self, query: str, params: Dict = None) -> List[Dict]:
        return []

