
"""Main application module for the Byte City Dispatch Desk API."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.errors import ApiError
from app.routers import incidents, system, units


app = FastAPI(
    title="Byte City Dispatch Desk API",
    version="1.0.0",
)

# Register application routers
for router in (
    system.router,
    incidents.router,
    units.router,
):
    app.include_router(router)


def _error(status_code: int, code: str, message: str) -> JSONResponse:
    """Build a standardized JSON error response."""
    return JSONResponse(
        content={
            "error": code,
            "message": message,
        },
        status_code=status_code,
    )


@app.exception_handler(ApiError)
async def handle_api_error(request: Request, exc: ApiError):
    """Handle application-specific API errors."""
    return _error(
        exc.status_code,
        exc.code,
        exc.message,
    )


@app.exception_handler(HTTPException)
async def handle_http_error(request: Request, exc: HTTPException):
    """Handle HTTP errors with a consistent response format."""
    error_codes = {
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
    }

    code = error_codes.get(exc.status_code, "HTTP_ERROR")

    return _error(
        exc.status_code,
        code,
        str(exc.detail),
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception):
    """Return a generic response for unexpected server errors."""
    return _error(
        500,
        "INTERNAL_ERROR",
        "Unexpected server error",
    )
