"""
AXIOM — Query Intent Classifier
Classifies user queries into intent categories for routing.
"""

import re
from typing import Tuple, List
import logging

logger = logging.getLogger("axiom.intent")


# Intent categories
INTENTS = {
    "DIAGNOSTIC": {
        "patterns": [
            r"\bwhy\b.*\b(fail|trip|stop|shut|alarm|error|fault|broke|malfunction)",
            r"\bwhat\s+caused\b", r"\broot\s+cause\b", r"\brca\b",
            r"\bwhy\s+did\b", r"\bwhy\s+is\b", r"\bwhat\s+went\s+wrong\b",
            r"\binvestigat", r"\banalyze?\b.*\bfailure\b",
        ],
        "keywords": ["why", "cause", "failure", "trip", "fault", "investigate", "diagnos"],
    },
    "PROCEDURAL": {
        "patterns": [
            r"\bhow\s+(do|to|should|can)\b", r"\bprocedure\b", r"\bstep\s*by\s*step\b",
            r"\binstructions?\b", r"\bguide\b", r"\bmanual\b",
            r"\bhow\s+do\s+i\b", r"\bwhat\s+are\s+the\s+steps\b",
        ],
        "keywords": ["how", "procedure", "steps", "instructions", "guide", "manual", "method"],
    },
    "SAFETY_COMPLIANCE_CHECK": {
        "patterns": [
            r"\bsafe(ly)?\b.*\b(start|begin|proceed|do|perform|isolat|work)\b",
            r"\bcan\s+we\b.*\b(start|begin|proceed|isolat)\b",
            r"\bpermit\b", r"\bhot\s*work\b", r"\bgas\s*test\b",
            r"\bis\s+it\s+safe\b", r"\brisk\b.*\bassess\b",
            r"\bisolat(e|ion)\b", r"\block\s*out\b.*\btag\s*out\b",
        ],
        "keywords": ["safe", "permit", "hot work", "isolat", "risk", "hazard", "comply", "lockout"],
    },
    "COMPLIANCE_CHECK": {
        "patterns": [
            r"\bcompl(y|iance|iant)\b", r"\bregulat", r"\bstandard\b", r"\boisd\b",
            r"\bis\s+.*\ballowed\b", r"\blegal\b", r"\bpermit\b",
            r"\baudit\b", r"\binspection\s+requir",
        ],
        "keywords": ["compliance", "regulation", "standard", "allowed", "legal", "audit", "oisd"],
    },
    "COMPARATIVE": {
        "patterns": [
            r"\bcompar", r"\bdifference\b", r"\bvs\.?\b", r"\bversus\b",
            r"\bwhich\s+(is|are)\s+(better|worse|more|less)\b",
            r"\bsimilar\b.*\b(event|failure|incident)\b",
        ],
        "keywords": ["compare", "difference", "versus", "similar", "better", "worse"],
    },
    "ROOT_CAUSE_ANALYSIS": {
        "patterns": [
            r"\bwhat\s+if\b", r"\bcounterfactual\b", r"\bwhat\s+would\s+happen\b",
            r"\bsimulat", r"\bscenario\b", r"\bhypothetical\b",
        ],
        "keywords": ["what if", "counterfactual", "simulate", "scenario", "hypothetical"],
    },
}


def classify_intent(query: str) -> Tuple[str, float]:
    """
    Classify query intent using pattern matching and keyword scoring.

    Returns:
        Tuple of (intent_name, confidence_score)
    """
    query_lower = query.lower().strip()
    scores = {}

    for intent, rules in INTENTS.items():
        score = 0.0

        # Pattern matching (higher weight)
        for pattern in rules["patterns"]:
            if re.search(pattern, query_lower):
                score += 0.4

        # Keyword matching
        for keyword in rules["keywords"]:
            if keyword in query_lower:
                score += 0.15

        scores[intent] = min(score, 1.0)

    # Find best match
    if not scores or max(scores.values()) == 0:
        return "DIAGNOSTIC", 0.3  # Default fallback

    best_intent = max(scores, key=scores.get)
    confidence = scores[best_intent]

    # Boost safety if safety-related keywords are present
    if "safe" in query_lower or "permit" in query_lower or "hazard" in query_lower:
        if best_intent != "SAFETY_COMPLIANCE_CHECK":
            safety_score = scores.get("SAFETY_COMPLIANCE_CHECK", 0)
            if safety_score > 0.3:
                best_intent = "SAFETY_COMPLIANCE_CHECK"
                confidence = safety_score

    return best_intent, round(confidence, 2)


def extract_equipment_tags(query: str) -> List[str]:
    """Extract equipment tag patterns from query text.

    Handles full ISA/CFIHOS instrument tags including optional
    instrument-type suffixes (e.g. GD-2201-LEL, 12-VT-101A-DE, 12-VT-101A-NDE).
    """
    # Order matters — most specific first to avoid partial matches being preferred
    patterns = [
        # Full ISA tag: 12-P-101A, 12-VT-101A-DE, 12-VT-101A-NDE
        r'\b\d{2}-[A-Z]{1,3}-\d{3,4}[A-Z]?(?:-[A-Z]{2,4})?\b',
        # Instrument tag with optional suffix: GD-2201, GD-2201-LEL
        r'\b[A-Z]{2,3}-\d{3,4}[A-Z]?(?:-[A-Z]{2,4})?\b',
        # Bare pump/equipment reference: P-2201A
        r'\bP-\d{3,4}[A-Z]?\b',
    ]
    tags = set()
    for pattern in patterns:
        matches = re.findall(pattern, query, re.IGNORECASE)
        tags.update(m.upper() for m in matches)

    # De-duplicate: remove any tag that is a strict prefix of another tag already found
    # e.g. if both "GD-2201" and "GD-2201-LEL" were captured, drop "GD-2201"
    full_tags = set()
    for tag in tags:
        if not any(other != tag and other.startswith(tag) for other in tags):
            full_tags.add(tag)

    return list(full_tags)


def extract_timeframe(query: str) -> dict:
    """Extract temporal references from query."""
    timeframe = {"period": None, "specific_date": None}

    # Relative time references
    relative_patterns = {
        "last_week": r"\blast\s+week\b",
        "last_month": r"\blast\s+month\b",
        "last_quarter": r"\blast\s+quarter\b",
        "last_year": r"\blast\s+year\b",
        "this_month": r"\bthis\s+month\b",
        "today": r"\btoday\b",
        "recently": r"\brecent(ly)?\b",
    }

    for period, pattern in relative_patterns.items():
        if re.search(pattern, query.lower()):
            timeframe["period"] = period
            break

    return timeframe
