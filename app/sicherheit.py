"""Sicherheitsprüfung für Python-Code (Reiter PythonSCAD und FreeCAD).

PythonSCAD- und FreeCAD-Skripte sind echtes Python: Sie könnten alles, was das angemeldete Konto darf –
Dateien löschen, Programme starten, Daten ins Internet schicken. Für eine Konstruktion braucht man nichts davon.
Deshalb wird Code aus dem Chat, aus dem Browser oder aus einer Datei in diesen Reitern erst nach einem Klick auf
„▶ Berechnen“ ausgeführt, und auffällige Befehle werden vorher angezeigt.

Die Prüfung ist ein Stolperstein, kein vollständiger Schutz: Wer es darauf anlegt, kann Code verschleiern.
"""
from __future__ import annotations

import re

# (Muster, Erklärung) – geprüft wird Zeile für Zeile, Kommentare werden vorher entfernt
REGELN = [
    (r"\bimport\s+(os|sys|subprocess|shutil|socket|ctypes|winreg|_winreg|pathlib|glob|tempfile|importlib|"
     r"urllib|http|requests|ftplib|smtplib|webbrowser|pickle|marshal|base64|zlib|codecs|signal|threading|"
     r"multiprocessing|asyncio|platform|getpass|pty|shelve|sqlite3)\b",
     "lädt ein Modul für Dateien, Programme oder Internet – für eine Konstruktion nicht nötig"),
    (r"\bfrom\s+(os|sys|subprocess|shutil|socket|ctypes|winreg|pathlib|glob|tempfile|importlib|urllib|http|"
     r"requests|webbrowser|pickle|marshal|base64|zlib|codecs)\b",
     "lädt ein Modul für Dateien, Programme oder Internet – für eine Konstruktion nicht nötig"),
    (r"\b(remove|unlink|rmdir|removedirs|rmtree|truncate)\s*\(", "löscht Dateien oder Ordner"),
    (r"\b(system|popen|Popen|spawn\w*|exec[lv]p?e?|startfile|call|check_output|check_call|run)\s*\(",
     "startet andere Programme"),
    (r"(?<![\w.])open\s*\(", "öffnet eine Datei (lesen oder überschreiben)"),
    (r"\b(write_text|write_bytes|read_text|read_bytes|rename|chmod|copyfile|copytree)\s*\(",
     "liest, schreibt, verschiebt oder ändert Dateien"),
    (r"(?<![\w.])(eval|exec|compile|__import__)\s*\(", "führt versteckten oder nachgeladenen Code aus"),
    (r"\b(getattr|setattr|globals|locals|vars)\s*\(", "greift über Umwege auf Programmteile zu"),
    (r"__(?!name__|main__|init__)\w+__", "nutzt interne Python-Namen (oft zum Verstecken von Befehlen)"),
    (r"\b(urlopen|urlretrieve|socket|connect|sendall)\s*\(", "baut eine Internetverbindung auf"),
    (r"\b(b64decode|decompress|fromhex|unhexlify)\s*\(", "entschlüsselt versteckte Daten"),
    (r"\b(saveAs|save|exportStep|exportStl|export|write)\s*\(", "speichert Dateien (das erledigt NIT-CAD selbst)"),
    # PythonSCAD: nimport lädt Python-Code aus dem Internet, osimport/osinclude/osuse lesen Dateien,
    # scad() führt OpenSCAD-Code aus einem Text aus
    (r"\b(nimport|osimport|osinclude|osuse|scad)\s*\(", "lädt Code oder Dateien von außen – für eine Konstruktion nicht nötig"),
    (r"FreeCADGui|\bGui\.", "nutzt die FreeCAD-Oberfläche (läuft in NIT-CAD nicht)"),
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
                found.append((n, f"„{m.group(0).strip()}“ {msg}"))
                break
    return found
