"""
File:    backend/app/settings_store.py
Project: AI Unit Test Generator
Purpose: Keeps the AI connector settings the user saved in the GUI (API key,
         server address) between starts, so a model is connected once and
         stays connected. Nothing is stored until the user saves; a fresh
         install therefore starts with no connection.

Storage
-------
The file is ``model_settings.json`` in the data folder (see config.py), not
in the installation folder. Override the path with AIUTG_SETTINGS_FILE.
On Windows the API keys are encrypted with DPAPI, which ties them to the
current Windows account: another account, or a copy of the file on another
PC, cannot read them. Elsewhere the file is readable by its owner only.
"""

from __future__ import annotations

import base64
import json
import os
import threading
from pathlib import Path

from . import config

_lock = threading.Lock()


def settings_file() -> Path:
    custom = os.environ.get("AIUTG_SETTINGS_FILE", "")
    return Path(custom).expanduser() if custom else config.DATA_DIR / "model_settings.json"


# -- secret encoding ------------------------------------------------------
if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    class _Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    _crypt32 = ctypes.windll.crypt32
    _kernel32 = ctypes.windll.kernel32
    for _name in ("CryptProtectData", "CryptUnprotectData"):
        _fn = getattr(_crypt32, _name)
        _fn.argtypes = [ctypes.POINTER(_Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                        ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob)]
        _fn.restype = wintypes.BOOL
    _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    _kernel32.LocalFree.restype = ctypes.c_void_p
    _UI_FORBIDDEN = 0x1

    def _dpapi(data: bytes, protect: bool) -> bytes:
        buf = ctypes.create_string_buffer(data, len(data))
        src = _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
        out = _Blob()
        fn = _crypt32.CryptProtectData if protect else _crypt32.CryptUnprotectData
        if not fn(ctypes.byref(src), None, None, None, None, _UI_FORBIDDEN, ctypes.byref(out)):
            raise OSError("Windows could not encrypt/decrypt the saved API key")
        try:
            return ctypes.string_at(out.pbData, out.cbData)
        finally:
            _kernel32.LocalFree(ctypes.cast(out.pbData, ctypes.c_void_p))


def _encode_secret(value: str) -> dict:
    if os.name == "nt":
        return {"dpapi": base64.b64encode(_dpapi(value.encode("utf-8"), True)).decode("ascii")}
    return {"plain": value}


def _decode_secret(stored) -> str:
    """Returns "" when the value cannot be read (e.g. saved by another account)."""
    if not isinstance(stored, dict):
        return ""
    try:
        if "dpapi" in stored and os.name == "nt":
            return _dpapi(base64.b64decode(stored["dpapi"]), False).decode("utf-8")
        return str(stored.get("plain", ""))
    except (OSError, ValueError):
        return ""


# -- file access ------------------------------------------------------------
def _read_all() -> dict:
    try:
        data = json.loads(settings_file().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_all(data: dict) -> None:
    path = settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    if os.name != "nt":
        os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def load(provider_id: str) -> dict:
    """Saved settings of one connector: {"api_key": str, "base_url": str} (keys may be missing)."""
    with _lock:
        entry = _read_all().get("providers", {}).get(provider_id, {})
    result = {}
    if "api_key" in entry:
        key = _decode_secret(entry["api_key"])
        if key:
            result["api_key"] = key
    if entry.get("base_url"):
        result["base_url"] = str(entry["base_url"])
    return result


def save(provider_id: str, api_key: str | None = None, base_url: str | None = None) -> None:
    """Store the given values; None leaves a value unchanged, "" removes it."""
    with _lock:
        data = _read_all()
        entry = data.setdefault("providers", {}).setdefault(provider_id, {})
        if api_key is not None:
            if api_key:
                entry["api_key"] = _encode_secret(api_key)
            else:
                entry.pop("api_key", None)
        if base_url is not None:
            if base_url:
                entry["base_url"] = base_url
            else:
                entry.pop("base_url", None)
        if not entry:
            data["providers"].pop(provider_id, None)
        _write_all(data)


def forget(provider_id: str) -> None:
    """Remove everything saved for one connector (the "Disconnect" button)."""
    with _lock:
        data = _read_all()
        if data.get("providers", {}).pop(provider_id, None) is not None:
            _write_all(data)
