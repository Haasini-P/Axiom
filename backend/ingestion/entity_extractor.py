"""
AXIOM — Entity Extractor
Rule-based NLP extraction for equipment tags, parameters, dates, failure modes.
"""

import re
from typing import List, Dict, Tuple
from datetime import datetime
import logging

logger = logging.getLogger("axiom.entity_extractor")


# ISO 14224 failure mode categories
ISO_14224_FAILURE_MODES = {
    "BRF": "Bearing failure",
    "LKG": "External leakage",
    "FTS": "Fail to start",
    "FTO": "Fail to open",
    "FTC": "Fail to close",
    "ELF": "Electrical failure",
    "INL": "Internal leakage",
    "VIB": "Vibration",
    "OHE": "Overheating",
    "SER": "Structural/erosion failure",
    "PLU": "Plugged/choked",
    "OTH": "Other",
}

# Common industrial units
PARAMETER_PATTERNS = [
    (r"(\d+\.?\d*)\s*(bar|barg|bara|psi|psig|kPa|MPa)", "pressure"),
    (r"(\d+\.?\d*)\s*(°C|°F|deg\s*C|deg\s*F|celsius|fahrenheit)", "temperature"),
    (r"(\d+\.?\d*)\s*(mm/s|in/s|mil)", "vibration"),
    (r"(\d+\.?\d*)\s*(m3/h|m³/h|gpm|l/min|bbl/d)", "flow_rate"),
    (r"(\d+\.?\d*)\s*(rpm|rev/min)", "speed"),
    (r"(\d+\.?\d*)\s*(%\s*LEL|ppm)", "gas_concentration"),
    (r"(\d+\.?\d*)\s*(kW|MW|HP|hp)", "power"),
    (r"(\d+\.?\d*)\s*(hours?|hrs?)\b", "operating_hours"),
]

# Equipment tag patterns (CFIHOS-style)
EQUIPMENT_TAG_PATTERNS = [
    r'\b(\d{2}-[A-Z]{1,3}-\d{3,4}[A-Z]?)\b',   # 12-P-101A, 12-V-102
    r'\b([A-Z]{2,3}-\d{3,4}[A-Z]?)\b',           # GD-2201
    r'\b(P-\d{3,4}[A-Z]?)\b',                     # P-2201A
    r'\b(WO[-#]?\d{4,})\b',                        # WO-1847, WO#1923
]

# Date patterns
DATE_PATTERNS = [
    (r'\b(\d{4}-\d{2}-\d{2})\b', "%Y-%m-%d"),
    (r'\b(\d{2}/\d{2}/\d{4})\b', "%d/%m/%Y"),
    (r'\b(\d{2}-\d{2}-\d{4})\b', "%d-%m-%Y"),
]


