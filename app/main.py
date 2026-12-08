"""Application entry point: uvicorn app.main:app"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.errors import ApiError
from app.routers import incidents, system, units

app = FastAPI(title="Byte City Dispatch Desk API", version="1.0.0")

app.include_router(system.router)
app.include_router(incidents.router)
app.include_router(units.router)


def _error(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": code, "message": message}, status_code=status_code)


@app.exception_handler(ApiError)
async def handle_api_error(request: Request, exc: ApiError):
    return _error(exc.status_code, exc.code, exc.message)


@app.exception_handler(HTTPException)
async def handle_http_error(request: Request, exc: HTTPException):
    # Unknown path or wrong method: keep the same JSON error shape.
    codes = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return _error(exc.status_code, codes.get(exc.status_code, "HTTP_ERROR"), str(exc.detail))


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception):
    return _error(500, "INTERNAL_ERROR", "Unexpected server error")
