#!/usr/bin/env python
"""Launch the FastAPI server."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

subprocess.run(
    [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--reload",
        "--host",
        "0.0.0.0",
        "--port",
        "8000",
        "--app-dir",
        str(ROOT / "src"),
    ],
    cwd=str(ROOT),
    check=True,
)
