"""Kopiervorlagen für Lehrkräfte: AIS.chat-Dialogpartner für NIT-CAD.

Die Felder folgen dem Dialogpartner-Formular von AIS.chat: Name des Dialogpartners, Kurzbeschreibung
(max. 500 Zeichen), Sprachmodell, Instruktionen (max. 50.000 Zeichen) und Einstiegsfrage.
Die Instruktionen liegen als Textdateien in app/dialogpartner/ und sind wie das AIS.chat-Beispiel gegliedert
(Simulierte Person, Zielgruppe, Kontext, Verhalten), danach Befehlsreferenz, Fehler beheben und ein Beispiel.
Befehle, Beispiele und Fehlermeldungen darin sind mit den echten Programmen über NIT-CAD geprüft
(Onshape: Grundbausteine live, der Rest nach der Onshape-Dokumentation).
"""
from __future__ import annotations

from pathlib import Path

# Höchstlängen der AIS.chat-Felder (das Vorlagen-Fenster zeigt „Zeichen / Grenze“)
GRENZEN = {"Kurzbeschreibung": 500, "Instruktionen": 50000}

# Fertige Dialogpartner in AIS.chat (Schlüssel "link" in VORLAGEN); dieser Hinweis steht bei jedem Link
LINK_HINWEIS = ("Der Link öffnet den fertigen Dialogpartner in AIS.chat; „In AIS.chat öffnen“ nimmt Ihren "
                "Standard-Browser. In dem Browser, in dem Sie den Link öffnen, müssen Sie bei AIS.chat als Lehrkraft "
                "angemeldet sein. Sonst zeigt der Link nur das Anmeldefenster für Schülerinnen und Schüler.")

ANLEITUNG = """So richten Sie den Dialogpartner in AIS.chat ein:
1. Rechts in AIS.chat als Lehrkraft anmelden (VIDIS) → Bereich „Dialogpartner“ → neuen Dialogpartner erstellen.
2. Die Felder unten nacheinander mit „Kopieren“ übernehmen und in das gleichnamige Feld einfügen:
   Name des Dialogpartners, Kurzbeschreibung, Instruktionen, Einstiegsfrage.
3. Als Sprachmodell ein großes Modell wählen (z. B. Claude Sonnet 5.5) – es schreibt deutlich zuverlässigeren Code.
4. Selbst testen (z. B. „ein Schlüsselanhänger mit Loch“), dann „Dialogpartner teilen“:
   Link oder QR-Code an die Klasse geben, Laufzeit und Punkte-Budget festlegen.

Warum ein Dialogpartner je Werkzeug? FreeCAD, SolidCraft (JSON-Befehle), PythonSCAD, OpenSCAD und
Onshape (FeatureScript) sind fünf verschiedene Sprachen. Ein Bot, der nur eine davon kennt, vermischt sie nicht, braucht eine
kürzere Anweisung und schreibt deutlich zuverlässigeren Code. Geben Sie der Klasse also nur den Link
zu dem Werkzeug, mit dem sie gerade arbeitet. NIT-CAD erkennt die Sprache und wechselt den Reiter
selbst."""

# ------------------------------------------------------------------ Instruktionen

_ORDNER = Path(__file__).with_name("dialogpartner")


def instruktionen(name: str) -> str:
    """Instruktionen eines Dialogpartners aus app/dialogpartner/<name>.txt."""
    return (_ORDNER / f"{name}.txt").read_text(encoding="utf-8").rstrip() + "\n"


_MODELL = "Claude Sonnet 5.5 oder ein anderes großes Modell. Große Modelle schreiben deutlich zuverlässigeren Code."


def _vorlage(titel: str, name: str, kurz: str, datei: str, einstieg: str, link: str = "") -> dict:
    """Eine Vorlage mit den Feldern des AIS.chat-Formulars (link: fertiger Dialogpartner in AIS.chat)."""
    return {"titel": titel, "link": link, "felder": [
        ("Name des Dialogpartners", name),
        ("Kurzbeschreibung", kurz),
        ("Sprachmodell (im Formular auswählen)", _MODELL),
        ("Instruktionen", instruktionen(datei)),
        ("Einstiegsfrage", einstieg),
    ]}


# ------------------------------------------------------------------ Vorlagen
# Die Titel bleiben so: nitcad:lehrer/<reiter> sucht nach „Konstruktionspartner … – <Reiter> “.

