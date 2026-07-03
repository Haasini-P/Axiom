"""
AXIOM Pydantic Models — Reasoning engine schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from enum import Enum


class AgentRole(str, Enum):
    SAFETY = "safety"
    MAINTENANCE = "maintenance"
    COMPLIANCE = "compliance"
    RELIABILITY = "reliability"
    PRODUCTION = "production"
    COST = "cost"


class Recommendation(str, Enum):
    APPROVE = "APPROVE"
    REJECT = "REJECT"
    CAUTION = "CAUTION"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class QueryIntent(str, Enum):
    DIAGNOSTIC = "DIAGNOSTIC"
    PROCEDURAL = "PROCEDURAL"
    COMPLIANCE = "COMPLIANCE_CHECK"
    SAFETY = "SAFETY_COMPLIANCE_CHECK"
    COMPARATIVE = "COMPARATIVE"
    RCA = "ROOT_CAUSE_ANALYSIS"


# Precedence order: Safety > Compliance > Reliability > Maintenance > Production > Cost
AGENT_PRECEDENCE = [
    AgentRole.SAFETY,
    AgentRole.COMPLIANCE,
    AgentRole.RELIABILITY,
    AgentRole.MAINTENANCE,
    AgentRole.PRODUCTION,
    AgentRole.COST,
]


class EvidenceBundle(BaseModel):
    """Aggregated evidence passed to agents for evaluation."""
    query: str = ""
    query_intent: str = "DIAGNOSTIC"
    equipment_tag: Optional[str] = None
    equipment_data: Dict = Field(default_factory=dict)
    related_events: List[Dict] = []
    related_documents: List[Dict] = []
    telemetry_readings: List[Dict] = []
    regulations: List[Dict] = []
    process_parameters: List[Dict] = []
    failure_modes: List[Dict] = []
    user_role: str = "Field Technician"
    user_location: Optional[List[float]] = None


class PhysicsConstraint(BaseModel):
    """A single physical constraint to check."""
    parameter_name: str
    proposed_value: float
    limit_value: float
    limit_type: str = "max"  # max, min, range
    unit: str = ""
    source: str = ""  # OEM manual reference


class PhysicsGateResult(BaseModel):
    passed: bool = True
    violations: List[Dict] = []
    constraints_checked: int = 0
    override_recommendation: Optional[str] = None


class DebateState(BaseModel):
    """Tracks the state of a multi-agent debate."""
    turn: int = 0
    max_turns: int = 3
    agent_scores: Dict[str, float] = {}
    agent_positions: Dict[str, str] = {}
    converged: bool = False
    disagreement_flag: bool = False
    resolution_method: str = ""  # consensus, precedence_override, timeout


class DCIComponents(BaseModel):
    """Decision Confidence Index breakdown."""
    evidence_quality: float = Field(ge=0.0, le=1.0, default=0.5)
    agent_agreement: float = Field(ge=0.0, le=1.0, default=0.5)
    source_recency: float = Field(ge=0.0, le=1.0, default=0.5)
    evidence_completeness: float = Field(ge=0.0, le=1.0, default=0.5)
    final_score: float = Field(ge=0.0, le=100.0, default=50.0)
    formula: str = "0.35*EQ + 0.25*AA + 0.20*SR + 0.20*EC"
