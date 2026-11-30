"""Katalog-Bausteine: Feld, Typ, Kurzform `F` und Standard-Etikett."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    options: tuple[str, ...] = ()
    unit: str = ""
    hint: str = ""
    extra: bool = False  # optional: im Formular unter „Weitere Angaben“ eingeklappt
    row: str = ""  # gleiche Zeilen-Kennung hintereinander = nebeneinander im Formular


@dataclass(frozen=True)
class Type:
    key: str
    group: str
    label: str
    cat: str  # Code-Präfix (CNS, CMP, TOL, PWT, RAW, ART)
    fields: tuple[Field, ...]
    parts: tuple[
        tuple[str, ...], ...
    ]  # je Teil Alternativen, z. B. ("{thread}x{length}", "{thread}")
    cmp: bool = False  # Elektronik: Felder landen im Datenblatt (Profil „Elektronikbauteil“)
    material: str = (
        ""  # fil/res/psu/cbl: Felder landen zusätzlich in den Materialdaten (Datenblatt)
    )
    single: bool = False  # Einzelstücke: jede Spule/Flasche eigenes Teil mit eigenem Code
    label_lines: tuple[str, ...] = ()  # Etikett: Zeile 1 (Typ + Spezifikation), Zeile 2 (Maße)
    extras: str = "basis"  # Profil der Zusatzfelder („Weitere Angaben“), siehe EXTRAS


def F(
    key: str,
    label: str,
    options: str = "",
    unit: str = "",
    hint: str = "",
    extra: bool = False,
    row: str = "",
) -> Field:
    opts = tuple(o.strip() for o in options.split("|") if o.strip())
    return Field(key, label, opts, unit, hint, extra, row)


def default_label_layout(t: Type) -> dict[str, object]:
    """Standard-Etikett, dreizeilig: Typ + Spezifikation · Maße · Code (QR links).

    Typen ohne eigene `label_lines` leiten es aus der Namensvorlage ab: die ersten ein bis zwei
    Teile (Art, Gewinde) oben, der Rest als Maße. Leere Felder lassen ihre Zeile entfallen."""
    if t.label_lines:
        first, second = t.label_lines
    else:
        tpl = [alts[0] if not isinstance(alts, str) else alts for alts in t.parts]
        cut = 2 if len(tpl) >= 3 else 1
        first, second = " ".join(tpl[:cut]), " ".join(tpl[cut:])
    lines = [{"t": first, "w": 2, "a": "center"}]
    if second:
        lines.append({"t": second, "w": 2, "a": "center"})
    lines.append({"t": "{code}", "w": 1, "a": "center"})
    return {"qr": "left", "lines": lines}
