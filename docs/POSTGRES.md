# KP Lager auf PostgreSQL (data) – Analyse und Plan

Stand 2026-12-10. **Noch nicht umgesetzt.** Ziel: Postgres 17 auf `data` (192.168.74.91).

## Empfehlung
Postgres, nicht InfluxDB (Zeitreihen, passt nicht zum relationalen Modell). Umstieg als eigener
Meilenstein mit **nur noch einem Backend** – SQLite und Postgres parallel zu pflegen verdoppelt
SQL, Migrationen und Tests.

Vorher abwägen: Lager läuft auf `infra`; mit Postgres hängt es zusätzlich an `data`. Windows-Client
und Betrieb ohne Server brauchen dann ebenfalls ein Postgres. Gewinn: zentrales Backup, Abfragen
aus Grafana, parallele Schreiber. Für die heutige Datenmenge ist SQLite technisch ausreichend.

## Was an SQLite hängt (Größenordnung)
| Stelle | Umfang | Postgres |
|---|---|---|
| `conn.execute` mit `?` in `app/` | ~330 | `%s` (psycopg 3) |
| `datetime('now')` / `date('now')` | ~65 | `now()`; Spalten zunächst als TEXT im selben Format (SQL-Funktion), sonst brechen Vergleiche im Code |
| `lastrowid` | ~23 | `INSERT … RETURNING id` |
| `INSERT OR …`, `NOCASE`, `fold()`, `GLOB`, `group_concat`, `json_extract` | ~75 | `ON CONFLICT`, `citext`/`lower()`-Index, SQL-Funktion `fold`, `~`, `string_agg`, `jsonb` |
| FTS5 trigram (`002_fts.sql`, `app/search.py`) | Suche | `pg_trgm` + GIN-Index; Rangfolge neu abstimmen |
| `PRAGMA user_version` (`app/db.py`) | Migrationen | Tabelle `schema_version`; 30 Migrationen zu einem Basisschema zusammenfassen |
| `app/backup.py`, `app/restore.py`, Gesamtarchiv | Sicherung | `pg_dump`; Fotos weiter als Dateien |
| Tests (`tmp_path`-Datenbank) | alle | Wegwerf-Postgres (Docker), Schema je Test |

## Schritte
1. Datenzugriff bündeln: `sqlite3.Connection`/`Row` nur noch über `app/db.py` (eigene Typen), Verhalten unverändert.
2. SQL dialektneutral machen, wo möglich (`ON CONFLICT`, `RETURNING` kann auch SQLite).
3. `app/db.py` auf psycopg 3 + Pool, Basisschema, `pg_trgm`-Suche; Tests gegen Wegwerf-Postgres.
4. Einmal-Import `tools/sqlite_nach_postgres.py` (IDs erhalten, Sequenzen setzen, Zeilenzahlen und Fremdschlüssel prüfen).
5. Auf `data`: Rolle und Datenbank `kplager`, `pg_hba` nur für `infra`, Passwort über KP Vault, nächtlicher `pg_dump`.
6. Umschalten: Lager stoppen, Import, Stichproben; SQLite-Datei als Rückweg aufheben.
