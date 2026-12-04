"""FastAPI application factory."""

from fastapi import FastAPI

from voxguard.api.health import router as health_router
from voxguard.api.routes import router as evaluation_router
from voxguard.infrastructure.database import initialize_database


def create_app() -> FastAPI:
    """Create and configure the VoxGuard API application."""

    initialize_database()

    app = FastAPI(
        title="VoxGuard API",
        description=(
            "Safety and invariant verification API "
            "for autonomous AI voice agents."
        ),
        version="0.1.0",
    )

    app.include_router(health_router)
    app.include_router(evaluation_router)

    return app


app = create_app()
