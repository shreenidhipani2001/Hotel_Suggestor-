#!/usr/bin/env python
"""Start the React + Vite dev server (P5)."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"


def main() -> int:
    if not (FRONTEND / "package.json").exists():
        print("frontend/package.json not found", file=sys.stderr)
        return 1

    npm = "npm.cmd" if sys.platform == "win32" else "npm"
    env = os.environ.copy()

    if not (FRONTEND / "node_modules").exists():
        print("Installing frontend dependencies…")
        subprocess.check_call([npm, "install"], cwd=FRONTEND, env=env)

    print("Starting Vite dev server at http://localhost:5173")
    print("Ensure API is running: python scripts/run_api.py")
    return subprocess.call([npm, "run", "dev"], cwd=FRONTEND, env=env)


if __name__ == "__main__":
    sys.exit(main())
