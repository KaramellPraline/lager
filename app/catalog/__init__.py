# ruff: noqa: E501
"""Teile-Katalog: häufige Teile (Heimwerken, 3D-Druck, Laser, Elektronik) mit Auswahlfeldern.

Jeder Typ hat Felder (Auswahl + freie Eingabe) und eine Namensvorlage; daraus entsteht der
Teilename wie im Lager üblich („Zylinderkopfschraube M3x10“, „Holzinsert M4“). Es geht um
schnelles Anlegen, nicht um exakte Erfassung – Details lassen sich am Teil nachtragen.

Aufbau: `model` (Field/Type), Daten in `data_base`, `data_2_0`, `data_2_1`, Zusatzfelder in
`extras`; hier die Logik (Namen bilden, Raten, Favoriten, eigene Typen, Anlegen).
"""

import contextlib
import json
import re
import sqlite3

from app import codes, materials, repo
from app.catalog.data_2_0 import TYPES_2_0
from app.catalog.data_2_1 import TYPES_2_1
from app.catalog.data_base import AREA_OF, AREAS, GROUPS, LENGTH, THREAD, TYPES
from app.catalog.extras import EXTRAS, _with_extras
from app.catalog.model import F, Field, Type, default_label_layout
from app.repo import LagerError

__all__ = [
    "AREAS", "AREA_OF", "EXTRAS", "GROUPS", "LENGTH", "THREAD", "TYPES_2_0", "TYPES_2_1",
    "F", "Field", "Type", "default_label_layout",
]  # fmt: skip


# Bisherige Typen bewerten in `guess` wie bisher (kurze Werte dürfen mehrfach zählen); neue Typen
# zählen jeden kurzen Wert nur einmal, damit z. B. „5-polig“ keine Maß-Felder doppelt trifft.
_LEGACY_KEYS = frozenset(t.key for t in TYPES)
TYPES = _with_extras(TYPES + TYPES_2_0 + TYPES_2_1)


BY_KEY = {t.key: t for t in TYPES}


CUSTOM_GROUP = "Eigene Typen"
FAVORITES = "Favoriten"


DEFAULT_NODES = (
    "Nut 5", "Nut 6", "Nut 8", "Nut 10", "Profil 2020", "Profil 3030", "Profil 4040", "Holz",
    "3D-Druckteil", "Blech", "Kunststoff",
)  # fmt: skip


def node_types(conn: sqlite3.Connection | None) -> list[str]:
    """Eigene Node-Liste (Einstellungen -> Admin), sonst die Standardliste."""
    raw = codes.get_setting(conn, "node_types", "") if conn is not None else ""
    custom = [x.strip() for x in raw.splitlines() if x.strip()]
    return custom or list(DEFAULT_NODES)


def brands(conn: sqlite3.Connection | None, t: Type) -> list[str]:
    """Hersteller-Auswahl: Katalogliste + alles, was je manuell eingetragen wurde."""
    base = next((f.options for f in t.fields if f.key == "brand"), ())
    raw = codes.get_setting(conn, f"brands_{t.key}", "") if conn is not None else ""
    manual = [x.strip() for x in raw.split("|") if x.strip()]
    return list(dict.fromkeys([*base, *manual]))


def remember_brand(conn: sqlite3.Connection, t: Type, brand: str) -> None:
    """Manuell eingetragener Hersteller wird künftig in Auswahl und Presets angeboten."""
    brand = brand.strip()
    if not brand or brand.casefold() in {b.casefold() for b in brands(conn, t)}:
        return
    if not any(f.key == "brand" for f in t.fields):
        return
    manual = [b for b in codes.get_setting(conn, f"brands_{t.key}", "").split("|") if b]
    codes.set_setting(conn, f"brands_{t.key}", "|".join([*manual, brand]))


