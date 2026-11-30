import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import ai, auth, dashboard, documents, images, projects
from app.core import database
from app.core.config import get_settings
from app.core.errors import install_error_handlers

log = logging.getLogger("patentvision")


class PlatformMiddleware:
    """Pure ASGI middleware for serverless hosting.

    - Requests arriving as /api/... (Vercel routes that prefix to this service) get root_path=/api, so the
      same routes answer at /projects locally and at /api/projects in production.
    - The Vercel request headers (including the short-lived OIDC token used for Blob credentials) are
      exposed to the Vercel SDK for the duration of the request.
    """

    def __init__(self, app, prefix: str) -> None:
        self.app = app
        self.prefix = prefix.rstrip("/")

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "websocket"):
            path = scope.get("path", "")
            if self.prefix and (path == self.prefix or path.startswith(self.prefix + "/")):
                scope = {**scope, "root_path": self.prefix}
            if scope["type"] == "http":
                try:
                    from vercel.headers import headers_from_asgi_scope, set_headers

                    set_headers(headers_from_asgi_scope(scope))
                except ImportError:
                    pass
        await self.app(scope, receive, send)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    if not settings.use_blob and not settings.on_vercel:
        settings.storage_root.mkdir(parents=True, exist_ok=True)
    try:
        database.init_db()
        # Clean up any jobs that were interrupted by a server restart or crash
        try:
            from app.models import ACTIVE_STATUSES, Image, ProcessingJob
            from sqlalchemy import update

            with database.SessionLocal() as db:
                db.execute(
                    update(Image)
                    .where(Image.processing_status.in_(ACTIVE_STATUSES))
                    .values(processing_status="Failed")
                )
                db.execute(
                    update(ProcessingJob)
                    .where(ProcessingJob.job_status.in_(ACTIVE_STATUSES))
                    .values(
                        job_status="Failed",
                        error_message="Processing interrupted by server restart. Click Generate to retry.",
                        failed_stage="server_restart",
                    )
                )
                db.commit()
        except Exception:
            log.warning("could not reset interrupted jobs on startup (database may be unconfigured)")
    except Exception:  # surfaced per request instead (e.g. database_not_configured)
        log.exception("database initialisation failed at startup")

    # Warm the AI background-removal model so the first request does not pay the cold-start penalty.
    # This runs in a background thread to avoid blocking the ASGI event loop.
    import threading

    def _warm_model() -> None:
        try:
            from app.ai.background import _shared_u2net_session
            _shared_u2net_session()
            log.info("rembg/U2Net model session warmed successfully")
        except Exception:
            log.warning("model warm-up failed (will retry on first request)", exc_info=True)

    threading.Thread(target=_warm_model, daemon=True, name="model-warmup").start()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="PatentVision AI",
        version="1.1.0",
        description="Turns product photographs into clean black-and-white patent-style outline drawings.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=settings.cors_origin_regex,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )
    app.add_middleware(PlatformMiddleware, prefix=settings.api_prefix)
    install_error_handlers(app)
    for router in (auth.router, projects.router, images.router, ai.router, dashboard.router, documents.router):
        app.include_router(router)

    @app.get("/", tags=["meta"])
    def root():
        return {"status": "ok", "service": "PatentVision AI"}

    @app.get("/health", tags=["meta"])
    def health():
        return {"status": "ok"}

    return app


app = create_app()
