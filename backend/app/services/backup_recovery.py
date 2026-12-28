"""Reconnect requests and low-cost probes after transient Drive failures."""
from datetime import UTC, datetime
from app.services.backup_health import (
    MAX_ATTEMPTS_PER_WINDOW, RETRY_INTERVAL, _as_utc, attempts_in_window,
    has_pending_failure, last_attempt_at, last_success_at, local_day, scheduled_backup_due,
)


def pending_request(row) -> bool:
    request = _as_utc(getattr(row, "backup_requested_at", None))
    success = last_success_at(row)
    return bool(request and (success is None or success < request))


def backup_due(row, now: datetime | None = None) -> bool:
    if not getattr(row, "encrypted_drive_refresh_token", None):
        return False
    now = now or datetime.now(UTC)
    if pending_request(row):
        attempt = last_attempt_at(row)
        request = _as_utc(row.backup_requested_at)
        if attempt is None or attempt < request:
            return True
        return (now - attempt >= RETRY_INTERVAL
                and attempts_in_window(row, local_day(now)) < MAX_ATTEMPTS_PER_WINDOW)
    return bool(getattr(row, "backup_enabled", False) and scheduled_backup_due(row, now))


def needs_connection_probe(row, now: datetime | None = None) -> bool:
    now = now or datetime.now(UTC)
    attempt = last_attempt_at(row)
    code = str(getattr(row, "backup_last_error_code", "") or "")
    retryable = code == "network" or code == "http_429" or code.startswith("http_5")
    return bool((getattr(row, "backup_enabled", False) or pending_request(row))
                and has_pending_failure(row) and retryable and attempt
                and now - attempt >= RETRY_INTERVAL and not backup_due(row, now))


def record_backup_attempt(row, now: datetime | None = None) -> None:
    day = local_day(now or datetime.now(UTC)).isoformat()
    if row.backup_attempts_date != day:
        row.backup_attempts_date, row.backup_attempts_today = day, 0
    row.backup_attempts_today = int(row.backup_attempts_today or 0) + 1
