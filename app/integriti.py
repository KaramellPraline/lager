"""Druck über Integriti (D30 und Netzwerkdrucker) – die Geräte hängen dort.

Einrichtung: LAGER_INTEGRITI_URL + LAGER_INTEGRITI_TOKEN(_FILE), sonst Einstellungen ›
Anbindungen › Druck. Token ist ein Integriti-API-Token (`igr_…`) mit Rolle OPERATOR.
"""

import base64
import io
import json
import os
import sqlite3
import urllib.error
import urllib.request
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image

from app import codes, db
from app.repo import LagerError

BATCH = 30  # Integriti nimmt höchstens so viele Etiketten je Auftrag
DB_PATH: Path | None = None  # setzt create_app; Druckfunktionen haben keine Verbindung


@dataclass(frozen=True)
class Config:
    url: str
    token: str
    printer_id: str = ""  # Netzwerkdrucker in Integriti; leer = erster IPP-Drucker


def env_set() -> bool:
    return bool(os.environ.get("LAGER_INTEGRITI_URL", "").strip())


def _env_token() -> str:
    if path := os.environ.get("LAGER_INTEGRITI_TOKEN_FILE", "").strip():
        try:
            return Path(path).read_text(encoding="utf-8").strip()
        except OSError:
            return ""
    return os.environ.get("LAGER_INTEGRITI_TOKEN", "").strip()


def config(conn: sqlite3.Connection | None = None) -> Config | None:
    if env_set():
        return Config(
            os.environ["LAGER_INTEGRITI_URL"].strip().rstrip("/"),
            _env_token(),
            os.environ.get("LAGER_INTEGRITI_PRINTER", "").strip(),
        )
    if conn is None:
        if DB_PATH is None or not DB_PATH.exists():
            return None
        with closing(db.connect(DB_PATH)) as own:
            return config(own)
    url = codes.get_setting(conn, "integriti_url", "")
    if not url:
        return None
    return Config(
        url,
        codes.get_secret(conn, "integriti_token"),
        codes.get_setting(conn, "integriti_printer", ""),
    )


def configured() -> bool:
    return config() is not None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keine Weiterleitungen: sonst ginge der Token an eine andere Adresse."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def request(
    cfg: Config, method: str, path: str, body: dict[str, Any] | None = None, timeout: float = 120.0
) -> Any:
    req = urllib.request.Request(
        f"{cfg.url}/api/v1{path}",
        data=None if body is None else json.dumps(body).encode(),
        method=method,
        headers={"X-API-Key": cfg.token, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=timeout) as resp:
            return json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read()).get("detail", "")
        except (ValueError, AttributeError):
            detail = ""
        raise LagerError(f"Integriti: HTTP {exc.code} {detail}"[:200]) from None
    except (OSError, ValueError) as exc:
        raise LagerError(f"Integriti nicht erreichbar: {exc}"[:200]) from None


def _need() -> Config:
    cfg = config()
    if cfg is None:
        raise LagerError("Integriti ist nicht eingerichtet")
    return cfg


def _png(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def status() -> tuple[bool, str]:
    """(D30 erreichbar, Hinweis)."""
    try:
        data = request(_need(), "GET", "/labels/status", timeout=5.0)
        return bool(data.get("available")), str(data.get("msg", ""))
    except LagerError as exc:
        return False, str(exc)


def print_labels(images: list[Image.Image]) -> None:
    """D30-Etiketten (320×96)."""
    cfg = _need()
    for start in range(0, len(images), BATCH):
        chunk = [_png(i) for i in images[start : start + BATCH]]
        try:
            request(cfg, "POST", "/labels/print", {"images": chunk}, timeout=30 + 10 * len(chunk))
        except LagerError as exc:
            done = f" ({start} von {len(images)} sicher gedruckt)" if start else ""
            raise LagerError(f"{exc}{done}") from None


def _office_printer(cfg: Config) -> int:
    if cfg.printer_id.isdigit():
        return int(cfg.printer_id)
    for p in request(cfg, "GET", "/printers", timeout=10.0):
        if p.get("printer_type") == "PRINTER_IPP":
            return int(p["id"])
    raise LagerError("In Integriti ist kein Netzwerkdrucker (IPP) angelegt")


def print_pages(pages: list[Image.Image], title: str) -> None:
    """A4-Seiten an den Netzwerkdrucker, je Seite ein Auftrag (der Epson nimmt kein PDF)."""
    cfg = _need()
    printer = _office_printer(cfg)
    for n, page in enumerate(pages, 1):
        body = {
            "title": f"{title} {n}",
            "paper_format": "A4",
            "image_base64": _png(page.convert("RGB")),
        }
        try:
            request(cfg, "POST", f"/printers/{printer}/ipp-print-document", body)
        except LagerError as exc:
            raise LagerError(f"{exc} ({n - 1} von {len(pages)} Seiten gedruckt)") from None
