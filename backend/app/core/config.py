from dataclasses import dataclass
from pathlib import Path
from uuid import UUID
import os

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[3]

load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    """Application configuration."""

    app_name: str = "GeoRoute Intelligence"
    app_version: str = "0.1.0"
    api_prefix: str = "/api/v1"

    snapshot_id: UUID | None = None

    snapping_tolerance_m: float = 250.0

    isochrone_hull_ratio: float = 0.25
    isochrone_buffer_m: float = 50.0


def load_settings() -> Settings:
    """Load application settings."""

    raw_snapshot = os.getenv(
        "GEOROUTE_SNAPSHOT_ID", ""
    ).strip()

    snapshot_id = (
        UUID(raw_snapshot)
        if raw_snapshot
        else None
    )

    return Settings(
        snapshot_id=snapshot_id
    )
