# ruff: noqa: E501
"""Katalog-Daten 2.0: weitere Werkstatt-Typen."""

from app.catalog.data_base import THREAD
from app.catalog.model import F, Type

# Seit 2.0: weitere Werkstatt-Typen. Sie stehen hinter den bisherigen, damit `guess` bei
# Gleichstand weiterhin die bisherigen Typen bevorzugt.
# fmt: off
TYPES_2_0: tuple[Type, ...] = (
    # Befestigung
    Type(
        "niete", "Dübel, Nieten & Stifte", "Niete / Einnietmutter", "CNS",
        (
            F("kind", "Art", "Blindniete|Popniete|Hohlniete|Vollniete|Einnietmutter|Spreizniete"),
            F("dia", "Durchmesser / Gewinde", "2.4|3|3.2|4|4.8|5|6|M3|M4|M5|M6|M8", "mm"),
            F("length", "Länge", "6|8|10|12|14|16|20|25", "mm"),
            F("material", "Material", "Aluminium|Stahl|Edelstahl|Kupfer|Kunststoff"),
        ),
        (("{kind}",), ("{dia}x{length}", "{dia}")),
        extras="kleinteile",
    ),
    Type(
        "sicherungsring", "Dübel, Nieten & Stifte", "Sicherungsring / Splint / Stift", "CNS",
        (
            F("kind", "Art", "Sicherungsring Welle (DIN 471)|Sicherungsring Bohrung (DIN 472)|"
              "Sicherungsscheibe (DIN 6799)|Splint|Federstecker|Klappstecker|Zylinderstift|"
              "Spannstift|Kegelstift"),
            F("size", "Größe (Welle / Ø)", "2|3|4|5|6|8|10|12|15|20|25", "mm"),
            F("length", "Länge (Stifte)", "10|16|20|30|40|50", "mm"),
            F("material", "Material", "Federstahl|Edelstahl|Stahl verzinkt"),
        ),
        (("{kind}",), ("{size}x{length}", "{size}mm")),
        extras="kleinteile",
    ),
    Type(
        "schelle", "Schellen, Haken & Beschläge", "Schlauch- / Rohrschelle", "CNS",
        (
            F("kind", "Art", "Schlauchschelle|Ohrklemme|Federbandschelle|Rohrschelle|Kabelschelle|"
              "P-Clip|Gelenkbolzenschelle|Rohrhalter"),
            F("range", "Spannbereich / Ø", "6-12|8-16|10-16|12-22|16-27|20-32|25-40|32-50", "mm"),
            F("width", "Bandbreite", "6|9|12", "mm", extra=True),
            F("material", "Material", "Stahl verzinkt|Edelstahl W4|Kunststoff|Gummi"),
        ),
        (("{kind}",), ("{range}mm",)),
        extras="kleinteile",
    ),
    Type(
        "haken", "Schellen, Haken & Beschläge", "Haken / Öse / Karabiner", "CNS",
        (
            F("kind", "Art", "Schraubhaken|Ringschraube|Augenschraube|Ringmutter|S-Haken|Wandhaken|"
              "Karabiner|Schäkel|Seilklemme|Spannschloss"),
            F("size", "Größe / Gewinde", "M4|M5|M6|M8|M10|30|40|50|60|80", hint="Gewinde oder Länge in mm"),
            F("material", "Material", "Stahl verzinkt|Edelstahl|Messing"),
        ),
        (("{kind}",), ("{size}",)),
        extras="kleinteile",
    ),
    Type(
        "beschlag", "Schellen, Haken & Beschläge", "Scharnier / Beschlag / Winkel", "CNS",
        (
            F("kind", "Art", "Scharnier|Klavierband|Topfband|Winkel|Flachverbinder|Lochband|"
              "Möbelverbinder|Schubladenauszug|Griff|Riegel|Magnetschnäpper"),
            F("size", "Größe", "20|25|30|40|50|60|80|100|150", "mm"),
            F("material", "Material", "Stahl verzinkt|Edelstahl|Messing|Aluminium|Kunststoff"),
        ),
        (("{kind}",), ("{size}mm",)),
        extras="kleinteile",
    ),
    # Mechanik & Antrieb
    Type(
        "dichtung", "Federn, Dichtungen & Pneumatik", "O-Ring / Dichtung", "CNS",
        (
            F("kind", "Art", "O-Ring|Flachdichtung|Dichtring Kupfer|Dichtring Aluminium|"
              "Wellendichtring|Gummitülle|Quad-Ring|O-Ring-Sortiment"),
            F("id", "Innen-Ø", "3|4|5|6|8|10|12|15|20|25|30", "mm", row="ring"),
            F("cs", "Schnurstärke / Dicke", "1|1.5|1.9|2|2.5|3|3.5|4", "mm", row="ring"),
            F("material", "Material", "NBR|FKM (Viton)|EPDM|Silikon|PTFE|Kupfer|Fiber"),
        ),
        (("{kind}",), ("{id}x{cs}", "Ø{id}"), ("{material}",)),
        label_lines=("{kind} {id}x{cs}", "{material}"),
        extras="mechanik",
    ),
    Type(
        "feder", "Federn, Dichtungen & Pneumatik", "Feder", "CNS",
        (
            F("kind", "Art", "Druckfeder|Zugfeder|Schenkelfeder|Tellerfeder|Gasdruckfeder|Federsortiment"),
            F("od", "Außen-Ø", "3|4|5|6|8|10|12|15|20", "mm", row="dim"),
            F("length", "Länge", "5|10|15|20|25|30|40|50", "mm", row="dim"),
            F("wire", "Drahtstärke", "0.3|0.5|0.6|0.8|1|1.2|1.5|2", "mm", extra=True),
            F("force", "Kraft (Gasfeder)", "50|100|150|200|300|500", "N", extra=True),
        ),
        (("{kind}",), ("Ø{od}",), ("L{length}",)),
        extras="mechanik",
    ),
    Type(
        "zahnriemen", "Antrieb & Bewegung", "Zahnriemen", "CNS",
        (
            F("profile", "Profil", "GT2|GT3|HTD 3M|HTD 5M|T2.5|T5|XL"),
            F("width", "Breite", "6|9|10|12|15|20", "mm"),
            F("kind", "Ausführung", "Meterware (offen)|Geschlossen|Mit Stahlcord|Mit Glasfaser"),
            F("length", "Länge (geschlossen)", "110|158|200|280|400|610|852", "mm"),
        ),
        (("Zahnriemen {profile}",), ("{width}mm",), ("L{length}",)),
        extras="mechanik",
    ),
    Type(
        "riemenscheibe", "Antrieb & Bewegung", "Riemenscheibe / Umlenkrolle", "CNS",
        (
            F("kind", "Art", "Zahnriemenscheibe|Umlenkrolle gezahnt|Umlenkrolle glatt|Spannrolle|Keilriemenscheibe"),
            F("profile", "Profil", "GT2|GT3|HTD 3M|HTD 5M|T5"),
            F("teeth", "Zähne", "16|20|30|36|40|60", row="dim"),
            F("bore", "Bohrung", "3|5|6|6.35|8|10", "mm", row="dim"),
            F("width", "Für Riemenbreite", "6|9|10|15", "mm", extra=True),
        ),
        (("{kind}",), ("{profile}",), ("{teeth}Z",), ("B{bore}",)),
        extras="mechanik",
    ),
    Type(
        "zahnrad", "Antrieb & Bewegung", "Zahnrad / Zahnstange / Getriebe", "CNS",
        (
            F("kind", "Art", "Stirnrad|Kegelrad|Schnecke|Schneckenrad|Zahnstange|Planetengetriebe|Getriebemotor-Zahnrad"),
            F("module", "Modul", "0.5|0.8|1|1.5|2|2.5"),
            F("teeth", "Zähne", "10|12|15|20|25|30|40|50|60", row="dim"),
            F("bore", "Bohrung", "3|4|5|6|8|10|12", "mm", row="dim"),
            F("material", "Material", "Stahl|Messing|POM|Nylon|Kunststoff"),
        ),
        (("{kind}",), ("M{module}",), ("{teeth}Z",)),
        extras="mechanik",
    ),
    Type(
        "linear", "Lager & Führung", "Linearführung / Welle", "CNS",
        (
            F("kind", "Art", "Linearwelle|Linearschiene|Führungswagen|Linearkugellager|Wellenhalter|"
              "Wellenbock|V-Slot-Rolle|Linearmodul"),
            F("size", "Ø / Baugröße", "6|8|10|12|16|20|MGN7|MGN9|MGN12|MGN15|LM8UU|SK8|SHF8"),
            F("length", "Länge", "100|200|300|400|500|600|1000", "mm"),
        ),
        (("{kind}",), ("{size}x{length}", "{size}")),
        extras="mechanik",
    ),
    Type(
        "gleitlager", "Lager & Führung", "Gleitlager / Buchse / Distanzhülse", "CNS",
        (
            F("kind", "Art", "Gleitlager Sinterbronze|Gleitlager Kunststoff (igus)|Flanschbuchse|"
              "Messingbuchse|Distanzhülse|Distanzrolle|Anlaufscheibe"),
            F("id", "Innen-Ø", "3|4|5|6|8|10|12|16", "mm", row="dim"),
            F("od", "Außen-Ø", "5|6|8|10|12|14|16|20", "mm", row="dim"),
            F("length", "Länge", "3|4|5|6|8|10|12|16|20", "mm", row="dim"),
        ),
        (("{kind}",), ("{id}x{od}x{length}", "{id}x{od}", "Ø{id}")),
        extras="mechanik",
    ),
    Type(
        "spindel", "Lager & Führung", "Gewindespindel / Trapezmutter", "CNS",
        (
            F("kind", "Art", "Trapezgewindespindel|Trapezmutter|Anti-Backlash-Mutter|"
              "Kugelumlaufspindel|Kugelumlaufmutter|Spindel mit Schrittmotor"),
            F("size", "Gewinde", "Tr8x2|Tr8x4|Tr8x8|Tr10x2|Tr12x3|Tr16x4|SFU1204|SFU1605|SFU1610"),
            F("length", "Länge", "100|200|300|400|500|600|1000", "mm"),
            F("material", "Material", "Edelstahl|Stahl|Messing|POM|Bronze"),
        ),
        (("{kind}",), ("{size}",), ("{length}mm",)),
        extras="mechanik",
    ),
    Type(
        "rolle", "Lager & Führung", "Rolle / Rad / Gleiter", "CNS",
        (
            F("kind", "Art", "Lenkrolle|Lenkrolle mit Bremse|Bockrolle|Kugelrolle|Möbelrolle|Rad|"
              "Laufrolle|Schwerlastrolle|Möbelgleiter"),
            F("dia", "Rad-Ø", "25|30|40|50|75|100|125|160", "mm"),
            F("mount", "Befestigung", "Anschraubplatte|Gewindezapfen|Steckzapfen|Achse|Kleben"),
            F("load", "Tragkraft", "20|30|50|75|100|150|250", "kg"),
        ),
        (("{kind}",), ("Ø{dia}",)),
        extras="mechanik",
    ),
    Type(
        "motor", "Antrieb & Bewegung", "Motor / Servo (Schritt, DC, BLDC)", "CMP",
        (
            F("kind", "Art", "Schrittmotor|Schrittmotor NEMA17|Schrittmotor NEMA14|Schrittmotor NEMA23|"
              "Schrittmotor 28BYJ-48|Gleichstrommotor|Getriebemotor|Servo SG90|Servo MG996R|"
              "Brushless|Vibrationsmotor"),
            F("voltage", "Spannung", "3.3|5|6|12|24|48", "V"),
            F("current", "Strom", "0.5|1|1.5|2|2.5|3", "A", extra=True),
            F("model", "Modell / Typ", hint="z. B. 17HS4401, LDO-42STH40"),
        ),
        (("{kind}",), ("{model}",), ("{voltage}V",)),
        cmp=True,
        extras="basis",
    ),
    Type(
        "luefter", "Antrieb & Bewegung", "Lüfter", "CMP",
        (
            F("size", "Baugröße", "2510|3010|4010|4020|5015|6015|6025|8025|9225|12025|14025"),
            F("voltage", "Spannung", "5|12|24", "V"),
            F("kind", "Bauart", "Axial|Radial (Blower)|Querstrom"),
            F("plug", "Anschluss", "2-Pin|3-Pin|4-Pin PWM|JST-XH|USB", extra=True),
            F("bearing", "Lager", "Gleitlager|Kugellager|Hydraulik", extra=True),
        ),
        (("Lüfter",), ("{size}",), ("{voltage}V",), ("{kind}",)),
        cmp=True,
        extras="basis",
    ),
    # Elektronik
    Type(
        "relais", "Bauteile", "Relais", "CMP",
        (
            F("kind", "Art", "Printrelais|Hutschienenrelais|Kfz-Relais|Reed-Relais|Solid-State-Relais|Zeitrelais|Stromstoßschalter"),
            F("voltage", "Spulenspannung", "3|5|12|24|230", "V"),
            F("contacts", "Kontakte", "1 Schließer|1 Wechsler|2 Wechsler|4 Wechsler"),
            F("current", "Schaltstrom", "1|2|5|10|16|30|40", "A"),
            F("model", "Modell", hint="z. B. SRD-05VDC-SL-C", extra=True),
        ),
        (("{kind}",), ("{voltage}V",), ("{contacts}",)),
        cmp=True,
        extras="elektronik",
    ),
    Type(
        "quarz", "Bauteile", "Quarz / Oszillator", "CMP",
        (
            F("kind", "Art", "Quarz|Quarzoszillator|Keramikresonator|Uhrenquarz|MEMS-Oszillator"),
            F("frequency", "Frequenz", "32.768 kHz|4 MHz|8 MHz|12 MHz|16 MHz|20 MHz|25 MHz|27 MHz"),
            F("package", "Bauform", "HC-49|HC-49S|SMD 3225|SMD 5032|DIP-4|SOP-4"),
        ),
        (("{kind}",), ("{frequency}",), ("{package}",)),
        cmp=True,
        extras="elektronik",
    ),
    Type(
        "kuehlkoerper", "Prototyping & Gehäuse", "Kühlkörper / Wärmeleitmaterial", "CMP",
        (
            F("kind", "Art", "Kühlkörper|Kühlkörper TO-220|Kühlkörper Raspberry Pi|Wärmeleitpad|"
              "Wärmeleitpaste|Wärmeleitkleber|Isolierscheibe|Heatpipe"),
            F("size", "Größe", "9x9|14x14|20x20|40x40|60x60|100x100", "mm"),
            F("thickness", "Dicke / Höhe", "0.5|1|1.5|2|3|5|10|20", "mm"),
            F("conductivity", "Wärmeleitfähigkeit", "1.5|3|6|8|12", "W/mK", extra=True),
        ),
        (("{kind}",), ("{size}",), ("{thickness}mm",)),
        extras="drucker",
    ),
    # Netzwerk & IT
    Type(
        "speicher", "Computer & Speicher", "Speicherkarte / USB-Stick / SSD", "CMP",
        (
            F("kind", "Art", "microSD|SD-Karte|USB-Stick|SSD SATA|SSD NVMe|HDD 2.5|HDD 3.5|eMMC-Modul"),
            F("capacity", "Kapazität", "4|8|16|32|64|128|256|512|1000|2000|4000", "GB"),
            F("speed", "Klasse / Standard", "Class 10|U1|U3|A1|A2|USB 2.0|USB 3.0|SATA III|PCIe 3.0|PCIe 4.0"),
        ),
        (("{kind}",), ("{capacity}GB",), ("{speed}",)),
        extras="netzwerk",
    ),
    Type(
        "adapter", "Computer & Speicher", "Adapter / Hub / Kartenleser", "CMP",
        (
            F("kind", "Art", "USB-C auf USB-A|USB-Hub|USB-C-Dock|HDMI auf DVI|DisplayPort auf HDMI|"
              "USB-C auf HDMI|Kartenleser|SATA auf USB|USB-Seriell (UART)|Klinke 3.5 auf 6.3|"
              "Reiseadapter|Gender Changer"),
            F("ports", "Anschlüsse", "1|2|3|4|7", hint="Anzahl Ports (Hub)"),
            F("model", "Modell", hint="z. B. CH340, CP2102"),
        ),
        (("{kind}",), ("{ports}-fach",), ("{model}",)),
        extras="netzwerk",
    ),
    Type(
        "pc", "Computer & Speicher", "PC-Komponente / Peripherie", "CMP",
        (
            F("kind", "Art", "Arbeitsspeicher (RAM)|Prozessor|Grafikkarte|PC-Netzteil|Mainboard|"
              "Gehäuselüfter|Tastatur|Maus|Webcam|Monitor|Mini-PC"),
            F("model", "Modell", hint="z. B. DDR4 16GB 3200"),
            F("iface", "Anschluss / Sockel", "USB|DDR4|DDR5|SO-DIMM|AM4|AM5|LGA1700|PCIe|SATA"),
        ),
        (("{kind}",), ("{model}",)),
        extras="netzwerk",
    ),
    # Elektrik & Strom
    Type(
        "akkuzelle", "Akkus & Netzteile", "Akkuzelle (18650, LiPo …)", "ART",
        (
            F("form", "Bauform", "18650|21700|14500|26650|AA|AAA|Pouch (LiPo)|9V|C|D"),
            F("chem", "Chemie", "Li-Ion|LiFePO4|LiPo|NiMH|NiCd"),
            F("cap", "Kapazität", "500|800|1000|2000|2500|3000|3500|5000", "mAh"),
            F("volt", "Nennspannung", "1.2|3.2|3.6|3.7|7.4|11.1", "V"),
            F("prot", "Schutzschaltung", "Geschützt|Ungeschützt|Mit Lötfahne|Flat Top|Button Top", extra=True),
        ),
        (("{form}",), ("{chem}",), ("{cap}mAh",)),
        extras="basis",
    ),
    Type(
        "werkzeugakku", "Akkus & Netzteile", "Werkzeug-Akku", "ART",
        (
            F("brand", "System / Marke", "Makita LXT|Bosch Professional|Bosch Grün|Parkside X20V|"
              "Ryobi ONE+|DeWalt|Einhell Power X-Change|Metabo CAS|Milwaukee"),
            F("volt", "Spannung", "10.8|12|18|20|36|40", "V"),
            F("cap", "Kapazität", "1.5|2|2.5|3|4|5|6|8|12", "Ah"),
        ),
        (("Akku",), ("{brand}",), ("{volt}V",), ("{cap}Ah",)),
        single=True,
        extras="basis",
    ),
    Type(
        "ladegeraet", "Akkus & Netzteile", "Ladegerät", "ART",
        (
            F("kind", "Art", "Akku-Ladegerät (Rundzellen)|Werkzeug-Ladegerät|Modellbau-Lader|"
              "USB-Ladegerät|USB-C PD Ladegerät|Kfz-Ladegerät|Solar-Laderegler|Blei-Ladegerät"),
            F("chem", "Für Chemie", "Li-Ion|LiFePO4|LiPo|NiMH|Blei|Universal"),
            F("power", "Leistung", "10|18|20|30|45|65|100|140", "W"),
            F("slots", "Schächte / Ports", "1|2|4|8", extra=True),
        ),
        (("{kind}",), ("{chem}",), ("{power}W",)),
        extras="basis",
    ),
    Type(
        "steckdosenleiste", "Verbinden & Installation", "Steckdosenleiste / Verlängerung", "ART",
        (
            F("kind", "Art", "Steckdosenleiste|Steckdosenleiste schaltbar|Kabeltrommel|Verlängerung|"
              "Mehrfachstecker|Zwischenstecker|Zeitschaltuhr|Smarte Steckdose"),
            F("sockets", "Steckdosen", "1|2|3|4|5|6|8", row="dim"),
            F("length", "Kabellänge", "1.5|2|3|5|10|25|50", "m", row="dim"),
            F("plug", "Stecker", "Schuko|CEE 16A blau|CEE 16A rot|Euro|Kaltgerät", extra=True),
        ),
        (("{kind}",), ("{sockets}-fach",), ("{length}m",)),
        extras="elektrik",
    ),
    Type(
        "installation", "Verbinden & Installation", "Elektroinstallation (Dose, Schalter, LS)", "CNS",
        (
            F("kind", "Art", "Unterputzdose|Abzweigdose|Aufputzdose|Schalter UP|Steckdose UP|"
              "Leitungsschutzschalter|FI-Schutzschalter|Hutschienenklemme|Mantelleitung NYM|Leerrohr"),
            F("size", "Größe / Typ", "B6|B10|B16|C16|3x1.5|3x2.5|5x2.5|M16|M20|M25|Ø60"),
            F("poles", "Pole", "1|2|3|4", extra=True),
        ),
        (("{kind}",), ("{size}",)),
        extras="elektrik",
    ),
    # Werkzeug & Messen
    Type(
        "gewindebohrer", "Bohren, Fräsen & Sägen", "Gewindebohrer / Schneideisen", "TOL",
        (
            F("kind", "Art", "Gewindebohrer|Maschinengewindebohrer|Handgewindebohrer-Satz|Schneideisen|"
              "Gewindeformer|Gewindereparatur-Satz|Windeisen"),
            F("thread", "Gewinde", THREAD + "|G1/8|G1/4|1/4-20|UNC 6-32"),
            F("material", "Material", "HSS|HSS-E (Co)|HSS-TiN|Hartmetall"),
        ),
        (("{kind}",), ("{thread}",)),
        extras="basis",
    ),
    Type(
        "fraeser", "Bohren, Fräsen & Sägen", "Fräser / Gravierstichel", "TOL",
        (
            F("kind", "Art", "Schaftfräser|Nutfräser|Abrundfräser|Fasefräser|Bündigfräser|"
              "Kugelfräser|V-Nut-Fräser|Gravierstichel|Planfräser|Fräser-Satz"),
            F("dia", "Durchmesser", "1|1.5|2|3|3.175|4|6|8|10|12", "mm", row="dim"),
            F("shank", "Schaft", "3.175|4|6|6.35|8|12", "mm", row="dim"),
            F("flutes", "Schneiden", "1|2|3|4", extra=True),
            F("material", "Material", "Hartmetall|HSS|HM beschichtet|Diamant", extra=True),
        ),
        (("{kind}",), ("Ø{dia}",), ("S{shank}",)),
        extras="basis",
    ),
    Type(
        "saegeblatt", "Bohren, Fräsen & Sägen", "Sägeblatt / Lochsäge", "TOL",
        (
            F("kind", "Art", "Kreissägeblatt|Stichsägeblatt|Säbelsägeblatt|Multitool-Sägeblatt|"
              "Bandsägeblatt|Metallsägeblatt|Japansägeblatt|Lochsäge"),
            F("for", "Für", "Holz|Metall|Kunststoff|Laminat|Alu|Universal|Stein"),
            F("size", "Ø / Länge", "20|32|50|75|100|160|190|210|254", "mm"),
            F("teeth", "Zähne", "24|40|48|60|80", extra=True),
            F("bore", "Aufnahme", "T-Schaft|U-Schaft|Starlock|OIS|16|20|30", extra=True),
        ),
        (("{kind}",), ("{for}",), ("{size}mm",)),
        extras="basis",
    ),
    Type(
        "bit", "Bohren, Fräsen & Sägen", "Bit / Stecknuss", "TOL",
        (
            F("kind", "Art", "Bit|Kraftbit|Stecknuss|Bithalter|Bit-Verlängerung|Steckschlüssel-Adapter"),
            F("profile", "Profil", "PH|PZ|TX|HEX|SL|SW|Vierkant", row="p"),
            F("size", "Größe", "1|2|3|2.5|4|5|6|8|10|13|15|20|25|30|40", row="p"),
            F("length", "Länge", "25|50|75|90|150", "mm"),
            F("drive", "Aufnahme", "1/4 Zoll|3/8 Zoll|1/2 Zoll", extra=True),
        ),
        (("{kind}",), ("{profile}{size}", "{size}"), ("L{length}",)),
        extras="basis",
    ),
    Type(
        "trennscheibe", "Schleifen & Trennen", "Trenn- / Schleifscheibe", "TOL",
        (
            F("kind", "Art", "Trennscheibe|Schruppscheibe|Fächerschleifscheibe|Fiberscheibe|"
              "Diamanttrennscheibe|Klett-Schleifscheibe|Polierscheibe|Drahtbürste|Schleifhülse"),
            F("dia", "Durchmesser", "32|50|76|115|125|150|180|230", "mm"),
            F("for", "Für / Körnung", "Metall|Inox|Stein|Holz|K40|K60|K80|K120|K240"),
        ),
        (("{kind}",), ("Ø{dia}",), ("{for}",)),
        extras="basis",
    ),
    # Material & Chemie
    Type(
        "pinsel", "Farbe & Oberfläche", "Pinsel / Roller", "TOL",
        (
            F("kind", "Art", "Flachpinsel|Rundpinsel|Lackierpinsel|Heizkörperpinsel|Künstlerpinsel|"
              "Farbroller|Schaumstoffroller|Abstreifgitter|Spachtel"),
            F("width", "Breite", "10|20|25|35|50|70|100|180|250", "mm"),
            F("for", "Für", "Lack|Lasur|Dispersion|Öl|Kleber|Harz"),
        ),
        (("{kind}",), ("{width}mm",)),
        extras="basis",
    ),
    Type(
        "reiniger", "Löten, Schmieren & Reinigen", "Reiniger / Lösungsmittel", "CNS",
        (
            F("kind", "Art", "Isopropanol|Aceton|Spiritus|Bremsenreiniger|Waschbenzin|Verdünnung|"
              "Entfetter|Kontaktreiniger|Glasreiniger|Handreiniger|Silikonentferner|Druckluftspray"),
            F("conc", "Konzentration", "70|90|99|99.9", "%"),
            F("content", "Inhalt", "100|250|400|500|1000|5000", "ml"),
        ),
        (("{kind}",), ("{conc}%",), ("{content}ml",)),
        extras="verbrauch",
    ),
    Type(
        "spachtel", "Kleben & Dichten", "Silikon / Acryl / Spachtel", "ART",
        (
            F("kind", "Art", "Sanitärsilikon|Acryl-Fugenmasse|Montagekleber|Holzspachtel|Feinspachtel|"
              "Gips|Bauschaum|Fugenmörtel|Dichtband|Karosseriespachtel"),
            F("color", "Farbe", "Weiß|Transparent|Grau|Braun|Schwarz|Buche|Eiche"),
            F("content", "Inhalt", "100|250|300|310|500|750|1000", "ml/g"),
        ),
        (("{kind}",), ("{color}",), ("{content}ml",)),
        extras="verbrauch",
    ),
    Type(
        "schlauch", "Federn, Dichtungen & Pneumatik", "Schlauch (Wasser, Silikon, PTFE)", "CNS",
        (
            F("kind", "Art", "PVC-Schlauch|Silikonschlauch|PTFE-Schlauch|Gartenschlauch|"
              "Druckluftschlauch|Gewebeschlauch|Benzinschlauch|Vakuumschlauch"),
            F("id", "Innen-Ø", "1.9|2|3|4|5|6|8|10|12|13|19", "mm", row="dim"),
            F("od", "Außen-Ø", "4|5|6|8|10|12|16|20", "mm", row="dim"),
            F("length", "Länge", "0.5|1|2|5|10|25|50", "m"),
        ),
        (("{kind}",), ("{id}x{od}", "Ø{id}"), ("{length}m",)),
        extras="mechanik",
    ),
    # 3D-Druck & Laser
    Type(
        "druckbett", "Druckerteile", "Druckbett / Druckplatte", "CMP",
        (
            F("kind", "Art", "PEI glatt|PEI texturiert|PEI pulverbeschichtet|Glasplatte|G10 / Garolite|"
              "Federstahlblech|Magnetfolie|Heizbett|BuildTak|Kaltplatte"),
            F("size", "Größe", "180x180|220x220|235x235|256x256|300x300|310x310|350x350", "mm"),
        ),
        (("{kind}",), ("{size}",)),
        extras="drucker",
    ),
    Type(
        "heizung", "Druckerteile", "Heizpatrone / Thermistor", "CMP",
        (
            F("kind", "Art", "Heizpatrone|Thermistor NTC 100k|Thermistor 104GT|PT100|PT1000|"
              "Thermoelement Typ K|Heizmatte Silikon|Thermosicherung|Keramikheizer"),
            F("volt", "Spannung", "12|24|230", "V", row="el"),
            F("watt", "Leistung", "30|40|50|60|80|100|200", "W", row="el"),
            F("size", "Maße", "6x15|6x20|6x30|3x15", "mm"),
        ),
        (("{kind}",), ("{volt}V",), ("{watt}W",)),
        extras="drucker",
    ),
    Type(
        "laserplatte", "Laser", "Laser-Platte / Zuschnitt", "RAW",
        (
            F("kind", "Material", "Pappel-Sperrholz|Birke-Sperrholz|MDF|HDF|Acryl klar|Acryl farbig|"
              "Acryl gespiegelt|Leder|Kork|Filz|Karton|Graupappe|Moosgummi|Furnier"),
            F("thickness", "Stärke", "1|1.5|2|3|4|5|6|8|10", "mm"),
            F("size", "Format", "200x300|300x300|300x400|400x400|400x600|600x400|A4|A3"),
            F("color", "Farbe", "Natur|Schwarz|Weiß|Rot|Blau|Grün|Gold|Silber|Transparent"),
        ),
        (("{kind}",), ("{thickness}mm",), ("{size}",)),
        label_lines=("{kind} {thickness}mm", "{size} {color}"),
        extras="material",
    ),
    # Haus & Schutz
    Type(
        "handschuhe", "Schutzausrüstung", "Handschuhe", "PPE",
        (
            F("kind", "Art", "Nitril Einweg|Latex Einweg|Montagehandschuhe|Schnittschutz|"
              "Lederhandschuhe|Hitzeschutz|Chemikalienschutz|Schweißerhandschuhe"),
            F("size", "Größe", "S|M|L|XL|XXL|7|8|9|10|11"),
            F("pack", "Packung", "1 Paar|10|50|100", "Stk"),
        ),
        (("{kind}",), ("{size}",)),
        extras="basis",
    ),
    Type(
        "augenschutz", "Schutzausrüstung", "Schutzbrille / Laserschutz", "PPE",
        (
            F("kind", "Art", "Schutzbrille|Überbrille|Vollsichtbrille|Laserschutzbrille|Gesichtsschutz|"
              "Schweißschirm|Schweißerbrille"),
            F("protect", "Schutzbereich", "Klar|Getönt|190-540 nm OD6+|445 nm OD5+|1064 nm OD6+|"
              "10600 nm (CO2)|DIN 9-13"),
        ),
        (("{kind}",), ("{protect}",)),
        extras="basis",
    ),
    Type(
        "atemschutz", "Schutzausrüstung", "Atemschutz / Filter", "PPE",
        (
            F("kind", "Art", "FFP2-Maske|FFP3-Maske|Halbmaske|Vollmaske|Filter|Vorfilter"),
            F("class", "Klasse / Filter", "FFP2|FFP3|P2|P3|A1|A2|A2P3|ABEK1"),
            F("size", "Größe", "S|M|L", extra=True),
        ),
        (("{kind}",), ("{class}",)),
        extras="basis",
    ),
    Type(
        "gehoerschutz", "Schutzausrüstung", "Gehörschutz", "PPE",
        (
            F("kind", "Art", "Kapselgehörschutz|Ohrstöpsel|Bügelgehörschutz|Otoplastik|Gehörschutz mit Radio"),
            F("snr", "Dämmwert (SNR)", "20|25|28|30|33|37", "dB"),
        ),
        (("{kind}",), ("SNR {snr}",)),
        extras="basis",
    ),
    Type(
        "brandschutz", "Sicherheit & Erste Hilfe", "Feuerlöscher / Melder", "PPE",
        (
            F("kind", "Art", "Feuerlöscher|Löschspray|Löschdecke|Rauchmelder|CO-Melder|Hitzemelder|"
              "Wassermelder"),
            F("agent", "Löschmittel / Klasse", "Schaum AB|Pulver ABC|CO2|Wasser|Fettbrand F|Lithium"),
            F("size", "Inhalt", "0.4 l|1 kg|2 kg|6 kg|6 l|9 l|12 kg"),
            F("due", "Nächste Prüfung", hint="z. B. 2027-03", extra=True),
        ),
        (("{kind}",), ("{agent}",), ("{size}",)),
        single=True,
        extras="basis",
    ),
    Type(
        "erstehilfe", "Sicherheit & Erste Hilfe", "Erste Hilfe", "PPE",
        (
            F("kind", "Art", "Verbandkasten|Pflaster|Pflasterstrips|Mullbinde|Kompresse|Augenspülung|"
              "Brandgel|Kühlpack|Splitterpinzette|Rettungsdecke"),
            F("size", "Größe / Norm", "DIN 13157|DIN 13164|6 cm|8 cm|10 cm"),
            F("expiry", "Haltbar bis", hint="z. B. 2028-06", extra=True),
        ),
        (("{kind}",), ("{size}",)),
        extras="basis",
    ),
    Type(
        "leuchtmittel", "Haushalt, Licht & Sonstiges", "Leuchtmittel", "ART",
        (
            F("kind", "Art", "LED-Lampe|Filament-LED|LED-Röhre|Leuchtstoffröhre|Halogen|Smarte Lampe|"
              "LED-Spot|Glühlampe"),
            F("socket", "Sockel", "E27|E14|GU10|GU5.3|G9|G4|T8|R7s|B22"),
            F("watt", "Leistung", "2|4|5|7|9|12|15|18|24", "W"),
            F("tone", "Lichtfarbe", "Warmweiß 2700K|Warmweiß 3000K|Neutralweiß 4000K|Tageslicht 6500K|RGB"),
        ),
        (("{kind}",), ("{socket}",), ("{watt}W",)),
        extras="basis",
    ),
)
# fmt: on
