"""SolidCraft: JSON-Befehlsskripte prüfen, für die Kommandozeile vorbereiten und Meldungen auswerten.

Ein SolidCraft-Skript ist eine Liste derselben Befehle, die auch die Oberfläche ausführt:
    {"commands": [
      {"command": "parameters.add", "params": {"name": "breite", "expression": "40 mm", "comment": "[10:1:200] Breite"}},
      {"command": "solid.box", "params": {"length": "breite", "width": 30, "height": 10}}
    ]}
NIT-CAD startet  solidcraft-cli run skript.json --out modell.stl --out modell.step
(github.com/tangency-labs/solidcraft, docs/scripts.md).
"""
from __future__ import annotations

import json
import re
from sprache import t

# Befehlsgruppen, die nur am Modell arbeiten. Dateien, Programm, Einstellungen und Erweiterungen
# (file, doc, document, app, settings, plugin, render, view, …) bleiben gesperrt: NIT-CAD
# exportiert selbst, und ein Skript aus dem Chat soll nichts auf dem Rechner verändern.
ALLOWED_GROUPS = {
    "parameters", "sketch", "solid", "construct", "body", "material", "appearance", "inspect", "config",
    "timeline", "sheet", "surface", "frame", "form", "plastic", "weld", "gear", "pulley", "shaft_spline",
    "face", "expr", "model", "component", "occurrence", "joint", "assembly", "assemble", "motion", "contact",
    "explode", "named_selection", "select", "selection", "edit", "generator", "route", "bend_note",
}
# Genauigkeit der Dreiecke beim STL/3MF-Export in mm. SolidCraft rechnet sonst relativ zur Körpergröße
# und braucht für Kugeln/Ringe viel länger (8,8 s statt 1,8 s im Test); 0,02 mm ist für 3D-Druck genau genug.
CHORD_MM = "0.02"

BLOCKED_WORDS = ("export", "import", "save", "open", "load", "file", "insert_step", "insert_stl")

_CMD_KEY = re.compile(r'"command"\s*:')
_STEP_MSG = re.compile(r"\bstep (\d+)(?: \(([\w.]+)\))?: (?:(warning|error|info|note): )?(.*)", re.I)

_JSON_HINWEISE = [
    ("Expecting ',' delimiter", t("Hier fehlt ein Komma (oder eine schließende Klammer ] bzw. }).",
                                  "A comma is missing here (or a closing bracket ] or }).")),
    ("Expecting ':' delimiter", t("Hier fehlt ein Doppelpunkt zwischen Name und Wert.",
                                  "A colon between name and value is missing here.")),
    ("Expecting property name enclosed in double quotes",
     t('Hier wird ein Name in doppelten Anführungszeichen erwartet, z. B. "length".',
       'A name in double quotation marks is expected here, e.g. "length".')),
    ("Expecting value", t("Hier fehlt ein Wert (Zahl, \"Text\", [Liste] oder {…}).",
                          "A value is missing here (number, \"text\", [list] or {…}).")),
    ("Unterminated string", t("Ein Text ist nicht mit \" abgeschlossen.", "A text is not closed with \".")),
    ("Extra data", t("Nach dem Ende des Skripts steht noch etwas – erlaubt ist genau EIN JSON-Objekt.",
                     "There is something after the end of the script – exactly ONE JSON object is allowed.")),
    ("Invalid control character", t("Ungültiges Zeichen (z. B. ein Zeilenumbruch) in einem Text.",
                                    "Invalid character (e.g. a line break) inside a text.")),
    ("Invalid \\escape", t("Ungültiger Rückstrich \\ in einem Text.", "Invalid backslash \\ inside a text.")),
]

