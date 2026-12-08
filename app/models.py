"""Data models (Section 04)."""

from dataclasses import asdict, dataclass
from typing import Optional


@dataclass
class Incident:
    seq: int  # internal counter used for sorting, not part of the response
    id: str
    type: str
    severity: int
    district: str
    people_affected: int
    description: str
    reported_at: str
    priority_score: int
    priority_level: str
    status: str = "open"
    assigned_unit: Optional[str] = None

    def to_dict(self) -> dict:
        data = asdict(self)
        del data["seq"]
        return data


@dataclass
class Unit:
    seq: int
    id: str
    name: str
    type: str
    district: str
    status: str = "available"

    def to_dict(self) -> dict:
        data = asdict(self)
        del data["seq"]
        return data
