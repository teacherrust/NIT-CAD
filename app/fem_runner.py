"""FEM-Rechnung mit FreeCAD (Gmsh + CalculiX). Wird von freecadcmd ausgeführt, nicht von NIT-CAD importiert.

Umgebungsvariable NITCAD_FEM_JOB: Pfad zu einer JSON-Datei mit dem Auftrag.

  mode "faces":  STEP lesen, Flächen einzeln vernetzen → JSON für die Flächenauswahl in der 3D-Ansicht
  mode "solve":  STEP lesen, Einspannung + Kraft + Werkstoff setzen, vernetzen, rechnen
                 → JSON mit Oberflächennetz, Verschiebungen und Vergleichsspannung (von Mises)

Beide Modi lesen das Teil mit derselben Funktion (load_solid), damit die Flächennummern übereinstimmen.
"""
import json
import os
import subprocess
import sys
import time
import traceback

MESH_K = {"grob": (12, 1.0), "mittel": (22, 0.6), "fein": (35, 0.35)}   # (Teile der Diagonale, × dünnste Wand)


def txt(deutsch, englisch):
    """Text in der Sprache von NIT-CAD (wie sprache.t, hier ohne NIT-CAD im Suchpfad)."""
    return englisch if os.environ.get("NITCAD_LANG") == "en" else deutsch


def finish(code):
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


def say(kind, text):
    print(f"{kind}: {text}", flush=True)


def load_solid(Part, step):
    shape = Part.read(step)
    solids = shape.Solids
    if not solids:
        raise RuntimeError(txt("Das Modell enthält keinen Volumenkörper.", "The model does not contain a solid body."))
    if len(solids) == 1:
        return solids[0]
    fused = solids[0].fuse(solids[1:]).removeSplitter()
    if len(fused.Solids) != 1:
        raise RuntimeError(txt(f"Das Modell besteht aus {len(fused.Solids)} getrennten Körpern. Für FEM muss es ein "
                               "zusammenhängendes Teil sein.",
                               f"The model consists of {len(fused.Solids)} separate bodies. For FEM it has to be one "
                               "connected part."))
    return fused.Solids[0]


def r4(v):
    return round(float(v), 4)


# ------------------------------------------------------------------ Flächen für die Auswahl
def export_faces(Part, job):
    solid = load_solid(Part, job["step"])
    bb = solid.BoundBox
    tol = max(bb.DiagonalLength / 400.0, 0.01)
    pos, tri, tri_face, faces = [], [], [], []
    for i, f in enumerate(solid.Faces):
        try:
            pts, tris = f.tessellate(tol)
        except Exception:
            pts, tris = [], []
        base = len(pos) // 3
        for p in pts:
            pos += [r4(p.x), r4(p.y), r4(p.z)]
        for a, b, c in tris:          # Dreiecke als Punkt-Indizes, je Dreieck die Flächennummer
            tri += [base + a, base + b, base + c]
            tri_face.append(i)
        try:
            u0, u1, v0, v1 = f.ParameterRange
            n = f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
        except Exception:
            n = None
        c = f.CenterOfMass
        faces.append({"c": [r4(c.x), r4(c.y), r4(c.z)], "n": [r4(n.x), r4(n.y), r4(n.z)] if n else [0, 0, 0],
                      "a": r4(f.Area), "t": type(f.Surface).__name__})
    out = {"pos": pos, "tri": tri, "tri_face": tri_face, "faces": faces,
           "bbox": [r4(bb.XMin), r4(bb.YMin), r4(bb.ZMin), r4(bb.XMax), r4(bb.YMax), r4(bb.ZMax)],
           "volume": r4(solid.Volume)}
    with open(job["faces_out"], "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"))
    say("INFO", txt(f"{len(faces)} Flächen", f"{len(faces)} faces"))