def field_choices() -> list[tuple[str, str]]:
    """Alle Feld-Schlüssel der Katalogtypen (für die Sammelbearbeitung)."""
    seen: dict[str, str] = {}
    for t in TYPES:
        for f in t.fields:
            seen.setdefault(f.key, f.label)
    return sorted(seen.items(), key=lambda kv: kv[1].lower())


def options_for(
    conn: sqlite3.Connection | None, f: Field, t: Type | None = None
) -> tuple[str, ...]:
    if f.key == "node":
        return tuple(node_types(conn))
    if f.key == "brand" and t is not None:
        return tuple(brands(conn, t))
    return f.options


def area_of(t: Type) -> str:
    """Bereich eines Typs; eigene Typen stehen immer im Bereich „Eigene Typen“."""
    return AREA_OF.get(t.group, CUSTOM_GROUP) if t.key in BY_KEY else CUSTOM_GROUP


def grouped(conn: sqlite3.Connection | None = None) -> list[tuple[str, list[Type]]]:
    """Flache Liste (Gruppe, Typen) – Favoriten zuerst, eigene Typen am Ende."""
    out = [(g, [t for t in TYPES if t.group == g]) for g in GROUPS]
    if conn is None:
        return out
    mine = custom_types(conn)
    groups = list(dict.fromkeys(t.group for t in mine))
    out += [(g, [t for t in mine if t.group == g]) for g in groups]
    favs = favorite_keys(conn)  # Favoriten: je Gruppe ganz oben, dazu eine Gruppe „Favoriten“
    out = [(g, sorted(ts, key=lambda t: t.key not in favs)) for g, ts in out]
    top = [t for _g, ts in out for t in ts if t.key in favs]
    return ([(FAVORITES, top)] if top else []) + out


def areas(
    conn: sqlite3.Connection | None = None,
) -> list[tuple[str, list[tuple[str, list[Type]]]]]:
    """Zwei Ebenen: [(Bereich, [(Gruppe, Typen)])]. Favoriten bilden einen eigenen Bereich
    ganz oben, eigene Typen den Bereich „Eigene Typen“ am Ende; leere Gruppen entfallen."""
    out: dict[str, list[tuple[str, list[Type]]]] = {}
    for g, ts in grouped(conn):
        if not ts:
            continue
        area = FAVORITES if g == FAVORITES else area_of(ts[0])
        out.setdefault(area, []).append((g, ts))
    return list(out.items())


def area_groups(conn: sqlite3.Connection | None = None) -> list[tuple[str, list[Type]]]:
    """Flache Liste für Auswahllisten (optgroup): („Bereich › Gruppe“, Typen)."""
    return [(g if g == a else f"{a} › {g}", ts) for a, gs in areas(conn) for g, ts in gs]


def favorite_keys(conn: sqlite3.Connection) -> set[str]:
    return {k for k in codes.get_setting(conn, "fav_types", "").split(",") if k}


def toggle_favorite(conn: sqlite3.Connection, key: str) -> bool:
    """Typ als Favorit markieren oder wieder lösen; liefert den neuen Zustand."""
    favs = favorite_keys(conn)
    on = key not in favs
    favs = favs | {key} if on else favs - {key}
    codes.set_setting(conn, "fav_types", ",".join(sorted(favs)))
    return on


# --- Eigene Typen ------------------------------------------------------------------------


def slug(text: str) -> str:
    table = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
    return re.sub(r"[^a-z0-9]+", "_", text.casefold().translate(table)).strip("_")[:30]


def _custom(row: sqlite3.Row) -> Type:
    fields = tuple(
        Field(f["key"], f["label"], tuple(f.get("options", ())), f.get("unit", ""))
        for f in json.loads(row["fields"] or "[]")
    )
    tpl = row["name_tpl"].strip() or " ".join("{" + f.key + "}" for f in fields)
    parts = tuple((part,) for part in tpl.split())
    return Type(row["key"], row["grp"] or CUSTOM_GROUP, row["label"], row["cat"], fields, parts)


