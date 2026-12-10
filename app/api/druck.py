"""REST-API › Drucken (D30, A4), Projektbox, Chemie und Karten-Vorlagen."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app import a4, cards, chemistry, codes, d30, integriti, labels, projectbox, repo
from app.api.common import Conn, Write, bad, find_item, find_node, item_json, node_json
from app.config import QR_HOST
from app.repo import LagerError


class Codes(BaseModel):
    codes: list[str]


class Confirm(BaseModel):
    confirm: bool = False  # A4 geht nur nach ausdrücklicher Bestätigung auf Papier


class BoxLink(BaseModel):
    code: str = ""  # vorhandener Behälter; leer = neue Box anlegen


class ItemRef(BaseModel):
    item: str


class FromTemplate(BaseModel):
    template: str


def register(router: APIRouter) -> None:
    @router.get("/print/status")
    def print_status(conn: Conn) -> dict[str, Any]:
        ok, msg = d30.status()
        return {
            "d30": {"available": ok, "msg": msg},
            "via": "integriti" if integriti.config(conn) else "direkt",
            "a4_queue": a4.count(conn),
        }

    @router.post("/labels/print", dependencies=[Write])
    def print_labels(conn: Conn, body: Codes) -> dict[str, Any]:
        wanted = [c for raw in body.codes if (c := codes.normalize(raw))]
        known = [c for c in wanted if labels.find(conn, QR_HOST, c)]
        try:
            n = d30.print_codes(conn, QR_HOST, known)
        except LagerError as exc:
            raise bad(exc) from None
        return {"printed": n, "missing": [c for c in body.codes if codes.normalize(c) not in known]}

    @router.post("/a4/queue", dependencies=[Write])
    def a4_add(conn: Conn, body: Codes) -> dict[str, Any]:
        queued: list[str] = []
        missing: list[str] = []
        for raw in body.codes:
            code = codes.normalize(raw) or raw
            if (item := repo.get_item_by_code(conn, code)) is not None:
                a4.enqueue(conn, a4.job_item(conn, QR_HOST, item, "black"))
            elif (node := repo.get_container_by_code(conn, code)) is not None:
                a4.enqueue(conn, a4.job_container(conn, QR_HOST, node, "black"))
            else:
                missing.append(raw)
                continue
            queued.append(code)
        return {"queued": queued, "missing": missing, "queue": a4.count(conn)}

    @router.post("/a4/print", dependencies=[Write])
    def a4_print(conn: Conn, body: Confirm) -> dict[str, Any]:
        if not body.confirm:
            raise HTTPException(400, "Druck nicht bestätigt (confirm=true)")
        queue = a4.queue(conn)
        if not queue:
            raise HTTPException(400, "Keine Etiketten in der A4-Warteschlange")
        try:
            a4.send_to_printer(
                codes.get_setting(conn, "a4_printer", ""),
                [q["job"] for q in queue],
                f"KP Lager {len(queue)} Etiketten",
            )
        except LagerError as exc:
            raise bad(exc) from None
        a4.clear(conn)
        return {"printed": len(queue)}

    def box_json(conn: Conn, pid: int) -> dict[str, Any]:
        box = projectbox.box_of(conn, pid)
        return {
            "box": node_json(conn, box) if box else None,
            "items": [
                {**item_json(conn, i), "origin": i["origin"]}
                for i in projectbox.contents(conn, pid)
            ],
        }

    @router.get("/projects/{pid}/box")
    def box_get(conn: Conn, pid: int) -> dict[str, Any]:
        try:
            return box_json(conn, pid)
        except LagerError as exc:
            raise HTTPException(404, str(exc)) from None

    @router.post("/projects/{pid}/box", dependencies=[Write])
    def box_create(conn: Conn, pid: int, body: BoxLink) -> dict[str, Any]:
        try:
            if body.code:
                projectbox.link(conn, pid, body.code)
            else:
                projectbox.ensure(conn, pid)
            return box_json(conn, pid)
        except LagerError as exc:
            raise bad(exc) from None

    @router.post("/projects/{pid}/box/items", dependencies=[Write])
    def box_put(conn: Conn, pid: int, body: ItemRef) -> dict[str, Any]:
        item = find_item(conn, body.item)
        try:
            projectbox.stash(conn, pid, item["id"])
            return box_json(conn, pid)
        except LagerError as exc:
            raise bad(exc) from None

    @router.post("/projects/{pid}/box/return", dependencies=[Write])
    def box_return(conn: Conn, pid: int, body: ItemRef) -> dict[str, Any]:
        item = find_item(conn, body.item)
        try:
            projectbox.unstash(conn, pid, item["id"])
            return box_json(conn, pid)
        except LagerError as exc:
            raise bad(exc) from None

    @router.get("/chemicals")
    def chemicals(conn: Conn) -> list[dict[str, Any]]:
        return chemistry.overview(conn)

    @router.post("/items/{ref}/cards/template", dependencies=[Write])
    def item_card_template(conn: Conn, ref: str, body: FromTemplate) -> dict[str, Any]:
        item = find_item(conn, ref)
        try:
            return {"card_id": cards.from_template(conn, body.template, item_id=item["id"])}
        except LagerError as exc:
            raise bad(exc) from None

    @router.post("/containers/{ref}/cards/template", dependencies=[Write])
    def node_card_template(conn: Conn, ref: str, body: FromTemplate) -> dict[str, Any]:
        node = find_node(conn, ref)
        try:
            return {"card_id": cards.from_template(conn, body.template, container_id=node["id"])}
        except LagerError as exc:
            raise bad(exc) from None
