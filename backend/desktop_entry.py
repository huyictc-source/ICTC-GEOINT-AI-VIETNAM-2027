"""Standalone desktop entrypoint for ICTC GEOINT AI VIETNAM PROFESSIONAL 2027.

Used by PyInstaller to bundle the FastAPI backend + static Next.js frontend into a single
Windows executable managed by the Electron shell.
"""

from __future__ import annotations

import argparse
import multiprocessing
import os
from pathlib import Path

import uvicorn


def main() -> None:
    multiprocessing.freeze_support()

    parser = argparse.ArgumentParser(description="ICTC GEOINT AI Vietnam 2027 Desktop Backend")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--data-dir", default="")
    parser.add_argument("--static-dir", default="")
    args = parser.parse_args()

    if args.data_dir:
        data_path = Path(args.data_dir).resolve()
        data_path.mkdir(parents=True, exist_ok=True)
        db_file = (data_path / "geoint_vietnam.db").as_posix()
        os.environ["GEOINT_DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file}"

    if args.static_dir:
        static_path = Path(args.static_dir).resolve()
        if static_path.is_dir():
            os.environ["GEOINT_STATIC_DIR"] = str(static_path)

    # Import app AFTER setting GEOINT_* env vars so Settings & SQLAlchemy pick them up
    from app.main import app

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level="info",
        access_log=False,
    )


if __name__ == "__main__":
    main()
