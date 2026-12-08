"""Descriptions for the /docs page only. They do not change validation."""

from app.constants import (
    INCIDENT_STATUSES,
    INCIDENT_TYPES,
    PRIORITY_LEVELS,
    UNIT_STATUSES,
    UNIT_TYPES,
)


def _body(example: dict) -> dict:
    return {
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": {"type": "object"}, "example": example}},
        }
    }


def _query(name: str, schema: dict) -> dict:
    return {"name": name, "in": "query", "required": False, "schema": schema}


def _choice(name: str, values: tuple) -> dict:
    return _query(name, {"type": "string", "enum": list(values)})


CREATE_INCIDENT = _body({
    "type": "medical",
    "severity": 3,
    "district": "Zindabazar",
    "people_affected": 2,
    "description": "Chest pain at bus stand",
    "reported_at": "2027-01-01T08:30:00Z",
})

CREATE_UNIT = _body({"name": "Medic-1", "type": "ambulance", "district": "Zindabazar"})

LIST_INCIDENTS = {
    "parameters": [
        _choice("status", INCIDENT_STATUSES),
        _choice("type", INCIDENT_TYPES),
        _choice("level", PRIORITY_LEVELS),
        _query("district", {"type": "string"}),
        _query("limit", {"type": "integer"}),
        _query("offset", {"type": "integer"}),
    ]
}

LIST_UNITS = {"parameters": [_choice("status", UNIT_STATUSES)]}
