"""M57: Projektbox, Karten mit Anhang/Vorlagen, Chemie-Übersicht, Druck über Integriti."""

import io
import sqlite3
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import (
    a4,
    cards,
    catalog,
    chemistry,
    d30,
    db,
    expiry,
    integriti,
    projectbox,
    projects,
    repo,
)
from app.repo import LagerError


@pytest.fixture
def conn(tmp_path: Path) -> sqlite3.Connection:
    return db.connect(tmp_path / "lager.db")


def _item(conn: sqlite3.Connection, name: str = "ESP32") -> tuple[int, int]:
    shelf = repo.create_container(conn, "Regal", "shelf")
    return repo.add_item(conn, shelf, name, qty=2), shelf


def test_projectbox_stash_and_return(conn: sqlite3.Connection) -> None:
    item, shelf = _item(conn)
    pid = projects.create(conn, "Uhr")
    projectbox.stash(conn, pid, item)
    box = projectbox.box_of(conn, pid)
    assert box is not None and box["code"]
    assert [i["id"] for i in projectbox.contents(conn, pid)] == [item]
    assert repo.get_item(conn, item)["qty"] == 2  # umgelagert, nicht entnommen
    with pytest.raises(LagerError):
        projectbox.stash(conn, pid, item)
    projectbox.unstash(conn, pid, item)
    assert repo.get_item(conn, item)["container_id"] == shelf
    assert projectbox.contents(conn, pid) == []


def test_projectbox_keeps_origin_across_projects(conn: sqlite3.Connection) -> None:
    item, shelf = _item(conn)
    a, b = projects.create(conn, "A"), projects.create(conn, "B")
    projectbox.stash(conn, a, item)
    projectbox.stash(conn, b, item)
    projectbox.unstash(conn, b, item)
    assert repo.get_item(conn, item)["container_id"] == shelf


def test_card_templates_attachment_and_toggle(conn: sqlite3.Connection, tmp_path: Path) -> None:
    item, _ = _item(conn)
    for key in cards.TEMPLATES:
        cards.from_template(conn, key, item_id=item)
    card = cards.for_item(conn, item)[0]
    buf = io.BytesIO()
    Image.new("RGB", (20, 10)).save(buf, "PNG")
    name = cards.attach(conn, card["id"], buf.getvalue(), tmp_path)
    assert (tmp_path / name).exists()
    with pytest.raises(LagerError):
        cards.attach(conn, card["id"], b"<svg onload=alert(1)>", tmp_path)
    cards.toggle(conn, card["id"])
    assert cards.get(conn, card["id"])["collapsed"] == 1
    cards.delete(conn, card["id"], tmp_path)
    assert not (tmp_path / name).exists()


def test_chemistry_overview_and_default_shelf_life(conn: sqlite3.Connection) -> None:
    item, _ = _item(conn, "Sekundenkleber")
    catalog.store(conn, item, "kleber", {"kind": "Sekundenkleber", "hazard": "Reizend (GHS07)"})
    expiry.opened_now(conn, item)
    [row] = chemistry.overview(conn)
    assert row["opened"] and row["expires"] and row["hazard"] == "Reizend (GHS07)"


def test_pages_render(client: TestClient) -> None:
    client.post("/projekte", data={"name": "Uhr"})
    client.post("/projekte/1/box")
    assert "Projektbox Uhr" in client.get("/projekte/1").text
    assert client.get("/chemie").status_code == 200
    assert client.get("/settings/anbindungen").status_code == 200


def test_integriti_routes_both_printers(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[str, dict[str, Any] | None]] = []

    def fake(cfg: Any, method: str, path: str, body: Any = None, timeout: float = 0) -> Any:
        calls.append((path, body))
        if path == "/printers":
            return [{"id": 7, "printer_type": "PRINTER_IPP"}]
        return {"available": True, "msg": ""}

    monkeypatch.setattr(integriti, "request", fake)
    monkeypatch.setenv("LAGER_INTEGRITI_URL", "http://integriti.test:8080")
    d30.send([Image.new("1", (320, 96), 1)] * 31)
    assert [len(b["images"]) for p, b in calls if p == "/labels/print" and b] == [30, 1]
    a4.send_to_printer("", [a4.clean_job({"type": "content", "lines": ["x"]})], "Test")
    path, body = calls[-1]
    assert path == "/printers/7/ipp-print-document" and body and body["image_base64"]


def test_integriti_token_dropped_when_url_changes(client: TestClient) -> None:
    form = {"url": "http://a.test", "token": "igr_x", "printer": ""}
    client.post("/settings/anbindungen/integriti", data=form)
    assert integriti.config() and integriti.config().token == "igr_x"  # type: ignore[union-attr]
    client.post("/settings/anbindungen/integriti", data={"url": "http://b.test"})
    assert integriti.config().token == ""  # type: ignore[union-attr]
