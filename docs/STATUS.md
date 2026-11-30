# Status

Stand: 2026-11-30 · Version: 2.2.0 (auf `main`, läuft auf `infra`)
Älteres (Stände, M0–M54 im Detail): `docs/HISTORY.md`.

## Aktuell
- Läuft unter **https://lager.home.lan**: App auf `infra` (192.168.74.90:8082, `/opt/stacks/kp-lager`, gebaut aus `/opt/stacks/lager-src` = git `main`), Caddy auf kp-pi3. Anmeldung aktiv (`docs/SICHERHEIT.md`).
- Code nach Bereichen: `app/web/routes/*`, `app/api/*`, Katalog als Paket `app/catalog/` (seit M56).
- **M56 (2.2.0, auf `main`):**
  - M53 (Einsätze mit Rastermaß/Teilung) und M54 (Scanner-Quadrat) aus 1.4.x in 2.1.0 übernommen. M55 (CFS-Platte) bewusst **nicht** – 3D-Druck-Unterstützung entfällt, Filament bleibt ein normales Teil.
  - Scanner neu: `app/static/qrscan.js` (Erkennung) + `qrworker.js` (jsQR im Worker) + `scan-page.js` (Ablauf). Je Kamerabild eine Erkennung, Mehrfach-Durchgänge (Mitte vergrößert, invertiert), Doppeltreffer für Fremdtexte, Hauptkamera statt Ultraweitwinkel, Licht/Zoom/Kamera wechseln, Pause im Hintergrund.
  - API/MCP „Alltag“: `app/api/alltag.py` (Einlagern, Verlauf, Rückgängig, Verleihen, Entnahmen, Ablauf, freie Plätze, Platz-Vorschlag, Etiketten-Warteschlange, Filament + Wiegen), 16 MCP-Tools, 3 MCP-Prompts. `PATCH /items` nimmt `expires`/`opened`.
  - Oberfläche: Teile-Zeilen am Handy (Einheit unter der Zahl, kompakter Stepper), untere Leiste ohne Leerspalte, kein seitliches Scrollen in `/neu`.

## Offen / ungeprüft
- Scanner am echten Handy (Android Chrome + iOS Safari): Startzeit, kleine 40×12-Etiketten, Licht/Zoom. Im Test nur mit simuliertem Kamerabild geprüft.
- Hardware: D30-Papierdruck über App, A4 am echten IPP-Drucker, Bin-Testdruck (Passung).
- Pi zieht Image aus ghcr (Paket privat); Standalone-Teile je Fach im Sortierkasten-Editor; `/neu/material` entfernen.
- Offen zur Entscheidung: Slicer-Import und Trockner gehören zur 3D-Druck-Unterstützung – behalten oder entfernen?

## Backlog in Wellen (Stand 2026-11-30)
Regeln bleiben: keine KI, offline im LAN, mobile first, Schema nur per Migration. 3D-Druck: nur Filament als Teil (Restgewicht, Einkauf) – keine Drucker-/Slicer-/CFS-Anbindung.

- **W1 Artikelstamm (M57):** Tabelle `article` (ein Ding, Bestand je Ort als Item), Gesamtbestand + Mindestbestand je Artikel, Einkaufsliste über alle Orte, „vom vollsten Ort nehmen“, Sets/Kits mit einem Etikett.
- **W2 Inventur & Alltag (M58):** Inventur-Scan je Box (fehlt/fremd/falscher Ort, Korrektur mit einem Tipp), Werkzeug verleihen an Personen mit Rückgabedatum + Erinnerung, Maschinen-Wartung (Intervall, Checkliste, Aufgaben-Karte), EAN-Barcode → Teil (eigene Zuordnungstabelle, Scanner liest dann auch EAN).
- **W3 Projekte & Einkauf (M59):** Stücklisten-Import (KiCad/LCSC/Mouser-CSV, Abgleich über Art.-Nr.), Preisverlauf je Lieferant, Einkaufsliste je Lieferant als Warenkorb-CSV.
- **W4 Smart Home (M60):** MQTT-Ereignisse (Nachkauf, Ablauf, Entnahme) für Home Assistant, „Finden“-Licht (WLED/ESP an der Box), NFC als QR-Alternative (Web NFC / APK).
- **W5 Betrieb (M61):** Rücksicherungstest automatisch + Ergebnis auf `/status`, Gast-PIN fürs Schreiben, Grundriss-Ansicht (SVG, Raum → Regal → Box).

## Nächste Schritte
1. M56 am Handy prüfen (Scanner). Tag `v2.2.0` (Installer, APK, ghcr-Image) noch nicht gepusht.
2. Entscheidung Slicer/Trockner (siehe Offen).
3. W1 Artikelstamm beginnen (eigener Branch `feat/m57-artikel`).

## Session-Start (autonome Umsetzung)
> Lies CLAUDE.md und docs/STATUS.md. Setze die nächste Welle um (eigener Branch), bis Tests/Lint/Typecheck grün sind. Hake sie hier ab, pflege ARCHITECTURE/DECISIONS, committe; PR nach `main`.
