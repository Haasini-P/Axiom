"""
AXIOM Pydantic Models — Graph node schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime


class EquipmentNode(BaseModel):
    tag: str = Field(..., description="CFIHOS compliant equipment tag")
    name: str = ""
    equipment_class: str = ""  # ISO 14224 classification
    location: str = ""
    parent_system: str = ""
    install_date: Optional[str] = None
    operating_state: str = "operational"  # operational, standby, shutdown, failed
    criticality: str = "medium"  # low, medium, high, critical
    description: str = ""
    oem_manufacturer: str = ""
    design_pressure: Optional[float] = None
    design_temperature: Optional[float] = None
    max_flow_rate: Optional[float] = None


class EventNode(BaseModel):
    event_id: str
    event_type: str  # maintenance, inspection, incident, document_update, modification
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    severity: str = "info"  # info, low, medium, high, critical
    description: str = ""
    root_cause: Optional[str] = None
    corrective_action: Optional[str] = None
    linked_equipment: str = ""
    performed_by: Optional[str] = None
    linked_document: Optional[str] = None


class PersonNode(BaseModel):
    person_id: str
    name: str
    role: str
    department: str = ""
    certifications: List[str] = []
    access_level: str = "standard"


class RegulationNode(BaseModel):
    standard_id: str
    title: str
    clause: str = ""
    applicable_equipment_class: str = ""
    jurisdiction: str = "India"
    effective_date: Optional[str] = None


class ProcessParameterNode(BaseModel):
    param_id: str
    name: str
    normal_min: Optional[float] = None
    normal_max: Optional[float] = None
    alarm_low: Optional[float] = None
    alarm_high: Optional[float] = None
    unit: str = ""
    linked_equipment: str = ""


class FailureModeNode(BaseModel):
    fm_id: str
    category: str  # ISO 14224 mapped
    description: str = ""
    frequency: str = "rare"  # rare, occasional, frequent
    downstream_symptoms: List[str] = []
    mtbf_hours: Optional[float] = None


class GraphRelationship(BaseModel):
    source: str
    target: str
    rel_type: str  # PART_OF, MENTIONED_IN, CAUSED_BY, LED_TO, GOVERNED_BY, etc.
    properties: Dict = Field(default_factory=dict)


class TimelineEvent(BaseModel):
    event_id: str
    event_type: str
    timestamp: str
    severity: str
    description: str
    document_title: Optional[str] = None
    performed_by: Optional[str] = None


class ContradictionItem(BaseModel):
    id: int = 0
    doc_a_id: str
    doc_a_title: str
    doc_b_id: str
    doc_b_title: str
    field: str
    value_a: str
    value_b: str
    severity: str = "medium"
    detected_at: Optional[str] = None
