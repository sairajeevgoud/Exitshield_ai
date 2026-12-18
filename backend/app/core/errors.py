"""Consistent API exception classes and FastAPI error handlers."""

from __future__ import annotations

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas.error import ErrorDetail, ErrorResponse

logger = logging.getLogger("exitshield")


class AppError(Exception):
    """Domain/application error producing a standardized error response."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 400,
        code: str = "APPLICATION_ERROR",
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details


def _request_id_from(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


def _status_code_to_error_code(status_code: int) -> str:
    try:
        return HTTPStatus(status_code).name
    except ValueError:
        return "HTTP_ERROR"


def _build_json_error(
    *,
    status_code: int,
    code: str,
    message: str,
    request_id: str,
    details: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    payload = ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            request_id=request_id,
            details=details,
        )
    )
    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(exclude_none=True),
        headers={"X-Request-ID": request_id},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach consistent JSON exception handlers to the FastAPI application."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        req_id = _request_id_from(request)
        logger.warning(
            "AppError [%s] %s on %s %s (request_id=%s)",
            exc.code,
            exc.message,
            request.method,
            request.url.path,
            req_id,
        )
        return _build_json_error(
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            request_id=req_id,
            details=exc.details,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        req_id = _request_id_from(request)
        message = exc.detail if isinstance(exc.detail, str) else "HTTP request error."
        return _build_json_error(
            status_code=exc.status_code,
            code=_status_code_to_error_code(exc.status_code),
            message=message,
            request_id=req_id,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        req_id = _request_id_from(request)
        sanitized_errors = [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": str(err.get("msg", "Invalid value")),
                "type": str(err.get("type", "value_error")),
            }
            for err in exc.errors()
        ]
        return _build_json_error(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Request payload failed validation.",
            request_id=req_id,
            details=sanitized_errors,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        req_id = _request_id_from(request)
        logger.error(
            "Unhandled exception on %s %s (request_id=%s): %s",
            request.method,
            request.url.path,
            req_id,
            type(exc).__name__,
        )
        return _build_json_error(
            status_code=500,
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected internal server error occurred.",
            request_id=req_id,
        )

