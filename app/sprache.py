"""Sprache von NIT-CAD: Deutsch oder Englisch.

Texte stehen im Code immer in beiden Sprachen nebeneinander, zuerst Deutsch, dann Englisch:
    self.setWindowTitle(t("Einstellungen", "Settings"))
    self._status(t(f"Gespeichert: {pfad}", f"Saved: {pfad}"))
So kann keine Übersetzung fehlen (tests/test_sprache.py sucht trotzdem nach vergessenen Texten).

Lange Texte liegen in eigenen Dateien; die englische Fassung heißt gleich und liegt im Unterordner en/
(anleitung, beispiele, dialogpartner, docs/anleitung). Den richtigen Pfad liefert datei().

Welche Sprache gilt, steht beim Start fest:
  1. Umgebungsvariable NITCAD_LANG ("de" oder "en") – für Tests und die Skripte, die in FreeCAD laufen
  2. Einstellung "language" in config.json: "de", "en" oder "auto" (Vorgabe)
  3. "auto": Deutsch auf einem deutschsprachigen Betriebssystem, sonst Englisch
Nach dem Umstellen unter ⚙ Optionen startet NIT-CAD neu.
"""
from __future__ import annotations

import os
from pathlib import Path

SPRACHEN = ("de", "en")
_aktiv: str | None = None          # wird beim ersten Text bestimmt


def system_sprache() -> str:
    """Sprache der Betriebssystem-Oberfläche: "de" oder "en"."""
    try:
        from PySide6.QtCore import QLocale
        sprachen = QLocale.system().uiLanguages()
    except Exception:
        sprachen = []
    return "de" if sprachen and sprachen[0].lower().startswith("de") else "en"


def bestimme(einstellung: str) -> str:
    """Aus der Einstellung ("auto", "de", "en") die Sprache machen. NITCAD_LANG geht vor."""
    for wahl in (os.environ.get("NITCAD_LANG", ""), einstellung):
        if wahl in SPRACHEN:
            return wahl
    return system_sprache()


def kuerzel() -> str:
    """"de" oder "en"."""
    global _aktiv
    if _aktiv is None:
        _aktiv = bestimme("auto")           # gilt schon für Meldungen beim Lesen der Einstellungen
        if os.environ.get("NITCAD_LANG", "") not in SPRACHEN:
            from config import load_config  # erst hier: config benutzt selbst t()
            _aktiv = bestimme(str(load_config().get("language", "auto")))
    return _aktiv


def englisch() -> bool:
    return kuerzel() == "en"


def t(deutsch: str, englischer_text: str) -> str:
    """Der Text in der eingestellten Sprache."""
    return englischer_text if kuerzel() == "en" else deutsch


def datei(ordner: Path, name: str) -> Path:
    """Datei in der eingestellten Sprache: ordner/en/name, sonst (oder wenn es sie nicht gibt) ordner/name."""
    if englisch() and (ordner / "en" / name).is_file():
        return ordner / "en" / name
    return ordner / name


# ------------------------------------------------------------------ Zahlen und Zeiten

def zahlenformat():
    """Zahlenfelder von Qt (Kraft, Regler, Laser) in der Sprache von NIT-CAD: 2,5 oder 2.5. Vor dem ersten Fenster."""
    from PySide6.QtCore import QLocale
    QLocale.setDefault(QLocale(QLocale.Language.English, QLocale.Country.UnitedKingdom) if englisch()
                       else QLocale(QLocale.Language.German, QLocale.Country.Germany))


def dezimal(text: str) -> str:
    """Zahl als Text mit dem Dezimalzeichen der Sprache: "2.5" → "2,5" (Deutsch)."""
    return text if englisch() else text.replace(".", ",")


def tausender(zahl: float) -> str:
    """Ganze Zahl mit Tausendertrennung: 12.345 (Deutsch) oder 12,345 (Englisch)."""
    s = f"{zahl:,.0f}"
    return s if englisch() else s.replace(",", ".")


DATUM = {"de": "%d.%m.%Y", "en": "%Y-%m-%d"}                       # auf Englisch eindeutig (kein Tag/Monat-Rätsel)
DATUM_ZEIT = {"de": "%d.%m.%Y, %H:%M Uhr", "en": "%Y-%m-%d, %H:%M"}
KURZ_ZEIT = {"de": "%d.%m. %H:%M", "en": "%m-%d %H:%M"}


# ------------------------------------------------------------------ Herkunft des Codes

# In den Dateien des Verlaufs steht die Herkunft immer auf Deutsch; übersetzt wird erst beim Anzeigen.
_HERKUNFT = {"Beispiel": "Example", "Verlauf": "History", "Datei": "File", "Einfügen": "Paste",
             "Sitzung": "Session", "Parameter": "Parameters"}


def herkunft(quelle: str) -> str:
    """Anzeige für „Chat“, „Editor“, „Beispiel“, „Verlauf v3“ …"""
    if not englisch():
        return quelle
    wort, leer, rest = quelle.partition(" ")
    return _HERKUNFT.get(wort, wort) + leer + rest
