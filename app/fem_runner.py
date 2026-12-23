"""FEM-Rechnung mit FreeCAD (Gmsh + CalculiX). Wird von freecadcmd ausgeführt, nicht von NIT-CAD importiert.

Umgebungsvariable NITCAD_FEM_JOB: Pfad zu einer JSON-Datei mit dem Auftrag.

  mode "faces":  STEP lesen, Flächen einzeln vernetzen → JSON für die Flächenauswahl in der 3D-Ansicht
  mode "solve":  STEP lesen, Randbedingungen und Werkstoff setzen, vernetzen, rechnen → JSON mit Oberflächennetz und
                 analysis "static":   Kräfte → Verschiebungen (U) und Vergleichsspannung (S, von Mises)
                 analysis "modal":    Eigenfrequenzen → je Eigenform Frequenz und Auslenkung (modes)
                 analysis "thermal":  Wärme → Temperatur (temp), mit Einspannung auch U und S

Beide Modi lesen das Teil mit derselben Funktion (load_solid), damit die Flächennummern übereinstimmen.
"""
import json
import os
import re
import shutil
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
def fehlende_bibliothek(gmsh_dir, ablage):
    """Nur Windows: In FreeCAD 26.3 braucht gmsh.dll die Datei libomp140.x86_64.dll, die nur mit Visual Studio kommt
    (github.com/FreeCAD/FreeCAD/issues/34747). Ohne sie startet Gmsh nicht. FreeCADs libomp.dll ist dieselbe
    Bibliothek (LLVM OpenMP) unter anderem Namen: Sie wird unter dem gesuchten Namen nach „ablage“ kopiert.
    Ergebnis: Ordner für das Ende von PATH, oder "" (nichts zu tun oder nicht möglich)."""
    try:
        with open(os.path.join(gmsh_dir, "gmsh.dll"), "rb") as fh:
            treffer = re.search(rb"libomp140\.\w+\.dll", fh.read())
        if not treffer:
            return ""
        name = treffer.group().decode("ascii")
        quelle = os.path.join(gmsh_dir, "libomp.dll")
        if os.path.exists(os.path.join(gmsh_dir, name)) or not os.path.exists(quelle):
            return ""
        ziel = os.path.join(ablage, name)
        alt, neu = os.path.exists(ziel) and os.stat(ziel), os.stat(quelle)
        if not alt or (alt.st_size, int(alt.st_mtime)) != (neu.st_size, int(neu.st_mtime)):
            os.makedirs(ablage, exist_ok=True)
            shutil.copy2(quelle, ziel)
        return ablage
    except OSError:
        return ""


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
    env = dict(os.environ)
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002)   # kein Windows-Fenster, das auf OK wartet
        ordner = fehlende_bibliothek(os.path.dirname(tool.gmsh_bin),
                                     os.path.join(os.path.dirname(os.environ["NITCAD_FEM_JOB"]), "gmsh"))
        if ordner:      # ans Ende: Eine echte libomp140 im System hat Vorrang
            env["PATH"] = env.get("PATH", "") + os.pathsep + ordner
    try:
        p = subprocess.run([tool.gmsh_bin, "-", geo], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout, creationflags=flags, env=env)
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
    if p.returncode & 0xFFFFFFFF in (0xC0000135, 0xC0000139):     # Windows: DLL bzw. Funktion darin fehlt
        raise RuntimeError(txt("Gmsh startet nicht, weil in dieser FreeCAD-Installation eine Programmdatei (DLL) fehlt. "
                               "Abhilfe: FreeCAD 1.1 oder eine neuere FreeCAD-Version verwenden.",
                               "Gmsh does not start because a program file (DLL) is missing in this FreeCAD "
                               "installation. Remedy: use FreeCAD 1.1 or a newer version of FreeCAD."))
    if p.returncode != 0:
        tail = [ln for ln in (p.stdout + p.stderr).splitlines() if "rror" in ln][-2:]
        raise RuntimeError(txt("Das Netz konnte nicht erzeugt werden (Gmsh). ",
                               "The mesh could not be created (Gmsh). ") + " / ".join(tail))
    if hasattr(tool, "update_properties"):
        tool.update_properties()
    else:
        tool.error = False
        tool.read_and_set_new_mesh()


