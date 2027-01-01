"""Start a fresh local browser fixture. Never read the application's .env."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from secrets import token_hex

import uvicorn
from alembic import command
from alembic.config import Config


def serve(root):
    url = "sqlite:///" + (root / "demo.sqlite").as_posix()
    os.environ.update(
        DATABASE_URL=url,
        DIRECT_DATABASE_URL=url,
        ENVIRONMENT="test",
        JWT_SECRET_KEY=token_hex(32),
        DEMO_PASSWORD=token_hex(16),
        FRONTEND_URL="http://127.0.0.1:4175",
        UPLOAD_DIR=str(root / "uploads"),
        RAZORPAY_KEY_ID="",
        RAZORPAY_KEY_SECRET="",
    )
    from app.core.config import Settings

    Settings.model_config["env_file"] = None
    from app.db.session import SessionLocal, engine
    from app.db.seed import seed

    command.upgrade(Config("alembic.ini"), "head")
    with SessionLocal() as session:
        seed(session, demo=True, execution=True, showcase=True)
    try:
        uvicorn.run("app.main:app", host="127.0.0.1", port=8175, log_level="warning")
    finally:
        engine.dispose()


if __name__ == "__main__":
    with TemporaryDirectory(prefix="empower-e2e-") as directory:
        serve(Path(directory))
