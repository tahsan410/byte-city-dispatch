from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app import api_docs
from app.store import store
from app.validators import parse_json_object, validate_unit, validate_unit_query

router = APIRouter()


@router.post("/units", status_code=201, openapi_extra=api_docs.CREATE_UNIT)
async def create_unit(request: Request):
    data = validate_unit(parse_json_object(await request.body()))
    return JSONResponse(store.create_unit(data).to_dict(), status_code=201)


@router.get("/units", openapi_extra=api_docs.LIST_UNITS)
async def list_units(request: Request):
    status = validate_unit_query(request.query_params)
    return {"items": [u.to_dict() for u in store.list_units(status)]}
