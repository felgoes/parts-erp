"""Keep application diagnostics free of authorization values."""

import logging
import os
import re
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any

_QUERY = re.compile(
    r"([?&](?:code|state|token|access_token|refresh_token|sign)=)[^&\s\"'<>]+", re.I
)
_DOCUMENT = re.compile(r"(/documents/public/)[^?\s\"'<>]+")
_BEARER = re.compile(r"(Bearer\s+)[A-Za-z0-9._~-]+", re.I)
_FIELDS = re.compile(
    r"([\"']?(?:access_token|refresh_token|client_secret|password|partner_key)[\"']?\s*[:=]\s*[\"']?)[^\s,}\"'&]+",
    re.I,
)


def redact(value: str) -> str:
    for pattern in (_QUERY, _DOCUMENT, _BEARER, _FIELDS):
        value = pattern.sub(lambda match: match[1] + "[redacted]", value)
    return value


def _safe(value: Any) -> Any:
    text = str(value)
    filtered = redact(text)
    return filtered if filtered != text else value


def install() -> None:
    original = logging.getLogRecordFactory()
    if getattr(original, "parts_erp_safe", False):
        return

    def factory(*args, **kwargs):
        record = original(*args, **kwargs)
        record.msg = _safe(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(_safe(value) for value in record.args)
        elif isinstance(record.args, dict):
            record.args = {key: _safe(value) for key, value in record.args.items()}
        if record.exc_info:
            record.exc_text = redact("".join(traceback.format_exception(*record.exc_info)))
        return record

    factory.parts_erp_safe = True
    logging.setLogRecordFactory(factory)


def get_logger(name: str) -> logging.Logger:
    install()
    return logging.getLogger(name)


def sanitize_files(directory: Path) -> int:
    changed = 0
    for path in directory.iterdir():
        if (
            path.is_symlink()
            or not path.is_file()
            or not re.fullmatch(
                r"(?:api|worker|nginx-access|nginx-error|nginx-api)\.log(?:\.\d+)?", path.name
            )
        ):
            continue
        original = path.read_text(errors="replace")
        filtered = redact(original)
        if original == filtered:
            path.chmod(0o600)
            continue
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", dir=directory, prefix=".filtered-", delete=False
            ) as target:
                temporary = Path(target.name)
                target.write(filtered)
            os.replace(temporary, path)
            changed += 1
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)
    return changed


if __name__ == "__main__":
    print(f"Application log files prepared: {sanitize_files(Path(sys.argv[1]))}")
