"""
File:    backend/app/core/process.py
Project: AI Unit Test Generator
Purpose: Options for starting child programs (g++, gcov, git, the test
         binary). The desktop app has no console, so on Windows every console
         program would otherwise flash up its own black window.
"""

from __future__ import annotations

import os
import subprocess

# Pass as **NO_WINDOW to subprocess.run / subprocess.Popen.
NO_WINDOW: dict = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