def custom_types(conn: sqlite3.Connection) -> list[Type]:
    rows = conn.execute("SELECT * FROM custom_type ORDER BY grp, label COLLATE NOCASE").fetchall()
    return [_custom(r) for r in rows]


def lookup(conn: sqlite3.Connection | None, key: str) -> Type | None:
    """Katalog-Typ oder eigener Typ."""
    if key in BY_KEY:
        return BY_KEY[key]
    if conn is None or not key:
        return None
    row = conn.execute("SELECT * FROM custom_type WHERE key = ?", (key,)).fetchone()
    return _custom(row) if row else None


def parse_field_lines(text: str) -> list[dict[str, object]]:
    """Formular „Feldname | Option, Option | Einheit“ (eine Zeile je Feld) -> Feldliste."""
    out: list[dict[str, object]] = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split("|")]
        if not parts[0]:
            continue
        key = slug(parts[0]) or f"f{len(out) + 1}"
        if any(f["key"] == key for f in out):
            raise LagerError(f"Feld „{parts[0]}“ doppelt")
        options = [o.strip() for o in parts[1].split(",") if o.strip()] if len(parts) > 1 else []
        out.append({"key": key, "label": parts[0], "options": options,
                    "unit": parts[2] if len(parts) > 2 else ""})  # fmt: skip
    if not out:
        raise LagerError("Mindestens ein Feld angeben")
    return out


def save_custom(
    conn: sqlite3.Connection,
    label: str,
    fields_text: str,
    cat: str = "ART",
    group: str = "",
    name_tpl: str = "",
    key: str = "",
) -> str:
    """Eigenen Typ anlegen oder (mit `key`) ändern; gibt den Schlüssel zurück."""
    if not label.strip():
        raise LagerError("Name des Typs fehlt")
    cat = cat.strip().upper() or "ART"
    if cat not in codes.ITEM_PREFIXES:
        raise LagerError(f"Unbekannte Kategorie {cat}")
    fields = parse_field_lines(fields_text)
    for ref in re.findall(r"{(\w+)}", name_tpl):
        if ref not in {f["key"] for f in fields}:
            raise LagerError(f"Namensvorlage nutzt unbekanntes Feld {{{ref}}}")
    key = key or "c_" + slug(label)
    if not key or key == "c_":
        raise LagerError("Name des Typs ungültig")
    if key in BY_KEY:
        raise LagerError("Diesen Namen hat schon ein Katalog-Typ")
    with conn:
        conn.execute(
            "INSERT INTO custom_type (key, label, grp, cat, fields, name_tpl) VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(key) DO UPDATE SET label = excluded.label, grp = excluded.grp,"
            " cat = excluded.cat, fields = excluded.fields, name_tpl = excluded.name_tpl",
            (key, label.strip(), group.strip() or CUSTOM_GROUP, cat,
             json.dumps(fields, ensure_ascii=False), name_tpl.strip()),
        )  # fmt: skip
    return key


def delete_custom(conn: sqlite3.Connection, key: str) -> int:
    """Eigenen Typ löschen; Teile behalten Name und Felder, verlieren nur die Typ-Zuordnung."""
    with conn:
        n = conn.execute("UPDATE item SET ctype = NULL WHERE ctype = ?", (key,)).rowcount
        conn.execute("DELETE FROM custom_type WHERE key = ?", (key,))
    return n


def field_lines(t: Type) -> str:
    """Rückweg fürs Bearbeiten-Formular."""
    return "\n".join(
        " | ".join(x for x in (f.label, ", ".join(f.options), f.unit) if x) if f.unit
        else " | ".join(x for x in (f.label, ", ".join(f.options)) if x)
        for f in t.fields
    )  # fmt: skip


ADDITIVE_SHORT = {"glasfaser": "GF", "carbonfaser": "CF", "kohlefaser": "CF"}


