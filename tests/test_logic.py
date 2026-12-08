"""Unit tests for scoring, validation and business rules. Run: python -m pytest"""

import json

import pytest

from app.errors import ApiError
from app.scoring import priority_level, priority_score
from app.store import Store
from app.validators import (
    parse_json_object,
    validate_incident,
    validate_incident_query,
    validate_unit,
)

BASE = {
    "type": "medical",
    "severity": 3,
    "district": "Zindabazar",
    "people_affected": 2,
    "description": "Chest pain at bus stand",
    "reported_at": "2027-01-01T08:30:00Z",
}


def code_of(func, *args) -> str:
    with pytest.raises(ApiError) as caught:
        func(*args)
    return caught.value.code


def test_scores():
    assert priority_score("medical", 3, 2, "Chest pain") == 74
    assert priority_score("fire", 5, 12, "Warehouse EXPLOSION, workers trapped") == 100
    assert priority_score("crime", 1, 0, "Bike theft") == 20
    assert priority_score("accident", 2, 5, "Two cars collided") == 55
    assert priority_score("crime", 1, 0, "Children child CHILD") == 25
    assert priority_score("crime", 1, 0, "child trapped explosion") == 35


@pytest.mark.parametrize("score,level", [
    (0, "LOW"), (39, "LOW"), (40, "MEDIUM"), (59, "MEDIUM"),
    (60, "HIGH"), (79, "HIGH"), (80, "CRITICAL"), (100, "CRITICAL"),
])
def test_levels(score, level):
    assert priority_level(score) == level


@pytest.mark.parametrize("field,value", [
    ("severity", 0), ("severity", 6), ("severity", "3"), ("severity", 3.0),
    ("severity", True), ("severity", None),
    ("people_affected", -1), ("people_affected", 10001), ("people_affected", False),
    ("type", "flood"), ("type", "Fire"), ("type", ["fire"]),
    ("district", "   "), ("district", "a" * 51), ("district", 5),
    ("description", ""), ("description", "a" * 501), ("description", "\ud800"),
    ("reported_at", "2027-02-30T10:00:00Z"), ("reported_at", "2027-01-01T24:00:00Z"),
    ("reported_at", "2027-01-01T10:00:60Z"), ("reported_at", "2027-1-1T10:00:00Z"),
    ("reported_at", "2027-01-01T10:00:00+00:00"), ("reported_at", "2027-01-01T10:00:00Z\n"),
])
def test_invalid_incident_values(field, value):
    assert code_of(validate_incident, {**BASE, field: value}) == "VALIDATION_ERROR"


@pytest.mark.parametrize("field", list(BASE))
def test_missing_fields(field):
    data = {k: v for k, v in BASE.items() if k != field}
    assert code_of(validate_incident, data) == "VALIDATION_ERROR"


def test_trimming_and_extra_fields():
    result = validate_incident({**BASE, "district": "  Zindabazar  ", "extra": 1})
    assert result["district"] == "Zindabazar"
    assert "extra" not in result


@pytest.mark.parametrize("raw", [b"{broken json", b"", b"\xff", b'{"severity": NaN}'])
def test_invalid_json(raw):
    assert code_of(parse_json_object, raw) == "INVALID_JSON"


@pytest.mark.parametrize("value", [[], "text", 5, None])
def test_non_object_body(value):
    assert code_of(parse_json_object, json.dumps(value).encode()) == "VALIDATION_ERROR"


@pytest.mark.parametrize("params", [
    {"limit": "0"}, {"limit": "51"}, {"limit": "abc"}, {"limit": "2.5"}, {"limit": ""},
    {"offset": "-1"}, {"status": "closed"}, {"level": "high"}, {"type": "flood"},
])
def test_invalid_query(params):
    assert code_of(validate_incident_query, params) == "VALIDATION_ERROR"


def test_sorting_filtering_and_pagination():
    store = Store()
    store.create_incident(validate_incident({**BASE, "reported_at": "2027-01-02T00:00:00Z"}))
    store.create_incident(validate_incident(BASE))
    store.create_incident(validate_incident(BASE))
    page = store.list_incidents(validate_incident_query({"district": "ZINDABAZAR"}))
    assert [i["id"] for i in page["items"]] == ["INC-0002", "INC-0003", "INC-0001"]
    page = store.list_incidents(validate_incident_query({"limit": "1", "offset": "2"}))
    assert page["total"] == 3 and page["items"][0]["id"] == "INC-0001"


def test_assignment_rules():
    store = Store()

    def unit(name, district):
        return store.create_unit(
            validate_unit({"name": name, "type": "ambulance", "district": district})
        )

    unit("Alpha", "Ambarkhana")
    unit("zulu", "zindabazar")
    unit("Bravo", "ZINDABAZAR")
    assert code_of(unit, "ALPHA", "X") == "DUPLICATE_UNIT"

    for _ in range(4):
        store.create_incident(validate_incident(BASE))
    assert store.assign("INC-0001")[1].name == "Bravo"
    assert store.assign("INC-0002")[1].name == "zulu"
    assert store.assign("INC-0003")[1].name == "Alpha"
    assert code_of(store.assign, "INC-0004") == "NO_UNIT_AVAILABLE"
    assert code_of(store.assign, "INC-0001") == "INVALID_STATE"
    assert code_of(store.resolve, "INC-0004") == "INVALID_STATE"
    assert store.resolve("INC-0001")[1].status == "available"
    assert code_of(store.resolve, "INC-0001") == "INVALID_STATE"
    assert code_of(store.assign, "INC-9999") == "NOT_FOUND"


def test_stats_and_reset():
    store = Store()
    assert store.stats()["avg_priority_score"] == 0
    store.create_incident(validate_incident(BASE))
    stats = store.stats()
    assert stats["avg_priority_score"] == 74
    assert set(stats["by_level"]) == {"CRITICAL", "HIGH", "MEDIUM", "LOW"}
    store.reset()
    assert store.stats()["total"] == 0
    assert store.create_incident(validate_incident(BASE)).id == "INC-0001"
