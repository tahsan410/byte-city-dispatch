"""End-to-end check over HTTP (public tests P1-P6 and edge cases). Standard library only.

Usage: python scripts/smoke_test.py http://127.0.0.1:8000
WARNING: it calls POST /reset, which deletes all data on the target server.
"""

import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE_URL = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
failures = []
passed = 0


def call(method, path, body=None, raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    request = urllib.request.Request(
        BASE_URL + path, data=data, method=method, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def check(label, condition, detail=""):
    global passed
    if condition:
        passed += 1
    else:
        failures.append(f"{label} {detail}")


def incident(kind, severity, district, people, description, minute):
    return {"type": kind, "severity": severity, "district": district,
            "people_affected": people, "description": description,
            "reported_at": f"2027-01-01T{minute}:00Z"}


def expect_error(label, response, status, code):
    check(label, response[0] == status and response[1].get("error") == code, str(response))


check("health", call("GET", "/health") == (200, {"status": "ok"}))
check("reset", call("POST", "/reset") == (200, {"status": "reset"}))

p1 = incident("medical", 3, "Zindabazar", 2, "Chest pain at bus stand", "08:30")
cases = [
    ("P1", p1, 74, "HIGH"),
    ("P2", incident("fire", 5, "Ambarkhana", 12, "Warehouse EXPLOSION, workers trapped", "09:00"),
     100, "CRITICAL"),
    ("P3a", incident("crime", 1, "Subid Bazar", 0, "Bike theft", "09:10"), 20, "LOW"),
    ("P3b", incident("accident", 2, "Subid Bazar", 5, "Two cars collided", "09:20"), 55, "MEDIUM"),
]
for number, (label, body, score, level) in enumerate(cases, 1):
    status, data = call("POST", "/incidents", body)
    check(label, status == 201 and data["id"] == f"INC-{number:04d}"
          and data["priority_score"] == score and data["priority_level"] == level
          and data["status"] == "open" and data["assigned_unit"] is None, str(data))

for field, value in [("severity", 6), ("severity", "3"), ("type", "flood"),
                     ("reported_at", "2027-02-30T10:00:00Z")]:
    expect_error(f"P4 {field}={value}", call("POST", "/incidents", {**p1, field: value}),
                 400, "VALIDATION_ERROR")
missing = {k: v for k, v in p1.items() if k != "description"}
expect_error("P4 missing", call("POST", "/incidents", missing), 400, "VALIDATION_ERROR")
expect_error("P4 json", call("POST", "/incidents", raw=b"{broken json"), 400, "INVALID_JSON")

status, data = call("GET", "/incidents?limit=2")
check("P5 list", status == 200 and (data["total"], data["limit"], data["offset"]) == (4, 2, 0)
      and [i["id"] for i in data["items"]] == ["INC-0002", "INC-0001"], str(data))
status, data = call("GET", "/incidents?level=LOW")
check("P5 level", data["total"] == 1 and data["items"][0]["id"] == "INC-0003", str(data))
expect_error("P5 limit", call("GET", "/incidents?limit=0"), 400, "VALIDATION_ERROR")

medic2 = {"name": "Medic-2", "type": "ambulance", "district": "Ambarkhana"}
medic1 = {"name": "Medic-1", "type": "ambulance", "district": "Zindabazar"}
status, data = call("POST", "/units", medic2)
check("P6 unit1", status == 201 and data["id"] == "UNIT-001", str(data))
status, data = call("POST", "/units", medic1)
check("P6 unit2", status == 201 and data["id"] == "UNIT-002", str(data))
expect_error("P6 dup", call("POST", "/units", {**medic1, "name": "medic-1"}), 409, "DUPLICATE_UNIT")
status, data = call("POST", "/incidents/INC-0001/assign")
check("P6 assign", status == 200 and data["unit"]["id"] == "UNIT-002"
      and data["unit"]["status"] == "busy" and data["incident"]["status"] == "assigned", str(data))
expect_error("P6 reassign", call("POST", "/incidents/INC-0001/assign"), 409, "INVALID_STATE")
expect_error("P6 no unit", call("POST", "/incidents/INC-0002/assign"), 409, "NO_UNIT_AVAILABLE")
status, data = call("GET", "/units?status=busy")
check("units busy", [u["id"] for u in data["items"]] == ["UNIT-002"], str(data))
status, data = call("POST", "/incidents/INC-0001/resolve")
check("P6 resolve", status == 200 and data["unit"]["status"] == "available"
      and data["incident"]["status"] == "resolved", str(data))
expect_error("P6 re-resolve", call("POST", "/incidents/INC-0001/resolve"), 409, "INVALID_STATE")
expect_error("P6 404", call("GET", "/incidents/INC-9999"), 404, "NOT_FOUND")
expect_error("unknown path", call("GET", "/nope"), 404, "NOT_FOUND")
expect_error("bad unit filter", call("GET", "/units?status=x"), 400, "VALIDATION_ERROR")

status, data = call("GET", "/stats")
check("stats", data == {"total": 4, "by_status": {"open": 3, "assigned": 0, "resolved": 1},
                        "by_level": {"CRITICAL": 1, "HIGH": 1, "MEDIUM": 1, "LOW": 1},
                        "avg_priority_score": 62.25}, str(data))

# 20 concurrent requests: ids must stay unique.
call("POST", "/reset")
started = time.perf_counter()
with ThreadPoolExecutor(max_workers=20) as pool:
    results = list(pool.map(lambda _: call("POST", "/incidents", p1), range(200)))
elapsed = time.perf_counter() - started
check("concurrency", all(s == 201 for s, _ in results)
      and len({d["id"] for _, d in results}) == 200)
call("POST", "/reset")

print(f"passed: {passed}, failed: {len(failures)}, 200 concurrent requests in {elapsed:.2f}s")
for failure in failures:
    print("FAIL:", failure)
sys.exit(1 if failures else 0)
