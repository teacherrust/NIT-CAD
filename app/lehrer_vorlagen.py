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

import sprache
from sprache import t

# Die Felder heißen wie im AIS.chat-Formular; auf Englisch steht der deutsche Name in Klammern dabei
FELD_NAME = t("Name des Dialogpartners", "Name (Name des Dialogpartners)")
FELD_KURZ = t("Kurzbeschreibung", "Short description (Kurzbeschreibung)")
FELD_INSTRUKTIONEN = t("Instruktionen", "Instructions (Instruktionen)")
# Höchstlängen der AIS.chat-Felder (das Vorlagen-Fenster zeigt „Zeichen / Grenze“)
GRENZEN = {FELD_KURZ: 500, FELD_INSTRUKTIONEN: 50000}

# Fertige Dialogpartner in AIS.chat (Schlüssel "link" in VORLAGEN); dieser Hinweis steht bei jedem Link
LINK_HINWEIS = (t("Der Link öffnet den fertigen Dialogpartner in AIS.chat; „In AIS.chat öffnen“ nimmt Ihren "
                  "Standard-Browser. In dem Browser, in dem Sie den Link öffnen, müssen Sie bei AIS.chat als Lehrkraft "
                  "angemeldet sein. Sonst zeigt der Link nur das Anmeldefenster für Schülerinnen und Schüler.",
                  "The link opens the ready-made dialogue partner in AIS.chat; it was set up for German-speaking "
                  "classes and answers in German. “Open in AIS.chat” uses your default browser. You must be logged "
                  "in to AIS.chat as a teacher in the browser in which you open the link. Otherwise the link only "
                  "shows the login window for pupils."))

ANLEITUNG = t("""So richten Sie den Dialogpartner in AIS.chat ein:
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
selbst.""",
    """How to set up the dialogue partner in AIS.chat
(AIS.chat is a German service, so the German names of its buttons and fields are given in brackets):
1. Log in to AIS.chat as a teacher on the right-hand side (VIDIS) → area “Dialogpartner” → create a new one.
2. Take over the fields below one after the other with “Copy” and paste them into the matching field:
   name (Name des Dialogpartners), short description (Kurzbeschreibung), instructions (Instruktionen),
   opening question (Einstiegsfrage).
3. Choose a large language model (Sprachmodell), e.g. Claude Sonnet 5.5 – it writes much more reliable code.
4. Test it yourself (e.g. “a key ring with a hole”), then share it (Dialogpartner teilen):
   give the link or QR code to the class and set the duration and the points budget.
The same texts also work in any other AI chat that lets you set up your own assistant.

Why one dialogue partner per tool? FreeCAD, SolidCraft (JSON commands), PythonSCAD, OpenSCAD and
Onshape (FeatureScript) are five different languages. A bot that knows only one of them does not mix them up,
needs shorter instructions and writes much more reliable code. So only give the class the link to the tool
they are working with at the moment. NIT-CAD recognises the language and switches to the right tab by itself.""")

# ------------------------------------------------------------------ Instruktionen

_ORDNER = Path(__file__).with_name("dialogpartner")


def instruktionen(name: str) -> str:
    """Instruktionen eines Dialogpartners aus app/dialogpartner/<name>.txt (englisch: app/dialogpartner/en/)."""
    return sprache.datei(_ORDNER, f"{name}.txt").read_text(encoding="utf-8").rstrip() + "\n"


_MODELL = t("Claude Sonnet 5.5 oder ein anderes großes Modell. Große Modelle schreiben deutlich zuverlässigeren Code.",
            "Claude Sonnet 5.5 or another large model. Large models write much more reliable code.")


def _vorlage(titel: str, name: str, kurz: str, datei: str, einstieg: str, link: str = "") -> dict:
    """Eine Vorlage mit den Feldern des AIS.chat-Formulars (link: fertiger Dialogpartner in AIS.chat)."""
    return {"titel": titel, "link": link, "felder": [
        (FELD_NAME, name),
        (FELD_KURZ, kurz),
        (t("Sprachmodell (im Formular auswählen)", "Language model (Sprachmodell – choose it in the form)"), _MODELL),
        (FELD_INSTRUKTIONEN, instruktionen(datei)),
        (t("Einstiegsfrage", "Opening question (Einstiegsfrage)"), einstieg),
    ]}


# ------------------------------------------------------------------ Vorlagen
# Die Titel bleiben so: nitcad:lehrer/<reiter> sucht nach „Konstruktionspartner … – <Reiter> “
# (englisch „Design partner … – <Reiter> “).