# häufige Meldungen von SolidCraft → kurzer, verständlicher Hinweis
HINTS = [
    ("unknown command", t("Diesen Befehl gibt es in SolidCraft nicht – nur Befehle aus der Start-Anweisung verwenden.",
                          "SolidCraft does not have this command – only use commands from the start prompt.")),
    ("unknown key", t("Diese Angabe kennt der Befehl nicht und lässt sie weg – Schreibweise prüfen (siehe Start-Anweisung).",
                      "The command does not know this entry and ignores it – check the spelling (see start prompt).")),
    ("unknown parameter", t("Diesen Namen gibt es nicht – Parameter zuerst mit parameters.add anlegen oder Schreibweise prüfen.",
                            "This name does not exist – create the parameter with parameters.add first or check "
                            "the spelling.")),
    ("fillet is larger", t("Die Rundung ist zu groß für die Kante – Radius verkleinern.",
                           "The fillet is too large for the edge – reduce the radius.")),
    ("runs past its faces", t("Rundung oder Fase ist zu groß für die Kante – Maß verkleinern.",
                              "The fillet or chamfer is too large for the edge – reduce the dimension.")),
    ("unexpected", t("Unbekannter oder falscher Parameter – Schreibweise prüfen.",
                     "Unknown or wrong parameter – check the spelling.")),
    ("nothing was written", t("Ein Konstruktionsschritt ist fehlgeschlagen; deshalb wurde kein Modell erzeugt.",
                              "A design step failed, so no model was created.")),
    ("no profile", t("Die Skizze hat keine geschlossene Fläche – Rechteck/Kreis/geschlossene Linie verwenden.",
                     "The sketch has no closed area – use a rectangle, a circle or a closed line.")),
    ("no sketch", t("Vorher mit sketch.create eine Skizze anlegen und mit sketch.finish abschließen.",
                    "Create a sketch with sketch.create first and finish it with sketch.finish.")),
    ("no body", t("Es gibt noch keinen Körper, an dem dieser Schritt arbeiten kann.",
                  "There is no body yet for this step to work on.")),
    ("not found", t("Ein Name (Körper, Skizze, Parameter oder Kante) wurde nicht gefunden – Schreibweise prüfen.",
                    "A name (body, sketch, parameter or edge) was not found – check the spelling.")),
    ("cycle", t("Zwei Parameter hängen im Kreis voneinander ab.", "Two parameters depend on each other in a circle.")),
]


def _hint(msg: str) -> str:
    low = msg.lower()
    for key, hint in HINTS:
        if key in low:
            return f"{msg}  →  {hint}"
    return msg


# ------------------------------------------------------------------ JSON großzügig lesen

def _strip_comments(text: str) -> str:
    """// … und /* … */ außerhalb von Texten durch Leerzeichen ersetzen (Zeilen bleiben gleich)."""
    out, i, n, in_str = [], 0, len(text), False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"' or c == "\n":
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
        elif text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
            continue
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\n]", " ", text[i:j]))
            i = j
            continue
        out.append(c)
        i += 1
    return "".join(out)


def _strip_trailing_commas(text: str) -> str:
    """Komma direkt vor ] oder } (außerhalb von Texten) entfernen."""
    out, in_str, esc = list(text), False, False
    for i, c in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"' or c == "\n":
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == ",":
            j = i + 1
            while j < len(text) and text[j] in " \t\r\n":
                j += 1
            if j < len(text) and text[j] in "]}":
                out[i] = " "
    return "".join(out)


def lenient(text: str) -> str:
    """Typische KI-Abweichungen von striktem JSON entfernen: Kommentare und überzählige Kommas."""
    return _strip_trailing_commas(_strip_comments(text.replace("\r\n", "\n")))


def command_lines(text: str) -> list[int]:
    """Zeilennummer (1-basiert) jedes "command"-Eintrags – Schritt n ↔ Eintrag n."""
    return [text.count("\n", 0, m.start()) + 1 for m in _CMD_KEY.finditer(text)]


def _json_error(e: json.JSONDecodeError) -> str:
    for meldung, hinweis in _JSON_HINWEISE:
        if e.msg.startswith(meldung):
            return t(f"JSON-Fehler (Spalte {e.colno}): {hinweis}", f"JSON error (column {e.colno}): {hinweis}")
    return t(f"JSON-Fehler (Spalte {e.colno}): {e.msg}", f"JSON error (column {e.colno}): {e.msg}")


def prepare(code: str, allow_files: bool = False) -> tuple[dict | None, list[int], tuple | None]:
    """Prüft das Skript. Rückgabe: (Skript für die Kommandozeile, Zeile je Schritt, Fehler (zeile, text)).

    allow_files: Lehrkräfte können die Sperre der Datei-Befehle in den Einstellungen aufheben."""
    clean = lenient(code)
    try:
        data = json.loads(clean)
    except json.JSONDecodeError as e:
        return None, [], (e.lineno, _json_error(e))
    cmds = data.get("commands") if isinstance(data, dict) else data
    if not isinstance(cmds, list) or not cmds:
        return None, [], (1, t('Das Skript muss so aufgebaut sein: {"commands": [ {"command": "…", "params": {…}}, … ]}',
                               'The script must look like this: {"commands": [ {"command": "…", "params": {…}}, … '
                               ']}'))
    lines = command_lines(clean)
    if len(lines) != len(cmds):
        lines = []
    out = []
    for k, c in enumerate(cmds):
        ln = lines[k] if lines else None
        if not isinstance(c, dict) or not isinstance(c.get("command"), str):
            return None, lines, (ln, t(f'Schritt {k + 1}: Jeder Befehl braucht die Form {{"command": "…", "params": {{…}}}}.',
                                       f'Step {k + 1}: every command needs the form {{"command": "…", "params": '
                                       f'{{…}}}}.'))
        name = c["command"].strip()
        group, _, rest = name.partition(".")
        if not allow_files and (group not in ALLOWED_GROUPS or any(w in rest for w in BLOCKED_WORDS)):
            return None, lines, (ln, t(f"Schritt {k + 1}: Der Befehl „{name}“ ist in NIT-CAD gesperrt – Speichern "
                                       "und Exportieren erledigt NIT-CAD selbst (Lehrkräfte: ⚙ Optionen → Sicherheit).",
                                       f"Step {k + 1}: the command “{name}” is blocked in NIT-CAD – NIT-CAD takes "
                                       "care of saving and exporting itself (teachers: ⚙ Options → Security)."))
        params = c.get("params", {})
        if params is None:
            params = {}
        if not isinstance(params, dict):
            return None, lines, (ln, t(f'Schritt {k + 1}: "params" muss ein Objekt {{…}} sein.',
                                       f'Step {k + 1}: "params" must be an object {{…}}.'))
        out.append({"command": name, "params": params})
    return {"commands": out}, lines, None


