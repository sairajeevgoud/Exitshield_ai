"""FastAPI application factory for ExitShield AI."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.demo import router as demo_router
from app.api.employees import router as employees_router
from app.api.exits import router as exits_router
from app.api.health import router as health_router
from app.api.memory import router as memory_router
from app.core.config import Settings, get_settings
from app.core.database import Base, build_engine, build_session_factory
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.memory.adapter import HindsightMemoryAdapter
from app.models import offboarding as _offboarding_models  # noqa: F401
from app.services.seed_service import seed_synthetic_demo_data


class RequestIdMiddleware:
    """Pure ASGI middleware attaching a correlation X-Request-ID to every request/response."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = ""
        for header_name, header_value in scope.get("headers", ()):
            if header_name.lower() == b"x-request-id":
                request_id = header_value.decode("latin-1").strip()
                break
        if not request_id:
            request_id = uuid4().hex

        scope.setdefault("state", {})["request_id"] = request_id

        async def send_with_request_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id
            await send(message)

        await self.app(scope, receive, send_with_request_id)


def create_app(
    settings: Settings | None = None,
    *,
    memory_adapter: HindsightMemoryAdapter | None = None,
) -> FastAPI:
    """Construct and configure the ExitShield AI FastAPI application."""
    resolved_settings = settings or get_settings()
    logger = configure_logging(
        level=resolved_settings.log_level,
        explicit_secrets=resolved_settings.sensitive_values(),
    )

    engine = build_engine(resolved_settings.database_url)
    session_factory = build_session_factory(engine)
    resolved_memory_adapter = memory_adapter or HindsightMemoryAdapter(resolved_settings)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(bind=engine)
        if resolved_settings.app_env != "test":
            with session_factory() as db_session:
                seed_result = seed_synthetic_demo_data(db_session)
                logger.info(
                    "SQLite demo seed state: total_employees=%d total_cases=%d",
                    seed_result["total_employees"],
                    seed_result["total_cases"],
                )
        logger.info(
            "Starting %s v%s (%s) in '%s' mode",
            resolved_settings.app_name,
            resolved_settings.app_version,
            resolved_settings.milestone,
            resolved_settings.app_env,
        )
        try:
            yield
        finally:
            logger.info("Shutting down %s", resolved_settings.app_name)
            await application.state.memory_adapter.aclose()
            application.state.db_engine.dispose()

    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description=(
            "Memory-powered employee offboarding assurance backend "
            "(M00-M05: Foundation, Hindsight Memory, Risk Graph, Adaptive Agent & Learning Loop)."
        ),
        lifespan=lifespan,
    )

    application.state.settings = resolved_settings
    application.state.db_engine = engine
    application.state.db_session_factory = session_factory
    application.state.memory_adapter = resolved_memory_adapter
    application.state.hindsight_connected = False

    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    application.add_middleware(RequestIdMiddleware)

    register_exception_handlers(application)
    application.include_router(health_router)
    application.include_router(memory_router)
    application.include_router(employees_router)
    application.include_router(exits_router)
    application.include_router(demo_router)

    return application


app = create_app()
