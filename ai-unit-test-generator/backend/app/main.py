"""
File:    backend/app/main.py
Project: AI Unit Test Generator
Purpose: Collects the JSON API routes (/api/...) into one application object.
         The desktop window (run.py) calls these routes in-process through
         its JavaScript bridge; there is no network server.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from . import __version__, config
from .api import git, jobs, models, project
from .core import generator, test_runner


def create_app() -> FastAPI:
    config.ensure_dirs()
    generator.cleanup_old_jobs()
    app = FastAPI(title="AI Unit Test Generator", version=__version__)

    for module in (project, git, models, jobs):
        app.include_router(module.router)

    @app.get("/api/health")
    def health():
        """Version, defaults and which build tools were found."""
        return {"version": __version__, "toolchain": test_runner.toolchain_status(),
                "defaults": {"pass_goal": config.DEFAULT_PASS_GOAL, "coverage_goal": config.DEFAULT_COVERAGE_GOAL,
                             "max_rounds": config.DEFAULT_MAX_ROUNDS, "cxx": config.DEFAULT_CXX,
                             "cc": config.DEFAULT_CC, "gcov": config.DEFAULT_GCOV,
                             "test_subdir": config.DEFAULT_TEST_SUBDIR},
                "results_db": str(config.RESULTS_DB)}

    @app.exception_handler(Exception)
    async def unexpected(_: Request, exc: Exception):
        return JSONResponse(status_code=500, content={"detail": f"Internal error: {exc}"})

    return app
