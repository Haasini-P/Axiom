"""
AXIOM — Multi-Agent Debate Arena
Implements the Debate Convergence Protocol with 3-turn hard limit
and safety-first precedence fallback.
"""

from typing import Dict, List, Tuple
from backend.models.reasoning import EvidenceBundle, AgentRole, AGENT_PRECEDENCE, DebateState
from backend.reasoning.agents.base_agent import BaseAgent
import statistics
import logging

logger = logging.getLogger("axiom.debate_arena")


class DebateArena:
    """
    Multi-Agent Debate Arena for the Operational Reasoning Engine.

    Protocol:
    1. All agents evaluate independently (Turn 0)
    2. If disagreement (std_dev of confidences > threshold), run debate turns
    3. Max 3 turns enforced
    4. If unresolved after Turn 3, precedence matrix applies:
       Safety > Compliance > Reliability > Maintenance > Production > Cost
    """

    MAX_TURNS = 3
    DISAGREEMENT_THRESHOLD = 0.25  # std_dev of confidence scores
    RECOMMENDATION_CONFLICT_THRESHOLD = 0.5  # fraction of agents that must agree

    def __init__(self, agents: List[BaseAgent]):
        self.agents = {agent.name: agent for agent in agents}
        self._agent_priority = {
            agent.name: agent.priority for agent in agents
        }

    def run_debate(self, evidence: EvidenceBundle) -> Dict:
        """
        Run the full multi-agent debate protocol.

        Returns:
            Dict with:
                - final_recommendation: str
                - agent_opinions: Dict[str, Dict]
                - debate_transcript: List[Dict]
                - debate_state: DebateState
                - resolution_method: str
        """
        state = DebateState(max_turns=self.MAX_TURNS)
        transcript = []

        # === Turn 0: Independent evaluation ===
        opinions = {}
        for name, agent in self.agents.items():
            try:
                opinion = agent.evaluate(evidence)
                opinions[name] = opinion
                state.agent_scores[name] = opinion["confidence"]
                state.agent_positions[name] = opinion["recommendation"]

                transcript.append({
                    "turn_number": 0,
                    "agent_name": name,
                    "position": opinion["recommendation"],
                    "argument": opinion["reason"],
                    "revised_confidence": opinion["confidence"],
                })
            except Exception as e:
                logger.error(f"Agent {name} failed: {e}")
                opinions[name] = {
                    "agent_name": name,
                    "recommendation": "INSUFFICIENT_DATA",
                    "confidence": 0.0,
                    "reason": f"Agent error: {str(e)}",
                    "evidence_used": [],
                    "risks": [],
                    "mitigations": [],
                }

        # Check for consensus after Turn 0
        if self._has_consensus(opinions):
            state.converged = True
            state.resolution_method = "consensus"
            return self._build_result(opinions, transcript, state)

        # === Debate Turns 1-3 ===
        for turn in range(1, self.MAX_TURNS + 1):
            state.turn = turn
            logger.info(f"Debate Turn {turn}/{self.MAX_TURNS}")

            new_opinions = {}
            for name, agent in self.agents.items():
                try:
                    # Each agent sees other agents' opinions and can revise
                    other_opinions = {k: v for k, v in opinions.items() if k != name}
                    revised = agent.respond_to_debate(evidence, other_opinions, turn)
                    new_opinions[name] = revised

                    state.agent_scores[name] = revised["confidence"]
                    state.agent_positions[name] = revised["recommendation"]

                    transcript.append({
                        "turn_number": turn,
                        "agent_name": name,
                        "position": revised["recommendation"],
                        "argument": revised["reason"],
                        "revised_confidence": revised["confidence"],
                    })
                except Exception as e:
                    logger.error(f"Agent {name} debate error at turn {turn}: {e}")
                    new_opinions[name] = opinions[name]

            opinions = new_opinions

            # Check consensus after each turn
            if self._has_consensus(opinions):
                state.converged = True
                state.resolution_method = "consensus"
                logger.info(f"Debate converged at Turn {turn}")
                return self._build_result(opinions, transcript, state)

        # === Turn 3 exhausted — Apply precedence matrix ===
        state.turn = self.MAX_TURNS
        state.converged = False
        state.disagreement_flag = True
        state.resolution_method = "precedence_override"

        logger.warning(
            "Debate did not converge. Applying precedence: "
            "Safety > Compliance > Reliability > Maintenance > Production > Cost"
        )

        return self._build_result(opinions, transcript, state)

    def _has_consensus(self, opinions: Dict[str, Dict]) -> bool:
        """Check if agents have reached consensus."""
        recommendations = [
            op.get("recommendation", "")
            for op in opinions.values()
            if op.get("recommendation") != "INSUFFICIENT_DATA"
        ]

        if not recommendations:
            return False

        # Check if majority agree on recommendation
        from collections import Counter
        counts = Counter(recommendations)
        most_common, most_count = counts.most_common(1)[0]

        # Consensus = >60% agree OR all safety-critical agents agree
        total = len(recommendations)
        if most_count / total >= 0.6:
            return True

        # Check if safety and compliance agree
        safety_rec = opinions.get("safety_agent", {}).get("recommendation", "")
        compliance_rec = opinions.get("compliance_agent", {}).get("recommendation", "")
        if safety_rec and safety_rec == compliance_rec:
            # If safety and compliance agree on REJECT, that's a consensus
            if safety_rec == "REJECT":
                return True

        return False

    def _build_result(self, opinions: Dict, transcript: List,
                      state: DebateState) -> Dict:
        """Build the final debate result."""
        final_rec = self._determine_final_recommendation(opinions, state)

        return {
            "final_recommendation": final_rec,
            "agent_opinions": opinions,
            "debate_transcript": transcript,
            "debate_state": state,
            "resolution_method": state.resolution_method,
        }

    def _determine_final_recommendation(self, opinions: Dict,
                                         state: DebateState) -> str:
        """Determine the final recommendation based on debate outcome.
        Safety-first: if safety or compliance REJECT, that always wins."""

        # SAFETY-FIRST OVERRIDE: Safety and Compliance REJECT always wins
        safety_rec = opinions.get("safety_agent", {}).get("recommendation", "")
        compliance_rec = opinions.get("compliance_agent", {}).get("recommendation", "")

        if safety_rec == "REJECT":
            return "REJECT"
        if compliance_rec == "REJECT":
            return "REJECT"

        if state.converged:
            # Use majority recommendation (only if no safety block)
            from collections import Counter
            recs = [
                op.get("recommendation", "INSUFFICIENT_DATA")
                for op in opinions.values()
                if op.get("recommendation") != "INSUFFICIENT_DATA"
            ]
            if recs:
                majority = Counter(recs).most_common(1)[0][0]
                # If safety says CAUTION, never return APPROVE — return CAUTION
                if majority == "APPROVE" and safety_rec == "CAUTION":
                    return "CAUTION"
                return majority
            return "INSUFFICIENT_DATA"

        # Precedence override — find the highest-priority agent with a strong opinion
        sorted_agents = sorted(
            opinions.items(),
            key=lambda x: self._agent_priority.get(x[0], 99)
        )

        for agent_name, opinion in sorted_agents:
            rec = opinion.get("recommendation", "")
            if rec in ("REJECT", "CAUTION"):
                return rec

        # If all high-priority agents approve, approve
        return "APPROVE"

    def compute_agent_agreement(self, opinions: Dict) -> float:
        """
        Compute agent agreement score (0.0 - 1.0).
        1.0 = all agents agree, 0.0 = maximum disagreement.
        """
        recommendations = [
            op.get("recommendation", "")
            for op in opinions.values()
            if op.get("recommendation") != "INSUFFICIENT_DATA"
        ]

        if len(recommendations) <= 1:
            return 1.0

        from collections import Counter
        counts = Counter(recommendations)
        most_common_count = counts.most_common(1)[0][1]
        agreement = most_common_count / len(recommendations)

        # Also factor in confidence score alignment
        confidences = [
            op.get("confidence", 0.5)
            for op in opinions.values()
            if op.get("recommendation") != "INSUFFICIENT_DATA"
        ]

        if len(confidences) >= 2:
            std = statistics.stdev(confidences)
            confidence_alignment = max(0.0, 1.0 - std * 2)
        else:
            confidence_alignment = 1.0

        return round(0.6 * agreement + 0.4 * confidence_alignment, 3)
