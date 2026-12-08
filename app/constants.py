"""Fixed values from the specification."""

INCIDENT_TYPES = ("fire", "medical", "accident", "crime")
UNIT_TYPES = ("fire_truck", "ambulance", "police")

INCIDENT_STATUSES = ("open", "assigned", "resolved")
UNIT_STATUSES = ("available", "busy")
PRIORITY_LEVELS = ("CRITICAL", "HIGH", "MEDIUM", "LOW")

TYPE_BONUS = {"medical": 10, "fire": 8, "accident": 5, "crime": 0}
KEYWORDS = ("child", "trapped", "explosion")

REQUIRED_UNIT_TYPE = {
    "fire": "fire_truck",
    "medical": "ambulance",
    "accident": "ambulance",
    "crime": "police",
}

DEFAULT_LIMIT = 10
MAX_LIMIT = 50
