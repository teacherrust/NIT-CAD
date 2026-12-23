"""Kanten für die technische Zeichnung mit FreeCAD (TechDraw). Wird von freecadcmd ausgeführt, nicht von NIT-CAD
importiert.

Umgebungsvariable NITCAD_ZEICHNUNG_JOB: Pfad zu einer JSON-Datei {"step": STEP-Datei, "out": Ergebnis}.

Ergebnis (JSON): {"bbox": [xmin, ymin, zmin, xmax, ymax, zmax],
                  "vorn" | "oben" | "links": {"sichtbar": [Linienzug, …], "verdeckt": […]}}
Ein Linienzug ist eine Liste von [x, y] in den Koordinaten von TechDraw.projectEx; zeichnung.freecad_einsetzen()
dreht sie in die Ansicht. Übernommen werden harte Kanten und Umrisslinien, nicht die Nähte von Zylindern
(liegt eine Naht genau auf dem Umriss, zählt projectEx sie zu den harten Kanten) und keine glatten Übergänge.
"""
import json
import os
import sys
import traceback

RICHTUNG = {"vorn": (0, -1, 0), "oben": (0, 0, 1), "links": (-1, 0, 0)}   # zum Betrachter
SICHTBAR = (0, 3)      # projectEx: 0 hart, 1 glatt, 2 Naht, 3 Umriss, 4 Iso – sichtbar; 5 … 9 dasselbe verdeckt
VERDECKT = (5, 8)


def txt(deutsch, englisch):
    """Text in der Sprache von NIT-CAD (wie sprache.t, hier ohne NIT-CAD im Suchpfad)."""
    return englisch if os.environ.get("NITCAD_LANG") == "en" else deutsch


def finish(code):
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


def r4(v):
    return round(float(v), 4)


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    with open(os.environ["NITCAD_ZEICHNUNG_JOB"], encoding="utf-8") as fh:
        job = json.load(fh)
    try:
        import FreeCAD as App
        import Part
        import TechDraw
    except Exception as exc:
        print(txt(f"ERROR: FreeCAD-Module fehlen: {exc}", f"ERROR: FreeCAD modules are missing: {exc}"))
        finish(2)

    shape = Part.read(job["step"])
    if shape.isNull() or not shape.Solids:
        print(txt("ERROR: Das Modell enthält keinen Volumenkörper.", "ERROR: The model does not contain a solid body."))
        finish(1)
    try:
        bb = shape.optimalBoundingBox()      # genau; BoundBox ist bei Rundungen zu groß
    except Exception:
        bb = shape.BoundBox
    tol = max(bb.DiagonalLength / 3000.0, 0.002)
    out = {"bbox": [r4(bb.XMin), r4(bb.YMin), r4(bb.ZMin), r4(bb.XMax), r4(bb.YMax), r4(bb.ZMax)]}
    for key, d in RICHTUNG.items():
        teile = TechDraw.projectEx(shape, App.Vector(*d))
        ansicht = {}
        for feld, nummern in (("sichtbar", SICHTBAR), ("verdeckt", VERDECKT)):
            linien = []
            for i in nummern:
                comp = teile[i] if i < len(teile) else None
                if comp is None or comp.isNull():
                    continue
                for e in comp.Edges:
                    try:
                        pts = e.discretize(Deflection=tol)
                    except Exception:
                        pts = [v.Point for v in e.Vertexes]
                    if len(pts) >= 2:
                        linien.append([[r4(p.x), r4(p.y)] for p in pts])
            ansicht[feld] = linien
        out[key] = ansicht
        print(f"INFO: {key}: {len(ansicht['sichtbar'])} sichtbare, {len(ansicht['verdeckt'])} verdeckte Kanten")
    with open(job["out"], "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"))
    finish(0)


try:
    main()
except Exception:
    traceback.print_exc()
    print(txt("ERROR: Die Ansichten konnten nicht gerechnet werden.", "ERROR: The views could not be calculated."))
    finish(3)