def looks_like_script(code: str) -> bool:
    return bool(re.search(r'"command"\s*:\s*"(parameters|sketch|solid|construct|body)\.', code))


# ------------------------------------------------------------------ Ausgabe auswerten

def _step_of_feature(name: str, commands: list) -> int | None:
    """Schritt (1-basiert), der das Feature „name“ erzeugt hat: über "name" oder die Zählung (Fillet2 = 2. solid.fillet)."""
    for k, c in enumerate(commands):
        if (c.get("params") or {}).get("name") == name:
            return k + 1
    m = re.fullmatch(r"([A-Za-z_]+?)(\d+)", name)
    if not m:
        return None
    kind, n = m.group(1).lower(), int(m.group(2))
    hits = [k + 1 for k, c in enumerate(commands)
            if c.get("command", "").rsplit(".", 1)[-1].replace("_", "") == kind]
    return hits[n - 1] if 0 < n <= len(hits) else None


def parse_run(log: str, result_text: str, lines: list[int], commands: list | None = None) -> tuple[list, list, list]:
    """Fehler/Warnungen (zeile|None, text) aus der Ausgabe von solidcraft-cli run --results --json-out."""
    def line_of(step: int):
        return lines[step - 1] if lines and step and 0 < step <= len(lines) else None

    errors, warnings, echos = [], [], []
    try:
        result = json.loads(result_text) if result_text.strip() else None
    except ValueError:
        result = None
    failed_step = None
    if isinstance(result, dict) and isinstance(result.get("error"), dict):
        e = result["error"]
        failed_step = int(e.get("step") or 0) or None
        msg = str(e.get("error") or t("Fehler", "Error"))
        cmd = e.get("command") or ""
        errors.append((line_of(failed_step or 0), _hint(t(f"Schritt {failed_step} ({cmd}): {msg}",
                                                          f"Step {failed_step} ({cmd}): {msg}") if failed_step else msg)))
    raw_lines = log.splitlines()
    timeline = []      # fehlgeschlagene Features: "Fillet1: …" unter "… timeline feature(s) failed …"
    for i, raw in enumerate(raw_lines):
        if "timeline feature" in raw.lower() and "failed" in raw.lower():
            for nxt in raw_lines[i + 1:]:
                fm = re.match(r"^\s*([\w .-]+?):\s+(.+)$", nxt)
                if not fm or nxt.lower().startswith(("error", "warning")):
                    break
                timeline.append((fm.group(1).strip(), fm.group(2).strip()))
            break
    for name, msg in timeline:
        step = _step_of_feature(name, commands or [])
        where = t(f"Schritt {step}, ", f"Step {step}, ") if step else ""
        errors.append((line_of(step), _hint(t(f"{where}„{name}“ ist fehlgeschlagen: {msg}",
                                              f"{where}“{name}” failed: {msg}"))))
    detail = {f"{n}: {m}" for n, m in timeline}
    for raw in raw_lines:
        s = raw.strip()
        if not s or s in detail:
            continue
        m = _STEP_MSG.search(s)
        if m:
            step, level, msg = int(m.group(1)), (m.group(3) or "").lower(), m.group(4).strip()
            if step == failed_step and errors:
                continue      # schon aus der JSON-Datei übernommen
            target = errors if level == "error" else warnings
            target.append((line_of(step), _hint(t(f"Schritt {step}: {msg}", f"Step {step}: {msg}"))))
            continue
        low = s.lower()
        if timeline and "timeline feature" in low:
            continue
        if low.startswith(("error", "fehler")) or ": error:" in low:
            if not errors:
                errors.append((None, _hint(s.split(":", 1)[-1].strip() if low.startswith("error") else s)))
        elif "warning" in low:
            warnings.append((None, s))
    return errors, warnings, echos
