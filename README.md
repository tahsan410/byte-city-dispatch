# Byte City Dispatch Desk API

REST API that records incidents, scores their urgency and assigns response units.

**Tech stack:** Python 3.12, FastAPI, Uvicorn, in-memory storage.

## Setup and run

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

Interactive docs: http://127.0.0.1:8000/docs
On `/docs`, click **Try it out** to edit the example body or filters, then **Execute**.

With Docker:

```bash
docker build -t byte-city .
docker run -p 8000:8000 byte-city
```

## Test

```bash
pip install -r requirements-dev.txt
python -m pytest                                      # logic tests
python scripts/smoke_test.py http://127.0.0.1:8000    # HTTP tests, server must be running
```

The smoke test calls `POST /reset`, so it deletes all data on the target server.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Liveness check |
| POST | /reset | Clear data and counters |
| POST | /incidents | Report an incident |
| GET | /incidents | List (status, type, level, district, limit, offset) |
| GET | /incidents/{id} | Get one incident |
| POST | /units | Register a unit |
| GET | /units | List units (status) |
| POST | /incidents/{id}/assign | Assign the best available unit |
| POST | /incidents/{id}/resolve | Resolve and free the unit |
| GET | /stats | Statistics |

## Project structure

```
app/
  main.py         app and error handlers
  routers/        HTTP endpoints
  validators.py   strict request validation
  scoring.py      priority formula
  store.py        in-memory data and business rules
  models.py       Incident and Unit
  constants.py    values from the specification
  api_docs.py     examples shown on /docs
  errors.py       error types
tests/            logic tests
scripts/          HTTP smoke test
```

## Design decisions

- Validation is manual so strings, floats and booleans are never converted to integers.
- One worker only, because data lives in process memory. A restart clears all data.
- Text fields are trimmed before the length check and stored trimmed (including unit name).
- A resolved incident keeps `assigned_unit` as a record of who handled it.
- An empty `district` filter is rejected with 400.

## Deploy (Render)

1. Push this folder to a GitHub repository.
2. On Render: New > Blueprint, select the repository (`render.yaml` is used).
3. Check `https://<your-app>.onrender.com/health`.

Free hosting plans may sleep when idle, which loses in-memory data and makes the first
request slow. For graded evaluation use a plan or host that stays awake.

## AI tools used

- Claude (Anthropic): code generation, tests and README.
- _Add any other tools your team used._

## Credits

FastAPI, Starlette, Pydantic, Uvicorn, pytest.
