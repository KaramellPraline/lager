# API für externe Werkzeuge und KI (Stand 2026-11-30)

Basis: `https://<host>/api/v1` · interaktive Beschreibung aller Endpunkte: `https://<host>/docs`.

## Schlüssel
Einstellungen › Anbindungen › API &amp; Schlüssel. Zwei Rechte:

| Recht | darf |
|---|---|
| **Lesen** | alles abfragen (Suche, Baum, Projekte, Einkaufsliste …) |
| **Lesen und schreiben** | zusätzlich Teile/Behälter anlegen und ändern, entnehmen, umlagern, Projekte, Einkäufe, Karten, Inventur |

Header `X-API-Key: kpl_…` (oder `Authorization: Bearer kpl_…`). Der Klartext wird nur einmal angezeigt.
Standard: Lesen ist im LAN offen. Einstellungen › Anbindungen › API › „Auch Lesen nur mit Schlüssel“ verlangt
auch zum Lesen einen Schlüssel (empfohlen, sobald das Lager von außen erreichbar ist).

## Lesen
`GET /overview` · `/tree?depth=` · `/items?container=&low=&limit=&offset=` · `/items/{ref}` · `/containers/{ref}` ·
`/search?q=` · `/schema` · `/shopping` · `/value` · `/projects` · `/projects/{id}` · `/suppliers` · `/inventory/due`

`{ref}` ist ein Code (`ART-0007`, `EUR-003`) oder die numerische ID.

## Schreiben (Schlüssel mit Schreibrecht)
| Aufruf | Zweck |
|---|---|
| `POST /items` · `POST /items/new` | Teile anlegen (Schnelleingabe / mit Kategorie und Eigenschaften) |
| `POST /items/catalog` | Teil nach Katalog-Typ anlegen wie der Hinzufügen-Tab (siehe unten) |
| `PATCH /items/{ref}` | name, notes, price, min_qty, order_qty, on_list, archived, `expires`/`opened` (JJJJ-MM-TT, "" = leeren), `qty` (absolut) oder `qty_delta` |
| `DELETE /items/{ref}?hard=` | archivieren (Standard) oder endgültig löschen |
| `POST /items/{ref}/take` · `/move` | entnehmen (7 Tage stornierbar) · umlagern |
| `POST /containers` · `PATCH /containers/{ref}` | Behälter anlegen, umbenennen, umlagern |
| `POST /projects` · `/projects/{id}/lines` · `/projects/{id}/shopping` | Projekt mit Stückliste planen, Fehlmengen auf die Einkaufsliste |
| `POST /items/{ref}/purchases` | Einkauf (Lieferant, Menge, Stückpreis) erfassen |
| `POST /items/{ref}/cards` · `/containers/{ref}/cards` | Notiz- oder Pinout-Karte |
| `POST /inventory/items/{ref}` · `/inventory/containers/{ref}/done` | Inventur bestätigen / abschließen |
| `POST /bulk` · `/import` · `/dryer/start` | Massenänderung, JSON-Import, Trockner |
| `POST /items/{ref}/put` | einlagern: Menge erhöhen (`qty`, `note`) |
| `POST /undo` | Buchung zurücknehmen (`event_id`, leer = letzte) |
| `POST /items/{ref}/lend` · `/return` | verleihen (`to`) · zurück |
| `POST /withdrawals/{id}/cancel` | offene Entnahme stornieren |
| `POST /labels/queue` | Etiketten für Codes in die D30-Warteschlange (`codes`); gedruckt wird in der App |
| `POST /items/{ref}/weigh` | Spule/Flasche wiegen (`gross_g`) → Restgewicht, fast leer → Einkaufsliste |

## Alltag lesen (M56)
`GET /events?limit=&item=` (Verlauf, `undoable`) · `/lent` · `/withdrawals` (offene zuerst, `days_left`) ·
`/expiring?days=` (`expired`, `soon`) · `/places/free` (leere Boxen, Sortierkästen mit freien Fächern) ·
`/places/suggest?type=&material=` (Behälter mit Ähnlichem, sonst frei) · `/labels/queue` ·
`/filament` (Filament/Harz mit `specs`, `rest_g`, `rest_share`, `low`).

## Beispiel: Projekt planen lassen
1. `GET /overview`, `GET /tree`, `GET /items?limit=500` – Bestand lesen.
2. `POST /projects` mit `{"name": "Wetterstation", "lines": [{"item": "ART-0007", "qty": 5}, {"name": "BME280", "qty": 1}]}`
   – die Antwort zeigt je Zeile `ok` / `teil` / `fehlt`, Fehlmengen und Kosten.
3. `POST /projects/{id}/shopping` – Fehlendes landet auf der Einkaufsliste.

## Typen, Einkauf, Home Assistant
`GET /types/catalog` (alle Typen mit Feldern, `area` = Bereich, `group` = Gruppe) · `GET /types/catalog/{key}/items` · `PATCH /items/{ref}` mit `ctype`, `fields`, `rename` ·
`POST /purchases/import/preview` und `/purchases/import` (Rechnung/CSV) · `POST /projects/{id}/reserve?release=` ·
`GET /ha` und `/ha/item/{ref}` für Home Assistant (siehe `docs/HOME_ASSISTANT.md`).

