"""Die fünf Konstruktions-Werkzeuge (Reiter links, in dieser Reihenfolge)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Mode:
    key: str            # scad | python | freecad | onshape | solidcraft
    title: str          # Reitername
    ext: str            # Dateiendung
    fence: str          # Sprache im ```-Codeblock
    syntax: str         # Syntaxfarben: scad | python | fs | json
    params: str         # Parameter-Erkennung: scad | python | fs | solidcraft
    file_filter: str
    missing_hint: str   # Hinweis, wenn das Werkzeug fehlt
    live: bool = True   # Parameter-Änderungen sofort neu berechnen?


MODES = [
    Mode("freecad", "FreeCAD", ".py", "python", "python", "python", "FreeCAD-Skript (*.py *.FCMacro)",
         "FreeCAD installieren (freecad.org) oder über ❓ Hilfe als portable Version laden"),
    Mode("solidcraft", "SolidCraft", ".json", "json", "json", "solidcraft", "SolidCraft-Skript (*.json)",
         "SolidCraft installieren (solidcraft.io) oder über ❓ Hilfe als portable Version laden"),
    Mode("python", "PythonSCAD", ".py", "python", "python", "python", "PythonSCAD (*.py)",
         "PythonSCAD installieren (pythonscad.org) oder über ❓ Hilfe als portable Version laden"),
    Mode("scad", "OpenSCAD", ".scad", "openscad", "scad", "scad", "OpenSCAD (*.scad)",
         "OpenSCAD oder PythonSCAD installieren (openscad.org / pythonscad.org)"),
    Mode("onshape", "Onshape", ".fs", "featurescript", "fs", "fs", "FeatureScript (*.fs)",
         "Onshape-API-Schlüssel unter ⚙ Einstellungen eintragen", live=False),
]
BY_KEY = {m.key: m for m in MODES}


def mode(key: str) -> Mode:
    return BY_KEY.get(key, MODES[0])
