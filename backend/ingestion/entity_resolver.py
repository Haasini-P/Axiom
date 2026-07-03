"""
AXIOM — Entity Resolver
Fuzzy matching logic to align parsed entities to CFIHOS tags in Neo4j.
"""

from rapidfuzz import fuzz, process
from typing import List, Dict, Optional, Tuple
import re
import logging

logger = logging.getLogger("axiom.entity_resolver")


class EntityResolver:
    """
    Resolves extracted entities against existing Knowledge Graph nodes.
    Uses fuzzy string matching and token similarity to align parsed
    equipment tags to canonical CFIHOS tags.
    """

    MATCH_THRESHOLD = 85  # Minimum token_sort_ratio score

    def __init__(self):
        self._known_tags: List[str] = []
        self._tag_to_data: Dict[str, Dict] = {}

    def load_known_tags(self, tags: List[Dict]):
        """Load known equipment tags from Neo4j for matching."""
        self._known_tags = [t.get("tag", "") for t in tags if t.get("tag")]
        self._tag_to_data = {t["tag"]: t for t in tags if t.get("tag")}
        logger.info(f"Loaded {len(self._known_tags)} known equipment tags for resolution")

    def resolve_tag(self, raw_tag: str) -> Optional[Dict]:
        """
        Resolve a raw extracted tag to its canonical CFIHOS form.

        Returns:
            Dict with matched tag, confidence, and method used,
            or None if no match found.
        """
        if not self._known_tags:
            return None

        # Normalize the input
        normalized = self._normalize_tag(raw_tag)

        # 1. Exact match (after normalization)
        for known_tag in self._known_tags:
            if self._normalize_tag(known_tag) == normalized:
                return {
                    "original": raw_tag,
                    "resolved_tag": known_tag,
                    "confidence": 1.0,
                    "method": "exact",
                    "equipment_data": self._tag_to_data.get(known_tag, {}),
                }

        # 2. Fuzzy match using rapidfuzz
        best_match = process.extractOne(
            normalized,
            [self._normalize_tag(t) for t in self._known_tags],
            scorer=fuzz.token_sort_ratio
        )

        if best_match and best_match[1] >= self.MATCH_THRESHOLD:
            # Map back to original tag
            match_idx = [self._normalize_tag(t) for t in self._known_tags].index(best_match[0])
            matched_tag = self._known_tags[match_idx]
            confidence = best_match[1] / 100.0

            return {
                "original": raw_tag,
                "resolved_tag": matched_tag,
                "confidence": round(confidence, 3),
                "method": "fuzzy",
                "score": best_match[1],
                "equipment_data": self._tag_to_data.get(matched_tag, {}),
            }

        # 3. Partial match — try matching just the numeric part
        partial = self._partial_match(raw_tag)
        if partial:
            return partial

        return None

    def resolve_tags_batch(self, raw_tags: List[str]) -> List[Dict]:
        """Resolve a batch of tags."""
        results = []
        for tag in raw_tags:
            match = self.resolve_tag(tag)
            if match:
                results.append(match)
            else:
                results.append({
                    "original": tag,
                    "resolved_tag": None,
                    "confidence": 0.0,
                    "method": "unresolved",
                })
        return results

    def _normalize_tag(self, tag: str) -> str:
        """
        Normalize a tag for comparison.
        Removes spaces, dashes, and converts to uppercase.
        e.g., '12-P-101A' -> '12P101A', '12 P 101A' -> '12P101A'
        """
        return re.sub(r'[\s\-_/.]', '', tag.upper())

    def _partial_match(self, raw_tag: str) -> Optional[Dict]:
        """Try to match using partial tag components."""
        # Extract numeric identifier
        numbers = re.findall(r'\d{3,4}', raw_tag)
        if not numbers:
            return None

        for num in numbers:
            for known_tag in self._known_tags:
                if num in known_tag:
                    # Verify with fuzzy match on the full tag
                    score = fuzz.ratio(
                        self._normalize_tag(raw_tag),
                        self._normalize_tag(known_tag)
                    )
                    if score >= 60:
                        return {
                            "original": raw_tag,
                            "resolved_tag": known_tag,
                            "confidence": round(score / 100.0 * 0.8, 3),
                            "method": "partial",
                            "score": score,
                            "equipment_data": self._tag_to_data.get(known_tag, {}),
                        }

        return None

    @staticmethod
    def compute_tag_similarity(tag_a: str, tag_b: str) -> float:
        """Compute similarity between two equipment tags."""
        norm_a = re.sub(r'[\s\-_/.]', '', tag_a.upper())
        norm_b = re.sub(r'[\s\-_/.]', '', tag_b.upper())
        return fuzz.token_sort_ratio(norm_a, norm_b) / 100.0
