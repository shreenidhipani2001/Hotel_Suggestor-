#!/usr/bin/env python
"""Launch the Streamlit UI."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
app_path = ROOT / "src" / "app" / "ui" / "streamlit_app.py"

subprocess.run(
    [sys.executable, "-m", "streamlit", "run", str(app_path), "--server.headless", "true"],
    cwd=str(ROOT),
    check=True,
)