def derive(t: Type, values: dict[str, str]) -> dict[str, str]:
    """Abgeleitete Werte: Filament-Werkstoff = „PA12 80 % + CF 20 %“ aus Kunststoff/Zusatz."""
    if t.key != "filament":
        return values
    plastic = values.get("plastic", "").strip()
    add = values.get("additive", "").strip()
    pct_raw = values.get("additive_pct", "").strip().rstrip("%").strip()
    try:
        pct = float(pct_raw) if pct_raw else None
    except ValueError:
        pct = None
    text = plastic
    if add:
        short = ADDITIVE_SHORT.get(add.casefold(), add)
        if pct is not None and plastic and 0 < pct < 100:  # Kunststoff = 100 − Zusatz
            text = f"{plastic} {100 - pct:g}% + {short} {pct:g}%"
        else:
            text = f"{plastic} + {short}".strip(" +")
    return {**values, "material": text} if text else values


def number(raw: str) -> str:
    """Dezimalzahlen immer mit Punkt: „1,75“ -> „1.75“ (Komma zwischen Ziffern)."""
    return re.sub(r"(?<=\d),(?=\d)", ".", raw)


def field_rows(fields: list[Field] | tuple[Field, ...]) -> list[list[Field]]:
    """Felder zu Formularzeilen: aufeinanderfolgende Felder mit gleicher `row` stehen nebeneinander."""
    out: list[list[Field]] = []
    for f in fields:
        if out and f.row and out[-1][-1].row == f.row:
            out[-1].append(f)
        else:
            out.append([f])
    return out


def name(t: Type, values: dict[str, str]) -> str:
    """Name aus den Vorlagen: pro Teil die erste Alternative, deren Felder alle ausgefüllt sind."""
    values = derive(t, values)
    out = []
    for alts in t.parts:
        for alt in (alts,) if isinstance(alts, str) else alts:
            keys = re.findall(r"{(\w+)}", alt)
            if all(values.get(k, "").strip() for k in keys):
                out.append(alt.format(**{k: values[k].strip() for k in keys}))
                break
    return " ".join(out).strip()


def types_json() -> dict[str, list[str]]:
    return {t.key: [f.key for f in t.fields] for t in TYPES}


def create(
    conn: sqlite3.Connection,
    type_key: str,
    values: dict[str, str],
    container_id: int,
    qty: int | None = None,
    standalone: bool = True,
) -> int:
    t = lookup(conn, type_key)
    if t is None:
        raise LagerError("Unbekannter Teile-Typ")
    clean = derive(t, {f.key: number(values.get(f.key, "")).strip() for f in t.fields})
    text = name(t, clean)
    if not text:
        raise LagerError(f"Bitte mindestens ein Feld für „{t.label}“ ausfüllen")
    code = (
        None
        if not standalone  # Fachinhalt ohne eigenes Etikett: nur Tags, kein Code
        else codes.new_item_code(conn)
        if t.cat == codes.ITEM_PREFIX
        else codes.reserve(conn, t.cat, 1)[0]
    )
    tags = auto_tags(t, clean)
    item_id = repo.add_item(conn, container_id, text, qty=qty, code=code, tags=tags)
    if not standalone:
        with conn:
            conn.execute("UPDATE item SET standalone = 0 WHERE id = ?", (item_id,))
    store(conn, item_id, t.key, clean)
    profile, spec = type_specs(t, clean)
    if profile:
        materials.save_specs(conn, item_id, profile, spec)
    if clean.get("price"):
        repo.update_item(conn, item_id, price=materials.parse_price(clean["price"]))
    remember_brand(conn, t, clean.get("brand", ""))
    return item_id


def profile_of(t: Type | None) -> str:
    """Eigenschafts-Profil, das der Typ festlegt (Elektronik -> cmp, Filament -> fil …)."""
    if t is None:
        return ""
    return t.material or ("cmp" if t.cmp else "")


