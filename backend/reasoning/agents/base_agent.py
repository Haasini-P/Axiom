"""
AXIOM — Base Domain Agent
Abstract interface for all six domain agents in the ORE mesh.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional
from backend.models.reasoning import EvidenceBundle, Recommendation
import logging


class BaseAgent(ABC):
    """
    Abstract base class for domain-specific reasoning agents.
    Each agent evaluates an evidence bundle from its domain perspective
    and returns a confidence-scored verdict.
    """

    def __init__(self, name: str, role: str, priority: int):
        self.name = name
        self.role = role
        self.priority = priority  # Lower = higher priority (Safety=1, Cost=6)
        self.logger = logging.getLogger(f"axiom.agent.{name}")

    @abstractmethod
    def evaluate(self, evidence: EvidenceBundle) -> Dict:
        """
        Evaluate the evidence bundle from this agent's domain perspective.

        Returns:
            Dict with keys:
                - agent_name: str
                - recommendation: APPROVE | REJECT | CAUTION | INSUFFICIENT_DATA
                - confidence: float (0.0 - 1.0)
                - reason: str
                - evidence_used: List[str]
                - risks: List[str]
                - mitigations: List[str]
        """
        pass

    @abstractmethod
    def respond_to_debate(self, evidence: EvidenceBundle,
                          other_opinions: Dict[str, Dict],
                          turn: int) -> Dict:
        """
        Respond in a debate turn, potentially revising position based
        on other agents' arguments.
        """
        pass

    def _build_base_response(self, recommendation: str, confidence: float,
                             reason: str, evidence_used: List[str] = None,
                             risks: List[str] = None,
                             mitigations: List[str] = None) -> Dict:
        """Build a standardized agent response."""
        return {
            "agent_name": self.name,
            "recommendation": recommendation,
            "confidence": round(max(0.0, min(1.0, confidence)), 3),
            "reason": reason,
            "evidence_used": evidence_used or [],
            "risks": risks or [],
            "mitigations": mitigations or [],
            "priority": self.priority,
        }

    def _check_evidence_sufficiency(self, evidence: EvidenceBundle) -> bool:
        """Check if there is enough evidence to make a recommendation."""
        has_equipment = bool(evidence.equipment_data)
        has_docs = len(evidence.related_documents) > 0
        has_events = len(evidence.related_events) > 0
        return has_equipment or has_docs or has_events
