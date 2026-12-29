from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse

from app.core.config import get_settings


def document_path(value: str) -> Path:
    root = Path(get_settings().documents_dir).resolve()
    path = Path(value).resolve()
    if root not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    return path


def document_response(
    path: str, filename: str, media_type: str, *, inline: bool = False
) -> FileResponse:
    return FileResponse(
        document_path(path),
        media_type=media_type,
        filename=Path(filename).name,
        content_disposition_type="inline" if inline else "attachment",
        headers={
            "Cache-Control": "private, no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
        },
    )