class EntityExtractor:
    """Extracts industrial entities from free text."""

    def extract_all(self, text: str) -> Dict:
        """
        Extract all entity types from text.

        Returns:
            Dict with lists of extracted entities by type
        """
        return {
            "equipment_tags": self.extract_equipment_tags(text),
            "parameters": self.extract_parameters(text),
            "failure_modes": self.extract_failure_modes(text),
            "dates": self.extract_dates(text),
            "persons": self.extract_persons(text),
            "actions": self.extract_actions(text),
            "regulations": self.extract_regulations(text),
        }

    def extract_equipment_tags(self, text: str) -> List[Dict]:
        """Extract CFIHOS-style equipment tags."""
        tags = []
        seen = set()

        for pattern in EQUIPMENT_TAG_PATTERNS:
            matches = re.finditer(pattern, text)
            for match in matches:
                tag = match.group(1).upper()
                if tag not in seen:
                    seen.add(tag)
                    # Determine equipment class from tag
                    eq_class = self._infer_equipment_class(tag)
                    tags.append({
                        "tag": tag,
                        "equipment_class": eq_class,
                        "position": match.start(),
                        "context": text[max(0, match.start()-50):match.end()+50].strip(),
                    })

        return tags

    def extract_parameters(self, text: str) -> List[Dict]:
        """Extract process parameter values with units."""
        params = []

        for pattern, param_type in PARAMETER_PATTERNS:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                value = float(match.group(1))
                unit = match.group(2)
                context = text[max(0, match.start()-80):match.end()+30].strip()

                # Check if this is an alarm/limit value
                is_limit = bool(re.search(
                    r'(max|min|alarm|limit|threshold|design|rated|trip)',
                    context.lower()
                ))

                params.append({
                    "type": param_type,
                    "value": value,
                    "unit": unit,
                    "is_limit": is_limit,
                    "context": context,
                    "position": match.start(),
                })

        return params

    def extract_failure_modes(self, text: str) -> List[Dict]:
        """Extract ISO 14224 failure mode references."""
        modes = []
        text_lower = text.lower()

        # Check for ISO 14224 codes
        for code, description in ISO_14224_FAILURE_MODES.items():
            if code.lower() in text_lower or description.lower() in text_lower:
                modes.append({
                    "code": code,
                    "description": description,
                    "source": "ISO 14224",
                })

        # Check for common failure keywords
        failure_keywords = {
            "bearing failure": "BRF",
            "bearing wear": "BRF",
            "seal leak": "LKG",
            "gasket leak": "LKG",
            "external leak": "LKG",
            "fail to start": "FTS",
            "trip": "FTS",
            "vibration": "VIB",
            "overheat": "OHE",
            "corrosion": "SER",
            "erosion": "SER",
            "plugged": "PLU",
            "choked": "PLU",
        }

        for keyword, code in failure_keywords.items():
            if keyword in text_lower:
                if not any(m["code"] == code for m in modes):
                    modes.append({
                        "code": code,
                        "description": ISO_14224_FAILURE_MODES[code],
                        "source": f"keyword match: '{keyword}'",
                    })

        return modes

    def extract_dates(self, text: str) -> List[Dict]:
        """Extract date references."""
        dates = []
        seen = set()

        for pattern, fmt in DATE_PATTERNS:
            matches = re.finditer(pattern, text)
            for match in matches:
                date_str = match.group(1)
                if date_str not in seen:
                    seen.add(date_str)
                    try:
                        parsed = datetime.strptime(date_str, fmt)
                        dates.append({
                            "raw": date_str,
                            "parsed": parsed.isoformat(),
                            "position": match.start(),
                        })
                    except ValueError:
                        pass

        return dates

    def extract_persons(self, text: str) -> List[Dict]:
        """Extract person references (simple pattern matching)."""
        persons = []

        # Look for common role patterns
        role_patterns = [
            r"(?:performed by|reported by|approved by|inspected by|signed by)\s*[:\-]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)",
            r"(?:technician|engineer|supervisor|operator|inspector)\s*[:\-]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)",
        ]

        for pattern in role_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                name = match.group(1).strip()
                if len(name) > 3 and len(name.split()) >= 2:
                    persons.append({
                        "name": name,
                        "context": text[max(0, match.start()-20):match.end()+20].strip(),
                    })

        return persons

    def extract_actions(self, text: str) -> List[Dict]:
        """Extract maintenance/corrective actions."""
        actions = []
        action_patterns = [
            r"(?:corrective action|action taken|recommendation|resolved by)\s*[:\-]?\s*(.{10,200}?)(?:\.|$)",
            r"(?:replaced|repaired|cleaned|calibrated|aligned|tightened|lubricated)\s+(.{5,100}?)(?:\.|$)",
        ]

        for pattern in action_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                action_text = match.group(0).strip()
                if len(action_text) > 10:
                    actions.append({
                        "action": action_text,
                        "position": match.start(),
                    })

        return actions

    def extract_regulations(self, text: str) -> List[Dict]:
        """Extract regulation/standard references."""
        regs = []
        reg_patterns = [
            r'\b(OISD[-\s]*\d{3})\b',
            r'\b(IS[-\s]*\d{3,5})\b',
            r'\b(OSHA\s+\d+\.\d+)\b',
            r'\b(API[-\s]*\d{3,4})\b',
            r'\b(ASME\s+[A-Z]+[\d\.]+)\b',
        ]

        for pattern in reg_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                reg_id = match.group(1).upper().replace(" ", "-")
                regs.append({
                    "standard_id": reg_id,
                    "position": match.start(),
                    "context": text[max(0, match.start()-30):match.end()+30].strip(),
                })

        return regs

    def _infer_equipment_class(self, tag: str) -> str:
        """Infer equipment class from tag prefix."""
        tag_upper = tag.upper()

        # Common CFIHOS prefixes
        prefix_map = {
            "P-": "pump", "V-": "valve", "C-": "column", "E-": "heat_exchanger",
            "K-": "compressor", "T-": "tank", "R-": "reactor",
            "D-": "drum", "F-": "filter", "B-": "boiler",
            "GD": "instrument", "PT": "instrument", "TT": "instrument",
            "FT": "instrument", "LT": "instrument", "PDT": "instrument",
        }

        for prefix, eq_class in prefix_map.items():
            if f"-{prefix}" in tag_upper or tag_upper.startswith(prefix):
                return eq_class

        return "equipment"
