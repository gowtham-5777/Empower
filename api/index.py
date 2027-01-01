"""Expose the same app package as running uvicorn from backend/."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.main import app as app  # noqa: E402
