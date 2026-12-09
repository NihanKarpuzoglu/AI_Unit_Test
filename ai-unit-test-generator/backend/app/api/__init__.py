"""
File:    backend/app/api/__init__.py
Project: AI Unit Test Generator
Purpose: HTTP API package. Each module holds the routes of one area and
         ``errors`` turns internal exceptions into readable HTTP errors.
"""

from __future__ import annotations

from contextlib import contextmanager

from fastapi import HTTPException

from ..core.git_service import GitError
from ..core.project import PathError
from ..providers import ProviderError


@contextmanager
def errors():
    """Map expected failures to HTTP 400/404 with a clear message."""
    try:
        yield
    except HTTPException:
        raise
    except KeyError as exc:
        raise HTTPException(404, f"Not found: {exc}") from exc
    except (PathError, GitError, ProviderError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, f"Permission denied: {exc.filename or exc}") from exc
    except OSError as exc:
        raise HTTPException(400, str(exc)) from exc