def spec_keys(t: Type) -> set[str]:
    """Datenblatt-Felder, die schon über die Typ-Felder befüllt werden."""
    profile = profile_of(t)
    if not profile:
        return set()
    own = {f.key for f in t.fields} | ({"material"} if t.key == "filament" else set())
    return own & {f.key for f in materials.FIELDS[profile]}


def type_specs(t: Type, clean: dict[str, str]) -> tuple[str, dict[str, str]]:
    """(Profil, Formularwerte spec_*) aus den Typ-Feldern – fürs Datenblatt und Restmengen."""
    profile = profile_of(t)
    if not profile:
        return "", {}
    keys = {f.key for f in materials.FIELDS[profile]}
    spec = {f"spec_{k}": v for k, v in clean.items() if v and k in keys}
    if t.cmp:
        spec["spec_function"] = " ".join(p for p in (t.label, clean.get("kind", "")) if p)
    if t.key == "filament" and spec.get("spec_weight"):  # Katalog in kg, Datenblatt in g
        with contextlib.suppress(ValueError):
            spec["spec_weight"] = f"{float(spec['spec_weight']) * 1000:g}"
    return profile, spec


PROFILE_TAGS = {
    "befestigung": "befestigung verbindung",
    "kleinteile": "befestigung",
    "verbrauch": "verbrauchsmaterial",
    "mechanik": "mechanik",
    "elektrik": "elektrik kabel",
    "elektronik": "elektronik bauteil",
    "werkzeug": "werkzeug",
    "drucker": "3d-druck laser drucker",
    "material": "rohmaterial",
    "netzwerk": "netzwerk lan it",
}
# Wert (Teilstring, klein) -> zusätzliche Tags
VALUE_TAGS = (
    (("edelstahl", "a2", "a4", "v2a"), "edelstahl rostfrei"),
    (("verzinkt", "zink"), "verzinkt"),
    (("messing",), "messing metall"),
    (("alu",), "aluminium metall"),
    (("nylon", "pa6", "pa12"), "kunststoff"),
    (("petg", "pla", "abs", "asa", "tpu"), "filament 3d-druck"),
    (("12v", "24v", "5v", "3.3v", "3,3v"), "spannung"),
    (("usb",), "usb"),
    (("rj45", "cat5", "cat6", "cat7"), "ethernet netzwerk"),
    (("led",), "beleuchtung led"),
    (("torx", "tx"), "torx"),
    (("innensechskant", "imbus"), "innensechskant imbus"),
    (("senk",), "senkkopf"),
)


def auto_tags(t: Type, values: dict[str, str]) -> str:
    """Tags automatisch: Typ, Gruppe, Feldwerte und Stichwort-Regeln (ohne Doppelte)."""
    words = [t.label.lower(), PROFILE_TAGS.get(t.extras, t.group.lower())]
    words += [v.lower() for v in values.values() if v]
    blob = " ".join(words)
    for needles, extra in VALUE_TAGS:
        if any(n in blob for n in needles):
            words.append(extra)
    return " ".join(dict.fromkeys(" ".join(words).split()))


def quick_options() -> list[tuple[str, list[tuple[str, str]]]]:
    """Für die Fachzeilen im Einsatz-Assistenten: (Gruppe, [(Wert, Anzeige)])."""
    out = []
    for group, types in grouped():
        opts = []
        for t in types:
            first = t.fields[0]
            for o in first.options:
                opts.append((f"{t.key}|{o}", o))
        if opts:
            out.append((group, opts))
    return out


def suggestions() -> dict[str, list[str]]:
    """Variantenvorschläge je Typ (zweites Feld mit Auswahl, z. B. Gewinde)."""
    out: dict[str, list[str]] = {}
    for t in TYPES:
        extra = next((f for f in t.fields[1:] if f.options and not f.extra), None)
        out[t.key] = list(extra.options) if extra else []
    return out


