-- Karten: Sicherungen und Schaltpläne, Datei-Anhang (Grafik/PDF), zugeklappt merken.
CREATE TABLE card_new (
    id           INTEGER PRIMARY KEY,
    item_id      INTEGER REFERENCES item(id) ON DELETE CASCADE,
    container_id INTEGER REFERENCES container(id) ON DELETE CASCADE,
    kind         TEXT NOT NULL DEFAULT 'note'
                 CHECK (kind IN ('note', 'pinout', 'spec', 'checklist', 'link', 'fuse', 'schematic')),
    title        TEXT NOT NULL,
    body         TEXT NOT NULL DEFAULT '',
    file         TEXT,
    collapsed    INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    CHECK ((item_id IS NULL) <> (container_id IS NULL))
);
INSERT INTO card_new (id, item_id, container_id, kind, title, body, created_at)
    SELECT id, item_id, container_id, kind, title, body, created_at FROM card;
DROP TABLE card;
ALTER TABLE card_new RENAME TO card;
CREATE INDEX card_item ON card(item_id);
CREATE INDEX card_container ON card(container_id);

-- Projektbox: Work-in-Progress-Kiste je Projekt; merkt je Teil den Herkunftsort.
ALTER TABLE project ADD COLUMN box_id INTEGER REFERENCES container(id) ON DELETE SET NULL;
CREATE TABLE project_stash (
    item_id    INTEGER PRIMARY KEY REFERENCES item(id) ON DELETE CASCADE,
    project_id INTEGER NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    from_id    INTEGER REFERENCES container(id) ON DELETE SET NULL,
    since      TEXT NOT NULL DEFAULT (datetime('now'))
);
