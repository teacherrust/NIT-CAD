"""Erkennen und Herauslösen von CAD-Code aus Chat-Text."""
from __future__ import annotations

import re

FENCE = re.compile(r"```[ \t]*([\w+#.-]*)[^\n]*\n(.*?)```", re.S)

SCAD_HINTS = re.compile(
    r"\b(cube|cylinder|sphere|polyhedron|square|circle|polygon|linear_extrude|rotate_extrude|"
    r"difference|union|intersection|translate|rotate|hull|minkowski|offset|mirror|scale)\s*\(")
PY_SCAD = re.compile(r"^\s*(from\s+(open|python)scad\s+import|import\s+(open|python)scad)", re.M)
PY_SYNTAX = re.compile(r"^\s*(def\s+\w+\(.*\)\s*:|import\s+\w+|from\s+\w+\s+import|print\()", re.M)
FS_HINT = re.compile(r"^\s*FeatureScript\s+\d+\s*;|\bdefineFeature\s*\(|import\s*\(\s*path\s*:\s*\"onshape/std", re.M)
FC_HINT = re.compile(
    r"^\s*(import\s+(FreeCAD|Part|FreeCADGui|Draft|Sketcher|PartDesign|Mesh)\b|from\s+FreeCAD\b)"
    r"|\bApp\.(Vector|ActiveDocument|newDocument|Placement|Rotation)\b|\bPart\.(make\w+|show|Face|Wire)\s*\(",
    re.M)

SC_HINT = re.compile(r'"command"\s*:\s*"(parameters|sketch|solid|construct|body)\.')

SCAD_ENDE = re.compile(r";\s*(//.*)?$|^\s*(module|function)\s+\w+\s*\(|\)\s*\{\s*$", re.M)

FENCE_LANGS = ("openscad", "scad", "python", "py", "pythonscad", "freecad", "featurescript", "fs", "json", "solidcraft")


def detect_mode(code: str) -> str:
    """'python' (PythonSCAD), 'freecad', 'onshape' (FeatureScript) oder 'solidcraft' (JSON-Befehle). OpenSCAD-Code
    ('scad') hat keinen Reiter mehr; NIT-CAD bietet an, ihn von der KI übersetzen zu lassen (fenster_chat.py)."""
    if SC_HINT.search(code) and code.lstrip()[:1] in "{[/":
        return "solidcraft"
    if FS_HINT.search(code):
        return "onshape"
    if PY_SCAD.search(code):
        return "python"
    if FC_HINT.search(code):
        return "freecad"
    if PY_SYNTAX.search(code) and not re.search(r";\s*$", code, re.M):
        return "python"
    return "scad" if SCAD_HINTS.search(code) and SCAD_ENDE.search(code) else "python"


detect_lang = detect_mode   # alter Name


def looks_like_cad(code: str) -> bool:
    if FS_HINT.search(code) or PY_SCAD.search(code) or FC_HINT.search(code) or SC_HINT.search(code):
        return True
    if not SCAD_HINTS.search(code):
        return False
    # OpenSCAD braucht ;   PythonSCAD braucht show(...)
    if ";" not in code and not re.search(r"\bshow\s*\(", code):
        return False
    lines = [l for l in code.splitlines() if l.strip()]
    # Fließtext (Erklärungen) aussortieren
    prose = sum(1 for l in lines
                if len(l.split()) >= 6 and not re.search(r"[;{}=\[\]]", l)
                and not l.strip().startswith(("//", "#", "/*", "*")))
    return prose / len(lines) < 0.3


def extract_code(text: str) -> str | None:
    """Liefert den CAD-Code aus einem Text (mit oder ohne ```-Codeblock) oder None."""
    text = text.replace("\r\n", "\n")
    blocks = FENCE.findall(text)
    if blocks:
        cands = [(lang.lower(), body) for lang, body in blocks if looks_like_cad(body)]
        if not cands:
            return None
        preferred = [b for l, b in cands if l in FENCE_LANGS]
        return max(preferred or [b for _, b in cands], key=len).strip("\n") + "\n"
    if looks_like_cad(text):
        return text.strip("\n") + "\n"
    return None
