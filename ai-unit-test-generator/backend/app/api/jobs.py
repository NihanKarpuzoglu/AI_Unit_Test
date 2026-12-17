"""
File:    backend/app/api/jobs.py
Project: AI Unit Test Generator
Purpose: Routes for test generation: start a job, poll its progress, cancel
         it, re-run edited tests ("Run & take coverage"), confirm (save the
         tests) and save the result to the results database.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from ..core import results_db
from ..core.generator import manager
from . import errors

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


class StartBody(BaseModel):
    project_root: str
    mode: str = "source"                 # "source" | "diff"
    targets: list[dict]
    target_commit: str = ""
    base_commit: str = ""
    pass_goal: float | str | None = None      # empty -> 100 %
    coverage_goal: float | str | None = None  # empty -> 85 %
    provider: str = "demo"
    model: str = ""
    max_rounds: int = 5
    settings: dict | None = None
    user_request: str = ""                    # optional extra instructions for the model


@router.post("")
def start(body: StartBody):
    with errors():
        return manager.start(body.model_dump()).snapshot()


@router.get("/{job_id}")
def status(job_id: str, since: int = 0):
    with errors():
        return manager.get(job_id).snapshot(since)


@router.post("/{job_id}/cancel")
def cancel(job_id: str):
    with errors():
        manager.get(job_id).cancel()
        return {"ok": True}


class FilesBody(BaseModel):
    files: dict[str, str]


@router.post("/{job_id}/rerun")
def rerun(job_id: str, body: FilesBody):
    with errors():
        job = manager.get(job_id)
        manager.rerun(job, body.files)
        return job.snapshot()


class ConfirmBody(BaseModel):
    files: dict[str, str]
    output_dir: str = ""
    overwrite: bool = False


@router.post("/{job_id}/confirm")
def confirm(job_id: str, body: ConfirmBody):
    with errors():
        return manager.confirm(manager.get(job_id), body.output_dir, body.files, body.overwrite)


class RecordBody(BaseModel):
    note: str = ""


@router.post("/{job_id}/record")
def record(job_id: str, body: RecordBody):
    """Store the run's result in the results database (the preview page's
    "Save result to database" button). Saving the same run again updates it."""
    with errors():
        job = manager.get(job_id)
        saved = results_db.save(results_db.record_for(job, body.note))
        job.recorded_id = saved["id"]
        return saved