def setze(obj, wert, *namen):
    """Eigenschaft setzen, die je nach FreeCAD-Version anders heißt (z. B. DFlux / DistributedHeatFlux)."""
    for name in namen:
        if name in obj.PropertiesList:
            setattr(obj, name, wert)
            return
    raise RuntimeError(f"FreeCAD: {' / '.join(namen)} ?")


def waehle(obj, name, *werte):
    """Auswahl-Eigenschaft auf den ersten Wert setzen, den diese FreeCAD-Version kennt."""
    kennt = obj.getEnumerationsOfProperty(name)
    setattr(obj, name, next(w for w in werte if w in kennt))


def verschieden(werte):
    """Gleiche Werte um einen winzigen Betrag verschieben: [834.0, 834.0] → [834.0, 834.001]."""
    out = []
    for w in werte:
        while w in out:
            w = round(w + 0.001, 3)
        out.append(w)
    return out


def gleiche_frequenzen_erlauben():
    """FreeCAD 26.3 ordnet die Eigenformen beim Einlesen nach ihrer Frequenz und bricht ab („Values need to be unique“),
    wenn zwei gleich sind, zum Beispiel bei einem quadratischen Balken (er schwingt auf und ab wie hin und her)."""
    try:
        from feminout import importCcxFrdResults as frd
        original = frd.setupPipeline
    except (ImportError, AttributeError):
        return

    def setup(doc, analysis, name, daten, *rest):
        if isinstance(daten, list) and len(daten) > 1 and isinstance(daten[1], list):
            daten = [daten[0], verschieden(daten[1]), *daten[2:]]
        return original(doc, analysis, name, daten, *rest)
    frd.setupPipeline = setup


def pruefe_auftrag(job, nfaces):
    """Flächennummern begrenzen und fehlende Angaben melden. Ergebnis: (Einspannung, Kräfte, Wärmequellen)."""
    def gueltig(nummern):
        return [i for i in nummern if 0 <= i < nfaces]
    art = job.get("analysis", "static")
    fixed = gueltig(job.get("fixed", []))
    loads = [{**k, "faces": gueltig(k["faces"])} for k in job.get("loads", [])] if art == "static" else []
    heat = [{**w, "faces": gueltig(w["faces"])} for w in job.get("heat", [])] if art == "thermal" else []
    loads, heat = [k for k in loads if k["faces"]], [w for w in heat if w["faces"]]
    if art == "static" and not fixed:
        raise RuntimeError(txt("Keine Einspannung gewählt.", "No fixed faces chosen."))
    if art == "static" and not loads:
        raise RuntimeError(txt("Keine Kraftfläche gewählt.", "No load faces chosen."))
    if art == "thermal" and not heat:
        raise RuntimeError(txt("Keine Wärmefläche gewählt.", "No heat faces chosen."))
    if art == "thermal" and not job.get("film") and all(w["kind"] == "power" for w in heat):
        raise RuntimeError(txt("Die Wärme kann nirgends abfließen: eine Kühlung wählen oder eine Fläche mit fester "
                               "Temperatur angeben.",
                               "The heat has nowhere to go: choose a type of cooling or add a face with a fixed "
                               "temperature."))
    return fixed, loads, heat


def flaechen(obj, nummern):
    return [(obj, [f"Face{i + 1}" for i in nummern])]


def kraefte(ObjectsFem, App, Part, doc, analysis, obj, loads):
    for nr, k in enumerate(loads, 1):
        if k.get("direction"):      # Kraft in eine feste Richtung
            line = doc.addObject("Part::Feature", f"Kraftrichtung{nr}")
            line.Shape = Part.makeLine(App.Vector(0, 0, 0), App.Vector(*k["direction"]))
            con = ObjectsFem.makeConstraintForce(doc, f"Kraft{nr}")
            con.References = flaechen(obj, k["faces"])
            con.Force = f"{float(k['force'])} N"
            con.Direction = (line, ["Edge1"])
        else:                       # senkrecht auf die Fläche drücken: Druck = Kraft / Fläche
            area = sum(obj.Shape.Faces[i].Area for i in k["faces"])
            con = ObjectsFem.makeConstraintPressure(doc, f"Druck{nr}")
            con.References = flaechen(obj, k["faces"])
            con.Pressure = f"{float(k['force']) / area} MPa"
        con.Reversed = False
        analysis.addObject(con)