def create_quick(
    conn: sqlite3.Connection,
    type_key: str,
    art: str,
    variant: str,
    container_id: int,
    qty: int | None = None,
) -> int:
    """Teil aus Art + Variante („Zylinderkopfschraube“ + „M3x10“) – für Fächer im Einsatz."""
    t = lookup(conn, type_key)
    if t is None:
        raise LagerError("Unbekannter Teile-Typ")
    text = f"{art} {variant}".strip()
    code = (
        codes.new_item_code(conn)
        if t.cat == codes.ITEM_PREFIX
        else codes.reserve(conn, t.cat, 1)[0]
    )
    tags = " ".join(x.lower() for x in (t.label, art, variant) if x)
    item_id = repo.add_item(conn, container_id, text, qty=qty, code=code, tags=tags)
    vals = {t.fields[0].key: art} if t.fields and art else {}
    if variant and len(t.fields) > 1:
        vals.update(split_variant(t, variant))
    store(conn, item_id, t.key, vals)
    if t.cmp:
        materials.save_specs(conn, item_id, "cmp", {"spec_function": f"{t.label} {art}".strip()})
    return item_id


# --- Typ am Teil: speichern, bearbeiten, Dubletten ---------------------------------------------


def store(conn: sqlite3.Connection, item_id: int, key: str, values: dict[str, str]) -> None:
    clean = {k: v.strip() for k, v in values.items() if v and v.strip()}
    with conn:
        conn.execute(
            "UPDATE item SET ctype = ?, cfields = ? WHERE id = ?",
            (key, json.dumps(clean, ensure_ascii=False), item_id),
        )


def values_of(item: sqlite3.Row) -> dict[str, str]:
    try:
        data = json.loads(item["cfields"] or "{}")
    except ValueError:
        return {}
    return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}


def split_variant(t: Type, variant: str) -> dict[str, str]:
    """„M3x10“ -> thread/length, sonst die Variante ins zweite Feld."""
    keys = [f.key for f in t.fields]
    m = re.fullmatch(r"\s*(M\d+(?:[.,]\d+)?)\s*[x×]\s*(\d+(?:[.,]\d+)?)\s*", variant, re.I)
    if m and "thread" in keys and "length" in keys:
        return {"thread": m.group(1).upper(), "length": m.group(2)}
    return {keys[1]: variant.strip()}


def set_fields(
    conn: sqlite3.Connection, item_id: int, key: str, values: dict[str, str], rename: bool = True
) -> str:
    """Typ und Felder am Teil setzen; optional Namen aus den Feldern neu bilden."""
    t = lookup(conn, key)
    if t is None:
        raise LagerError("Unbekannter Teile-Typ")
    allowed = {f.key for f in t.fields}
    clean = {k: v.strip() for k, v in values.items() if k in allowed}
    store(conn, item_id, key, clean)
    new_name = name(t, clean)
    if rename and new_name:
        tags = " ".join(v.lower() for v in (t.label, *clean.values()) if v)
        repo.update_item(conn, item_id, name=new_name, tags=tags)
    return new_name


def _norm(values: dict[str, str]) -> dict[str, str]:
    return {k: v.strip().casefold().replace(",", ".") for k, v in values.items() if v.strip()}


def duplicates(conn: sqlite3.Connection, key: str, values: dict[str, str]) -> list[sqlite3.Row]:
    """Teile desselben Typs mit genau denselben ausgefüllten Feldern (nicht archiviert)."""
    want = _norm(values)
    if not want:
        return []
    rows = conn.execute(
        "SELECT * FROM item WHERE ctype = ? AND archived = 0 ORDER BY id", (key,)
    ).fetchall()
    return [r for r in rows if _norm(values_of(r)) == want]


# --- Altbestand: Typ und Felder aus dem Namen erkennen (regelbasiert) ------------------------


