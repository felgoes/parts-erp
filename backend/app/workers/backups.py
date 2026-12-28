import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import ErpSettings
from app.services.backup_health import scheduled_backup_due
from app.services.backup_recovery import backup_due, needs_connection_probe
from app.services.google_drive_backup import run_backup, validate_drive_access

logger = logging.getLogger(__name__)


def _scheduled_backup_is_due(settings: ErpSettings, now_utc: datetime | None = None) -> bool:
    """Return whether the worker should attempt the backup now."""
    return scheduled_backup_due(settings, now_utc)


def run_scheduled_backup() -> str | None:
    with SessionLocal() as db:
        settings = db.scalar(select(ErpSettings).where(ErpSettings.id == "global"))
        if (
            not settings
            or not settings.encrypted_drive_refresh_token
        ):
            return None
        if needs_connection_probe(settings):
            try:
                validate_drive_access(settings)
            except Exception:
                settings.backup_last_attempt_at = datetime.now(UTC)
                db.commit()
                return None
            # Connectivity returned after the retry budget was exhausted. Request
            # one fresh copy; probes never create snapshots or repeatedly upload.
            settings.backup_requested_at = datetime.now(UTC)
            settings.backup_attempts_today = 0
            settings.backup_attempts_date = None
            db.commit()
        if not backup_due(settings):
            return None
        try:
            return run_backup(db, scheduled=True)
        except Exception:
            logger.exception("scheduled Google Drive backup failed")
            return None


async def scheduled_google_drive_backup(ctx: dict[str, Any]) -> str | None:
    del ctx
    return await asyncio.to_thread(run_scheduled_backup)
