# ruff: noqa: E501
"""Optionale Zusatzfelder je Profil („Weitere Angaben“) und ihr Anhängen an die Typen."""

from dataclasses import replace

from app.catalog.model import F, Field, Type

# --- Optionale Zusatzfelder (eingeklappt unter „Weitere Angaben“) ---------------------------
_BRAND = F("brand", "Hersteller / Marke", extra=True)
_SOURCE = F("source", "Bezugsquelle / Art.-Nr.", extra=True)
_MATERIAL = F(
    "material",
    "Material",
    "Stahl|Edelstahl A2|Edelstahl A4|Messing|Aluminium|Kunststoff|Holz",
    extra=True,
)
_COLOR = F("color", "Farbe", "Schwarz|Weiß|Rot|Blau|Grün|Gelb|Natur|Transparent", extra=True)
_STANDARD = F("standard", "Norm / Serie", extra=True)
_PACK = F("pack", "Packungsgröße", "10|50|100|200|500|1000", "Stk", extra=True)
_NODE = F("node", "Node (Nut-Typ / Einbauort)", hint="für welchen Node / welche Nut", extra=True)

# Profil -> Zusatzfelder. Die Profile der bisherigen Typen entsprechen ihren früheren Gruppen
# (Feld-Schlüssel am Teil bleiben so unverändert).
EXTRAS: dict[str, tuple[Field, ...]] = {
    "befestigung": (
        F(
            "standard",
            "Norm",
            "DIN 912|DIN 933|DIN 7991|DIN 7380|DIN 934|DIN 985|DIN 125|ISO 4762|ISO 10642",
            extra=True,
        ),
        F("strength", "Festigkeitsklasse", "4.6|5.8|8.8|10.9|12.9|A2-70|A4-80", extra=True),
        F(
            "coating",
            "Beschichtung",
            "Blank|Verzinkt|Schwarz oxidiert|Geomet|Vernickelt|Gelb chromatiert",
            extra=True,
        ),
        F("pitch", "Steigung", "Regelgewinde|Feingewinde", extra=True),
        F("threadlen", "Gewindelänge", "Vollgewinde|Teilgewinde", extra=True),
        _PACK,
        _NODE,
        _BRAND,
        _SOURCE,
    ),
    "verbrauch": (
        F("content", "Inhalt", "5|10|20|50|100|250|500", "ml/g", extra=True),
        F("cure", "Aushärtezeit", "5 min|30 min|24 h", extra=True),
        F("temp", "Temperaturbereich", "", "°C", extra=True),
        _COLOR,
        _BRAND,
        _SOURCE,
    ),
    "chemie": (
        F("content", "Inhalt", "5|10|20|50|100|250|500", "ml/g", extra=True),
        F("cure", "Aushärtezeit", "5 min|30 min|24 h", extra=True),
        F("temp", "Temperaturbereich", "", "°C", extra=True),
        _COLOR,
        _BRAND,
        _SOURCE,
        F("potlife", "Topfzeit / offene Zeit", "5 min|30 min|90 min", extra=True),
        F(
            "hazard",
            "Gefahrenhinweis",
            "Reizend (GHS07)|Ätzend (GHS05)|Entzündbar (GHS02)|Gesundheitsgefahr (GHS08)|"
            "Umweltgefahr (GHS09)|Kein Piktogramm",
            extra=True,
        ),
        F(
            "storage",
            "Lagerung",
            "Kühl|Frostfrei|Dunkel|Lösemittelschrank|Raumtemperatur",
            extra=True,
        ),
        F("sds", "Sicherheitsdatenblatt (Link)", extra=True),
    ),
    "mechanik": (
        _MATERIAL,
        F("load", "Belastbarkeit", "", "N", extra=True),
        _STANDARD,
        _BRAND,
        _SOURCE,
    ),
    "elektrik": (
        _COLOR,
        F("rated", "Nennstrom", "1|2|3|5|10|16", "A", extra=True),
        F("rvolt", "Nennspannung", "5|12|24|48|230", "V", extra=True),
        _BRAND,
        _SOURCE,
    ),
    "elektronik": (
        F(
            "package",
            "Bauform / Gehäuse",
            "THT|SMD 0603|SMD 0805|SMD 1206|SOT-23|SOIC-8|DIP-8|TO-220|TO-92",
            extra=True,
        ),
        F("tolerance", "Toleranz", "1%|5%|10%|20%", extra=True),
        F("rating", "Belastbarkeit", "", "W/V/A", extra=True),
        _BRAND,
        _SOURCE,
    ),
    "werkzeug": (F("size", "Größe", extra=True), _MATERIAL, _BRAND, _SOURCE),
    "drucker": (
        F(
            "compat",
            "Passend für",
            "Voron|Bambu Lab|Prusa|Creality|Ender|Laser|Allgemein",
            extra=True,
        ),
        _MATERIAL,
        _BRAND,
        _SOURCE,
    ),
    "material": (F("dims", "Maße", extra=True), _MATERIAL, _COLOR, _BRAND, _SOURCE),
    "netzwerk": (_COLOR, _BRAND, _SOURCE),
    "kleinteile": (_STANDARD, _PACK, _BRAND, _SOURCE),
    "basis": (_BRAND, _SOURCE),
}


def _with_extras(types: tuple[Type, ...]) -> tuple[Type, ...]:
    out = []
    for t in types:
        have = {f.key for f in t.fields}
        add = tuple(f for f in EXTRAS[t.extras] if f.key not in have)
        out.append(replace(t, fields=t.fields + add) if add else t)
    return tuple(out)
