"""Die fünf Konstruktions-Werkzeuge (Reiter links, in dieser Reihenfolge)."""
from __future__ import annotations

from dataclasses import dataclass
from sprache import t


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
    Mode("freecad", "FreeCAD", ".py", "python", "python", "python",
         t("FreeCAD-Skript (*.py *.FCMacro)", "FreeCAD script (*.py *.FCMacro)"),
         t("FreeCAD installieren (freecad.org) oder über ❓ Hilfe als portable Version laden",
           "install FreeCAD (freecad.org) or download it as a portable version under ❓ Help")),
    Mode("solidcraft", "SolidCraft", ".json", "json", "json", "solidcraft",
         t("SolidCraft-Skript (*.json)", "SolidCraft script (*.json)"),
         t("SolidCraft installieren (solidcraft.io) oder über ❓ Hilfe als portable Version laden",
           "install SolidCraft (solidcraft.io) or download it as a portable version under ❓ Help")),
    Mode("python", "PythonSCAD", ".py", "python", "python", "python", "PythonSCAD (*.py)",
         t("PythonSCAD installieren (pythonscad.org) oder über ❓ Hilfe als portable Version laden",
           "install PythonSCAD (pythonscad.org) or download it as a portable version under ❓ Help")),
    Mode("scad", "OpenSCAD", ".scad", "openscad", "scad", "scad", "OpenSCAD (*.scad)",
         t("OpenSCAD oder PythonSCAD installieren (openscad.org / pythonscad.org)",
           "install OpenSCAD or PythonSCAD (openscad.org / pythonscad.org)")),
    Mode("onshape", "Onshape", ".fs", "featurescript", "fs", "fs", "FeatureScript (*.fs)",
         t("Onshape-API-Schlüssel unter ⚙ Optionen eintragen",
           "enter the Onshape API key under ⚙ Options"), live=False),
]
BY_KEY = {m.key: m for m in MODES}


def mode(key: str) -> Mode:
    return BY_KEY.get(key, MODES[0])