def waerme(ObjectsFem, doc, analysis, obj, heat, fixed, ambient, film):
    """Feste Temperaturen (°C), Heizleistungen (W) und Kühlung (film in W/(m²·K)) an allen nicht gewählten Flächen."""
    start = ObjectsFem.makeConstraintInitialTemperature(doc, "Anfangstemperatur")
    setze(start, f"{ambient + 273.15} K", "InitialTemperature", "initialTemperature")
    analysis.addObject(start)
    for nr, w in enumerate(heat, 1):
        if w["kind"] == "temp":
            con = ObjectsFem.makeConstraintTemperature(doc, f"Temperatur{nr}")
            con.References = flaechen(obj, w["faces"])
            con.ConstraintType = "Temperature"
            con.Temperature = f"{float(w['value']) + 273.15} K"
        else:
            area = sum(obj.Shape.Faces[i].Area for i in w["faces"])       # mm²
            con = ObjectsFem.makeConstraintHeatflux(doc, f"Heizleistung{nr}")
            con.References = flaechen(obj, w["faces"])
            waehle(con, "ConstraintType", "Flux", "DFlux")
            setze(con, f"{float(w['value']) / (area * 1e-6)} W/m^2", "DistributedHeatFlux", "DFlux")
        analysis.addObject(con)
    belegt = {i for w in heat for i in w["faces"]} | set(fixed)
    frei = [i for i in range(len(obj.Shape.Faces)) if i not in belegt]
    if film and frei:
        con = ObjectsFem.makeConstraintHeatflux(doc, "Kuehlung")
        con.References = flaechen(obj, frei)
        waehle(con, "ConstraintType", "Convection")
        con.AmbientTemp = f"{ambient + 273.15} K"
        con.FilmCoef = f"{float(film)} W/m^2/K"
        analysis.addObject(con)


