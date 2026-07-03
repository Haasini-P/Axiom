"""
AXIOM Seed Script — Populates Neo4j with realistic demo data
Run: python -m db_init.seed.seed_graph
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from neo4j import GraphDatabase
from datetime import datetime, timedelta
import random

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "axiom_pass_2024")


def seed_graph(driver):
    """Seed the knowledge graph with realistic industrial plant data."""
    with driver.session() as session:
        # Clear existing data
        session.run("MATCH (n) DETACH DELETE n")

        # ============================================================
        # Equipment Nodes (CFIHOS tagged)
        # ============================================================
        equipment = [
            {"tag": "12-P-101A", "name": "Centrifugal Feed Pump A", "equipment_class": "pump",
             "location": "Unit 12 - Crude Distillation", "parent_system": "Feed System",
             "install_date": "2018-03-15", "operating_state": "operational", "criticality": "high",
             "description": "Main crude feed pump, 2-stage centrifugal, 350 m3/h capacity",
             "oem_manufacturer": "Sulzer", "design_pressure": 45.0, "design_temperature": 280.0, "max_flow_rate": 380.0},
            {"tag": "12-P-101B", "name": "Centrifugal Feed Pump B (Standby)", "equipment_class": "pump",
             "location": "Unit 12 - Crude Distillation", "parent_system": "Feed System",
             "install_date": "2018-03-15", "operating_state": "standby", "criticality": "high",
             "description": "Standby crude feed pump, identical to 12-P-101A",
             "oem_manufacturer": "Sulzer", "design_pressure": 45.0, "design_temperature": 280.0, "max_flow_rate": 380.0},
            {"tag": "12-V-102", "name": "Gas Line Isolation Valve", "equipment_class": "valve",
             "location": "Unit 12 - Gas Processing", "parent_system": "Gas Distribution",
             "install_date": "2016-07-22", "operating_state": "operational", "criticality": "critical",
             "description": "16-inch gate valve on main gas header, manual isolation",
             "oem_manufacturer": "Cameron", "design_pressure": 65.0, "design_temperature": 150.0, "max_flow_rate": 500.0},
            {"tag": "12-V-105", "name": "Bypass Valve - Gas Vent", "equipment_class": "valve",
             "location": "Unit 12 - Gas Processing", "parent_system": "Gas Distribution",
             "install_date": "2016-07-22", "operating_state": "operational", "criticality": "high",
             "description": "8-inch bypass valve for emergency gas venting",
             "oem_manufacturer": "Cameron", "design_pressure": 40.0, "design_temperature": 120.0, "max_flow_rate": 200.0},
            {"tag": "12-C-201", "name": "Atmospheric Distillation Column", "equipment_class": "column",
             "location": "Unit 12 - Crude Distillation", "parent_system": "Distillation Train",
             "install_date": "2015-01-10", "operating_state": "operational", "criticality": "critical",
             "description": "Main crude atmospheric distillation column, 42 trays",
             "oem_manufacturer": "L&T Process", "design_pressure": 3.5, "design_temperature": 370.0, "max_flow_rate": 1200.0},
            {"tag": "12-E-301", "name": "Crude Preheater Exchanger", "equipment_class": "heat_exchanger",
             "location": "Unit 12 - Crude Distillation", "parent_system": "Feed Preheat Train",
             "install_date": "2015-01-10", "operating_state": "operational", "criticality": "medium",
             "description": "Shell & tube heat exchanger, crude preheat duty 18 MW",
             "oem_manufacturer": "BHEL", "design_pressure": 25.0, "design_temperature": 320.0, "max_flow_rate": 400.0},
            {"tag": "GD-2201", "name": "Gas Detector - Zone 12A", "equipment_class": "instrument",
             "location": "Unit 12 - Gas Processing", "parent_system": "Safety Instrumented System",
             "install_date": "2020-06-01", "operating_state": "operational", "criticality": "critical",
             "description": "Catalytic bead gas detector, LEL monitoring for Unit 12 gas area",
             "oem_manufacturer": "Honeywell", "design_pressure": None, "design_temperature": None, "max_flow_rate": None},
            {"tag": "12-K-401", "name": "Gas Compressor Stage 1", "equipment_class": "compressor",
             "location": "Unit 12 - Gas Compression", "parent_system": "Gas Compression Train",
             "install_date": "2017-09-12", "operating_state": "operational", "criticality": "high",
             "description": "Reciprocating gas compressor, 2500 kW, discharge to fuel gas system",
             "oem_manufacturer": "Dresser-Rand", "design_pressure": 35.0, "design_temperature": 180.0, "max_flow_rate": 800.0},
        ]

        for eq in equipment:
            session.run("""
                CREATE (e:Equipment {
                    tag: $tag, name: $name, equipment_class: $equipment_class,
                    location: $location, parent_system: $parent_system,
                    install_date: $install_date, operating_state: $operating_state,
                    criticality: $criticality, description: $description,
                    oem_manufacturer: $oem_manufacturer,
                    design_pressure: $design_pressure, design_temperature: $design_temperature,
                    max_flow_rate: $max_flow_rate,
                    freshness_score: 0.85, last_reviewed: datetime()
                })
            """, **eq)

        # Equipment hierarchy (PART_OF)
        hierarchy = [
            ("12-P-101A", "Feed System"), ("12-P-101B", "Feed System"),
            ("12-V-102", "Gas Distribution"), ("12-V-105", "Gas Distribution"),
            ("12-C-201", "Distillation Train"), ("12-E-301", "Feed Preheat Train"),
            ("GD-2201", "Safety Instrumented System"), ("12-K-401", "Gas Compression Train"),
        ]
        for child_tag, parent in hierarchy:
            session.run("""
                MATCH (child:Equipment {tag: $child_tag})
                MATCH (parent:Equipment)
                WHERE parent.parent_system = $parent AND parent.tag <> $child_tag
                CREATE (child)-[:PART_OF {relationship_type: 'system_hierarchy'}]->(parent)
            """, child_tag=child_tag, parent=parent)

        # Physical connections
        connections = [
            ("12-P-101A", "12-E-301", "feeds_to"),
            ("12-P-101B", "12-E-301", "feeds_to"),
            ("12-E-301", "12-C-201", "feeds_to"),
            ("12-V-102", "12-V-105", "bypass_of"),
            ("GD-2201", "12-V-102", "monitors"),
        ]
        for src, tgt, conn_type in connections:
            session.run("""
                MATCH (a:Equipment {tag: $src}), (b:Equipment {tag: $tgt})
                CREATE (a)-[:CONNECTED_TO {connection_type: $conn_type}]->(b)
            """, src=src, tgt=tgt, conn_type=conn_type)

        # ============================================================
        # Document Nodes
        # ============================================================
        documents = [
            {"doc_id": "doc_safety_sop_09", "title": "Hot Work Safety Standard", "filename": "Hot_Work_Safety_Standard.pdf",
             "hash": "a1b2c3d4e5f6", "doc_type": "safety_procedure", "source_system": "SharePoint",
             "version": "3.2", "authority_level": "mandatory",
             "content_summary": "Defines all hot work permit requirements including gas testing, fire watch, and distance limits from flammable sources. No hot work shall be permitted within 15 meters of an active flammable gas venting point."},
            {"doc_id": "doc_oem_sulzer_p101", "title": "Sulzer Pump P-101 Operations Manual", "filename": "Sulzer_P101_OEM_Manual.pdf",
             "hash": "b2c3d4e5f6a7", "doc_type": "oem_manual", "source_system": "Engineering Vault",
             "version": "2.1", "authority_level": "reference",
             "content_summary": "Complete OEM operations, maintenance, and troubleshooting manual for Sulzer centrifugal pump model CPE 350. Maximum operating pressure 42 bar. Bearing replacement interval: 18000 operating hours."},
            {"doc_id": "doc_wo_2024_1847", "title": "Work Order #1847 - Pump P-101A Bearing Replacement",
             "filename": "WO_1847_P101A_Bearing.pdf", "hash": "c3d4e5f6a7b8", "doc_type": "work_order",
             "source_system": "SAP PM", "version": "1.0", "authority_level": "standard",
             "content_summary": "Emergency bearing replacement on 12-P-101A after excessive vibration detected. DE bearing replaced with SKF 6320. NDE bearing within tolerance. Root cause: insufficient lubrication due to blocked grease line."},
            {"doc_id": "doc_wo_2024_1923", "title": "Work Order #1923 - Pump P-101A Second Trip Investigation",
             "filename": "WO_1923_P101A_Trip.pdf", "hash": "d4e5f6a7b8c9", "doc_type": "work_order",
             "source_system": "SAP PM", "version": "1.0", "authority_level": "standard",
             "content_summary": "Second trip of 12-P-101A within 30 days. Vibration levels 12.5 mm/s (alarm at 11.0). Investigation found NDE bearing deterioration, likely from same root cause as WO-1847. Recommend full bearing set replacement."},
            {"doc_id": "doc_insp_2024_q2", "title": "Q2 2024 Inspection Report - Unit 12 Rotating Equipment",
             "filename": "Q2_2024_Rotating_Equipment_Inspection.pdf", "hash": "e5f6a7b8c9d0",
             "doc_type": "inspection_report", "source_system": "Inspection Database",
             "version": "1.0", "authority_level": "standard",
             "content_summary": "Quarterly inspection of all rotating equipment in Unit 12. 12-P-101A flagged for accelerated bearing wear. 12-K-401 piston rings showing 60% wear at 12000 hours (expected life 20000 hours). All other equipment within specification."},
            {"doc_id": "doc_oisd_144", "title": "OISD Standard 144 - Petroleum Refinery Safety",
             "filename": "OISD_144_Refinery_Safety.pdf", "hash": "f6a7b8c9d0e1",
             "doc_type": "regulation", "source_system": "Regulatory Library",
             "version": "2019", "authority_level": "mandatory",
             "content_summary": "Oil Industry Safety Directorate standard for petroleum refinery operations. Covers gas testing requirements, hot work procedures, confined space entry, and emergency isolation procedures."},
            {"doc_id": "doc_pid_unit12_rev3", "title": "P&ID Unit 12 - Crude Feed System Rev 3",
             "filename": "PID_Unit12_CrudeFeed_Rev3.pdf", "hash": "a7b8c9d0e1f2",
             "doc_type": "P&ID", "source_system": "Engineering Vault",
             "version": "Rev 3", "authority_level": "controlled",
             "content_summary": "Piping and instrumentation diagram for Unit 12 crude feed system. Shows pump 12-P-101A/B, preheater 12-E-301, and associated instrumentation."},
            {"doc_id": "doc_oem_bulletin_2024_03", "title": "Sulzer Technical Bulletin TB-2024-03",
             "filename": "Sulzer_TB_2024_03.pdf", "hash": "b8c9d0e1f2a3",
             "doc_type": "oem_manual", "source_system": "OEM Portal",
             "version": "1.0", "authority_level": "advisory",
             "content_summary": "URGENT: Revised maximum operating pressure for CPE 350 series pumps reduced from 42 bar to 38 bar following field failure analysis. Applies to serial numbers SN-2016xxx through SN-2019xxx. Immediate compliance required."},
        ]

        for doc in documents:
            session.run("""
                CREATE (d:Document {
                    doc_id: $doc_id, title: $title, filename: $filename,
                    hash: $hash, doc_type: $doc_type, source_system: $source_system,
                    version: $version, authority_level: $authority_level,
                    content_summary: $content_summary,
                    ingested_date: datetime(), page_count: 0
                })
            """, **doc)

        # Document-Equipment links (MENTIONED_IN)
        doc_equipment_links = [
            ("12-P-101A", "doc_oem_sulzer_p101", 0.98, "Primary subject of OEM manual"),
            ("12-P-101A", "doc_wo_2024_1847", 0.99, "Emergency bearing replacement"),
            ("12-P-101A", "doc_wo_2024_1923", 0.99, "Second trip investigation"),
            ("12-P-101A", "doc_insp_2024_q2", 0.90, "Flagged for accelerated bearing wear"),
            ("12-P-101A", "doc_pid_unit12_rev3", 0.95, "Shown on P&ID"),
            ("12-P-101A", "doc_oem_bulletin_2024_03", 0.95, "Affected by pressure revision"),
            ("12-P-101B", "doc_oem_sulzer_p101", 0.98, "Same model pump"),
            ("12-P-101B", "doc_pid_unit12_rev3", 0.95, "Shown on P&ID"),
            ("12-V-102", "doc_safety_sop_09", 0.85, "Hot work near gas systems"),
            ("12-V-102", "doc_oisd_144", 0.80, "Gas isolation requirements"),
            ("GD-2201", "doc_safety_sop_09", 0.90, "Gas detection monitoring"),
            ("12-K-401", "doc_insp_2024_q2", 0.88, "Piston ring wear noted"),
            ("12-E-301", "doc_pid_unit12_rev3", 0.93, "Shown on P&ID"),
        ]

        for tag, doc_id, conf, snippet in doc_equipment_links:
            session.run("""
                MATCH (e:Equipment {tag: $tag}), (d:Document {doc_id: $doc_id})
                CREATE (e)-[:MENTIONED_IN {confidence: $conf, snippet: $snippet}]->(d)
            """, tag=tag, doc_id=doc_id, conf=conf, snippet=snippet)

        # Document supersession (contradiction detection)
        session.run("""
            MATCH (new:Document {doc_id: 'doc_oem_bulletin_2024_03'}),
                  (old:Document {doc_id: 'doc_oem_sulzer_p101'})
            CREATE (new)-[:SUPERSEDES {
                field: 'max_operating_pressure',
                old_value: '42 bar',
                new_value: '38 bar',
                reason: 'Field failure analysis - revised OEM limit',
                effective_date: '2024-03-15'
            }]->(old)
        """)

        # ============================================================
        # Event Nodes (Dynamic Equipment Timeline)
        # ============================================================
        base_time = datetime(2024, 6, 1)
        events = [
            {"event_id": "evt_001", "event_type": "maintenance", "days_offset": -90,
             "severity": "medium", "description": "Routine bearing inspection - all within tolerance",
             "root_cause": None, "corrective_action": "Lubrication topped up",
             "linked_equipment": "12-P-101A", "performed_by": "Rajan Kumar", "linked_document": "doc_wo_2024_1847"},
            {"event_id": "evt_002", "event_type": "incident", "days_offset": -45,
             "severity": "high", "description": "Pump trip due to high vibration - 14.2 mm/s on DE bearing",
             "root_cause": "Blocked grease line leading to bearing lubrication failure",
             "corrective_action": "DE bearing replaced, grease line cleaned",
             "linked_equipment": "12-P-101A", "performed_by": "Rajan Kumar", "linked_document": "doc_wo_2024_1847"},
            {"event_id": "evt_003", "event_type": "incident", "days_offset": -15,
             "severity": "high", "description": "Second pump trip - 12.5 mm/s vibration on NDE bearing",
             "root_cause": "NDE bearing deterioration from same root cause as first trip",
             "corrective_action": "Full investigation initiated, NDE bearing ordered",
             "linked_equipment": "12-P-101A", "performed_by": "Amit Sharma", "linked_document": "doc_wo_2024_1923"},
            {"event_id": "evt_004", "event_type": "inspection", "days_offset": -10,
             "severity": "medium", "description": "Q2 quarterly rotating equipment inspection",
             "root_cause": None, "corrective_action": "12-P-101A flagged for priority maintenance",
             "linked_equipment": "12-P-101A", "performed_by": "QA Team", "linked_document": "doc_insp_2024_q2"},
            {"event_id": "evt_005", "event_type": "document_update", "days_offset": -5,
             "severity": "critical", "description": "OEM bulletin received: max pressure reduced from 42 to 38 bar",
             "root_cause": None, "corrective_action": "Compliance review initiated",
             "linked_equipment": "12-P-101A", "performed_by": "Engineering", "linked_document": "doc_oem_bulletin_2024_03"},
            {"event_id": "evt_006", "event_type": "inspection", "days_offset": -10,
             "severity": "medium", "description": "Compressor piston rings at 60% wear (12000 of 20000 hrs)",
             "root_cause": None, "corrective_action": "Schedule replacement at next turnaround",
             "linked_equipment": "12-K-401", "performed_by": "QA Team", "linked_document": "doc_insp_2024_q2"},
            {"event_id": "evt_007", "event_type": "incident", "days_offset": -2,
             "severity": "high", "description": "Gas detector GD-2201 reading 15% LEL - elevated hydrocarbon concentration",
             "root_cause": "Minor flange leak on 12-V-105 bypass",
             "corrective_action": "Area cordoned, hot work permits suspended in zone",
             "linked_equipment": "GD-2201", "performed_by": "Safety Team", "linked_document": None},
        ]

        for evt in events:
            ts = base_time + timedelta(days=evt["days_offset"])
            session.run("""
                CREATE (ev:Event {
                    event_id: $event_id, event_type: $event_type,
                    timestamp: datetime($ts),
                    severity: $severity, description: $description,
                    root_cause: $root_cause, corrective_action: $corrective_action,
                    linked_equipment: $linked_equipment, performed_by: $performed_by,
                    linked_document: $linked_document
                })
            """, **{**evt, "ts": ts.isoformat()})

            # Link event to equipment
            session.run("""
                MATCH (ev:Event {event_id: $event_id}), (e:Equipment {tag: $tag})
                CREATE (e)-[:HAS_EVENT]->(ev)
            """, event_id=evt["event_id"], tag=evt["linked_equipment"])

            # Link event to document if exists
            if evt["linked_document"]:
                session.run("""
                    MATCH (ev:Event {event_id: $event_id}), (d:Document {doc_id: $doc_id})
                    CREATE (ev)-[:DOCUMENTED_IN]->(d)
                """, event_id=evt["event_id"], doc_id=evt["linked_document"])

        # Causal chains
        session.run("""
            MATCH (e1:Event {event_id: 'evt_002'}), (e2:Event {event_id: 'evt_003'})
            CREATE (e2)-[:CAUSED_BY {confidence: 0.92, reasoning: 'Same root cause - blocked grease line affected both bearings'}]->(e1)
        """)

        # ============================================================
        # Person Nodes
        # ============================================================
        persons = [
            {"person_id": "per_001", "name": "Rajan Kumar", "role": "Field Technician",
             "department": "Maintenance", "certifications": ["Pump Specialist", "Hot Work Permit Issuer"],
             "access_level": "standard"},
            {"person_id": "per_002", "name": "Amit Sharma", "role": "Shift Supervisor",
             "department": "Operations", "certifications": ["Area Authority", "Gas Tester"],
             "access_level": "elevated"},
            {"person_id": "per_003", "name": "Dr. Priya Patel", "role": "Reliability Engineer",
             "department": "Reliability", "certifications": ["CMRP", "RBI Specialist"],
             "access_level": "elevated"},
        ]

        for per in persons:
            session.run("""
                CREATE (p:Person {
                    person_id: $person_id, name: $name, role: $role,
                    department: $department, certifications: $certifications,
                    access_level: $access_level
                })
            """, **per)

        # ============================================================
        # Regulation Nodes
        # ============================================================
        regulations = [
            {"standard_id": "OISD-144", "title": "OISD Standard 144 - Petroleum Refinery Safety",
             "clause": "Section 8.3: Hot work permits require gas-free certification within 15m radius",
             "applicable_equipment_class": "all", "jurisdiction": "India",
             "effective_date": "2019-01-01"},
            {"standard_id": "OISD-116", "title": "OISD Standard 116 - Fire Protection for Refineries",
             "clause": "Section 5.2: Fire watch mandatory for all hot work in classified hazardous areas",
             "applicable_equipment_class": "all", "jurisdiction": "India",
             "effective_date": "2018-06-15"},
            {"standard_id": "IS-2825", "title": "IS 2825 - Unfired Pressure Vessels",
             "clause": "Section 4.1: Pressure vessels shall not operate above design pressure under any conditions",
             "applicable_equipment_class": "vessel", "jurisdiction": "India",
             "effective_date": "2015-01-01"},
        ]

        for reg in regulations:
            session.run("""
                CREATE (r:Regulation {
                    standard_id: $standard_id, title: $title, clause: $clause,
                    applicable_equipment_class: $applicable_equipment_class,
                    jurisdiction: $jurisdiction, effective_date: $effective_date
                })
            """, **reg)

        # Link regulations to equipment
        session.run("""
            MATCH (r:Regulation {standard_id: 'OISD-144'}), (e:Equipment {tag: '12-V-102'})
            CREATE (e)-[:GOVERNED_BY {compliance_status: 'active', last_audit: '2024-01-15'}]->(r)
        """)

        # ============================================================
        # Process Parameters
        # ============================================================
        params = [
            {"param_id": "pp_001", "name": "discharge_pressure", "normal_min": 30.0, "normal_max": 40.0,
             "alarm_low": 28.0, "alarm_high": 42.0, "unit": "bar", "linked_equipment": "12-P-101A"},
            {"param_id": "pp_002", "name": "vibration_de", "normal_min": 0.0, "normal_max": 7.0,
             "alarm_low": None, "alarm_high": 11.0, "unit": "mm/s", "linked_equipment": "12-P-101A"},
            {"param_id": "pp_003", "name": "vibration_nde", "normal_min": 0.0, "normal_max": 7.0,
             "alarm_low": None, "alarm_high": 11.0, "unit": "mm/s", "linked_equipment": "12-P-101A"},
            {"param_id": "pp_004", "name": "bearing_temperature", "normal_min": 40.0, "normal_max": 85.0,
             "alarm_low": None, "alarm_high": 95.0, "unit": "°C", "linked_equipment": "12-P-101A"},
            {"param_id": "pp_005", "name": "lel_reading", "normal_min": 0.0, "normal_max": 5.0,
             "alarm_low": None, "alarm_high": 10.0, "unit": "% LEL", "linked_equipment": "GD-2201"},
        ]

        for pp in params:
            session.run("""
                CREATE (p:ProcessParameter {
                    param_id: $param_id, name: $name,
                    normal_min: $normal_min, normal_max: $normal_max,
                    alarm_low: $alarm_low, alarm_high: $alarm_high,
                    unit: $unit, linked_equipment: $linked_equipment
                })
            """, **pp)
            session.run("""
                MATCH (p:ProcessParameter {param_id: $param_id}), (e:Equipment {tag: $tag})
                CREATE (e)-[:HAS_PARAMETER]->(p)
            """, param_id=pp["param_id"], tag=pp["linked_equipment"])

        # ============================================================
        # Failure Modes (ISO 14224)
        # ============================================================
        failure_modes = [
            {"fm_id": "fm_001", "category": "BRF", "description": "Bearing failure - excessive wear",
             "frequency": "occasional", "downstream_symptoms": ["High vibration", "Elevated temperature", "Noise"],
             "mtbf_hours": 25000},
            {"fm_id": "fm_002", "category": "LKG", "description": "External leakage - seal/gasket failure",
             "frequency": "occasional", "downstream_symptoms": ["Visible leak", "Pressure drop", "Gas detection alarm"],
             "mtbf_hours": 35000},
            {"fm_id": "fm_003", "category": "FTS", "description": "Fail to start on demand",
             "frequency": "rare", "downstream_symptoms": ["Motor trip", "No flow", "Control system alarm"],
             "mtbf_hours": 50000},
        ]

        for fm in failure_modes:
            session.run("""
                CREATE (f:FailureMode {
                    fm_id: $fm_id, category: $category, description: $description,
                    frequency: $frequency, downstream_symptoms: $downstream_symptoms,
                    mtbf_hours: $mtbf_hours
                })
            """, **fm)

        # Link failure modes to events
        session.run("""
            MATCH (f:FailureMode {fm_id: 'fm_001'}), (ev:Event {event_id: 'evt_002'})
            CREATE (ev)-[:FAILURE_MODE]->(f)
        """)
        session.run("""
            MATCH (f:FailureMode {fm_id: 'fm_001'}), (ev:Event {event_id: 'evt_003'})
            CREATE (ev)-[:FAILURE_MODE]->(f)
        """)

        print("✅ AXIOM Knowledge Graph seeded successfully!")
        print(f"   Equipment: {len(equipment)} nodes")
        print(f"   Documents: {len(documents)} nodes")
        print(f"   Events: {len(events)} nodes")
        print(f"   Persons: {len(persons)} nodes")
        print(f"   Regulations: {len(regulations)} nodes")
        print(f"   Parameters: {len(params)} nodes")
        print(f"   Failure Modes: {len(failure_modes)} nodes")


def main():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    try:
        driver.verify_connectivity()
        print("Connected to Neo4j")

        # Run init.cypher first
        init_path = os.path.join(os.path.dirname(__file__), '..', 'neo4j', 'init.cypher')
        if os.path.exists(init_path):
            with open(init_path, 'r') as f:
                cypher = f.read()
            with driver.session() as session:
                for statement in cypher.split(';'):
                    stmt = statement.strip()
                    if stmt and not stmt.startswith('//'):
                        try:
                            session.run(stmt)
                        except Exception as e:
                            print(f"  Skipping: {e}")
            print("✅ Schema constraints and indexes applied")

        seed_graph(driver)
    finally:
        driver.close()


if __name__ == "__main__":
    main()
