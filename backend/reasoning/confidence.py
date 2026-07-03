"""
AXIOM — Decision Confidence Index (DCI)
Implements the confidence formula:
  DCI = 0.35 × Evidence Quality + 0.25 × Agent Agreement + 0.20 × Source Recency + 0.20 × Evidence Completeness
"""

from backend.models.reasoning import DCIComponents
from typing import Dict, List
from datetime import datetime
import logging

logger = logging.getLogger("axiom.confidence")


class ConfidenceCalculator:
    """Computes the Decision Confidence Index (DCI) from component scores."""

    # Weights from the reference design
    W_EVIDENCE_QUALITY = 0.35
    W_AGENT_AGREEMENT = 0.25
    W_SOURCE_RECENCY = 0.20
    W_EVIDENCE_COMPLETENESS = 0.20

    def compute(self, evidence_quality: float, agent_agreement: float,
                source_recency: float, evidence_completeness: float) -> DCIComponents:
        """
        Compute the DCI from component scores.

        All inputs should be in [0.0, 1.0].
        Output final_score is in [0.0, 100.0].
        """
        eq = max(0.0, min(1.0, evidence_quality))
        aa = max(0.0, min(1.0, agent_agreement))
        sr = max(0.0, min(1.0, source_recency))
        ec = max(0.0, min(1.0, evidence_completeness))

        raw_score = (
            self.W_EVIDENCE_QUALITY * eq +
            self.W_AGENT_AGREEMENT * aa +
            self.W_SOURCE_RECENCY * sr +
            self.W_EVIDENCE_COMPLETENESS * ec
        )

        final_score = round(raw_score * 100, 1)

        return DCIComponents(
            evidence_quality=round(eq, 3),
            agent_agreement=round(aa, 3),
            source_recency=round(sr, 3),
            evidence_completeness=round(ec, 3),
            final_score=final_score,
            formula=f"0.35×{eq:.2f} + 0.25×{aa:.2f} + 0.20×{sr:.2f} + 0.20×{ec:.2f} = {final_score}"
        )

    def compute_source_recency(self, documents: List[Dict], events: List[Dict]) -> float:
        """
        Score how recent the evidence sources are (0.0 - 1.0).
        More recent = higher score.
        """
        if not documents and not events:
            return 0.3  # No data = low recency

        recency_scores = []

        # Score document versions
        for doc in documents:
            version = doc.get("version", "1.0")
            try:
                v = float(version.replace("Rev ", "").strip())
                recency_scores.append(min(1.0, v / 5.0))  # Newer versions score higher
            except (ValueError, AttributeError):
                recency_scores.append(0.5)

        # Score event timestamps
        now = datetime.utcnow()
        for event in events:
            ts = event.get("timestamp")
            if ts:
                try:
                    if isinstance(ts, str):
                        # Handle ISO format
                        ts_clean = ts.replace("Z", "+00:00")
                        event_time = datetime.fromisoformat(ts_clean.replace("+00:00", ""))
                    elif isinstance(ts, datetime):
                        event_time = ts
                    else:
                        continue

                    days_ago = (now - event_time).days
                    if days_ago <= 7:
                        recency_scores.append(1.0)
                    elif days_ago <= 30:
                        recency_scores.append(0.85)
                    elif days_ago <= 90:
                        recency_scores.append(0.70)
                    elif days_ago <= 365:
                        recency_scores.append(0.50)
                    else:
                        recency_scores.append(0.30)
                except (ValueError, TypeError):
                    recency_scores.append(0.5)

        if not recency_scores:
            return 0.5

        return round(sum(recency_scores) / len(recency_scores), 3)
