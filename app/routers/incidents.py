from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app import api_docs
from app.store import store
from app.validators import parse_json_object, validate_incident, validate_incident_query

router = APIRouter()


@router.post("/incidents", status_code=201, openapi_extra=api_docs.CREATE_INCIDENT)
async def create_incident(request: Request):
    data = validate_incident(parse_json_object(await request.body()))
    return JSONResponse(store.create_incident(data).to_dict(), status_code=201)


@router.get("/incidents", openapi_extra=api_docs.LIST_INCIDENTS)
async def list_incidents(request: Request):
    return store.list_incidents(validate_incident_query(request.query_params))


@router.get("/incidents/{incident_id}")
async def get_incident(incident_id: str):
    return store.get_incident(incident_id).to_dict()


@router.post("/incidents/{incident_id}/assign")
async def assign_incident(incident_id: str):
    incident, unit = store.assign(incident_id)
    return {"incident": incident.to_dict(), "unit": unit.to_dict()}


@router.post("/incidents/{incident_id}/resolve")
async def resolve_incident(incident_id: str):
    incident, unit = store.resolve(incident_id)
    return {"incident": incident.to_dict(), "unit": unit.to_dict()}
