"""Wird von freecadcmd ausgeführt (nicht von NIT-CAD importiert).

Umgebungsvariablen:
  CADWB_SRC    Python-Datei mit dem Code der Lernenden
  CADWB_STL    Ziel für die Ansicht (STL)
  CADWB_STEP   Ziel für STEP (für Onshape / andere CAD-Programme)
  CADWB_FCSTD  Ziel für das FreeCAD-Dokument (zum Weiterarbeiten in FreeCAD)
"""
import os
import sys
import traceback


def finish(code):
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    src = os.environ["CADWB_SRC"]
    try:
        import FreeCAD as App
        import Part
        import MeshPart
    except Exception as exc:  # FreeCAD unvollständig installiert
        print(f"ERROR: FreeCAD-Module fehlen: {exc}")
        finish(2)

    doc = App.newDocument("Modell")
    App.setActiveDocument(doc.Name)
    ns = {"__name__": "__main__", "App": App, "FreeCAD": App, "Part": Part, "Vector": App.Vector}
    try:
        with open(src, encoding="utf-8-sig") as fh:
            code = fh.read()
        exec(compile(code, "modell.py", "exec"), ns)
    except SystemExit:
        pass
    except Exception:
        traceback.print_exc()
        finish(1)

    doc = App.ActiveDocument or doc
    doc.recompute()
    for o in doc.Objects:
        if "Invalid" in getattr(o, "State", []):
            print(f"WARNING: Objekt {o.Label} konnte nicht berechnet werden")

    # Endergebnisse: Objekte mit Volumenkörpern, von denen kein anderes Objekt abhängt
    def solid(o):
        s = getattr(o, "Shape", None)
        return s is not None and not s.isNull() and len(s.Solids) > 0

    objs = [o for o in doc.Objects if solid(o) and not [p for p in o.InList if solid(p)]]
    # Körper (PartDesign Body) statt ihrer einzelnen Features
    bodies = [o for o in objs if o.TypeId == "PartDesign::Body"]
    if bodies:
        objs = bodies + [o for o in objs if not any(o in b.Group for b in bodies) and o not in bodies]
    shapes = [o.Shape for o in objs]
    if not shapes:
        for name in ("ergebnis", "result", "teil", "shape"):
            v = ns.get(name)
            if isinstance(v, Part.Shape) and not v.isNull() and v.Solids:
                shapes = [v]
                Part.show(v)
                break
    if not shapes:
        print("ERROR: Kein Körper erzeugt. Am Ende Part.show(ergebnis) aufrufen.")
        finish(1)

    shape = shapes[0] if len(shapes) == 1 else Part.makeCompound(shapes)
    if not shape.isValid():
        print("WARNING: Die Form ist geometrisch nicht sauber (isValid = False)")
    bb = shape.BoundBox
    print(f"INFO: {len(shapes)} Körper, Volumen {shape.Volume:.1f} mm³, "
          f"Maße {bb.XLength:.1f} × {bb.YLength:.1f} × {bb.ZLength:.1f} mm")

    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.2, Relative=False)
    mesh.write(os.environ["CADWB_STL"])
    step = os.environ.get("CADWB_STEP")
    if step:
        try:
            shape.exportStep(step)
        except Exception as exc:
            print(f"WARNING: STEP-Export fehlgeschlagen: {exc}")
    fcstd = os.environ.get("CADWB_FCSTD")
    if fcstd:
        try:
            doc.saveAs(fcstd)
        except Exception as exc:
            print(f"WARNING: FCStd speichern fehlgeschlagen: {exc}")
    finish(0)


try:
    main()
except Exception:
    traceback.print_exc()
    finish(3)
