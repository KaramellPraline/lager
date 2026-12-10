"""Projektbox: Work-in-Progress-Kiste eines Projekts.

Teile werden als Ganzes in die Kiste umgelagert (Menge bleibt Bestand, anders als beim
Einsammeln) und können an ihren Herkunftsort zurück.
"""

import sqlite3
from typing import Any

from app import codes, projects, repo
from app.repo import LagerError, Row


def box_of(conn: sqlite3.Connection, pid: int) -> Row | None:
    box_id = projects.get(conn, pid)["box_id"]
    return repo.get_container(conn, box_id) if box_id else None


def ensure(conn: sqlite3.Connection, pid: int) -> Row:
    """Kiste des Projekts; fehlt sie, wird eine Box mit Code angelegt."""
    if (box := box_of(conn, pid)) is not None:
        return box
    code = codes.reserve(conn, codes.KIND_PREFIX["box"], 1)[0]
    name = f"Projektbox {projects.get(conn, pid)['name']}"
    box_id = repo.create_container(conn, name, "box", code=code)
    _assign(conn, pid, box_id)
    box = repo.get_container(conn, box_id)
    assert box is not None
    return box


def link(conn: sqlite3.Connection, pid: int, ref: str) -> Row:
    """Vorhandenen Behälter (Code) als Projektbox verwenden."""
    projects.get(conn, pid)
    box = repo.get_container_by_code(conn, codes.normalize(ref) or ref.strip())
    if box is None:
        raise LagerError(f"Behälter {ref} nicht gefunden")
    other = conn.execute(
        "SELECT name FROM project WHERE box_id = ? AND id != ? AND done = 0", (box["id"], pid)
    ).fetchone()
    if other:
        raise LagerError(f"Die Kiste gehört schon zu „{other['name']}“")
    _assign(conn, pid, box["id"])
    return box


def _assign(conn: sqlite3.Connection, pid: int, box_id: int) -> None:
    with conn:
        conn.execute("UPDATE project SET box_id = ? WHERE id = ?", (box_id, pid))


def stash(conn: sqlite3.Connection, pid: int, item_id: int) -> str:
    box = ensure(conn, pid)
    item = repo.get_item(conn, item_id)
    if item["container_id"] == box["id"]:
        raise LagerError(f"„{item['name']}“ liegt schon in der Projektbox")
    # Kommt das Teil aus einer anderen Projektbox, bleibt der ursprüngliche Lagerort erhalten.
    prev = conn.execute(
        "SELECT s.from_id FROM project_stash s JOIN project p ON p.id = s.project_id"
        " WHERE s.item_id = ? AND p.box_id = ?",
        (item_id, item["container_id"]),
    ).fetchone()
    from_id = prev["from_id"] if prev else item["container_id"]
    repo.move_item(conn, item_id, box["id"])
    with conn:
        conn.execute(
            "INSERT INTO project_stash (item_id, project_id, from_id) VALUES (?, ?, ?)"
            " ON CONFLICT(item_id) DO UPDATE SET project_id = excluded.project_id,"
            " from_id = excluded.from_id, since = datetime('now')",
            (item_id, pid, from_id),
        )
    return f"„{item['name']}“ liegt in der Projektbox"


def unstash(conn: sqlite3.Connection, pid: int, item_id: int) -> str:
    item = repo.get_item(conn, item_id)
    row = conn.execute(
        "SELECT from_id FROM project_stash WHERE item_id = ? AND project_id = ?", (item_id, pid)
    ).fetchone()
    box = box_of(conn, pid)
    if row is None or row["from_id"] is None or box is None or item["container_id"] != box["id"]:
        raise LagerError(f"Herkunft von „{item['name']}“ unbekannt – bitte von Hand umlagern")
    repo.move_item(conn, item_id, row["from_id"])
    with conn:
        conn.execute("DELETE FROM project_stash WHERE item_id = ?", (item_id,))
    return f"„{item['name']}“ zurück nach {repo.path_label(conn, row['from_id'])}"


def contents(conn: sqlite3.Connection, pid: int) -> list[dict[str, Any]]:
    """Was in der Kiste liegt, mit Herkunft (leer, wenn von Hand hineingelegt)."""
    box = box_of(conn, pid)
    if box is None:
        return []
    out = []
    for item in repo.items_in(conn, box["id"]):
        row = conn.execute(
            "SELECT from_id FROM project_stash WHERE item_id = ? AND project_id = ?",
            (item["id"], pid),
        ).fetchone()
        origin = repo.path_label(conn, row["from_id"]) if row and row["from_id"] else ""
        out.append({**dict(item), "origin": origin})
    return out
