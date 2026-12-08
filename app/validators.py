"""Strict request validation.

Done by hand (not with Pydantic models) so that no value is silently converted
("3" -> 3, true -> 1) and the status codes match the specification exactly.
"""

import json
import re
from datetime import datetime
from typing import Any, Mapping, Optional

from app.constants import (
    DEFAULT_LIMIT,
    INCIDENT_STATUSES,
    INCIDENT_TYPES,
    MAX_LIMIT,
    PRIORITY_LEVELS,
    UNIT_STATUSES,
    UNIT_TYPES,
)
from app.errors import invalid_json, validation_error

TIMESTAMP_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
DIGITS_RE = re.compile(r"[0-9]{1,18}")


def _reject_constant(value: str):
    # NaN and Infinity are accepted by Python but are not valid JSON.
    raise ValueError(f"Invalid JSON constant: {value}")


def parse_json_object(raw: bytes) -> dict:
    try:
        data = json.loads(raw.decode("utf-8"), parse_constant=_reject_constant)
    except (ValueError, RecursionError):
        raise invalid_json()
    if not isinstance(data, dict):
        raise validation_error("Request body must be a JSON object")
    return data


def _required(data: dict, field: str) -> Any:
    if field not in data:
        raise validation_error(f"'{field}' is required")
    return data[field]


def _string(data: dict, field: str, max_length: int) -> str:
    value = _required(data, field)
    if not isinstance(value, str):
        raise validation_error(f"'{field}' must be a string")
    value = value.strip()
    if not 1 <= len(value) <= max_length:
        raise validation_error(f"'{field}' must be 1 to {max_length} characters")
    try:
        value.encode("utf-8")  # a lone surrogate would break the JSON response
    except UnicodeEncodeError:
        raise validation_error(f"'{field}' contains invalid characters")
    return value


def _integer(data: dict, field: str, minimum: int, maximum: int) -> int:
    value = _required(data, field)
    # type() instead of isinstance(): bool is a subclass of int and must be rejected.
    if type(value) is not int:
        raise validation_error(f"'{field}' must be an integer")
    if not minimum <= value <= maximum:
        raise validation_error(f"'{field}' must be between {minimum} and {maximum}")
    return value


def _choice(data: dict, field: str, allowed: tuple) -> str:
    value = _required(data, field)
    if not isinstance(value, str) or value not in allowed:
        raise validation_error(f"'{field}' must be one of: {', '.join(allowed)}")
    return value


def _timestamp(data: dict, field: str) -> str:
    value = _required(data, field)
    if not isinstance(value, str) or not TIMESTAMP_RE.fullmatch(value):
        raise validation_error(f"'{field}' must be in the form YYYY-MM-DDTHH:MM:SSZ")
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")  # rejects e.g. 30 February
    except ValueError:
        raise validation_error(f"'{field}' is not a real date and time")
    return value


def validate_incident(data: dict) -> dict:
    return {
        "type": _choice(data, "type", INCIDENT_TYPES),
        "severity": _integer(data, "severity", 1, 5),
        "district": _string(data, "district", 50),
        "people_affected": _integer(data, "people_affected", 0, 10000),
        "description": _string(data, "description", 500),
        "reported_at": _timestamp(data, "reported_at"),
    }


def validate_unit(data: dict) -> dict:
    return {
        "name": _string(data, "name", 30),
        "type": _choice(data, "type", UNIT_TYPES),
        "district": _string(data, "district", 50),
    }


def _query_choice(params: Mapping[str, str], name: str, allowed: tuple) -> Optional[str]:
    value = params.get(name)
    if value is not None and value not in allowed:
        raise validation_error(f"'{name}' must be one of: {', '.join(allowed)}")
    return value


def _query_int(params: Mapping[str, str], name: str, default: int,
               minimum: int, maximum: Optional[int] = None) -> int:
    raw = params.get(name)
    if raw is None:
        return default
    if not DIGITS_RE.fullmatch(raw):
        raise validation_error(f"'{name}' must be an integer")
    value = int(raw)
    if value < minimum or (maximum is not None and value > maximum):
        raise validation_error(f"'{name}' is out of range")
    return value


def validate_incident_query(params: Mapping[str, str]) -> dict:
    district = params.get("district")
    if district is not None and not district.strip():
        raise validation_error("'district' must not be empty")
    return {
        "status": _query_choice(params, "status", INCIDENT_STATUSES),
        "type": _query_choice(params, "type", INCIDENT_TYPES),
        "level": _query_choice(params, "level", PRIORITY_LEVELS),
        "district": district,
        "limit": _query_int(params, "limit", DEFAULT_LIMIT, 1, MAX_LIMIT),
        "offset": _query_int(params, "offset", 0, 0),
    }


def validate_unit_query(params: Mapping[str, str]) -> Optional[str]:
    return _query_choice(params, "status", UNIT_STATUSES)