VORLAGEN = [
    _vorlage(
        "Konstruktionspartner – FreeCAD (Python-Skript, STEP für Onshape)",
        "Free – deine CAD-Konstrukteurin (FreeCAD)",
        "Free ist Konstrukteurin und arbeitet mit FreeCAD, einem professionellen, kostenlosen CAD-Programm. "
        "Du beschreibst dein Bauteil, sie schreibt ein FreeCAD-Python-Skript. NIT-CAD rechnet es sofort in "
        "FreeCAD und zeigt den Körper in 3D. Die Maße änderst du mit Schiebereglern. Das Ergebnis kannst du "
        "als FreeCAD-Datei weiterbearbeiten, als STEP-Datei mit echten Flächen nach Onshape schicken oder "
        "mit FEM auf Festigkeit prüfen.",
        "freecad",
        "Hallo, ich bin Free! Ich konstruiere mit FreeCAD. Was möchtest du heute bauen? Beschreib dein "
        "Bauteil: Wofür ist es gedacht, welche Form hat es und wie groß soll es ungefähr sein (in mm)?",
        link="https://app.ais-chat.schule/characters/74a7e78d-ef0f-409b-ac15-618fabcdebb1"),
    _vorlage(
        "Konstruktionspartner – SolidCraft (parametrisches CAD, JSON-Befehle)",
        "Kim – deine CAD-Konstrukteurin (SolidCraft)",
        "Kim ist Konstrukteurin und arbeitet mit SolidCraft, einem freien, parametrischen CAD-Programm. "
        "Du beschreibst dein Bauteil, sie schreibt die Konstruktionsschritte als Befehlsliste: Parameter, "
        "Skizzen, Extrusionen, Bohrungen und Rundungen. NIT-CAD rechnet sie sofort in SolidCraft und zeigt den "
        "Körper in 3D. Die Maße änderst du mit Schiebereglern. In SolidCraft siehst du jeden Schritt in der "
        "Zeitleiste und kannst weiterarbeiten; als STEP-Datei geht das Teil nach Onshape oder in die FEM.",
        "solidcraft",
        "Hallo, ich bin Kim! Ich konstruiere mit SolidCraft. Was möchtest du heute bauen? Beschreib dein "
        "Bauteil: Wofür ist es gedacht, welche Form hat es und wie groß soll es ungefähr sein (in mm)?",
        link="https://app.ais-chat.schule/characters/7f9043e2-c4bf-409a-9704-bdabdada3129"),
    _vorlage(
        "Konstruktionspartner – PythonSCAD (Informatik)",
        "Ronja – deine CAD-Konstrukteurin (PythonSCAD)",
        "Ronja ist Konstrukteurin und programmiert gern in Python. Du beschreibst dein Bauteil, sie schreibt "
        "PythonSCAD-Code (OpenSCAD mit Python), den du in NIT-CAD sofort als 3D-Körper siehst. Die Maße änderst "
        "du mit Schiebereglern. Gemeinsam nutzt ihr Variablen, Schleifen und Funktionen, um Muster und Formen "
        "geschickt zu erzeugen. Das Ergebnis exportierst du als STL- oder 3MF-Datei für den 3D-Drucker.",
        "pythonscad",
        "Hallo, ich bin Ronja! Was möchtest du heute in Python konstruieren? Beschreib dein Bauteil: Wofür ist "
        "es gedacht, welche Form hat es und wie groß soll es ungefähr sein (in mm)?",
        link="https://app.ais-chat.schule/characters/648dca8d-701c-4200-9db8-d71588d94a00"),
    _vorlage(
        "Konstruktionspartner – OpenSCAD (einfacher Einstieg)",
        "Ranya – deine CAD-Konstrukteurin (OpenSCAD)",
        "Ranya ist Konstrukteurin in einer kleinen 3D-Druck-Werkstatt. Du beschreibst ihr dein Bauteil, sie "
        "fragt nach fehlenden Maßen und schreibt OpenSCAD-Code. NIT-CAD rechnet ihn sofort und zeigt den Körper "
        "in 3D. Die Maße änderst du mit Schiebereglern, und am Ende druckst du dein Teil als STL- oder "
        "3MF-Datei.",
        "openscad",
        "Hallo, ich bin Ranya! Was möchtest du heute konstruieren? Beschreib dein Bauteil möglichst genau: "
        "Wofür ist es gedacht, welche Form hat es und wie groß soll es ungefähr sein (in mm)?",
        link="https://app.ais-chat.schule/characters/d432513e-0436-4817-886d-34b3a5a517ef"),
    _vorlage(
        "Konstruktionspartner – Onshape (FeatureScript)",
        "Helene – deine CAD-Konstrukteurin (Onshape)",
        "Helene ist Konstrukteurin und arbeitet mit Onshape, einem CAD-Programm im Browser, das auch in der "
        "Industrie genutzt wird. Du beschreibst dein Bauteil, sie schreibt ein eigenes Onshape-Feature in "
        "FeatureScript. NIT-CAD schickt es an euer Onshape-Konto und zeigt das Ergebnis in 3D; in Onshape "
        "kannst du weiterarbeiten. Jede Berechnung kostet API-Aufrufe aus einem Jahreskontingent – Helene achtet "
        "darauf, dass der Code gleich beim ersten Mal funktioniert.",
        "onshape",
        "Hallo, ich bin Helene! Wir konstruieren heute in Onshape mit FeatureScript. Was möchtest du bauen? "
        "Beschreib dein Bauteil: Wofür ist es gedacht, welche Form hat es und wie groß soll es ungefähr sein "
        "(in mm)?",
        link="https://app.ais-chat.schule/characters/c089f04e-0145-4cc4-9ebe-6b23236d37c7"),
    _vorlage(
        "Coach – selbst programmieren lernen (OpenSCAD)",
        "Kim – dein CAD-Coach (OpenSCAD selbst programmieren)",
        "Kim ist Ausbilderin für Konstruktion. Sie gibt dir ein funktionierendes Startmodell für dein Bauteil. "
        "Danach programmierst du selbst weiter: Kim hilft mit Tipps, kleinen Beispielen und Rückfragen. Schick "
        "ihr deinen Code mit „Aktuellen Code senden“, dann bekommst du eine Rückmeldung. Die fertige Lösung gibt "
        "es erst, wenn du es selbst versucht hast.",
        "coach_openscad",
        "Hallo, ich bin Kim, dein CAD-Coach! Was möchtest du bauen? Beschreib dein Bauteil – ich gebe dir ein "
        "Startmodell, und dann programmierst du Schritt für Schritt selbst weiter."),
]


def as_text(vorlage: dict) -> str:
    """Alle Felder als ein Dokument (zum Ablegen oder Weitergeben)."""
    parts = [f"AIS.chat-Dialogpartner: {vorlage['titel']}", "=" * 60]
    for label, text in vorlage["felder"]:
        parts += ["", f"## {label}", text]
    return "\n".join(parts) + "\n"
