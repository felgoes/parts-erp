from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
import httpx
import pytest
from app.core.security import encrypt_secret
from app.models import ErpSettings
from app.services import backup_recovery as recovery, google_drive_backup as drive
from app.workers import backups, settings as workers


def test_authorization_requests_durable_backup_and_reuses_access_token(db, monkeypatch):
    row = ErpSettings(id="global", encrypted_drive_client_secret=encrypt_secret("qa-secret"))
    db.add(row)
    db.commit()
    calls = []
    def post(url, **kwargs):
        calls.append("exchange")
        return httpx.Response(200, json={"refresh_token": "qa-refresh", "access_token": "qa-access"}, request=httpx.Request("POST", url))
    def get(url, **kwargs):
        calls.append("validate")
        assert kwargs["headers"]["Authorization"] == "Bearer qa-access"
        return httpx.Response(200, json={"files": []}, request=httpx.Request("GET", url))
    monkeypatch.setattr(drive.httpx, "post", post)
    monkeypatch.setattr(drive.httpx, "get", get)
    drive.exchange_code(row, "qa-code")
    db.commit()
    assert calls == ["exchange", "validate"]
    assert row.backup_requested_at and row.backup_last_status == "ready"
    assert recovery.backup_due(row)


def test_failed_validation_preserves_previous_connection_and_does_not_request_backup(monkeypatch):
    previous = encrypt_secret("previous-qa-refresh")
    row = ErpSettings(encrypted_drive_refresh_token=previous, encrypted_drive_client_secret=encrypt_secret("qa-secret"))
    monkeypatch.setattr(drive.httpx, "post", lambda url, **kwargs: httpx.Response(200, json={"refresh_token": "new", "access_token": "qa-access"}, request=httpx.Request("POST", url)))
    def fail(*args, **kwargs): raise drive.DriveAccessError("unavailable")
    monkeypatch.setattr(drive, "validate_drive_access", fail)
    with pytest.raises(drive.DriveAccessError): drive.exchange_code(row, "qa-code")
    assert row.encrypted_drive_refresh_token == previous and row.backup_requested_at is None


def test_pending_request_runs_before_schedule_even_when_recurring_policy_is_disabled():
    now = datetime(2026, 12, 28, 4, tzinfo=UTC)
    row = ErpSettings(backup_enabled=False, backup_time="02:00", encrypted_drive_refresh_token="qa", backup_requested_at=now)
    assert recovery.backup_due(row, now)
    row.backup_last_success_at = now + timedelta(minutes=1)
    assert not recovery.backup_due(row, now + timedelta(minutes=2))


def test_request_survives_worker_restart_and_success_does_not_repeat(db, monkeypatch, tmp_path):
    row = ErpSettings(id="global", backup_enabled=False, encrypted_drive_refresh_token="qa", backup_requested_at=datetime.now(UTC))
    db.add(row)
    db.commit()
    monkeypatch.setattr(backups, "SessionLocal", lambda: nullcontext(db))
    calls = []
    def run(db, *, scheduled=False):
        calls.append(scheduled)
        row.backup_last_success_at = datetime.now(UTC)
        row.backup_last_status = "success"
        db.commit()
        return "qa-backup.db"
    monkeypatch.setattr(backups, "run_backup", run)
    assert backups.run_scheduled_backup() == "qa-backup.db"
    assert backups.run_scheduled_backup() is None
    assert calls == [True]


def test_recovered_network_after_retry_budget_requests_one_copy(db, monkeypatch):
    now = datetime.now(UTC)
    row = ErpSettings(id="global", backup_enabled=True, encrypted_drive_refresh_token="qa",
        backup_last_status="failed", backup_last_error_code="network", backup_last_attempt_at=now-timedelta(minutes=31),
        backup_attempts_date=recovery.local_day(now).isoformat(), backup_attempts_today=4)
    db.add(row)
    db.commit()
    monkeypatch.setattr(backups, "SessionLocal", lambda: nullcontext(db))
    probes = []
    monkeypatch.setattr(backups, "validate_drive_access", lambda row: probes.append(True))
    monkeypatch.setattr(backups, "run_backup", lambda db, **kw: "qa-recovered.db")
    assert backups.run_scheduled_backup() == "qa-recovered.db"
    assert row.backup_requested_at and row.backup_attempts_today == 0 and probes == [True]


def test_backup_request_failure_obeys_retry_interval_and_does_not_repeat_success():
    now = datetime(2026, 12, 28, 12, tzinfo=UTC)
    row = ErpSettings(encrypted_drive_refresh_token="qa", backup_requested_at=now-timedelta(minutes=2),
        backup_last_attempt_at=now-timedelta(minutes=1), backup_last_status="failed",
        backup_attempts_date="2026-12-28", backup_attempts_today=1)
    assert not recovery.backup_due(row, now)
    assert recovery.backup_due(row, now+timedelta(minutes=30))
    row.backup_last_success_at = now
    assert not recovery.backup_due(row, now+timedelta(minutes=30))


def test_backup_startup_catches_pending_reconnection_request():
    job = next(j for j in workers.WorkerSettings.cron_jobs if j.name == "scheduled-google-drive-backup")
    assert job.run_at_startup and job.timeout_s == 600


def test_fourth_backup_attempt_is_allowed_and_lock_is_released(db, monkeypatch, tmp_path):
    now = datetime.now(UTC)
    row = ErpSettings(id="global", backup_enabled=True, backup_last_status="failed",
        encrypted_drive_refresh_token="qa", backup_requested_at=now-timedelta(hours=3),
        backup_last_attempt_at=now-timedelta(minutes=31), backup_attempts_today=3,
        backup_attempts_date=recovery.local_day(now).isoformat())
    db.add(row)
    db.commit()
    monkeypatch.setattr(drive, "local_backup_dir", lambda: tmp_path)
    def run(db):
        saved=db.get(ErpSettings, "global")
        assert saved.backup_attempts_today == 4
        saved.backup_last_success_at = datetime.now(UTC)
        db.commit()
        return "qa-fourth.db"
    monkeypatch.setattr(drive, "_run_backup", run)
    assert drive.run_backup(db, scheduled=True) == "qa-fourth.db"
    assert drive.run_backup(db, scheduled=True) is None


def test_manual_and_scheduled_backup_cannot_run_at_the_same_time(db, monkeypatch, tmp_path):
    from fcntl import LOCK_EX, LOCK_NB, flock
    monkeypatch.setattr(drive, "local_backup_dir", lambda: tmp_path)
    with (tmp_path / ".backup.lock").open("a") as other:
        flock(other, LOCK_EX | LOCK_NB)
        with pytest.raises(RuntimeError, match="backup em andamento"):
            drive.run_backup(db)
