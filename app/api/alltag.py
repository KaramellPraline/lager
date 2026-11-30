"""REST-API › Alltag: Einlagern, Verlauf + Rückgängig, Verleihen, Entnahmen stornieren,
Ablauf, freie Plätze, Platz-Vorschlag, Etiketten-Warteschlange und Filament (als Teile)."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app import codes, expiry, labels, materials, placement, repo, withdrawals
from app.api.common import Conn, Write, bad, find_item, item_json
from app.config import QR_HOST
from app.repo import LagerError


class Put(BaseModel):
    qty: int = 1
    note: str = ""


class Undo(BaseModel):
    event_id: int | None = None  # leer = letzte rückgängig-fähige Aktion


class Lend(BaseModel):
    to: str


class Weigh(BaseModel):
    gross_g: float  # Brutto mit Spule/Flasche in Gramm


class LabelCodes(BaseModel):
    codes: list[str]  # Teile- oder Behälter-Codes


def _event(e: Any) -> dict[str, Any]:
    return {
        "id": e["id"], "at": e["ts"], "action": e["action"], "item": e["item_name"],
        "item_id": e["item_id"], "delta": e["delta"], "note": e["note"],
        "container": e["container_name"], "undone": bool(e["undone"]),
        "undoable": not e["undone"] and e["action"] in repo.UNDOABLE,
    }  # fmt: skip


def _place(r: dict[str, Any]) -> dict[str, Any]:
    return {"id": r["id"], "code": r.get("code"), "name": r["name"], "path": r["path"]}


def register(router: APIRouter) -> None:
    @router.post("/items/{ref}/put", dependencies=[Write])
    def put(conn: Conn, ref: str, body: Put) -> dict[str, Any]:
        """Einlagern: Menge erhöhen (Gegenstück zu /take)."""
        if body.qty < 1:
            raise HTTPException(400, "Menge muss mindestens 1 sein")
        item = find_item(conn, ref)
        try:
            repo.change_qty(conn, item["id"], body.qty, note=body.note or "API")
        except LagerError as exc:
            raise bad(exc) from None
        return item_json(conn, repo.get_item(conn, item["id"]))

    @router.get("/events")
    def events(conn: Conn, limit: int = 30, item: str = "") -> list[dict[str, Any]]:
        """Verlauf (neueste zuerst); mit `item` nur die eines Teils."""
        if item:
            rows = repo.history(conn, find_item(conn, item)["id"])[: max(1, min(limit, 500))]
            return [_event({**dict(r), "container_name": None}) for r in rows]
        return [_event(e) for e in repo.recent_events(conn, max(1, min(limit, 500)))]

    @router.post("/undo", dependencies=[Write])
    def undo(conn: Conn, body: Undo) -> dict[str, str]:
        try:
            msg = repo.undo(conn, body.event_id) if body.event_id else repo.undo_last(conn)
        except LagerError as exc:
            raise bad(exc) from None
        return {"msg": msg}

    @router.get("/lent")
    def lent(conn: Conn) -> list[dict[str, Any]]:
        return [
            {"code": r["code"], "name": r["name"], "to": r["lent_to"], "since": r["lent_since"],
             "path": r["path"]}
            for r in repo.lent_items(conn)
        ]  # fmt: skip

    @router.post("/items/{ref}/lend", dependencies=[Write])
    def lend(conn: Conn, ref: str, body: Lend) -> dict[str, Any]:
        item = find_item(conn, ref)
        repo.lend_item(conn, item["id"], body.to)
        return item_json(conn, repo.get_item(conn, item["id"]))

    @router.post("/items/{ref}/return", dependencies=[Write])
    def give_back(conn: Conn, ref: str) -> dict[str, Any]:
        item = find_item(conn, ref)
        repo.return_item(conn, item["id"])
        return item_json(conn, repo.get_item(conn, item["id"]))

    @router.get("/withdrawals")
    def list_withdrawals(conn: Conn, limit: int = 50) -> list[dict[str, Any]]:
        return [
            {"id": w["id"], "item": w["item_name"], "item_id": w["item_id"], "qty": w["qty"],
             "state": w["state"], "at": w["created_at"], "confirm_at": w["confirm_at"],
             "days_left": w["days_left"]}
            for w in withdrawals.recent(conn, max(1, min(limit, 500)))
        ]  # fmt: skip

    @router.post("/withdrawals/{wid}/cancel", dependencies=[Write])
    def cancel_withdrawal(conn: Conn, wid: int) -> dict[str, str]:
        try:
            return {"msg": withdrawals.cancel(conn, wid)}
        except LagerError as exc:
            raise bad(exc) from None

    @router.get("/expiring")
    def expiring(conn: Conn, days: int = expiry.WARN_DAYS) -> dict[str, list[dict[str, Any]]]:
        due = expiry.due(conn, days=max(0, min(days, 3650)))
        return {
            k: [{"code": r["code"], "name": r["name"], "expires": r["expires"], "days": r["days"],
                 "path": r["path"]} for r in rows]
            for k, rows in due.items()
        }  # fmt: skip

    @router.get("/places/free")
    def free(conn: Conn) -> dict[str, list[dict[str, Any]]]:
        places = repo.free_places(conn)
        return {
            "empty_boxes": [_place(r) for r in places["empty"]],
            "sorting_boxes": [
                {**_place(r), "free": r["free"], "total": r["total"],
                 "free_slots": (r["free_slots"] or "").split()}
                for r in places["kaesten"]
            ],
        }  # fmt: skip

    @router.get("/places/suggest")
    def suggest(conn: Conn, type: str = "", material: str = "") -> list[dict[str, Any]]:
        """Wohin damit? Behälter mit Ähnlichem (Katalog-Typ oder fil/res), sonst freie Plätze."""
        return placement.suggest(conn, key=type, material=material)

    @router.get("/labels/queue")
    def label_queue(conn: Conn) -> list[dict[str, str]]:
        return [
            {"code": lb.code, "text": lb.text, "extra": lb.extra}
            for lb in labels.queue(conn, QR_HOST)
        ]

    @router.post("/labels/queue", dependencies=[Write])
    def queue_labels(conn: Conn, body: LabelCodes) -> dict[str, Any]:
        """Etiketten für Teile/Behälter in die D30-Warteschlange legen (gedruckt wird am Gerät)."""
        done: list[str] = []
        missing: list[str] = []
        for raw in body.codes:
            code = codes.normalize(raw)
            if not code:
                missing.append(raw)
                continue
            item = conn.execute("SELECT * FROM item WHERE code = ?", (code,)).fetchone()
            if item is not None:
                labels.enqueue(conn, code, *labels.item_texts(conn, item))
                done.append(code)
                continue
            node = repo.get_container_by_code(conn, code)
            if node is not None:
                labels.enqueue(conn, code, *labels.container_label(conn, node))
                done.append(code)
            else:
                missing.append(raw)
        return {"queued": done, "missing": missing, "queue": labels.queue_count(conn)}

    @router.get("/filament")
    def filament(conn: Conn) -> list[dict[str, Any]]:
        """Filament- und Harz-Teile mit Restmenge aus der letzten Wägung."""
        out = []
        for r in materials.all_materials(conn):
            rest = materials.remaining(r)
            share = rest["share"] if rest else None
            out.append({
                **item_json(conn, r), "material": r["material"], "specs": materials.specs(r),
                "rest_g": rest["grams"] if rest else None,
                "rest_share": round(share, 3) if isinstance(share, float) else None,
                "low": bool(rest and rest["low"]),
            })  # fmt: skip
        return out

    @router.post("/items/{ref}/weigh", dependencies=[Write])
    def weigh(conn: Conn, ref: str, body: Weigh) -> dict[str, Any]:
        """Spule/Flasche wiegen: Rest = Brutto − Leergewicht; fast leer → Einkaufsliste."""
        item = find_item(conn, ref)
        try:
            msg = materials.weigh(conn, item["id"], str(body.gross_g))
        except LagerError as exc:
            raise bad(exc) from None
        return {"msg": msg, "item": item_json(conn, repo.get_item(conn, item["id"]))}
