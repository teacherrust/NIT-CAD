"""Sicherheitsprüfung für Python-Code (Reiter PythonSCAD und FreeCAD).

PythonSCAD- und FreeCAD-Skripte sind echtes Python: Sie könnten alles, was das angemeldete Konto darf –
Dateien löschen, Programme starten, Daten ins Internet schicken. Für eine Konstruktion braucht man nichts davon.
Deshalb wird Code aus dem Chat, aus dem Browser oder aus einer Datei in diesen Reitern erst nach einem Klick auf
„▶ Berechnen“ ausgeführt, und auffällige Befehle werden vorher angezeigt.

Die Prüfung ist ein Stolperstein, kein vollständiger Schutz: Wer es darauf anlegt, kann Code verschleiern.
"""
from __future__ import annotations

import re
from sprache import t

# (Muster, Erklärung) – geprüft wird Zeile für Zeile, Kommentare werden vorher entfernt
REGELN = [
    (r"\bimport\s+(os|sys|subprocess|shutil|socket|ctypes|winreg|_winreg|pathlib|glob|tempfile|importlib|"
     r"urllib|http|requests|ftplib|smtplib|webbrowser|pickle|marshal|base64|zlib|codecs|signal|threading|"
     r"multiprocessing|asyncio|platform|getpass|pty|shelve|sqlite3)\b",
     t("lädt ein Modul für Dateien, Programme oder Internet – für eine Konstruktion nicht nötig",
       "loads a module for files, programs or the internet – not needed for a design")),
    (r"\bfrom\s+(os|sys|subprocess|shutil|socket|ctypes|winreg|pathlib|glob|tempfile|importlib|urllib|http|"
     r"requests|webbrowser|pickle|marshal|base64|zlib|codecs)\b",
     t("lädt ein Modul für Dateien, Programme oder Internet – für eine Konstruktion nicht nötig",
       "loads a module for files, programs or the internet – not needed for a design")),
    (r"\b(remove|unlink|rmdir|removedirs|rmtree|truncate)\s*\(", t("löscht Dateien oder Ordner",
                                                                   "deletes files or folders")),
    (r"\b(system|popen|Popen|spawn\w*|exec[lv]p?e?|startfile|call|check_output|check_call|run)\s*\(",
     t("startet andere Programme", "starts other programs")),
    (r"(?<![\w.])open\s*\(", t("öffnet eine Datei (lesen oder überschreiben)",
                               "opens a file (to read or overwrite it)")),
    (r"\b(write_text|write_bytes|read_text|read_bytes|rename|chmod|copyfile|copytree)\s*\(",
     t("liest, schreibt, verschiebt oder ändert Dateien", "reads, writes, moves or changes files")),
    (r"(?<![\w.])(eval|exec|compile|__import__)\s*\(", t("führt versteckten oder nachgeladenen Code aus",
                                                         "runs hidden code or code loaded from elsewhere")),
    (r"\b(getattr|setattr|globals|locals|vars)\s*\(", t("greift über Umwege auf Programmteile zu",
                                                        "gets at parts of the program in a roundabout way")),
    (r"__(?!name__|main__|init__)\w+__", t("nutzt interne Python-Namen (oft zum Verstecken von Befehlen)",
                                           "uses internal Python names (often to hide commands)")),
    # socket(…) und connect(…) allein sind auf Englisch harmlose CAD-Namen (Steckhülse, verbinden); ohne
    # „import socket“ (oben) gibt es keine Verbindung
    (r"\b(urlopen|urlretrieve|sendall)\s*\(|\bsocket\.\w+\s*\(|\.connect\s*\(",
     t("baut eine Internetverbindung auf", "opens an internet connection")),
    (r"\b(b64decode|decompress|fromhex|unhexlify)\s*\(", t("entschlüsselt versteckte Daten", "decodes hidden data")),
    (r"\b(saveAs|save|exportStep|exportStl|export|write)\s*\(", t("speichert Dateien (das erledigt NIT-CAD selbst)",
                                                                  "saves files (NIT-CAD does that itself)")),
    # PythonSCAD: nimport lädt Python-Code aus dem Internet, osimport/osinclude/osuse lesen Dateien,
    # scad() führt OpenSCAD-Code aus einem Text aus
    (r"\b(nimport|osimport|osinclude|osuse|scad)\s*\(", t("lädt Code oder Dateien von außen – für eine Konstruktion nicht nötig",
                                                          "loads code or files from outside – not needed for a "
                                                          "design")),
    (r"FreeCADGui|\bGui\.", t("nutzt die FreeCAD-Oberfläche (läuft in NIT-CAD nicht)",
                              "uses the FreeCAD window (does not run in NIT-CAD)")),
]
_COMPILED = [(re.compile(p), msg) for p, msg in REGELN]
# harmlose Ausnahmen
_OK = re.compile(r"^\s*(from\s+openscad\s+import|import\s+(FreeCAD|Part|Mesh|MeshPart|math|random|Draft|Sketcher|"
                 r"PartDesign|openscad)\b|from\s+(FreeCAD|math)\s+import)")


def _strip_comment(line: str) -> str:
    out, quote = [], ""
    for i, ch in enumerate(line):
        if quote:
            if ch == quote and line[i - 1] != "\\":
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch == "#":
            break
        out.append(ch)
    return "".join(out)


def scan_python(code: str) -> list[tuple[int, str]]:
    """Auffällige Zeilen: [(Zeilennummer ab 1, Erklärung)] – je Zeile höchstens eine Meldung."""
    found = []
    for n, raw in enumerate(code.splitlines(), 1):
        line = _strip_comment(raw)
        if not line.strip() or _OK.match(line):
            continue
        for rx, msg in _COMPILED:
            m = rx.search(line)
            if m:
                found.append((n, t(f"„{m.group(0).strip()}“ {msg}", f"“{m.group(0).strip()}” {msg}")))
                break
    return found
