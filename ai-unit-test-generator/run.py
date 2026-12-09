#!/usr/bin/env python3
"""
File:    run.py
Project: AI Unit Test Generator
Purpose: Starts the desktop application: a native window (pywebview, which
         uses Microsoft Edge WebView2 on Windows) showing the built GUI from
         frontend/dist. The GUI talks to the Python engine through the
         window's JavaScript bridge (``window.pywebview.api``), not over
         the network: each call is handed in-process to the API routes.

Usage:   pythonw run.py              normal start (no console window)
         python  run.py --debug      with the browser developer tools
         python  run.py --dev URL    GUI from the Vite dev server (npm run dev)
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))
INDEX = ROOT / "frontend" / "dist" / "index.html"
TITLE = "AI Unit Test Generator"


class Bridge:
    """Methods the GUI calls as ``window.pywebview.api.<name>(...)``.
    Names starting with "_" are not visible to the GUI."""

    def __init__(self, client) -> None:
        self._client = client
        self._window = None

    def request(self, method: str, url: str, body: str | None = None) -> dict:
        """One API call, e.g. ("GET", "/api/health"). Returns status and JSON text."""
        headers = {"Content-Type": "application/json"} if body is not None else {}
        resp = self._client.request(method, url, content=body, headers=headers)
        return {"status": resp.status_code, "body": resp.text}

    def pick_folder(self, initial: str = "") -> str | None:
        """Native "Select folder" dialog. Returns the chosen path or None."""
        import webview

        kind = getattr(getattr(webview, "FileDialog", None), "FOLDER", None)
        if kind is None:
            kind = webview.FOLDER_DIALOG  # pywebview < 6
        start = initial if initial and os.path.isdir(initial) else ""
        chosen = self._window.create_file_dialog(kind, directory=start)
        if not chosen:
            return None
        return chosen[0] if isinstance(chosen, (list, tuple)) else str(chosen)


def main() -> None:
    parser = argparse.ArgumentParser(description=TITLE)
    parser.add_argument("--debug", action="store_true", help="enable the developer tools (F12)")
    parser.add_argument("--dev", metavar="URL", help="load the GUI from a Vite dev server, e.g. http://localhost:5173")
    args = parser.parse_args()

    import webview
    from fastapi.testclient import TestClient

    from app import config
    from app.main import create_app

    if not args.dev and not INDEX.is_file():
        raise RuntimeError(f"The GUI is not built: {INDEX} is missing.\n"
                           "Run 'npm install' and 'npm run build' in the frontend folder.")
    # In-process client: requests go straight to the routes, no socket is opened.
    bridge = Bridge(TestClient(create_app(), raise_server_exceptions=False))
    window = webview.create_window(TITLE, args.dev or str(INDEX), js_api=bridge,
                                   width=1400, height=860, min_size=(1000, 640), maximized=True)
    bridge._window = window  # noqa: SLF001
    storage = config.DATA_DIR / "webview"
    storage.mkdir(parents=True, exist_ok=True)
    # The GUI is local files: an HTTP cache only risks old or broken copies
    # (e.g. after a GUI rebuild). Local Storage, which keeps settings, stays.
    for cache in ("Cache", "Code Cache"):
        shutil.rmtree(storage / "EBWebView" / "Default" / cache, ignore_errors=True)
    _fix_mime_types()
    # http_server: pywebview serves frontend/dist to its own window only
    # (127.0.0.1, random port) so the built /assets/... paths resolve.
    # private_mode=False keeps the GUI's saved choices (model, settings).
    webview.start(debug=args.debug, http_server=not args.dev, private_mode=False, storage_path=str(storage))


def _fix_mime_types() -> None:
    """pywebview's file server takes content types from Python's mimetypes,
    which on Windows reads the registry. Many PCs map .js to text/plain
    there, and WebView2 then refuses to run the GUI (a blank window)."""
    import mimetypes

    mimetypes.init()
    for ext, kind in ((".js", "text/javascript"), (".mjs", "text/javascript"), (".css", "text/css"),
                      (".svg", "image/svg+xml"), (".json", "application/json"), (".html", "text/html")):
        mimetypes.add_type(kind, ext)


def _report(exc: BaseException) -> None:
    """Show start-up errors even when started without a console (pythonw)."""
    text = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    try:
        from app import config

        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        log = config.DATA_DIR / "error.log"
        log.write_text(text, encoding="utf-8")
        text = f"{exc}\n\nDetails were written to {log}"
    except Exception:  # noqa: BLE001
        pass
    print(text, file=sys.stderr)
    if os.name == "nt":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, text, f"{TITLE} could not start", 0x10)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001
        _report(exc)
        sys.exit(1)
    # Background generation threads must not keep an invisible process alive.
    os._exit(0)