def solve(App, Part, job):
    import ObjectsFem
    from femmesh import gmshtools
    from femtools import ccxtools

    t0 = time.time()
    solid = load_solid(Part, job["step"])
    art = job.get("analysis", "static")
    fixed, loads, heat = pruefe_auftrag(job, len(solid.Faces))

    doc = App.newDocument("FEM")
    obj = doc.addObject("Part::Feature", "Teil")
    obj.Shape = solid
    doc.recompute()

    analysis = ObjectsFem.makeAnalysis(doc, "Analyse")
    solver = ObjectsFem.makeSolverCalculiXCcxTools(doc, "CalculiX")
    solver.WorkingDir = job["work_dir"]
    solver.SplitInputWriter = False
    solver.AnalysisType = {"static": "static", "modal": "frequency", "thermal": "thermomech"}[art]
    # FreeCAD bis 1.1: Text "linear"/"nonlinear"; ab 26.3: Ja/Nein (False = linear)
    try:
        solver.GeometricalNonlinearity = "linear"
    except TypeError:
        solver.GeometricalNonlinearity = False
    solver.ThermoMechSteadyState = art == "thermal"      # Wärme: Endzustand, nicht der zeitliche Verlauf
    if art == "thermal":      # ohne Einspannung nur die Temperaturen, mit Einspannung auch Wärmespannungen
        solver.ThermoMechType = "coupled" if fixed else "pure heat transfer"
    if art == "modal":
        # frei schwebend: 6 „Schwingungen“ mit 0 Hz sind nur Verschieben und Drehen. Sie werden mitgezählt, aber nicht
        # ausgegeben (untere Grenze 1 Hz).
        solver.EigenmodesCount = int(job.get("modes", 6)) + (0 if fixed else 6)
        solver.EigenmodeLowLimit = "1 Hz"
        solver.EigenmodeHighLimit = "1e9 Hz"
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
    if art == "thermal":
        d["ThermalConductivity"] = f"{m['k']} W/m/K"
        d["ThermalExpansionCoefficient"] = f"{m['alpha']} m/m/K"
        d["SpecificHeat"] = f"{m['c']} J/kg/K"
    mat.Material = d
    analysis.addObject(mat)

    if fixed:
        fix = ObjectsFem.makeConstraintFixed(doc, "Einspannung")
        fix.References = flaechen(obj, fixed)
        analysis.addObject(fix)
    kraefte(ObjectsFem, App, Part, doc, analysis, obj, loads)
    if art == "thermal":
        waerme(ObjectsFem, doc, analysis, obj, heat, fixed, float(job.get("ambient", 20)), job.get("film", 0))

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

    gleiche_frequenzen_erlauben()
    fea = ccxtools.FemToolsCcx(analysis, solver)
    for gerade in (False, True):
        t1 = time.time()
        if gerade:      # grobes Netz an Bohrungen: gekrümmte Kanten verdrehen Elemente, gerade nicht
            say("INFO", txt("Netz mit verzerrten Elementen, neuer Versuch mit geraden Kanten",
                            "Mesh with distorted elements, trying again with straight edges"))
            mesh.SecondOrderLinear = True
        run_gmsh(gmshtools, mesh, int(job.get("mesh_timeout", 120)))
        fm = mesh.FemMesh
        if fm.VolumeCount == 0:
            raise RuntimeError(txt("Das Netz konnte nicht erzeugt werden (Gmsh).",
                                   "The mesh could not be created (Gmsh)."))
        say("INFO", txt(f"Netz: {fm.NodeCount} Knoten, {fm.VolumeCount} Elemente, Elementgröße {size:.2f} mm "
                        f"({time.time() - t1:.1f} s)",
                        f"Mesh: {fm.NodeCount} nodes, {fm.VolumeCount} elements, element size {size:.2f} mm "
                        f"({time.time() - t1:.1f} s)"))
        if fm.NodeCount > 400000:
            raise RuntimeError(txt("Das Netz ist zu fein (mehr als 400 000 Knoten). Bitte „grob“ oder „mittel“ wählen.",
                                   "The mesh is too fine (more than 400 000 nodes). Please choose “coarse” or "
                                   "“medium”."))
        t2 = time.time()
        fea.purge_results()
        ok = fea.run()
        ausgabe = (getattr(fea, "ccx_stdout", "") or "") + (getattr(fea, "ccx_stderr", "") or "")
        low = ausgabe.lower()
        verzerrt = "nonpositive jacobian" in low
        if ok or not verzerrt:
            break

    res = [o for o in doc.Objects if o.isDerivedFrom("Fem::FemResultObject")]
    if not ok or not res:
        if verzerrt:
            raise RuntimeError(txt("Das Netz ist für dieses Teil zu grob (verzerrte Elemente an Rundungen oder "
                                   "Bohrungen). Bitte ein feineres Netz wählen.",
                                   "The mesh is too coarse for this part (distorted elements at curves or holes). "
                                   "Please choose a finer mesh."))
        if "zero pivot" in low or "singular" in low or "nonpositive" in low:
            raise RuntimeError(txt("Das Teil ist nicht ausreichend eingespannt und kann sich frei bewegen. "
                                   "Mehr Flächen als Einspannung wählen.",
                                   "The part is not held firmly enough and can move freely. Choose more faces as "
                                   "fixed faces."))
        raise RuntimeError(txt("CalculiX hat kein Ergebnis geliefert. ",
                               "CalculiX did not return a result. ") + ausgabe.strip()[-300:])
    say("INFO", f"CalculiX: {time.time() - t2:.1f} s")
    P, T, nummern = oberflaeche(fm)
    out = {"P": P, "T": T}
    summ = {"kind": art, "nodes": fm.NodeCount, "elements": fm.VolumeCount, "element_size": round(size, 3),
            "volume": r4(solid.Volume), "mass_g": r4(solid.Volume * 1e-9 * float(m.get("rho", 1000)) * 1000)}
    if art == "modal":
        out["modes"] = eigenformen(res, nummern, int(job.get("modes", 6)))
        if not out["modes"]:
            raise RuntimeError(txt("Es wurden keine Eigenfrequenzen gefunden.", "No natural frequencies were found."))
        summ["freqs"] = [f["f"] for f in out["modes"]]
        text = txt("Eigenfrequenzen: ", "natural frequencies: ") + ", ".join(f"{f:.1f} Hz" for f in summ["freqs"])
    else:
        r = res[-1]           # Wärme: letzter Zeitschritt = Endzustand
        texte = []
        if art == "static" or fixed:
            texte.append(festigkeit(r, fm, nummern, out, summ))
        if art == "thermal":
            texte.append(temperaturen(r, fm, nummern, out, summ))
        text = ", ".join(texte)
    out["summary"] = summ
    summ["seconds"] = round(time.time() - t0, 1)
    with open(job["result_out"], "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"))
    if job.get("fcstd_out"):
        try:
            doc.saveAs(job["fcstd_out"])
        except Exception as exc:
            say("WARNING", txt(f"FreeCAD-Datei konnte nicht gespeichert werden: {exc}",
                               f"The FreeCAD file could not be saved: {exc}"))
    say("INFO", text)


