"""M56: Oberfläche – Teile-Zeilen am Handy, Navigation ohne Leerspalte, kein seitliches Scrollen."""

from fastapi.testclient import TestClient


def test_item_row_shows_unit_under_number(client: TestClient) -> None:
    b = client.post("/containers", data={"name": "Kiste", "kind": "box"}).url.path.split("/")[-1]
    page = client.post(f"/n/{b}/items", data={"name": "3 Rollen Lötzinn"}).text
    assert "<b>3</b><small>Rollen</small>" in page


def test_css_mobile_layout_rules(client: TestClient) -> None:
    css = client.get("/static/style.css").text
    # Raster darf nicht über die Bildschirmbreite wachsen (nowrap-Chips im Anlegen-Formular)
    assert ".neu { display: grid; grid-template-columns: minmax(0, 1fr);" in css
    # untere Leiste: so viele gleich breite Spalten wie Einträge
    assert "grid-auto-flow: column; grid-auto-columns: 1fr;" in css
    assert ".qty small" in css and "@media (max-width: 599px)" in css