VORLAGEN = [
    _vorlage(
        t("Konstruktionspartner – FreeCAD (Python-Skript, STEP für Onshape)",
          "Design partner – FreeCAD (Python script, STEP for Onshape)"),
        t("Free – deine CAD-Konstrukteurin (FreeCAD)", "Free – your CAD designer (FreeCAD)"),
        t("Free ist Konstrukteurin und arbeitet mit FreeCAD, einem professionellen, kostenlosen CAD-Programm. "
          "Du beschreibst dein Bauteil, sie schreibt ein FreeCAD-Python-Skript. NIT-CAD rechnet es sofort in "
          "FreeCAD und zeigt den Körper in 3D. Die Maße änderst du mit Schiebereglern. Das Ergebnis kannst du "
          "als FreeCAD-Datei weiterbearbeiten, als STEP-Datei mit echten Flächen nach Onshape schicken oder "
          "mit FEM auf Festigkeit prüfen.",
          "Free is a designer and works with FreeCAD, a professional, free CAD program. You describe your part, "
          "she writes a FreeCAD Python script. NIT-CAD builds it in FreeCAD straight away and shows the body in "
          "3D. You change the dimensions with sliders. You can carry on editing the result as a FreeCAD file, send "
          "it to Onshape as a STEP file with real faces, or check its strength with FEM."),
        "freecad",
        t("Hallo, ich bin Free! Ich konstruiere mit FreeCAD. Was möchtest du heute bauen? Beschreib dein "
          "Bauteil: Wofür ist es gedacht, welche Form hat es und wie groß soll es ungefähr sein (in mm)?",
          "Hello, I’m Free! I design with FreeCAD. What would you like to build today? Describe your part: what is "
          "it for, what shape is it, and roughly how big should it be (in mm)?"),
        link="https://app.ais-chat.schule/characters/74a7e78d-ef0f-409b-ac15-618fabcdebb1"),
    _vorlage(
        t("Konstruktionspartner – SolidCraft (parametrisches CAD, JSON-Befehle)",
          "Design partner – SolidCraft (parametric CAD, JSON commands)"),
        t("Kim – deine CAD-Konstrukteurin (SolidCraft)", "Kim – your CAD designer (SolidCraft)"),
        t("Kim ist Konstrukteurin und arbeitet mit SolidCraft, einem freien, parametrischen CAD-Programm. "
          "Du beschreibst dein Bauteil, sie schreibt die Konstruktionsschritte als Befehlsliste: Parameter, "
          "Skizzen, Extrusionen, Bohrungen und Rundungen. NIT-CAD rechnet sie sofort in SolidCraft und zeigt den "
          "Körper in 3D. Die Maße änderst du mit Schiebereglern. In SolidCraft siehst du jeden Schritt in der "
          "Zeitleiste und kannst weiterarbeiten; als STEP-Datei geht das Teil nach Onshape oder in die FEM.",
          "Kim is a designer and works with SolidCraft, a free, parametric CAD program. You describe your part, "
          "she writes the design steps as a list of commands: parameters, sketches, extrusions, holes and fillets. "
          "NIT-CAD builds them in SolidCraft straight away and shows the body in 3D. You change the dimensions "
          "with sliders. In SolidCraft you see every step in the timeline and can carry on working; as a STEP file "
          "the part goes to Onshape or into FEM."),
        "solidcraft",
        t("Hallo, ich bin Kim! Ich konstruiere mit SolidCraft. Was möchtest du heute bauen? Beschreib dein "
          "Bauteil: Wofür ist es gedacht, welche Form hat es und wie groß soll es ungefähr sein (in mm)?",
          "Hello, I’m Kim! I design with SolidCraft. What would you like to build today? Describe your part: what "
          "is it for, what shape is it, and roughly how big should it be (in mm)?"),
        link="https://app.ais-chat.schule/characters/7f9043e2-c4bf-409a-9704-bdabdada3129"),
    _vorlage(
        t("Konstruktionspartner – PythonSCAD (Informatik)", "Design partner – PythonSCAD (computer science)"),
        t("Ronja – deine CAD-Konstrukteurin (PythonSCAD)", "Ronja – your CAD designer (PythonSCAD)"),
        t("Ronja ist Konstrukteurin und programmiert gern in Python. Du beschreibst dein Bauteil, sie schreibt "
          "PythonSCAD-Code (OpenSCAD mit Python), den du in NIT-CAD sofort als 3D-Körper siehst. Die Maße änderst "
          "du mit Schiebereglern. Gemeinsam nutzt ihr Variablen, Schleifen und Funktionen, um Muster und Formen "
          "geschickt zu erzeugen. Das Ergebnis exportierst du als STL- oder 3MF-Datei für den 3D-Drucker.",
          "Ronja is a designer and likes programming in Python. You describe your part, she writes PythonSCAD code "
          "(OpenSCAD with Python), which you see as a 3D body in NIT-CAD straight away. You change the dimensions "
          "with sliders. Together you use variables, loops and functions to create patterns and shapes cleverly. "
          "You export the result as an STL or 3MF file for the 3D printer."),
        "pythonscad",
        t("Hallo, ich bin Ronja! Was möchtest du heute in Python konstruieren? Beschreib dein Bauteil: Wofür ist "
          "es gedacht, welche Form hat es und wie groß soll es ungefähr sein (in mm)?",
          "Hello, I’m Ronja! What would you like to design in Python today? Describe your part: what is it for, "
          "what shape is it, and roughly how big should it be (in mm)?"),
        link="https://app.ais-chat.schule/characters/648dca8d-701c-4200-9db8-d71588d94a00"),
    _vorlage(
        t("Konstruktionspartner – OpenSCAD (einfacher Einstieg)", "Design partner – OpenSCAD (easy start)"),
        t("Ranya – deine CAD-Konstrukteurin (OpenSCAD)", "Ranya – your CAD designer (OpenSCAD)"),
        t("Ranya ist Konstrukteurin in einer kleinen 3D-Druck-Werkstatt. Du beschreibst ihr dein Bauteil, sie "
          "fragt nach fehlenden Maßen und schreibt OpenSCAD-Code. NIT-CAD rechnet ihn sofort und zeigt den Körper "
          "in 3D. Die Maße änderst du mit Schiebereglern, und am Ende druckst du dein Teil als STL- oder "
          "3MF-Datei.",
          "Ranya is a designer in a small 3D printing workshop. You describe your part to her, she asks about "
          "missing dimensions and writes OpenSCAD code. NIT-CAD builds it straight away and shows the body in 3D. "
          "You change the dimensions with sliders, and at the end you print your part as an STL or 3MF file."),
        "openscad",
        t("Hallo, ich bin Ranya! Was möchtest du heute konstruieren? Beschreib dein Bauteil möglichst genau: "
          "Wofür ist es gedacht, welche Form hat es und wie groß soll es ungefähr sein (in mm)?",
          "Hello, I’m Ranya! What would you like to design today? Describe your part as precisely as you can: what "
          "is it for, what shape is it, and roughly how big should it be (in mm)?"),
        link="https://app.ais-chat.schule/characters/d432513e-0436-4817-886d-34b3a5a517ef"),
    _vorlage(
        t("Konstruktionspartner – Onshape (FeatureScript)", "Design partner – Onshape (FeatureScript)"),
        t("Helene – deine CAD-Konstrukteurin (Onshape)", "Helene – your CAD designer (Onshape)"),
        t("Helene ist Konstrukteurin und arbeitet mit Onshape, einem CAD-Programm im Browser, das auch in der "
          "Industrie genutzt wird. Du beschreibst dein Bauteil, sie schreibt ein eigenes Onshape-Feature in "
          "FeatureScript. NIT-CAD schickt es an euer Onshape-Konto und zeigt das Ergebnis in 3D; in Onshape "
          "kannst du weiterarbeiten. Jede Berechnung kostet API-Aufrufe aus einem Jahreskontingent – Helene achtet "
          "darauf, dass der Code gleich beim ersten Mal funktioniert.",
          "Helene is a designer and works with Onshape, a CAD program in the browser that is also used in "
          "industry. You describe your part, she writes your own Onshape feature in FeatureScript. NIT-CAD sends "
          "it to your Onshape account and shows the result in 3D; you can carry on working in Onshape. Every build "
          "uses up API calls from a yearly quota – Helene makes sure that the code works first time."),
        "onshape",
        t("Hallo, ich bin Helene! Wir konstruieren heute in Onshape mit FeatureScript. Was möchtest du bauen? "
          "Beschreib dein Bauteil: Wofür ist es gedacht, welche Form hat es und wie groß soll es ungefähr sein "
          "(in mm)?",
          "Hello, I’m Helene! Today we are designing in Onshape with FeatureScript. What would you like to build? "
          "Describe your part: what is it for, what shape is it, and roughly how big should it be (in mm)?"),
        link="https://app.ais-chat.schule/characters/c089f04e-0145-4cc4-9ebe-6b23236d37c7"),
]


def as_text(vorlage: dict) -> str:
    """Alle Felder als ein Dokument (zum Ablegen oder Weitergeben)."""
    parts = [t(f"AIS.chat-Dialogpartner: {vorlage['titel']}",
               f"AIS.chat dialogue partner: {vorlage['titel']}"), "=" * 60]
    for label, text in vorlage["felder"]:
        parts += ["", f"## {label}", text]
    return "\n".join(parts) + "\n"
