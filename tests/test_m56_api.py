"""M56: API/Client/MCP für den Alltag – Einlagern, Verlauf, Rückgängig, Verleihen, Entnahmen,
Ablauf, freie Plätze, Platz-Vorschlag, Etiketten-Warteschlange, Filament als Teile."""

import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import apikeys, repo
from app.config import Settings
from app.db import connect
from app.web import create_app

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))
from lager_client import LagerClient, LagerError  # noqa: E402

Api = tuple[TestClient, dict[str, str]]


@pytest.fixture
def api(tmp_path: Path) -> Iterator[Api]:
    s = Settings(data_dir=tmp_path, base_url="https://lager.test")
    with TestClient(create_app(s)) as c:
        conn = connect(s.db_path)
        repo.create_container(conn, "Kiste", "eurobox", code="EUR-001")
        w = {"X-API-Key": apikeys.create(conn, "pflege", "write")}
        conn.close()
        yield c, w


def _item(c: TestClient, w: dict[str, str], text: str = "4 Muttern") -> dict[str, object]:
    got = c.post("/api/v1/items", json={"container": "EUR-001", "text": text}, headers=w).json()
    return dict(got[0])


def test_put_events_and_undo(api: Api) -> None:
    c, w = api
    code = _item(c, w)["code"]
    assert c.post(f"/api/v1/items/{code}/put", json={"qty": 3}).status_code in (401, 403)
    assert c.post(f"/api/v1/items/{code}/put", json={"qty": 3}, headers=w).json()["qty"] == 7
    assert c.post(f"/api/v1/items/{code}/put", json={"qty": 0}, headers=w).status_code == 400
    ev = c.get("/api/v1/events", params={"limit": 5}).json()
    assert ev[0]["action"] == "put" and ev[0]["delta"] == 3 and ev[0]["undoable"]
    assert c.get("/api/v1/events", params={"item": code}).json()[0]["action"] == "put"
    assert "zurückgenommen" in c.post("/api/v1/undo", json={}, headers=w).json()["msg"]
    assert c.get(f"/api/v1/items/{code}").json()["qty"] == 4
    assert c.post("/api/v1/undo", json={"event_id": 999}, headers=w).status_code == 400


def test_lend_return_and_withdrawals(api: Api) -> None:
    c, w = api
    code = _item(c, w, "1 Akkuschrauber")["code"]
    c.post(f"/api/v1/items/{code}/lend", json={"to": "Nachbar"}, headers=w)
    assert c.get("/api/v1/lent").json()[0]["to"] == "Nachbar"
    c.post(f"/api/v1/items/{code}/return", headers=w)
    assert c.get("/api/v1/lent").json() == []
    wid = c.post(f"/api/v1/items/{code}/take", json={"qty": 1}, headers=w).json()["withdrawal"]
    open_ = c.get("/api/v1/withdrawals").json()[0]
    assert open_["id"] == wid and open_["state"] == "offen" and open_["days_left"] >= 6
    assert c.post(f"/api/v1/withdrawals/{wid}/cancel", headers=w).status_code == 200
    assert c.get(f"/api/v1/items/{code}").json()["qty"] == 1


def test_places_expiry_labels(api: Api) -> None:
    c, w = api
    free = c.get("/api/v1/places/free").json()
    assert {"empty_boxes", "sorting_boxes"} <= set(free)
    assert free["empty_boxes"][0]["code"] == "EUR-001"
    assert isinstance(c.get("/api/v1/places/suggest", params={"type": "mutter"}).json(), list)
    code = _item(c, w, "1 Harz")["code"]
    c.patch(f"/api/v1/items/{code}", json={"expires": "2000-01-01"}, headers=w)
    exp = c.get("/api/v1/expiring").json()
    assert [r["code"] for r in exp["expired"]] == [code] and exp["expired"][0]["days"] < 0
    q = c.post("/api/v1/labels/queue", json={"codes": [code, "eur-001", "XYZ-9"]}, headers=w)
    assert q.json()["queued"] == [code, "EUR-001"] and q.json()["missing"] == ["XYZ-9"]
    assert {r["code"] for r in c.get("/api/v1/labels/queue").json()} >= {code, "EUR-001"}


def test_filament_and_weighing(api: Api) -> None:
    c, w = api
    spool = c.post(
        "/api/v1/items/new",
        json={"container": "EUR-001", "cat": "FIL", "name": "PLA schwarz",
              "specs": {"weight": "1000", "spool_weight": "200"}},
        headers=w,
    ).json()  # fmt: skip
    code = spool[0]["code"] if isinstance(spool, list) else spool["code"]
    got = c.post(f"/api/v1/items/{code}/weigh", json={"gross_g": 300}, headers=w).json()
    assert "100" in got["msg"]
    fil = c.get("/api/v1/filament").json()
    row = next(r for r in fil if r["code"] == code)
    assert row["material"] == "fil" and row["rest_g"] == 100 and row["low"] is True
    not_fil = _item(c, w, "1 Zange")["code"]
    assert (
        c.post(f"/api/v1/items/{not_fil}/weigh", json={"gross_g": 5}, headers=w).status_code == 400
    )


def test_client_and_mcp_tools(api: Api, monkeypatch: pytest.MonkeyPatch) -> None:
    c, w = api
    lc = LagerClient(url="http://testserver", api_key=w["X-API-Key"], http=c)
    code = str(_item(c, w)["code"])
    assert lc.put(code, 2)["qty"] == 6 and lc.events(1)[0]["action"] == "put"
    assert lc.free_places()["empty_boxes"] == [] and lc.queue_labels([code])["queued"] == [code]
    with pytest.raises(LagerError):
        LagerClient(url="http://testserver", api_key="", http=c).put(code, 1)
    mcp_mod = pytest.importorskip("lager_mcp")
    monkeypatch.setattr(mcp_mod, "_client", lc)
    assert mcp_mod.restock_item(code, 1)["qty"] == 7
    assert mcp_mod.recent_activity(1)[0]["undoable"]
    assert "zurückgenommen" in mcp_mod.undo()["msg"]
    assert mcp_mod.label_queue()[0]["code"] == code
    assert "search" in mcp_mod.where_is("Lötzinn") and "suggest_place" in mcp_mod.put_away("x")