# ------------------------------------------------------------------ Rechnung
def run_gmsh(gmshtools, mesh, timeout):
    """Gmsh selbst starten – mit Zeitlimit (FreeCAD wartet sonst unbegrenzt)."""
    tool = gmshtools.GmshTools(mesh)
    if hasattr(tool, "prepare"):          # FreeCAD 1.1 und neuer
        tool.prepare()
    else:                                 # ältere FreeCAD-Versionen
        for name in ("get_dimension", "get_tmp_file_paths", "get_gmsh_command", "get_group_data",
                     "get_region_data", "get_boundary_layer_data", "write_part_file", "write_geo"):
            getattr(tool, name)()
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    geo = getattr(tool, "temp_file_geo", "") or getattr(tool, "model_file", "")   # ab FreeCAD 26.3: model_file
    try:
        p = subprocess.run([tool.gmsh_bin, "-", geo], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout, creationflags=flags)
    except subprocess.TimeoutExpired:
        raise RuntimeError(txt(f"Das Vernetzen dauert zu lange (über {timeout} s). Bitte „grob“ wählen oder sehr "
                               "kleine Details (z. B. Schrift) für die Berechnung weglassen.",
                               f"Meshing takes too long (over {timeout} s). Please choose “coarse” or leave out very "
                               "small details (e.g. lettering) for the calculation."))
    except OSError as exc:
        raise RuntimeError(txt(f"Gmsh konnte nicht gestartet werden ({exc}). Gehört zu FreeCAD – evtl. unvollständig "
                               "installiert.",
                               f"Gmsh could not be started ({exc}). It belongs to FreeCAD – perhaps the installation "
                               "is incomplete."))
    if p.returncode != 0:
        tail = [ln for ln in (p.stdout + p.stderr).splitlines() if "rror" in ln][-2:]
        raise RuntimeError(txt("Das Netz konnte nicht erzeugt werden (Gmsh). ",
                               "The mesh could not be created (Gmsh). ") + " / ".join(tail))
    if hasattr(tool, "update_properties"):
        tool.update_properties()
    else:
        tool.error = False
        tool.read_and_set_new_mesh()


