"""In-memory storage and business rules.

No method here awaits anything and every route handler is `async`, so each
operation runs to completion on the single event loop. This keeps counters and
unit assignment safe under concurrent requests, as long as the server runs with
exactly ONE worker process.
"""

from decimal import ROUND_HALF_UP, Decimal

from app.constants import INCIDENT_STATUSES, PRIORITY_LEVELS, REQUIRED_UNIT_TYPE
from app.errors import conflict, not_found
from app.models import Incident, Unit
from app.scoring import priority_level, priority_score


class Store:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.incidents: dict[str, Incident] = {}
        self.units: dict[str, Unit] = {}
        self._incident_counter = 0
        self._unit_counter = 0

    # ---------- incidents ----------

    def create_incident(self, data: dict) -> Incident:
        self._incident_counter += 1
        seq = self._incident_counter
        score = priority_score(
            data["type"], data["severity"], data["people_affected"], data["description"]
        )
        incident = Incident(
            seq=seq,
            id=f"INC-{seq:04d}",
            priority_score=score,
            priority_level=priority_level(score),
            **data,
        )
        self.incidents[incident.id] = incident
        return incident

    def get_incident(self, incident_id: str) -> Incident:
        incident = self.incidents.get(incident_id)
        if incident is None:
            raise not_found(f"Incident {incident_id} not found")
        return incident

    def list_incidents(self, query: dict) -> dict:
        district = query["district"].casefold() if query["district"] is not None else None
        matches = [
            i for i in self.incidents.values()
            if (query["status"] is None or i.status == query["status"])
            and (query["type"] is None or i.type == query["type"])
            and (query["level"] is None or i.priority_level == query["level"])
            and (district is None or i.district.casefold() == district)
        ]
        # The fixed timestamp format sorts correctly as plain text.
        matches.sort(key=lambda i: (-i.priority_score, i.reported_at, i.seq))
        limit, offset = query["limit"], query["offset"]
        return {
            "total": len(matches),
            "limit": limit,
            "offset": offset,
            "items": [i.to_dict() for i in matches[offset:offset + limit]],
        }

    # ---------- units ----------

    def create_unit(self, data: dict) -> Unit:
        name = data["name"].casefold()
        if any(u.name.casefold() == name for u in self.units.values()):
            raise conflict("DUPLICATE_UNIT", f"Unit name '{data['name']}' is already used")
        self._unit_counter += 1
        seq = self._unit_counter
        unit = Unit(seq=seq, id=f"UNIT-{seq:03d}", **data)
        self.units[unit.id] = unit
        return unit

    def list_units(self, status: str | None) -> list[Unit]:
        # Insertion order is id order.
        return [u for u in self.units.values() if status is None or u.status == status]

    # ---------- state transitions ----------

    def assign(self, incident_id: str) -> tuple[Incident, Unit]:
        incident = self.get_incident(incident_id)
        if incident.status != "open":
            raise conflict("INVALID_STATE", f"Incident is {incident.status}, not open")

        required = REQUIRED_UNIT_TYPE[incident.type]
        candidates = [
            u for u in self.units.values()
            if u.status == "available" and u.type == required
        ]
        if not candidates:
            raise conflict("NO_UNIT_AVAILABLE", f"No available {required}")

        district = incident.district.casefold()
        # Same district first (False sorts before True), then name, then id.
        unit = min(
            candidates,
            key=lambda u: (u.district.casefold() != district, u.name.casefold(), u.seq),
        )
        incident.status = "assigned"
        incident.assigned_unit = unit.id
        unit.status = "busy"
        return incident, unit

    def resolve(self, incident_id: str) -> tuple[Incident, Unit]:
        incident = self.get_incident(incident_id)
        if incident.status != "assigned":
            raise conflict("INVALID_STATE", f"Incident is {incident.status}, not assigned")
        unit = self.units[incident.assigned_unit]
        incident.status = "resolved"  # assigned_unit stays as a record of who handled it
        unit.status = "available"
        return incident, unit

    # ---------- statistics ----------

    def stats(self) -> dict:
        by_status = {status: 0 for status in INCIDENT_STATUSES}
        by_level = {level: 0 for level in PRIORITY_LEVELS}
        score_sum = 0
        for incident in self.incidents.values():
            by_status[incident.status] += 1
            by_level[incident.priority_level] += 1
            score_sum += incident.priority_score

        total = len(self.incidents)
        average = 0
        if total:
            average = float(
                (Decimal(score_sum) / Decimal(total)).quantize(Decimal("0.01"), ROUND_HALF_UP)
            )
        return {
            "total": total,
            "by_status": by_status,
            "by_level": by_level,
            "avg_priority_score": average,
        }


store = Store()
