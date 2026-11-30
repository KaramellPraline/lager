"""M54/M56: Kamera-Scanner – Quadrat-Ausschnitt, Tipp-Fokus, schnelle und robuste Erkennung."""

from fastapi.testclient import TestClient


def test_scan_page_loads_scanner_modules(client: TestClient) -> None:
    page = client.get("/scan").text
    assert 'id="cam-box"' in page and 'class="cam-frame"' in page and 'id="cam-ring"' in page
    assert "/static/qrscan.js?v=" in page and "/static/scan-page.js?v=" in page
    assert 'id="scan-root"' in page and "data-beep=" in page
    # Werkzeuge erscheinen nur, wenn die Kamera sie kann (Licht, Zoom, Kamera wechseln)
    assert 'id="cam-torch"' in page and 'id="cam-zoom"' in page and 'id="cam-switch"' in page
    assert "tippen = dorthin scharfstellen" in page
    assert "<script>" not in page.split('id="scan-root"')[1]  # keine Inline-Logik mehr


def test_scanner_engine_square_crop_worker_and_passes(client: TestClient) -> None:
    js = client.get("/static/qrscan.js").text
    # nur das mittlere Quadrat des Kamerabilds wird erkannt (Ausschnitt = sichtbares Quadrat)
    assert "Math.min(vw, vh)" in js and "ctx.drawImage(video, (vw - side) / 2" in js
    # nativ zuerst, sonst jsQR im Worker; je Bild höchstens eine Erkennung
    assert "getSupportedFormats" in js and 'new Worker("/static/qrworker.js")' in js
    assert "requestVideoFrameCallback" in js and "busy" in js
    # Mitte vergrößert + Invertierung, fremde Texte brauchen zwei gleiche Treffer
    assert "PASSES_JSQR" in js and "attemptBoth" in client.get("/static/qrworker.js").text
    assert "OWN.test(text)" in js
    # Tipp-Fokus, Dauerfokus, Licht, Pause im Hintergrund
    assert "pointsOfInterest" in js and '"continuous"' in js and "torch" in js
    assert "visibilitychange" in js


def test_scan_page_logic_module(client: TestClient) -> None:
    js = client.get("/static/scan-page.js").text
    assert 'addEventListener("click"' in js and "scanner.focusAt" in js
    assert "inflight" in js  # gleicher Code wird nicht doppelt gesendet
    assert "keine Verbindung" in js  # Netzfehler werden gemeldet statt verschluckt


def test_scan_square_css(client: TestClient) -> None:
    css = client.get("/static/style.css").text
    assert ".cam-box" in css and "aspect-ratio: 1 / 1" in css and ".cam-ring" in css
    assert ".cam-box.hit" in css and ".cam-tools" in css


def test_service_worker_caches_scanner(client: TestClient) -> None:
    sw = client.get("/sw.js").text
    assert "/static/qrscan.js" in sw and "/static/qrworker.js" in sw