def solve(App, Part, job):
    import ObjectsFem
    from femmesh import gmshtools
    from femtools import ccxtools

    t0 = time.time()
    solid = load_solid(Part, job["step"])
    nfaces = len(solid.Faces)
    fixed = [i for i in job.get("fixed", []) if 0 <= i < nfaces]
    load = [i for i in job.get("load", []) if 0 <= i < nfaces]
    if not fixed:
        raise RuntimeError(txt("Keine Einspannung gewählt.", "No fixed faces chosen."))
    if not load:
        raise RuntimeError(txt("Keine Kraftfläche gewählt.", "No load faces chosen."))

    doc = App.newDocument("FEM")
    obj = doc.addObject("Part::Feature", "Teil")
    obj.Shape = solid
    doc.recompute()

    analysis = ObjectsFem.makeAnalysis(doc, "Analyse")
    solver = ObjectsFem.makeSolverCalculiXCcxTools(doc, "CalculiX")
    solver.WorkingDir = job["work_dir"]
    solver.SplitInputWriter = False
    solver.AnalysisType = "static"
    # FreeCAD bis 1.1: Text "linear"/"nonlinear"; ab 26.3: Ja/Nein (False = linear)
    try:
        solver.GeometricalNonlinearity = "linear"
    except TypeError:
        solver.GeometricalNonlinearity = False
    solver.ThermoMechSteadyState = False
    solver.MatrixSolverType = "default"
    solver.IterationsControlParameterTimeUse = False
    analysis.addObject(solver)

    m = job["material"]
    mat = ObjectsFem.makeMaterialSolid(doc, "Werkstoff")
    d = mat.Material
    d["Name"] = m.get("name", "Werkstoff")
    d["YoungsModulus"] = f"{m['E']} MPa"
    d["PoissonRatio"] = f"{m['nu']}"
    d["Density"] = f"{m.get('rho', 1000)} kg/m^3"
    mat.Material = d
    analysis.addObject(mat)

    fix = ObjectsFem.makeConstraintFixed(doc, "Einspannung")
    fix.References = [(obj, [f"Face{i + 1}" for i in fixed])]
    analysis.addObject(fix)

    force_n = float(job["force"])
    direction = job.get("direction")
    if direction:      # Kraft in eine feste Richtung
        line = doc.addObject("Part::Feature", "Kraftrichtung")
        line.Shape = Part.makeLine(App.Vector(0, 0, 0), App.Vector(*direction))
        con = ObjectsFem.makeConstraintForce(doc, "Kraft")
        con.References = [(obj, [f"Face{i + 1}" for i in load])]
        con.Force = f"{force_n} N"
        con.Direction = (line, ["Edge1"])
        con.Reversed = False
    else:              # senkrecht auf die Fläche drücken: Druck = Kraft / Fläche
        area = sum(solid.Faces[i].Area for i in load)
        con = ObjectsFem.makeConstraintPressure(doc, "Druck")
        con.References = [(obj, [f"Face{i + 1}" for i in load])]
        con.Pressure = f"{force_n / area} MPa"
        con.Reversed = False
    analysis.addObject(con)

    bb = solid.BoundBox
    k_diag, k_thin = MESH_K.get(job.get("mesh", "mittel"), MESH_K["mittel"])
    thinnest = min(d for d in (bb.XLength, bb.YLength, bb.ZLength) if d > 1e-6)
    size = max(min(bb.DiagonalLength / k_diag, thinnest * k_thin), 0.2)
    mesh = ObjectsFem.makeMeshGmsh(doc, "Netz")
    mesh.Shape = obj
    mesh.ElementOrder = "2nd"
    mesh.CharacteristicLengthMax = f"{size} mm"
    # Ohne Mindestgröße verfeinert Gmsh an Rundungen und Schrift endlos (Minuten statt Sekunden)
    mesh.CharacteristicLengthMin = f"{0.3 * size} mm"
    if hasattr(mesh, "MeshSizeFromCurvature"):
        mesh.MeshSizeFromCurvature = 0
    analysis.addObject(mesh)
    doc.recompute()

    t1 = time.time()
    run_gmsh(gmshtools, mesh, int(job.get("mesh_timeout", 120)))
    fm = mesh.FemMesh
    if fm.VolumeCount == 0:
        raise RuntimeError(txt("Das Netz konnte nicht erzeugt werden (Gmsh).", "The mesh could not be created (Gmsh)."))
    say("INFO", txt(f"Netz: {fm.NodeCount} Knoten, {fm.VolumeCount} Elemente, Elementgröße {size:.2f} mm "
                    f"({time.time() - t1:.1f} s)",
                    f"Mesh: {fm.NodeCount} nodes, {fm.VolumeCount} elements, element size {size:.2f} mm "
                    f"({time.time() - t1:.1f} s)"))
    if fm.NodeCount > 400000:
        raise RuntimeError(txt("Das Netz ist zu fein (mehr als 400 000 Knoten). Bitte „grob“ oder „mittel“ wählen.",
                               "The mesh is too fine (more than 400 000 nodes). Please choose “coarse” or “medium”."))

    t2 = time.time()
    fea = ccxtools.FemToolsCcx(analysis, solver)
    fea.purge_results()
    ok = fea.run()
    res = [o for o in doc.Objects if o.isDerivedFrom("Fem::FemResultObject")]
    if not ok or not res or not res[0].vonMises:
        ausgabe = (getattr(fea, "ccx_stdout", "") or "") + (getattr(fea, "ccx_stderr", "") or "")
        low = ausgabe.lower()
        if "zero pivot" in low or "singular" in low or "nonpositive" in low:
            raise RuntimeError(txt("Das Teil ist nicht ausreichend eingespannt und kann sich frei bewegen. "
                                   "Mehr Flächen als Einspannung wählen.",
                                   "The part is not held firmly enough and can move freely. Choose more faces as "
                                   "fixed faces."))
        raise RuntimeError(txt("CalculiX hat kein Ergebnis geliefert. ",
                               "CalculiX did not return a result. ") + ausgabe.strip()[-300:])
    say("INFO", f"CalculiX: {time.time() - t2:.1f} s")
    r = res[0]

    # --- Oberfläche des Volumennetzes (Tetraeder mit 10 Knoten) suchen und in Dreiecke teilen
    node_idx = {n: i for i, n in enumerate(r.NodeNumbers)}
    disp = r.DisplacementVectors
    vm = r.vonMises
    nodes = fm.Nodes
    count, info = {}, {}
    for e in fm.Volumes:
        en = fm.getElementNodes(e)
        if len(en) < 4:
            continue
        c = en[:4]
        mid = {}
        if len(en) >= 10:   # Reihenfolge der Mittelknoten: 12 23 31 14 24 34
            for (a, b), mnode in zip(((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)), en[4:10]):
                mid[frozenset((c[a], c[b]))] = mnode
        for tri, opp in (((0, 1, 2), 3), ((0, 1, 3), 2), ((0, 2, 3), 1), ((1, 2, 3), 0)):
            key = frozenset(c[t] for t in tri)
            count[key] = count.get(key, 0) + 1
            if key not in info:
                info[key] = (tuple(c[t] for t in tri), c[opp], mid)
    P, U, S, T, used = [], [], [], [], {}

    def vid(n):
        i = used.get(n)
        if i is None:
            i = used[n] = len(S)
            p = nodes[n]
            P.extend((r4(p.x), r4(p.y), r4(p.z)))
            j = node_idx.get(n)
            u = disp[j] if j is not None else App.Vector()
            U.extend((round(u.x, 7), round(u.y, 7), round(u.z, 7)))
            S.append(round(float(vm[j]), 3) if j is not None else 0.0)
        return i

    for key, n_ in count.items():
        if n_ != 1:
            continue
        (a, b, c), opp, mid = info[key]
        pa, pb, pc, po = nodes[a], nodes[b], nodes[c], nodes[opp]
        if (pb - pa).cross(pc - pa).dot(po - pa) > 0:   # Normale soll nach außen zeigen
            b, c = c, b
        mab, mbc, mca = (mid.get(frozenset(x)) for x in ((a, b), (b, c), (c, a)))
        if mab and mbc and mca:
            for t in ((a, mab, mca), (mab, b, mbc), (mca, mbc, c), (mab, mbc, mca)):
                T.extend(vid(n) for n in t)
        else:
            T.extend((vid(a), vid(b), vid(c)))

    smax = max(vm)
    imax = vm.index(smax)
    pmax = nodes[r.NodeNumbers[imax]]
    ulen = list(r.DisplacementLengths)
    umax = max(ulen)
    srt = sorted(vm)
    p99 = srt[min(len(srt) - 1, int(0.99 * len(srt)))]
    out = {"P": P, "U": U, "S": S, "T": T,
           "summary": {"vm_max": round(smax, 3), "vm_min": round(min(vm), 3), "vm_p99": round(p99, 3),
                       "vm_max_at": [r4(pmax.x), r4(pmax.y), r4(pmax.z)], "u_max": round(umax, 6),
                       "nodes": fm.NodeCount, "elements": fm.VolumeCount, "element_size": round(size, 3),
                       "volume": r4(solid.Volume), "mass_g": r4(solid.Volume * 1e-9 * float(m.get("rho", 1000)) * 1000),
                       "seconds": round(time.time() - t0, 1)}}
    with open(job["result_out"], "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"))
    if job.get("fcstd_out"):
        try:
            doc.saveAs(job["fcstd_out"])
        except Exception as exc:
            say("WARNING", txt(f"FreeCAD-Datei konnte nicht gespeichert werden: {exc}",
                               f"The FreeCAD file could not be saved: {exc}"))
    say("INFO", txt(f"größte Vergleichsspannung {smax:.2f} N/mm², größte Verschiebung {umax:.4f} mm",
                    f"largest equivalent stress {smax:.2f} N/mm², largest displacement {umax:.4f} mm"))


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    with open(os.environ["NITCAD_FEM_JOB"], encoding="utf-8") as fh:
        job = json.load(fh)
    import FreeCAD as App
    import Part
    try:
        if job["mode"] == "faces":
            export_faces(Part, job)
        else:
            solve(App, Part, job)
    except RuntimeError as exc:
        say("ERROR", str(exc))
        finish(1)
    finish(0)


try:
    main()
except Exception:
    traceback.print_exc()
    finish(3)
