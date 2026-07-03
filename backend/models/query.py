"""
AXIOM Pydantic Models — Query & Response schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime


class UserContext(BaseModel):
    user_id: str = "usr_0001"
    role: str = "Field Technician"
    location_gps: Optional[List[float]] = None
    department: str = ""


class QueryRequest(BaseModel):
    query: str = Field(..., description="Natural language query")
    user_context: UserContext = Field(default_factory=UserContext)
    enable_agent_debate: bool = True
    equipment_tag: Optional[str] = None


class EvidenceItem(BaseModel):
    source_id: str
    source_title: str
    exact_quote: str
    page: Optional[int] = None
    relevance_score: float = 0.0
    source_date: Optional[str] = None


class AgentOpinion(BaseModel):
    agent_name: str
    recommendation: str  # APPROVE, REJECT, CAUTION, INSUFFICIENT_DATA
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str
    evidence_used: List[str] = []


class DebateTurn(BaseModel):
    turn_number: int
    agent_name: str
    position: str
    argument: str
    revised_confidence: float


class QueryResponse(BaseModel):
    query_id: str
    query_intent: str  # DIAGNOSTIC, PROCEDURAL, COMPLIANCE, COMPARATIVE, SAFETY_CHECK
    recommendation: str  # PROCEED, DO_NOT_PROCEED, CAUTION, INSUFFICIENT_EVIDENCE
    summary: str
    confidence_score: float = Field(ge=0.0, le=100.0)
    evidence_trace: List[EvidenceItem] = []
    agent_opinions: Dict[str, AgentOpinion] = {}
    debate_transcript: List[DebateTurn] = []
    contradictions_found: List[Dict] = []
    physics_gate_result: Optional[Dict] = None
    alternative_hypotheses: List[str] = []
    missing_information: List[str] = []
    assumptions: List[str] = []
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class RCARequest(BaseModel):
    equipment_tag: str
    counterfactual: str = Field(
        ...,
        description="What-if scenario, e.g. 'What if the bearing had been replaced at the last inspection?'"
    )
    user_context: UserContext = Field(default_factory=UserContext)


class RCAResponse(BaseModel):
    equipment_tag: str
    scenario: str
    estimated_outcome: str
    comparable_cases: List[Dict] = []
    confidence_score: float = 0.0
    reasoning_trace: List[str] = []
