"""Vorlagen für Karten (zum Anpassen): Schlüssel -> (Name, Kartenart, Titel, Inhalt)."""

_ATX = (
    "3,3 V Orange|3,3 V Orange|GND Schwarz|5 V Rot|GND Schwarz|5 V Rot|GND Schwarz|"
    "PWR_OK Grau|5 VSB Violett|12 V Gelb|12 V Gelb|3,3 V Orange|3,3 V Orange|-12 V Blau|"
    "GND Schwarz|PS_ON Grün|GND Schwarz|GND Schwarz|GND Schwarz|frei (früher -5 V)|5 V Rot|"
    "5 V Rot|5 V Rot|GND Schwarz"
)

TEMPLATES: dict[str, tuple[str, str, str, str]] = {
    "esp32": (
        "ESP32 (WROOM-32) GPIOs",
        "pinout",
        "ESP32 GPIOs",
        "\n".join(
            (
                "0; Boot-Strapping; LOW beim Start = Flash-Modus",
                "1; TX0; USB-Seriell",
                "2; Strapping; oft Onboard-LED",
                "3; RX0; USB-Seriell",
                "4; GPIO; ADC2",
                "5; VSPI CS; Strapping",
                "6-11; Flash; nicht benutzen",
                "12; Strapping; muss beim Start LOW sein",
                "13; GPIO; ADC2",
                "14; GPIO; ADC2",
                "15; Strapping; ADC2",
                "16; GPIO; bei WROVER belegt (PSRAM)",
                "17; GPIO; bei WROVER belegt (PSRAM)",
                "18; VSPI SCK",
                "19; VSPI MISO",
                "21; I2C SDA",
                "22; I2C SCL",
                "23; VSPI MOSI",
                "25; DAC1; ADC2",
                "26; DAC2; ADC2",
                "27; GPIO; ADC2",
                "32; GPIO; ADC1",
                "33; GPIO; ADC1",
                "34; nur Eingang; ADC1, kein Pull-up",
                "35; nur Eingang; ADC1, kein Pull-up",
                "36; nur Eingang (VP); ADC1",
                "39; nur Eingang (VN); ADC1",
                "# ADC2 geht nicht, solange WLAN läuft",
            )
        ),
    ),
    "relais": (
        "Relaismodul (1 Kanal)",
        "pinout",
        "Relaismodul",
        "VCC; Versorgung; laut Aufdruck (5 V / 3,3 V)\nGND; Masse\n"
        "IN; Steuereingang; oft LOW-aktiv, prüfen\nCOM; Wechsler gemeinsam\n"
        "NO; Schließer; offen ohne Ansteuerung\nNC; Öffner; geschlossen ohne Ansteuerung",
    ),
    "netzteil": (
        "Einbau-Netzteil (Klemmen)",
        "pinout",
        "Klemmenbelegung Netzteil",
        "L; Netz Phase; 230 V\nN; Netz Neutral; 230 V\nPE; Schutzleiter\n"
        "-V; Ausgang Minus\n+V; Ausgang Plus; Spannung am Poti prüfen",
    ),
    "atx": (
        "ATX-Netzteil 24-polig",
        "pinout",
        "ATX 24-polig",
        "\n".join(f"{n}; {text}" for n, text in enumerate(_ATX.split("|"), 1)),
    ),
    "sicherungen": (
        "Sicherungen (leer)",
        "fuse",
        "Sicherungswerte",
        "F1; Wert und Charakteristik; Bauform; Stromkreis",
    ),
}