def _label_words(t: Type) -> list[str]:
    words = re.findall(r"[a-zäöüß]{4,}", t.label.casefold())
    return [w.removesuffix("en").removesuffix("e") if len(w) > 6 else w for w in words]


_NUM = r"\d+(?:[.,]\d+)?"


def _option_re(option: str, legacy: bool = False) -> str:
    """Suchmuster für einen Auswahlwert; bei neuen Typen Zahlen nicht mitten in anderen Zahlen
    („5“ in „0.5“). Bisherige Typen behalten ihr altes Muster (Ergebnisse bleiben gleich)."""
    o = re.escape(option.casefold())
    if option[:1].isdigit() and not legacy:
        return rf"(?<![\w.,]){o}(?![\w]|[.,]\d)"
    return rf"(?<![\w]){o}(?![\w])"


def _slot(options: tuple[str, ...]) -> str:
    """Platzhalter im Vorlagen-Muster: Zahl oder einer der (nicht-numerischen) Auswahlwerte."""
    words = [re.escape(o.casefold()) for o in options if not re.fullmatch(_NUM, o)]
    return "(" + "|".join([*sorted(words, key=len, reverse=True), _NUM]) + ")"


def _template_res(t: Type) -> list[tuple[str, list[str]]]:
    """Muster aus der Namensvorlage für Maßangaben wie „{width}mm“, „Ø{od}“ oder „{id}x{od}“."""
    out = []
    for alts in t.parts:
        for alt in (alts,) if isinstance(alts, str) else alts:
            keys = re.findall(r"{(\w+)}", alt)
            literal = re.sub(r"{\w+}", "", alt).strip()
            if not keys or not literal or " " in alt:
                continue
            opts = {f.key: f.options for f in t.fields}
            pattern = "".join(
                _slot(opts.get(p[1:-1], ())) if p.startswith("{") else re.escape(p.casefold())
                for p in re.split(r"({\w+})", alt)
                if p
            )
            out.append((rf"(?<![\w.,]){pattern}(?![\w])", keys))
    return out


def guess(conn: sqlite3.Connection | None, text: str) -> tuple[str, dict[str, str], int] | None:
    """(Typ, Felder, Punkte) für einen vorhandenen Teilenamen – oder None, wenn nichts passt."""
    low = text.casefold()
    best: tuple[str, dict[str, str], int] | None = None
    types = list(TYPES) + (custom_types(conn) if conn is not None else [])
    for t in types:
        score, vals, seen = 0, {}, set()
        legacy = t.key in _LEGACY_KEYS
        if any(w in low for w in _label_words(t)):
            score += 3
        for f in t.fields:
            hits = [o for o in f.options if re.search(_option_re(o, legacy), low)]
            if hits:
                vals[f.key] = max(hits, key=len)
                short = len(vals[f.key]) < 4
                if not short or legacy or vals[f.key].casefold() not in seen:
                    seen.add(vals[f.key].casefold())
                    score += 2 if short else 3
        if not legacy:  # Maße aus der Namensvorlage („6mm“, „Ø8“, „5x2“)
            for pattern, tkeys in _template_res(t):
                if (tm := re.search(pattern, low)) and not all(k in vals for k in tkeys):
                    vals.update({k: v for k, v in zip(tkeys, tm.groups(), strict=True)})
                    score += 2
        keys = {f.key for f in t.fields}
        m = re.search(r"\b(m\d+(?:[.,]\d+)?)\s*[x×]\s*(\d+(?:[.,]\d+)?)\b", low)
        if m and {"thread", "length"} <= keys:
            vals["thread"], vals["length"] = m.group(1).upper(), m.group(2)
            score += 3
        elif (m2 := re.search(r"\b(m\d+(?:[.,]\d+)?)\b", low)) and "thread" in keys:
            vals.setdefault("thread", m2.group(1).upper())
            score += 1
        if score >= 4 and (best is None or score > best[2]):
            best = (t.key, vals, score)
    return best