## Anlegen nach Katalog-Typ (`POST /items/catalog`)
Derselbe Weg wie im Hinzufügen-Tab: Typ-Schlüssel und Felder aus `GET /types/catalog` (je Feld `required`, `extra`,
`options`, `unit`; je Typ `template` und `single`). Beispiel:

```json
{"type": "mutter", "container": "EUR-003", "qty": 50,
 "fields": {"kind": "Sechskantmutter", "thread": "M3", "finish": "Edelstahl"}}
```

Antwort: `status` (`created`, `updated`, `duplicate`, `preview`), `created`/`updated` (Teile), `planned` (Name, Felder,
gefundene Dubletten), `container`. Optionen: `series_field` + `series` (Reihe, z. B. Längen), `count` (Einzelstücke wie
Elektrowerkzeug), `on_duplicate` (`ask` | `add` | `new`), `dry_run`, `label`, `queue_labels`, `name`, `unit`, `min_qty`,
`price`, `notes`, `tags`, `model`, `order_url`. Leerer `container` = „Zu sortieren“.

## MCP-Server
`uv run --group mcp python tools/lager_mcp.py` (Vorlage `docs/mcp.example.json`) bietet dieselben Funktionen als
Werkzeuge für KI-Assistenten (`LAGER_URL`, `LAGER_API_KEY`). Mit Lese-Schlüssel funktionieren alle Abfragen;
Schreibwerkzeuge melden dann „403: Dieser Schlüssel darf nur lesen“.

Werkzeuge seit M56: `restock_item`, `recent_activity`, `undo`, `lent_items`, `lend_item`, `return_item`,
`list_withdrawals`, `cancel_withdrawal`, `expiring_items`, `free_places`, `suggest_place`, `label_queue`,
`queue_labels`, `filament_stock`, `weigh_spool`. Vorlagen (MCP-Prompts): `where_is` (Wo liegt …?),
`put_away` (Typ bestimmen, Dubletten prüfen, Platz vorschlagen, erst nach Bestätigung anlegen),
`weekly_check` (Nachkauf, Ablauf, Verliehenes, Entnahmen, Etiketten, Filament – nur lesen).

## MCP: Artikel aus einem Chat anlegen
`tools/lager_mcp.py` ist ein MCP-Server (Tools: suchen, Behälter/Teile lesen, Teile anlegen, ein-/auslagern). In Claude Desktop (oder jedem MCP-Client) den Eintrag aus `docs/mcp.example.json` in die MCP-Konfiguration übernehmen, `--directory` auf diesen Ordner setzen, `LAGER_URL=https://lager.home.lan` und `LAGER_API_KEY` (Schreib-Schlüssel aus Einstellungen › Anbindungen; fertige Vorlage mit Server-Adresse dort unter „MCP“) eintragen; Voraussetzung `uv sync --group mcp`. Danach reicht im Chat z. B. „Lege 50 M3x10 Zylinderkopfschrauben ins Fach Elektro“. Das Werkzeug `add_item` legt dabei nach Katalog-Typ an (`typ`, `fields`; Typen und Felder über `get_schema()` bzw. `get_schema(typ)`), meldet Dubletten zurück und legt erst nach Rückfrage mit `on_duplicate` an. Der Schlüssel bleibt lokal und wird nie committet.

## Schlüssel abschaltbar (Debug)
`Einstellungen › Anbindungen › API › „Schreiben nur mit Schlüssel“` (Standard an). Aus: Schreiben per REST/CLI/MCP im LAN ohne Schlüssel – nur zum Testen, danach wieder einschalten. „API: auch Lesen nur mit Schlüssel“ bleibt davon unabhängig.

## Etikettenbild für Drucker-Werkzeuge (`/labels/img/<CODE>.png`)
Gehört zur Oberfläche, nicht zu `/api/v1`. Mit Anmeldung (`LAGER_AUTH=1`) ohne Sitzung nur so abrufbar:
- **D30-PC-Bridge** (Windows-Client): der Server gibt dem Browser je Code einen signierten Kurzlink-Schlüssel mit
  (15 Minuten gültig, nur für diesen Code); die Bridge ruft `/labels/img/<CODE>.png?t=<schlüssel>` ab. Nichts einzurichten.
- **Werkzeuge** (`tools/d30_print.py --key …`): Header `X-API-Key` mit einem Lese- oder Schreib-Schlüssel.


## Drucken, Projektbox, Chemie (M57)
`GET /print/status` · `POST /labels/print {codes}` · `POST /a4/queue {codes}` · `POST /a4/print {confirm:true}` ·
`GET|POST /projects/{id}/box` · `POST /projects/{id}/box/items|return {item}` · `GET /chemicals` ·
`POST /items|containers/{ref}/cards/template {template}`. POST braucht den Schreib-Schlüssel.

Druck über Integriti: `LAGER_INTEGRITI_URL`, `LAGER_INTEGRITI_TOKEN` (oder `_TOKEN_FILE`, Rolle OPERATOR),
optional `LAGER_INTEGRITI_PRINTER`; alternativ Einstellungen › Anbindungen › Druck.
