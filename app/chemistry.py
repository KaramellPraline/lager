"""Chemie, Kleber, Lacke, Harze: Übersicht mit Öffnungsdatum, Haltbarkeit und Gefahrenhinweis."""

import sqlite3
from datetime import date
from typing import Any

from app import catalog, materials, repo

# Katalog-Typen, die als Chemikalie gelten (zusätzlich alles mit Material-Profil UV-Harz)
TYPES = (
    "kleber",
    "heissleim",
    "schutzlack",
    "farbe",
    "spachtel",
    "bauchemie",
    "reiniger",
    "loeten",
    "schmierung",
)

# Richtwerte „Monate haltbar nach dem Öffnen“ je Art; Angabe des Herstellers geht immer vor.
SHELF_MONTHS = {
    "Sekundenkleber": 6,
    "2K-Epoxid": 12,
    "Silikon": 3,
    "Acryl": 3,
    "Silikonlack": 12,
    "Acryllack": 12,
    "PU-Lack": 6,
    "Holzleim": 12,
    "Bauschaum (PU)": 1,
}


def default_shelf_months(item: Any) -> int | None:
    if item["ctype"] not in TYPES:
        return None
    return SHELF_MONTHS.get(catalog.values_of(item).get("kind", ""))


def overview(conn: sqlite3.Connection, today: date | None = None) -> list[dict[str, Any]]:
    """Alle Chemikalien, Abgelaufenes zuerst, dann nach Haltbarkeit und Name."""
    today_iso = (today or date.today()).isoformat()
    marks = ", ".join("?" * len(TYPES))
    rows = conn.execute(
        f"SELECT * FROM item WHERE archived = 0 AND (ctype IN ({marks}) OR material = 'res')",
        TYPES,
    ).fetchall()
    out = []
    for r in rows:
        specs = {**materials.specs(r), **catalog.values_of(r)}
        out.append(
            {
                "id": r["id"],
                "code": r["code"],
                "name": r["name"],
                "qty": r["qty"],
                "unit": r["unit"],
                "path": repo.path_label(conn, r["container_id"]),
                "opened": r["opened"] or "",
                "expires": r["expires"] or "",
                "expired": bool(r["expires"]) and r["expires"] < today_iso,
                "hazard": specs.get("hazard", ""),
                "storage": specs.get("storage", ""),
                "potlife": specs.get("potlife", ""),
                "sds": specs.get("sds", ""),
            }
        )
    out.sort(key=lambda e: (not e["expired"], e["expires"] or "9999", e["name"].casefold()))
    return out
