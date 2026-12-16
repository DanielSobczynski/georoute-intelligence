"""Serve the same-origin WebGIS without changing the v1 API contract."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

FRONTEND_DIR = Path(__file__).resolve().parents[3] / "frontend"


def mount_frontend(app: FastAPI, directory: Path = FRONTEND_DIR) -> None:
    """Keep API-only deployments usable if frontend assets are not present."""
    if (directory / "index.html").is_file():
        app.mount("/app", StaticFiles(directory=directory, html=True), name="webgis")