# ------------------------------------------------------------------ Ergebnisse
def oberflaeche(fm):
    """Oberfläche des Volumennetzes (Tetraeder mit 10 Knoten), je Fläche vier Dreiecke.
    Ergebnis: Punkte, Dreiecke und zu jedem Punkt seine Knotennummer."""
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
    P, T, nummern, used = [], [], [], {}

    def vid(n):
        i = used.get(n)
        if i is None:
            i = used[n] = len(nummern)
            nummern.append(n)
            p = nodes[n]
            P.extend((r4(p.x), r4(p.y), r4(p.z)))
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
    return P, T, nummern


def festigkeit(r, fm, nummern, out, summ):
    vm, disp = r.vonMises, r.DisplacementVectors
    if not vm:
        raise RuntimeError(txt("CalculiX hat keine Spannungen geliefert.", "CalculiX did not return any stresses."))
    idx = {n: i for i, n in enumerate(r.NodeNumbers)}
    out["U"] = [round(w, 7) for n in nummern for w in (tuple(disp[idx[n]]) if n in idx else (0, 0, 0))]
    out["S"] = [round(float(vm[idx[n]]), 3) if n in idx else 0.0 for n in nummern]
    smax, umax = max(vm), max(r.DisplacementLengths)
    ort = fm.Nodes[r.NodeNumbers[vm.index(smax)]]
    srt = sorted(vm)
    summ.update(vm_max=round(smax, 3), vm_min=round(srt[0], 3),
                vm_p99=round(srt[min(len(srt) - 1, int(0.99 * len(srt)))], 3),
                vm_max_at=[r4(ort.x), r4(ort.y), r4(ort.z)], u_max=round(umax, 6))
    return txt(f"größte Vergleichsspannung {smax:.2f} N/mm², größte Verschiebung {umax:.4f} mm",
               f"largest equivalent stress {smax:.2f} N/mm², largest displacement {umax:.4f} mm")


def temperaturen(r, fm, nummern, out, summ):
    temp = [t - 273.15 for t in r.Temperature]
    if not temp:
        raise RuntimeError(txt("CalculiX hat keine Temperaturen geliefert.", "CalculiX did not return temperatures."))
    idx = {n: i for i, n in enumerate(r.NodeNumbers)}
    out["temp"] = [round(temp[idx[n]], 3) if n in idx else 0.0 for n in nummern]
    tmax, tmin = max(temp), min(temp)
    ort = fm.Nodes[r.NodeNumbers[temp.index(tmax)]]
    summ.update(t_max=round(tmax, 2), t_min=round(tmin, 2), t_max_at=[r4(ort.x), r4(ort.y), r4(ort.z)])
    return txt(f"Temperatur {tmin:.1f} bis {tmax:.1f} °C", f"temperature {tmin:.1f} to {tmax:.1f} °C")


def eigenformen(res, nummern, anzahl):
    """Frequenz und Schwingungsform je Eigenform, Auslenkung auf 1 normiert (die wirkliche hängt von der Anregung ab).
    Formen nahe 0 Hz sind Bewegungen des ganzen Teils und fallen weg."""
    formen = []
    for r in sorted(res, key=lambda o: o.Eigenmode):
        gross = max(r.DisplacementLengths, default=0)
        f = float(r.EigenmodeFrequency)
        if f < 1.0 or gross <= 0 or len(formen) >= anzahl:
            continue
        idx = {n: i for i, n in enumerate(r.NodeNumbers)}
        disp = r.DisplacementVectors
        formen.append({"f": round(f, 2),
                       "U": [round(w / gross, 5) for n in nummern
                             for w in (tuple(disp[idx[n]]) if n in idx else (0, 0, 0))]})
    return formen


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


if "NITCAD_FEM_JOB" in os.environ:      # ohne Auftrag (Tests) nur die Funktionen bereitstellen
    try:
        main()
    except Exception:
        traceback.print_exc()
        finish(3)
