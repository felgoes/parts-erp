import logging

from app.core.safe_logging import install, redact, sanitize_files


def test_authorization_values_are_filtered_and_events_remain_readable():
    source = "GET /callback?code=qa-code&state=qa-state status=200 /documents/public/qa-link Bearer qa-token"
    filtered = redact(source)
    for value in ("qa-code", "qa-state", "qa-link", "qa-token"):
        assert value not in filtered
    assert "status=200" in filtered and "GET /callback" in filtered
    assert redact(filtered) == filtered


def test_logger_preserves_interpolation_and_filters_exception():
    import sys

    original = logging.getLogRecordFactory()
    try:
        install()
        try:
            raise ValueError("callback?code=qa-code")
        except ValueError:
            record = logging.getLogRecordFactory()(
                "app",
                logging.ERROR,
                __file__,
                1,
                "Request %s, attempt %d",
                ("/callback?state=qa-state", 3),
                sys.exc_info(),
            )
        output = logging.Formatter().format(record)
        assert "qa-code" not in output and "qa-state" not in output
        assert "attempt 3" in output and "ValueError" in output
    finally:
        logging.setLogRecordFactory(original)


def test_prepare_existing_application_logs(tmp_path):
    log = tmp_path / "api.log"
    log.write_text("Request /callback?code=qa-code\nnormal event\n")
    unrelated = tmp_path / "other.log"
    unrelated.write_text("preserved")
    assert sanitize_files(tmp_path) == 1
    assert "qa-code" not in log.read_text() and "normal event" in log.read_text()
    assert log.stat().st_mode & 0o777 == 0o600
    assert unrelated.read_text() == "preserved"
    assert sanitize_files(tmp_path) == 0
