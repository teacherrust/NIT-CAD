"""Technische Zeichnung: Vorderansicht, Draufsicht und Seitenansicht von links mit Maßen – als PDF.

Anordnung nach DIN ISO 5456-2, Projektionsmethode 1 (in Europa üblich): Vorderansicht oben links, die Draufsicht
darunter, die Seitenansicht von links rechts daneben. Blatt A4 quer mit Rahmen und Schriftfeld, Maßstab nach
DIN ISO 5455 (2:1, 1:1, 1:2 …), Linien nach DIN ISO 128: sichtbare Kanten breit, verdeckte Kanten gestrichelt,
Mittellinien strichpunktiert.

Woher die Kanten kommen:
- **Dreiecksnetz** (jeder Reiter, aus der STL-Datei): Knickkanten (zwei Flächen stoßen mit mehr als 31°
  aneinander) und Umrisskanten (eine Nachbarfläche zeigt zum Betrachter, die andere nicht). Ob ein Stück einer
  Kante sichtbar ist, wird an Stichproben gegen die vorderen Dreiecke geprüft.
- **FreeCAD** (Reiter FreeCAD, genau): zeichnung_runner.py rechnet in freecadcmd mit TechDraw.projectEx die
  sichtbaren und verdeckten Kanten aus der STEP-Datei; freecad_einsetzen() übernimmt sie.

Kreise (für Ø-Maße und Mittellinien) werden immer im Netz gesucht: geschlossene, ebene Kantenzüge quer zur
Blickrichtung, deren Ecken auf einem Kreis liegen. Zeigen die Wände zur Achse hin, ist es eine Bohrung; hat sie
einen Boden, ist es ein Sackloch mit Tiefe.

Bemaßt werden (massplan):
- die Gesamtmaße: Breite und Höhe in der Vorderansicht, Tiefe in der Seitenansicht,
- die Lage der Bohrungen in der Ansicht, in der sie rund sind, als Maßkette von der linken bzw. unteren Kante,
- Stufen im Umriss (achsparallele Kanten, z. B. Plattendicke), jede Koordinate des Teils nur einmal,
- die Durchmesser, gleiche zusammengefasst („6× Ø10, 40 tief“).
Drei und mehr gleiche Abstände in einer Kette werden zu einer Teilung („7× 15 (=105)“).
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

import laser
from laser import Dreieck, Kontur, Punkt, Punkt3
from sprache import DATUM, dezimal, kuerzel, t

# Ansicht → (Achse nach rechts, Achse nach oben, Achse zum Betrachter), je (Achse, Vorzeichen); 0 = x, 1 = y, 2 = z
SICHT = {"vorn": ((0, 1), (2, 1), (1, -1)),     # Blick in +y, Betrachter vorn
         "oben": ((0, 1), (1, 1), (2, 1)),      # Blick von oben
         "links": ((1, -1), (2, 1), (0, -1))}    # Blick von links in +x
NAMEN = {"vorn": t("Vorderansicht", "Front view"), "oben": t("Draufsicht", "Top view"),
         "links": t("Seitenansicht von links", "View from the left")}
TIEF = t("tief", "deep")                 # Bohrungen: „Ø5, 10 tief“
RICHTUNG = {"vorn": (0, -1, 0), "oben": (0, 0, 1), "links": (-1, 0, 0)}   # zum Betrachter (für FreeCAD)
COS_KNICK = math.cos(math.radians(31))   # flacher ist eine Rundung (Facetten), kein Knick

A4 = (297.0, 210.0)                      # quer, mm
RAHMEN = (20.0, 10.0, 287.0, 200.0)      # links 20 mm Heftrand, sonst 10 mm
SCHRIFTFELD = (177.0, 168.0, 287.0, 200.0)
MASSSTAEBE = (10.0, 5.0, 2.0, 1.0, 0.5, 0.2, 0.1, 0.05, 0.02, 0.01)
MASSLINIE = 10.0        # Abstand der ersten Maßlinie vom Teil
REIHE = 7.0             # Abstand weiterer Maßlinien voneinander
EBENE = 4.5             # Maßzahl, die nicht neben die vorige passt, rückt so weit von der Maßlinie weg
TEXT_MM = 3.5           # Schrifthöhe der Maßzahlen
BREIT, SCHMAL = 0.5, 0.25
MAX_STUFEN = 5          # mehr Stufen in einer Richtung: wohl Schrift oder Muster – dann keine Stufenmaße
WINKEL_SIN = math.sin(math.radians(0.5))      # so schräg darf eine „achsparallele“ Kante sein

# Wo die Maßketten liegen: (Ansicht, Richtung) → Seite. u = waagerecht messen, v = senkrecht
SEITEN = {("vorn", "u"): "unten", ("vorn", "v"): "links", ("oben", "u"): "unten", ("oben", "v"): "links",
          ("links", "u"): "unten", ("links", "v"): "rechts"}
GESAMT = (("vorn", "u"), ("vorn", "v"), ("links", "u"))        # Breite, Höhe, Tiefe
VORRANG = {0: ("vorn", "oben"), 1: ("oben", "links"), 2: ("vorn", "links")}   # Stufen in x, y, z bemaßt …


class ZeichnungFehler(Exception):
    pass


# ---------------------------------------------------------------------- Daten

@dataclass
class Kreis:
    u: float
    v: float
    r: float
    achse: tuple[Punkt3, Punkt3]          # Mittelachse im Raum: für Mittellinien in den anderen Ansichten
    loch: bool = False                    # Bohrung (sonst Zapfen oder runde Außenform)
    tiefe: float | None = None            # Sackloch: Tiefe in mm


@dataclass
class Ansicht:
    sichtbar: list[Kontur] = field(default_factory=list)
    verdeckt: list[Kontur] = field(default_factory=list)
    kreise: list[Kreis] = field(default_factory=list)
    grenzen: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)    # umin, vmin, umax, vmax
    umriss: list[Kontur] = field(default_factory=list)                  # wie ein Schatten: für Stufenmaße


@dataclass
class Zeichnung:
    ansichten: dict[str, Ansicht]
    lo: Punkt3
    hi: Punkt3
    titel: str = ""
    name: str = ""
    klasse: str = ""
    datum: str = field(default_factory=lambda: time.strftime(DATUM[kuerzel()]))
    quelle: str = "netz"                   # "netz" oder "freecad"
    verdeckte: bool = True                 # verdeckte Kanten zeichnen

    @property
    def masse(self) -> tuple[float, float, float]:
        """Breite (x), Tiefe (y), Höhe (z) in mm."""
        return tuple(self.hi[k] - self.lo[k] for k in range(3))


def projiziere(p: Punkt3, key: str) -> tuple[float, float, float]:
    (au, su), (av, sv), (aw, sw) = SICHT[key]
    return p[au] * su, p[av] * sv, p[aw] * sw


def _grenzen(lo: Punkt3, hi: Punkt3, key: str) -> tuple[float, float, float, float]:
    a = projiziere(lo, key)
    b = projiziere(hi, key)
    return min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])


def zahl(v: float) -> str:
    """Maßzahl: höchstens zwei Nachkommastellen, auf Deutsch mit Komma."""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return dezimal("0" if s in ("-0", "") else s)


def massstab_text(s: float) -> str:
    return f"{s:g}:1" if s >= 1 else f"1:{round(1 / s):g}"


# ---------------------------------------------------------------------- Dreiecksnetz

@dataclass
class Netz:
    punkte: list[Punkt3]
    dreiecke: list[tuple[int, int, int]]
    normalen: list[Punkt3]
    kanten: dict[tuple[int, int], list[int]]     # (kleinere, größere Ecke) → Dreiecke an dieser Kante
    knicke: set[tuple[int, int]]                 # Kanten, an denen die Flächen abknicken (und offene Ränder)


def netz(dreiecke: list[Dreieck]) -> Netz:
    """Gleiche Ecken zusammenfassen, Nachbarschaften und Knickkanten bestimmen."""
    nummer: dict[tuple[int, int, int], int] = {}
    punkte: list[Punkt3] = []
    tris: list[tuple[int, int, int]] = []
    normalen: list[Punkt3] = []

    def nr(p: Punkt3) -> int:
        k = (round(p[0] * 1e4), round(p[1] * 1e4), round(p[2] * 1e4))
        i = nummer.get(k)
        if i is None:
            i = nummer[k] = len(punkte)
            punkte.append(p)
        return i

    for a, b, c in dreiecke:
        i, j, k = nr(a), nr(b), nr(c)
        if i == j or j == k or i == k:
            continue
        pa, pb, pc = punkte[i], punkte[j], punkte[k]
        ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
        vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        laenge = math.sqrt(nx * nx + ny * ny + nz * nz)
        if laenge < 1e-12:
            continue
        tris.append((i, j, k))
        normalen.append((nx / laenge, ny / laenge, nz / laenge))
    kanten: dict[tuple[int, int], list[int]] = {}
    for t, (i, j, k) in enumerate(tris):
        for a, b in ((i, j), (j, k), (k, i)):
            kanten.setdefault((a, b) if a < b else (b, a), []).append(t)
    knicke = set()
    for e, ts in kanten.items():
        if len(ts) != 2:
            knicke.add(e)
        else:
            n1, n2 = normalen[ts[0]], normalen[ts[1]]
            if n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2] < COS_KNICK:
                knicke.add(e)
    return Netz(punkte, tris, normalen, kanten, knicke)


def _kanten_netz(n: Netz, key: str, diag: float) -> tuple[list[tuple[Punkt, Punkt]], list[tuple[Punkt, Punkt]]]:
    """Sichtbare und verdeckte Kantenstücke einer Ansicht (2D)."""
    P = [projiziere(p, key) for p in n.punkte]
    aw, sw = SICHT[key][2]
    vorn = [nn[aw] * sw > 1e-6 for nn in n.normalen]
    eps = max(1e-4 * diag, 1e-5)

    # vordere Dreiecke in ein Gitter einsortieren: verdecken können nur sie
    us = [p[0] for p in P]
    vs = [p[1] for p in P]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    g = 96
    du_z = (u1 - u0) / g or 1.0
    dv_z = (v1 - v0) / g or 1.0
    zellen: list[list[tuple]] = [[] for _ in range(g * g)]
    for t, (i, j, k) in enumerate(n.dreiecke):
        if not vorn[t]:
            continue
        (x1, y1, w1), (x2, y2, w2), (x3, y3, w3) = P[i], P[j], P[k]
        det = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
        if abs(det) < 1e-14:
            continue
        xa, xb = min(x1, x2, x3), max(x1, x2, x3)
        ya, yb = min(y1, y2, y3), max(y1, y2, y3)
        eintrag = (xa, xb, ya, yb, max(w1, w2, w3), x3, y3, (y2 - y3) / det, (x3 - x2) / det,
                   (y3 - y1) / det, (x1 - x3) / det, w1 - w3, w2 - w3, w3, t)
        for gj in range(min(g - 1, int((ya - v0) / dv_z)), min(g - 1, int((yb - v0) / dv_z)) + 1):
            for gi in range(min(g - 1, int((xa - u0) / du_z)), min(g - 1, int((xb - u0) / du_z)) + 1):
                zellen[gj * g + gi].append(eintrag)

    def verdeckt(u: float, v: float, w: float, eigene: list[int]) -> bool:
        gi = min(g - 1, max(0, int((u - u0) / du_z)))
        gj = min(g - 1, max(0, int((v - v0) / dv_z)))
        for xa, xb, ya, yb, wmax, x3, y3, a1, b1, a2, b2, w13, w23, w3, t in zellen[gj * g + gi]:
            if wmax <= w + eps or u < xa or u > xb or v < ya or v > yb:
                continue
            dx, dy = u - x3, v - y3
            l1 = a1 * dx + b1 * dy
            if l1 < -1e-9:
                continue
            l2 = a2 * dx + b2 * dy
            if l2 < -1e-9 or l1 + l2 > 1 + 1e-9:
                continue
            if w3 + l1 * w13 + l2 * w23 > w + eps and t not in eigene:
                return True
        return False

    schritt = diag / 80
    sichtbar: list[tuple[Punkt, Punkt]] = []
    versteckt: list[tuple[Punkt, Punkt]] = []
    for (i, j), ts in n.kanten.items():
        if len(ts) == 2 and (i, j) not in n.knicke and vorn[ts[0]] == vorn[ts[1]]:
            continue                                   # weder Knick noch Umriss
        a, b = P[i], P[j]
        du, dv, dw = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        laenge = math.hypot(du, dv)
        if laenge < 1e-6:
            continue                                   # Kante zeigt auf den Betrachter: nur ein Punkt

        def zu(t: float) -> bool:
            return verdeckt(a[0] + t * du, a[1] + t * dv, a[2] + t * dw, ts)

        anzahl = max(2, min(200, math.ceil(laenge / schritt)))
        proben = [(k + 0.5) / anzahl for k in range(anzahl)]
        zustand = [zu(t) for t in proben]
        teile, stellen = [zustand[0]], [0.0]
        for k in range(1, anzahl):
            if zustand[k] != zustand[k - 1]:            # Wechsel: Stelle genauer suchen
                lo_t, hi_t = proben[k - 1], proben[k]
                for _ in range(8):
                    m = (lo_t + hi_t) / 2
                    if zu(m) == zustand[k - 1]:
                        lo_t = m
                    else:
                        hi_t = m
                stellen.append((lo_t + hi_t) / 2)
                teile.append(zustand[k])
        stellen.append(1.0)
        for k, z in enumerate(teile):
            t0, t1 = stellen[k], stellen[k + 1]
            seg = ((a[0] + t0 * du, a[1] + t0 * dv), (a[0] + t1 * du, a[1] + t1 * dv))
            (versteckt if z else sichtbar).append(seg)
    return sichtbar, versteckt


def _ohne_ueberdeckte(verdeckt: list[tuple[Punkt, Punkt]], sichtbar: list[tuple[Punkt, Punkt]],
                      tol: float) -> list[tuple[Punkt, Punkt]]:
    """Verdeckte Stücke weglassen, die genau unter einer sichtbaren Kante liegen (z. B. die Rückseite eines
    Quaders hinter seinem Umriss): Man sähe sie ohnehin nicht, sie machen nur die Datei größer."""
    if not verdeckt or not sichtbar:
        return verdeckt
    zelle = max(tol * 100, 1e-3)
    raster: dict[tuple[int, int], list[tuple[Punkt, Punkt]]] = {}
    for a, b in sichtbar:
        i0, i1 = math.floor((min(a[0], b[0]) - tol) / zelle), math.floor((max(a[0], b[0]) + tol) / zelle)
        j0, j1 = math.floor((min(a[1], b[1]) - tol) / zelle), math.floor((max(a[1], b[1]) + tol) / zelle)
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                raster.setdefault((i, j), []).append((a, b))

    def auf_sichtbarer(p: Punkt) -> bool:
        for a, b in raster.get((math.floor(p[0] / zelle), math.floor(p[1] / zelle)), ()):
            dx, dy = b[0] - a[0], b[1] - a[1]
            ll = dx * dx + dy * dy
            t = 0.0 if ll == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll))
            if math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy) <= tol:
                return True
        return False

    return [(a, b) for a, b in verdeckt
            if not all(auf_sichtbarer((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))) for t in (0.1, 0.5, 0.9))]


def _linien(segmente: list[tuple[Punkt, Punkt]]) -> list[Kontur]:
    """Kantenstücke zu Linienzügen verbinden (damit Strichlinien durchlaufen) und gerade Stücke zusammenfassen."""
    return [laser._vereinfachen(k) for k in laser._verketten(segmente)]


def _kreis_fit(pts: list[Punkt]) -> tuple[float, float, float] | None:
    """Kreis durch die Punkte (kleinste Quadrate) → (Mitte u, Mitte v, Radius), wenn alle Punkte draufliegen."""
    n = len(pts)
    mu = sum(p[0] for p in pts) / n
    mv = sum(p[1] for p in pts) / n
    suu = suv = svv = suuu = svvv = suvv = svuu = 0.0
    for x, y in pts:
        u, v = x - mu, y - mv
        suu += u * u
        svv += v * v
        suv += u * v
        suuu += u * u * u
        svvv += v * v * v
        suvv += u * v * v
        svuu += v * u * u
    det = suu * svv - suv * suv
    if abs(det) < 1e-12:
        return None
    bu = (suuu + suvv) / 2
    bv = (svvv + svuu) / 2
    cu = (bu * svv - bv * suv) / det
    cv = (bv * suu - bu * suv) / det
    r = math.sqrt(cu * cu + cv * cv + (suu + svv) / n)
    cu, cv = cu + mu, cv + mv
    if r < 1e-3 or max(abs(math.hypot(x - cu, y - cv) - r) for x, y in pts) > 0.01 * r + 0.002:
        return None
    return cu, cv, r


def _kreis_art(n: Netz, kanten: list[tuple[int, int]], cu: float, cv: float, r: float,
               key: str) -> tuple[int, bool]:
    """Was liegt an einem Kreis? → (Stimmen für Bohrung, hat einen Boden).
    Bohrung: Die Wand-Dreiecke zeigen zur Achse hin (bei einem Zapfen nach außen). Boden: Ein flaches Dreieck an
    der Kreiskante liegt innerhalb des Kreises (bei einer Durchgangsbohrung liegt die Fläche außen herum)."""
    (au, su), (av, sv), (aw, _sw) = SICHT[key]
    stimmen, boden = 0, False
    for i, j in kanten:
        p, q = n.punkte[i], n.punkte[j]
        du, dv = (p[au] + q[au]) / 2 * su - cu, (p[av] + q[av]) / 2 * sv - cv
        d = math.hypot(du, dv)
        if d < 1e-9 or abs(d - r) > 0.05 * r + 0.01:
            continue
        for t in n.kanten.get((i, j) if i < j else (j, i), ()):
            nn = n.normalen[t]
            if abs(nn[aw]) < 0.5:                            # Wand
                stimmen += 1 if nn[au] * su * du + nn[av] * sv * dv < 0 else -1
            else:                                            # Deckel oder Boden
                ecken = [n.punkte[x] for x in n.dreiecke[t]]
                mu = sum(e[au] for e in ecken) / 3 * su - cu
                mv = sum(e[av] for e in ecken) / 3 * sv - cv
                if math.hypot(mu, mv) < r * 0.999:
                    boden = True
    return stimmen, boden


def _kreise(n: Netz, key: str) -> list[Kreis]:
    """Kreise quer zur Blickrichtung: geschlossene Knick-Kantenzüge auf gleicher Tiefe mit Ecken auf einem Kreis.
    Gleiche Kreise auf verschiedenen Tiefen (oben und unten an einer Bohrung) ergeben einen Kreis mit Achse."""
    (au, su), (av, sv), (aw, _sw) = SICHT[key]
    ebenen: dict[int, list[tuple[Punkt, Punkt]]] = {}
    kanten: dict[int, list[tuple[int, int]]] = {}
    for i, j in n.knicke:
        p, q = n.punkte[i], n.punkte[j]
        if abs(p[aw] - q[aw]) > 1e-3:
            continue
        stufe = round(p[aw] * 100)
        ebenen.setdefault(stufe, []).append(((p[au] * su, p[av] * sv), (q[au] * su, q[av] * sv)))
        kanten.setdefault(stufe, []).append((i, j))
    gruppen: dict[tuple[int, int, int], list] = {}
    for stufe, segs in ebenen.items():
        for k in laser._verketten(segs):
            if not k.geschlossen or len(k.punkte) < 7:
                continue
            fit = _kreis_fit(k.punkte)
            if fit:
                cu, cv, r = fit
                eintrag = gruppen.setdefault((round(cu * 50), round(cv * 50), round(r * 50)), [cu, cv, r, []])
                eintrag[3].append((stufe / 100, *_kreis_art(n, kanten[stufe], cu, cv, r, key)))
    kreise = []
    for cu, cv, r, stufen in gruppen.values():
        tiefen = [w for w, _st, _bo in stufen]
        enden = []
        for w in (min(tiefen), max(tiefen)):
            p = [0.0, 0.0, 0.0]
            p[au], p[av], p[aw] = cu * su, cv * sv, w
            enden.append((p[0], p[1], p[2]))
        loch = sum(st for _w, st, _bo in stufen) > 0
        sackloch = loch and len(stufen) >= 2 and any(bo for _w, _st, bo in stufen)
        tiefe = max(tiefen) - min(tiefen) if sackloch else None
        kreise.append(Kreis(cu, cv, r, (enden[0], enden[1]), loch, tiefe))
    kreise.sort(key=lambda c: (-c.r, c.u, c.v))
    return kreise


def _umriss(n: Netz, key: str) -> list[Kontur]:
    """Umriss der Ansicht wie ein Schatten: Vereinigung der Dreiecke, die zum Betrachter zeigen (mit Löchern)."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QPainterPath, QPolygonF
    aw, sw = SICHT[key][2]
    P = [projiziere(p, key) for p in n.punkte]
    # Nur der Rand der zugewandten Flächen zählt: Innere Kanten heben sich auf (a→b gegen b→a). Die übrigen
    # gerichteten Kanten ergeben dieselbe Windungszahl wie alle Dreiecke zusammen, egal wie man sie zu Ringen
    # verkettet – Qt muss aber viel weniger vereinigen.
    netto: dict[tuple[int, int], int] = {}
    for t, (i, j, k) in enumerate(n.dreiecke):
        if n.normalen[t][aw] * sw > 1e-6:
            for a, b in ((i, j), (j, k), (k, i)):
                if netto.get((b, a)):
                    netto[(b, a)] -= 1
                else:
                    netto[(a, b)] = netto.get((a, b), 0) + 1
    weiter: dict[int, list[int]] = {}
    for (a, b), anzahl in netto.items():
        weiter.setdefault(a, []).extend([b] * anzahl)
    weg = QPainterPath()
    weg.setFillRule(Qt.FillRule.WindingFill)
    for start in list(weiter):
        while weiter.get(start):
            ring, v = [start], weiter[start].pop()
            while v != start and weiter.get(v):
                ring.append(v)
                v = weiter[v].pop()
            pts = [QPointF(P[i][0], P[i][1]) for i in ring]
            weg.addPolygon(QPolygonF(pts + pts[:1]))
    konturen = []
    for poly in weg.simplified().toSubpathPolygons():
        pts = [(q.x(), q.y()) for q in poly]
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        k = laser._vereinfachen(Kontur(pts, True))
        if len(k.punkte) >= 3 and abs(k.flaeche()) > 1e-6:
            konturen.append(k)
    return konturen


def aus_netz(dreiecke: list[Dreieck], titel: str = "") -> Zeichnung:
    """Zeichnung aus dem Dreiecksnetz (STL) – für jeden Reiter."""
    if not dreiecke:
        raise ZeichnungFehler(t("Das Modell ist leer.", "The model is empty."))
    n = netz(dreiecke)
    if not n.dreiecke:
        raise ZeichnungFehler(t("Das Modell hat keine Flächen.", "The model has no faces."))
    lo, hi = laser.grenzen(dreiecke)
    diag = math.dist(lo, hi) or 1.0
    ansichten = {}
    for key in SICHT:
        sicht, verd = _kanten_netz(n, key, diag)
        verd = _ohne_ueberdeckte(verd, sicht, 2e-4 * diag)
        ansichten[key] = Ansicht(_linien(sicht), _linien(verd), _kreise(n, key), _grenzen(lo, hi, key),
                                 _umriss(n, key))
    return Zeichnung(ansichten, lo, hi, titel)


# ---------------------------------------------------------------------- FreeCAD (genau)

RUNNER = Path(__file__).with_name("zeichnung_runner.py")


def freecad_kanten(cmd: list[str], step: Path, arbeit: Path, timeout_s: int = 120) -> dict:
    """zeichnung_runner.py in freecadcmd ausführen → Kanten je Ansicht (Koordinaten wie bei TechDraw)."""
    arbeit.mkdir(parents=True, exist_ok=True)
    aus = arbeit / "zeichnung_kanten.json"
    aus.unlink(missing_ok=True)
    auftrag = arbeit / "zeichnung_auftrag.json"
    auftrag.write_text(json.dumps({"step": str(step), "out": str(aus)}), encoding="utf-8")
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONHOME", "PYTHONPATH", "__PYVENV_LAUNCHER__", "VIRTUAL_ENV")}
    env["NITCAD_ZEICHNUNG_JOB"] = str(auftrag)
    env["NITCAD_LANG"] = kuerzel()
    try:
        r = subprocess.run([*cmd, str(RUNNER)], cwd=str(arbeit), env=env, capture_output=True, timeout=timeout_s,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ZeichnungFehler(t(f"FreeCAD konnte die Ansichten nicht rechnen: {exc}",
                                f"FreeCAD could not calculate the views: {exc}")) from exc
    if not aus.exists():
        log = (r.stdout + r.stderr).decode("utf-8", "replace").strip().splitlines()
        fehler = [z for z in log if z.startswith("ERROR")] or log[-3:]
        raise ZeichnungFehler(t("FreeCAD konnte die Ansichten nicht rechnen.\n",
                                "FreeCAD could not calculate the views.\n") + "\n".join(fehler))
    return json.loads(aus.read_text(encoding="utf-8"))


def _von_freecad(x: float, y: float, key: str) -> Punkt:
    """TechDraw-Koordinaten → Ansicht. Vorn und links liefert projectEx um 90° gedreht."""
    return (x, y) if key == "oben" else (y, -x)


def freecad_einsetzen(z: Zeichnung, daten: dict) -> None:
    """Die genauen Kanten aus FreeCAD übernehmen (Kreise und Mittellinien bleiben aus dem Netz)."""
    if "bbox" in daten:
        b = daten["bbox"]
        z.lo, z.hi = (b[0], b[1], b[2]), (b[3], b[4], b[5])
    tol = 2e-4 * (math.dist(z.lo, z.hi) or 1.0)
    for key, a in z.ansichten.items():
        d = daten.get(key) or {}
        segmente: dict[str, list[tuple[Punkt, Punkt]]] = {}
        for feld in ("sichtbar", "verdeckt"):
            segmente[feld] = []
            for linie in d.get(feld, []):
                pts = [_von_freecad(x, y, key) for x, y in linie]
                segmente[feld] += list(zip(pts, pts[1:]))
        a.sichtbar = _linien(segmente["sichtbar"])
        a.verdeckt = _linien(_ohne_ueberdeckte(segmente["verdeckt"], segmente["sichtbar"], tol))
        a.grenzen = _grenzen(z.lo, z.hi, key)
    z.quelle = "freecad"


# ---------------------------------------------------------------------- Maße planen

@dataclass
class Bezug:
    """Ein Punkt einer Maßkette: Koordinate in der Ansicht und wo seine Maßhilfslinie beginnt."""
    wert: float                   # u- bzw. v-Koordinate
    quer: float | None = None     # andere Koordinate am Anfang der Hilfslinie; None: an der Kante der Ansicht
    r: float = 0.0                # Bohrung: die Hilfslinie verlängert die Mittellinie, beginnt hinter dem Kreis


@dataclass
class Reihe:
    punkte: list[Bezug]           # aufsteigend, der erste ist die Bezugskante
    gesamt: bool = False


def _toleranz(z: Zeichnung) -> float:
    return max(0.01, 1e-4 * (math.dist(z.lo, z.hi) or 1.0))


def _richtung_achse(key: str, richtung: str) -> tuple[int, int]:
    """Modellachse und Vorzeichen, die in dieser Ansicht waagerecht (u) bzw. senkrecht (v) liegen."""
    return SICHT[key][0] if richtung == "u" else SICHT[key][1]


def _kreis_bezuege(a: Ansicht, richtung: str, seite: str, tol: float) -> list[Bezug]:
    """Lagemaße der Kreise einer Ansicht in einer Richtung (eine Koordinate je Bohrungsreihe)."""
    umin, vmin, umax, vmax = a.grenzen
    i = 0 if richtung == "u" else 1
    lo, hi = (umin, umax) if i == 0 else (vmin, vmax)

    def mitte(c: Kreis) -> float:
        return c.u if i == 0 else c.v

    def quer(c: Kreis) -> float:
        return c.v if i == 0 else c.u

    # Füllt ein Kreis die Ansicht ganz aus (runde Scheibe), liegt alles Runde um diese Mitte: kein Lagemaß nötig
    symmetrisch = [mitte(c) for c in a.kreise
                   if abs(mitte(c) - c.r - lo) <= 0.03 * c.r + tol and abs(mitte(c) + c.r - hi) <= 0.03 * c.r + tol]
    werte: list[tuple[float, Kreis]] = []
    for c in sorted(a.kreise, key=mitte):
        w = mitte(c)
        if abs(w - lo) <= tol or abs(w - hi) <= tol or any(abs(w - m) <= tol for m in symmetrisch):
            continue
        if werte and abs(w - werte[-1][0]) <= tol:
            alt = werte[-1][1]                         # die Hilfslinie kommt vom Kreis, der der Maßlinie am nächsten ist
            if (quer(c) + c.r > quer(alt) + alt.r) if seite == "rechts" else (quer(c) - c.r < quer(alt) - alt.r):
                werte[-1] = (werte[-1][0], c)
            continue
        werte.append((w, c))
    return [Bezug(w, quer(c), c.r) for w, c in werte]


def _stufen(z: Zeichnung, key: str, richtung: str, tol: float) -> list[list[float]]:
    """Stufen im Umriss: achsparallele Umrisskanten quer zur Maßrichtung → [Wert, Länge, quer von, quer bis].
    Kanten von Zylindern (Bohrung, Zapfen, runde Außenform) zählen nicht: Deren Lage folgt aus dem Kreis. Kanten
    unter 5 % der Teilgröße auch nicht. Sind es zu viele (Schrift, Muster), gibt es keine Stufenmaße."""
    a = z.ansichten[key]
    umin, vmin, umax, vmax = a.grenzen
    i = 0 if richtung == "u" else 1
    lo, hi = (umin, umax) if i == 0 else (vmin, vmax)
    quer_laenge = (vmax - vmin) if i == 0 else (umax - umin)
    roh = []
    for k in a.umriss:
        pts = k.punkte + k.punkte[:1]
        for p, q in zip(pts, pts[1:]):
            laenge = math.dist(p, q)
            if laenge > 1e-9 and abs(q[i] - p[i]) <= laenge * WINKEL_SIN:
                roh.append([(p[i] + q[i]) / 2, laenge, min(p[1 - i], q[1 - i]), max(p[1 - i], q[1 - i])])
    roh.sort()
    gruppen: list[list[float]] = []
    for g in roh:
        if gruppen and g[0] - gruppen[-1][0] <= tol:
            alt = gruppen[-1]
            alt[1] += g[1]
            alt[2], alt[3] = min(alt[2], g[2]), max(alt[3], g[3])
        else:
            gruppen.append(g)
    zylinder = []
    for b in z.ansichten.values():
        for c in b.kreise:
            pa, pb = projiziere(c.achse[0], key), projiziere(c.achse[1], key)
            if abs(pa[i] - pb[i]) <= tol:
                zylinder.append((pa[i], c.r))
    mindestens = 0.05 * max(umax - umin, vmax - vmin)        # kürzere Kanten: Schrift, Rundungen, Kleinkram
    stufen = [g for g in gruppen
              if abs(g[0] - lo) > tol and abs(g[0] - hi) > tol and g[1] >= mindestens
              and not any(abs(abs(g[0] - m) - r) <= 0.03 * r + tol for m, r in zylinder)]
    if len(stufen) > MAX_STUFEN:
        stufen = [g for g in stufen if g[1] >= 0.25 * quer_laenge]
    return stufen if len(stufen) <= MAX_STUFEN else []


def _kante_quer(a: Ansicht, richtung: str, wert: float, seite: str, tol: float) -> float | None:
    """Wo das Teil an der Koordinate wert der Maßlinie am nächsten ist (Anfang der Maßhilfslinie), aus dem Umriss.
    None: nicht gefunden, die Hilfslinie beginnt dann an der Kante der Ansicht."""
    i = 0 if richtung == "u" else 1
    quer = [q[1 - i] for k in a.umriss for q in k.punkte if abs(q[i] - wert) <= max(tol, 1e-3)]
    if not quer:
        return None
    return max(quer) if seite == "rechts" else min(quer)


def _kreuzungen(konturen: list[Kontur], i: int, c: float, quer: float, seite: str, tol: float,
                geschlossen: bool = False) -> list[float]:
    """Wo eine Maßhilfslinie (bei Koordinate c, quer zur Richtung i) die Konturen schneidet, bevor sie bei quer an
    ihrer Kante ankommt."""
    xs = []
    for k in konturen:
        pts = k.punkte + (k.punkte[:1] if geschlossen or k.geschlossen else [])
        for p, q in zip(pts, pts[1:]):
            if (p[i] - c) * (q[i] - c) >= 0:
                continue
            x = p[1 - i] + (c - p[i]) / (q[i] - p[i]) * (q[1 - i] - p[1 - i])
            if (x > quer + tol) if seite == "rechts" else (x < quer - tol):
                xs.append(x)
    return xs


def _erreichbar(a: Ansicht, richtung: str, wert: float, quer: float, seite: str, tol: float) -> bool:
    """Kommt die Maßhilfslinie von der Maßlinie zur Kante, ohne quer durch das Teil zu laufen? Geprüft knapp neben
    der Kante: Raus und wieder hinein (z. B. Deckel neben der Box) geht nicht. Einmal hinein geht, wenn die Linie
    höchstens durch die halbe Ansicht läuft (Wand, Fuß) oder dabei keine sichtbare Kante kreuzt."""
    i = 0 if richtung == "u" else 1
    umin, vmin, umax, vmax = a.grenzen
    eps = max(10 * tol, 1e-3 * max(umax - umin, vmax - vmin))
    quer_weite = (vmax - vmin) if i == 0 else (umax - umin)
    for c in (wert - eps, wert + eps):
        xs = _kreuzungen(a.umriss, i, c, quer, seite, tol, geschlossen=True)
        if not xs or (len(xs) == 1 and (abs(quer - xs[0]) <= 0.5 * quer_weite
                                        or len(_kreuzungen(a.sichtbar, i, c, quer, seite, tol)) <= 1)):
            return True
    return False


def massplan(z: Zeichnung) -> dict[tuple[str, str], list[Reihe]]:
    """Welche Maße wohin: je Ansicht und Richtung eine Maßkette (Lage der Bohrungen und Stufen) von der linken bzw.
    unteren Kante aus, weiter außen das Gesamtmaß. Jede Koordinate des Teils wird nur einmal bemaßt."""
    tol = _toleranz(z)
    punkte: dict[tuple[str, str], list[Bezug]] = {k: [] for k in SEITEN}
    belegt: list[tuple[int, float]] = []
    for (key, richtung), seite in SEITEN.items():
        achse, vz = _richtung_achse(key, richtung)
        for b in _kreis_bezuege(z.ansichten[key], richtung, seite, tol):
            punkte[(key, richtung)].append(b)
            belegt.append((achse, b.wert * vz))
    kandidaten = []
    for (key, richtung), seite in SEITEN.items():
        achse, vz = _richtung_achse(key, richtung)
        for w, _laenge, q0, q1 in _stufen(z, key, richtung, tol):
            if not _erreichbar(z.ansichten[key], richtung, w, q1 if seite == "rechts" else q0, seite, tol):
                continue
            rang = VORRANG[achse].index(key) if key in VORRANG[achse] else 9
            kandidaten.append((rang, achse, w * vz, key, richtung, Bezug(w, q1 if seite == "rechts" else q0)))
    for _rang, achse, wert, key, richtung, b in sorted(kandidaten, key=lambda k: k[0]):
        if not any(a == achse and abs(w - wert) <= tol for a, w in belegt):
            belegt.append((achse, wert))
            punkte[(key, richtung)].append(b)
    plan: dict[tuple[str, str], list[Reihe]] = {}
    for (key, richtung), seite in SEITEN.items():
        a = z.ansichten[key]
        umin, vmin, umax, vmax = a.grenzen
        lo, hi = (umin, umax) if richtung == "u" else (vmin, vmax)
        kette: list[Bezug] = []
        for b in sorted(punkte[(key, richtung)], key=lambda b: b.wert):
            if not kette or b.wert - kette[-1].wert > tol:
                kette.append(b)
        anfang = Bezug(lo, _kante_quer(a, richtung, lo, seite, tol))
        reihen = [Reihe([anfang, *kette])] if kette else []
        if (key, richtung) in GESAMT:
            reihen.append(Reihe([anfang, Bezug(hi, _kante_quer(a, richtung, hi, seite, tol))], gesamt=True))
        plan[(key, richtung)] = reihen
    return plan


def _abschnitte(werte: list[float], tol: float) -> list[tuple[int, int, str]]:
    """Abschnitte einer Maßkette: (von, bis, Maßzahl). Drei und mehr gleiche Abstände hintereinander werden zu
    einer Teilung zusammengefasst: „7× 15 (=105)“."""
    d = [werte[k + 1] - werte[k] for k in range(len(werte) - 1)]
    teile = []
    k = 0
    while k < len(d):
        m = k
        while m + 1 < len(d) and abs(d[m + 1] - d[k]) <= tol:
            m += 1
        anzahl = m - k + 1
        if anzahl >= 3:
            teile.append((k, m + 1, f"{anzahl}× {zahl(d[k])} (={zahl(werte[m + 1] - werte[k])})"))
            k = m + 1
        else:
            teile.append((k, k + 1, zahl(d[k])))
            k += 1
    return teile


_BREITEN = {**dict.fromkeys("0123456789", 0.556), ",": 0.278, ".": 0.278, " ": 0.278, "×": 0.584, "(": 0.333,
            ")": 0.333, "=": 0.584, "Ø": 0.778}


def _textbreite(s: str, hoehe: float = TEXT_MM) -> float:
    """Breite eines Maßtexts in mm (Arial-Laufweiten, Versalhöhe = hoehe). Für die Planung, ohne Qt."""
    return sum(_BREITEN.get(ch, 0.6) for ch in s) * hoehe / 0.716


def _textlagen(abschnitte: list[tuple[float, float, float]]) -> list[tuple[float, int]]:
    """Maßzahlen einer Kette verteilen: abschnitte = (Anfang, Ende, Textbreite) entlang der Maßlinie in mm.
    → (Mitte des Texts, Ebene). Passt eine Zahl am Anfang oder Ende der Kette nicht zwischen ihre Maßhilfslinien,
    steht sie davor oder dahinter auf der verlängerten Maßlinie (neben dem Pfeil). Sonst liegt Ebene 0 an der
    Maßlinie; passt eine Zahl nicht neben die vorige, rückt sie eine Ebene weiter weg."""
    frei: list[float] = []
    lagen = []
    letzter = len(abschnitte) - 1
    for k, (a, b, w) in enumerate(abschnitte):
        m = (a + b) / 2
        passt = b - a >= w + 2.0
        if not passt and k in (0, letzter):
            mitte = b + 3.0 + w / 2 if k == letzter else a - 3.0 - w / 2      # hinter dem letzten Pfeil
            if not frei:
                frei.append(-math.inf)
            frei[0] = max(frei[0], mitte + w / 2)
            lagen.append((mitte, 0))
            continue
        for ebene in range(6):
            belegt_bis = frei[ebene] if ebene < len(frei) else -math.inf
            start = max(m - w / 2, belegt_bis + 1.5)
            if start + w <= (b - 1.0 if passt else m + w / 2 + 3.0):
                break
        while len(frei) <= ebene:
            frei.append(-math.inf)
        frei[ebene] = start + w
        lagen.append((start + w / 2, ebene))
    return lagen


def _reihen_lage(ebenen: list[int], innen: bool) -> tuple[list[float], float]:
    """Abstände der Maßlinien von der Ansicht und Platzbedarf dieser Seite. innen: Die Maßzahlen stehen zwischen
    Ansicht und Maßlinie (unten und rechts), sonst außen (links, gedreht)."""
    abstaende: list[float] = []
    for k, ebene in enumerate(ebenen):
        text = 0.8 + TEXT_MM + EBENE * ebene + 1.5
        if k == 0:
            abstaende.append(max(MASSLINIE, text if innen else 0.0))
        else:
            vorher = 0.8 + TEXT_MM + EBENE * ebenen[k - 1] + 1.5
            abstaende.append(abstaende[-1] + max(REIHE, text if innen else vorher))
    if not abstaende:
        return [], 0.0
    return abstaende, abstaende[-1] + (2.5 if innen else 0.8 + TEXT_MM + EBENE * ebenen[-1] + 1.0)


@dataclass
class Schild:
    """Hinweislinie mit Text, z. B. „2× Ø5“ (ohne spitze: nur ein Hinweistext). Papier-mm, bezogen auf die linke
    obere Ecke der Ansicht."""
    spitze: Punkt | None
    knick: Punkt
    ende: Punkt
    text: str
    rechts: bool


def _ueberlappt(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _schilder(a: Ansicht, s: float, nach_rechts: bool) -> tuple[list[Schild], dict[str, float]]:
    """Durchmesser je Ansicht und Größe einmal („3× Ø5“), Hinweislinie vom obersten Kreis schräg nach oben. Läge
    der Text auf dem Rand der Ansicht, auf einem anderen Text oder einer anderen Hinweislinie, geht die Linie steil
    bis über die Ansicht, notfalls in eine weitere Zeile. Haben alle Bohrungen dieselbe Tiefe, steht sie einmal
    darüber („alle Bohrungen 15 tief“). → Schilder und wie weit sie über die Ansicht hinausragen."""
    umin, vmin, umax, vmax = a.grenzen
    W, H = (umax - umin) * s, (vmax - vmin) * s
    tiefen = {round(c.tiefe, 3) if c.tiefe else None for c in a.kreise if c.loch}
    gemeinsam = next(iter(tiefen)) if len(tiefen) == 1 and None not in tiefen else None
    gruppen: dict[str, list[Kreis]] = {}
    for c in a.kreise:
        tief = f", {zahl(c.tiefe)} {TIEF}" if c.tiefe and gemeinsam is None else ""
        gruppen.setdefault(f"Ø{zahl(2 * c.r)}" + tief, []).append(c)
    if gemeinsam is not None and len(gruppen) < 2:              # nur eine Bohrungsgröße: Tiefe direkt dazu
        gemeinsam = None
        gruppen = {f"{d}, {zahl(cs[0].tiefe)} {TIEF}" if cs[0].tiefe else d: cs for d, cs in gruppen.items()}
    sx = 1.0 if nach_rechts else -1.0
    schilder: list[Schild] = []
    kaesten: list[tuple[float, float, float, float]] = []      # Texte
    linien: list[tuple[float, float, float, float]] = []       # Hinweislinien
    auswahl = []
    for text0, cs in gruppen.items():
        c = max(cs, key=lambda k: (k.v, sx * k.u))             # der oberste
        auswahl.append(((f"{len(cs)}× " if len(cs) > 1 else "") + text0, c))
    # Texte laufen in Richtung sx: von der anderen Seite her anfangen, dann kreuzt keine Linie einen Text
    for text, c in sorted(auswahl, key=lambda tc: (-sx * tc[1].u, -tc[1].v))[:10]:
        w = _textbreite(text)
        mx, my, rr = (c.u - umin) * s, (vmax - c.v) * s, c.r * s
        spitze = (mx + sx * rr * 0.7071, my - rr * 0.7071)

        def kasten(dx: float, dy: float):
            k = (spitze[0] + sx * dx, spitze[1] - dy)
            xa, xb = sorted((k[0] + sx * 1.0, k[0] + sx * (1.0 + w)))
            linie = (min(spitze[0], k[0]) - 0.3, k[1] - 0.3, max(spitze[0], k[0]) + 0.3, spitze[1] + 0.3)
            return k, (xa - 0.5, k[1] - 0.8 - TEXT_MM - 0.5, xb + 0.5, k[1] + 0.5), linie

        def frei(r, linie) -> bool:
            return not any(_ueberlappt(r, q) for q in kaesten + linien) and not any(_ueberlappt(linie, q)
                                                                                    for q in kaesten)

        knick, r, linie = kasten(6.0, 6.0)
        if r[1] < 0 < r[3] or r[0] < 0 < r[2] or r[0] < W < r[2] or not frei(r, linie):
            dy = max(6.0, spitze[1] + 2.0)                     # steil bis über die Ansicht
            for _ in range(14):
                knick, r, linie = kasten(2.0, dy)
                if frei(r, linie):
                    break
                dy += EBENE
        kaesten.append(r)
        linien.append(linie)
        schilder.append(Schild(spitze, knick, (knick[0] + sx * (w + 2.0), knick[1]), text, nach_rechts))
    if gemeinsam is not None:
        oben = min([0.0] + [q[1] for q in kaesten])
        hinweis = t(f"alle Bohrungen {zahl(gemeinsam)} tief", f"all holes {zahl(gemeinsam)} deep")
        x = 0.0 if nach_rechts else W
        knick = (x, oben - 1.5)
        w = _textbreite(hinweis)
        kaesten.append((x - (0 if nach_rechts else w) - 0.5, knick[1] - TEXT_MM - 0.5,
                        x + (w if nach_rechts else 0) + 0.5, knick[1] + 0.5))
        schilder.append(Schild(None, knick, knick, hinweis, nach_rechts))
    alle = kaesten + linien
    rand = {"oben": max([0.0] + [-q[1] for q in alle]), "unten": max([0.0] + [q[3] - H for q in alle]),
            "links": max([0.0] + [-q[0] for q in alle]), "rechts": max([0.0] + [q[2] - W for q in alle])}
    return schilder, rand


@dataclass
class Lage:
    """Alles, was vom Maßstab abhängt: Maßlinien, Maßzahlen, Hinweise und der Platz um jede Ansicht."""
    abstaende: dict[tuple[str, str], list[float]]
    texte: dict[tuple[str, str], list[list[tuple[int, int, str, float, int]]]]   # je Reihe: von, bis, Text, Mitte, Ebene
    schilder: dict[str, list[Schild]]
    rand: dict[str, dict[str, float]]
    plan: dict[tuple[str, str], list[Reihe]]
    namen: dict[str, float]                 # Grundlinie des Ansichtsnamens: Abstand von der Ansicht


NAME = 3.5      # Platz über der Grundlinie des Ansichtsnamens (2,5 mm Schrift)


def _lage(z: Zeichnung, plan: dict[tuple[str, str], list[Reihe]], s: float) -> Lage:
    tol = _toleranz(z)
    abstaende, texte = {}, {}
    rand = {key: {"oben": 0.0, "unten": 0.0, "links": 0.0, "rechts": 0.0} for key in SICHT}
    laengs = {key: {"oben": 0.0, "unten": 0.0, "links": 0.0, "rechts": 0.0} for key in SICHT}
    for (key, richtung), reihen in plan.items():
        umin, vmin, umax, vmax = z.ansichten[key].grenzen
        lo, laenge = (umin, (umax - umin) * s) if richtung == "u" else (vmin, (vmax - vmin) * s)
        alle, ebenen = [], []
        vor = nach = 0.0                         # wie weit Pfeile und Zahlen längs über die Ansicht hinausgehen
        for reihe in reihen:
            werte = [b.wert for b in reihe.punkte]
            teile = _abschnitte(werte, tol)
            abschnitte = [((werte[i] - lo) * s, (werte[j] - lo) * s, _textbreite(t)) for i, j, t in teile]
            lagen = _textlagen(abschnitte)
            alle.append([(i, j, t, m, e) for (i, j, t), (m, e) in zip(teile, lagen)])
            ebenen.append(max([e for _m, e in lagen], default=0))
            for k, ((a, b, w), (m, _e)) in enumerate(zip(abschnitte, lagen)):
                kurz = b - a < 6.0
                vor = max(vor, w / 2 - m, 5.0 - a if kurz and k == 0 else 0.0)
                nach = max(nach, m + w / 2 - laenge, b + 5.0 - laenge if kurz and k == len(teile) - 1 else 0.0)
        seite = SEITEN[(key, richtung)]
        abstaende[(key, richtung)], platz = _reihen_lage(ebenen, innen=seite != "links")
        texte[(key, richtung)] = alle
        rand[key][seite] = max(rand[key][seite], platz)
        davor, dahinter = ("links", "rechts") if richtung == "u" else ("unten", "oben")
        laengs[key][davor] = max(laengs[key][davor], vor)
        laengs[key][dahinter] = max(laengs[key][dahinter], nach)
    schilder = {}
    for key, a in z.ansichten.items():
        schilder[key], r = _schilder(a, s, key != "links")       # Seitenansicht: rechts liegen die Maße
        for seite, wert in r.items():
            rand[key][seite] = max(rand[key][seite], wert)
    # Namen: über Vorder- und Seitenansicht, unter der Draufsicht – über den Mittellinien (2 mm über dem Teil)
    namen = {"vorn": rand["vorn"]["oben"] + 2.8, "links": rand["links"]["oben"] + 2.8,
             "oben": rand["oben"]["unten"] + 5.5}
    rand["vorn"]["oben"] = namen["vorn"] + NAME
    rand["links"]["oben"] = namen["links"] + NAME
    rand["oben"]["unten"] = namen["oben"] + 0.5
    for key in SICHT:
        for seite in rand[key]:
            rand[key][seite] = max(rand[key][seite], laengs[key][seite])
    return Lage(abstaende, texte, schilder, rand, plan, namen)


# ---------------------------------------------------------------------- Blatt aufteilen

@dataclass
class Blatt:
    s: float                                  # Maßstab (Papier-mm je Modell-mm)
    pos: dict[str, tuple[float, float]]       # linke obere Ecke jeder Ansicht auf dem Papier
    passt: bool = True
    lage: Lage | None = None
    rechtecke: list[tuple[float, float, float, float]] = field(default_factory=list)   # Ansichten mit Maßen


def anordnen(z: Zeichnung, massstab: float | None = None) -> Blatt:
    """Größten Maßstab wählen, bei dem alles aufs Blatt passt (oder den vorgegebenen)."""
    x0, y0, x1, y1 = RAHMEN[0] + 4, RAHMEN[1] + 4, RAHMEN[2] - 4, RAHMEN[3] - 4
    plan = massplan(z)

    def versuch(s: float, immer: bool = False) -> Blatt | None:
        lage = _lage(z, plan, s)
        b, t, h = (m * s for m in z.masse)
        rv, ro, rl = lage.rand["vorn"], lage.rand["oben"], lage.rand["links"]
        luecke_h = max(12.0, rv["rechts"] + rl["links"] + 4.0)
        luecke_v = max(12.0, rv["unten"] + ro["oben"] + 3.0)
        if ro["rechts"] > luecke_h - rl["links"] - 2.0:       # Draufsicht reicht bis unter die Seitenansicht
            luecke_v = max(luecke_v, rl["unten"] + ro["oben"] + 3.0)

        def rechtecke(fx: float, fy: float) -> dict[str, tuple[float, float, float, float]]:
            lx, oy = fx + b + luecke_h, fy + h + luecke_v
            return {"vorn": (fx - rv["links"], fy - rv["oben"], fx + b + rv["rechts"], fy + h + rv["unten"]),
                    "links": (lx - rl["links"], fy - rl["oben"], lx + t + rl["rechts"], fy + h + rl["unten"]),
                    "oben": (fx - ro["links"], oy - ro["oben"], fx + b + ro["rechts"], oy + t + ro["unten"])}

        r0 = rechtecke(0.0, 0.0).values()
        bx0, by0 = min(q[0] for q in r0), min(q[1] for q in r0)
        bx1, by1 = max(q[2] for q in r0), max(q[3] for q in r0)
        mitte = (x0 + (x1 - x0 - (bx1 - bx0)) / 2 - bx0, y0 + (y1 - y0 - (by1 - by0)) / 2 - by0)
        ecke = (x0 - bx0, y0 - by0)
        for fx, fy in (mitte, ecke, (ecke[0], mitte[1]), (mitte[0], ecke[1])):
            r = rechtecke(fx, fy)
            passt = not any(q[0] < x0 - 1e-6 or q[1] < y0 - 1e-6 or q[2] > x1 + 1e-6 or q[3] > y1 + 1e-6
                            or _ueberlappt(q, SCHRIFTFELD) for q in r.values())
            if passt or immer:
                return Blatt(s, {"vorn": (fx, fy), "links": (fx + b + luecke_h, fy), "oben": (fx, fy + h + luecke_v)},
                             passt, lage, list(r.values()))
        return None

    for s in ([massstab] if massstab else MASSSTAEBE):
        blatt = versuch(s)
        if blatt:
            return blatt
    blatt = versuch(massstab or MASSSTAEBE[-1], immer=True)
    blatt.passt = False
    return blatt


# ---------------------------------------------------------------------- Zeichnen (Qt, in Millimetern)

def zeichne(p, z: Zeichnung, blatt: Blatt) -> None:
    """Das ganze Blatt mit einem QPainter zeichnen, dessen Koordinaten Millimeter sind (y nach unten)."""
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QPainterPath, QPen, QPolygonF

    schwarz = QColor("#000000")
    grau = QColor("#555555")
    schrift = QFont()
    schrift.setFamilies(["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"])
    schrift.setPixelSize(100)
    fm = QFontMetricsF(schrift)
    cap = fm.capHeight() or 70.0
    s = blatt.s

    def stift(breite: float, art: str = "voll", farbe=schwarz) -> QPen:
        pen = QPen(farbe, breite)
        pen.setCapStyle(Qt.PenCapStyle.FlatCap if art != "voll" else Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        if art == "strich":                        # verdeckte Kante: 3 mm Strich, 0,75 mm Lücke
            pen.setDashPattern([3 / breite, 0.75 / breite])
        elif art == "strichpunkt":                 # Mittellinie
            pen.setDashPattern([6 / breite, 0.75 / breite, 0.25 / breite, 0.75 / breite])
        return pen

    def text(x: float, y: float, s_: str, hoehe: float = TEXT_MM, wo: str = "l", winkel: float = 0.0,
             farbe=schwarz) -> float:
        k = hoehe / cap
        w = fm.horizontalAdvance(s_) * k
        p.save()
        p.translate(x, y)
        if winkel:
            p.rotate(winkel)
        p.scale(k, k)
        p.setFont(schrift)
        p.setPen(QPen(farbe))
        p.drawText(QPointF({"l": 0.0, "m": -w / 2, "r": -w}[wo] / k, 0.0), s_)
        p.restore()
        return w

    def pfeil(spitze: tuple[float, float], richtung: tuple[float, float], laenge: float = 2.5):
        """Geschlossener, gefüllter Pfeil (15°), Spitze in Richtung richtung."""
        dx, dy = richtung
        n = math.hypot(dx, dy) or 1.0
        dx, dy = dx / n, dy / n
        bx, by = spitze[0] - dx * laenge, spitze[1] - dy * laenge
        q = math.tan(math.radians(7.5)) * laenge
        p.save()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(schwarz))
        p.drawPolygon(QPolygonF([QPointF(*spitze), QPointF(bx - dy * q, by + dx * q), QPointF(bx + dy * q, by - dx * q)]))
        p.restore()

    def linie(a, b, pen: QPen):
        p.setPen(pen)
        p.drawLine(QPointF(*a), QPointF(*b))

    def punkt(r: float = 0.45):
        def setzen(m: tuple[float, float]):
            p.save()
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(schwarz))
            p.drawEllipse(QPointF(*m), r, r)
            p.restore()
        return setzen

    def kette(key: str, richtung: str, reihe: Reihe, abstand: float, teile: list[tuple[int, int, str, float, int]]):
        """Eine Maßkette (oder ein einzelnes Maß) an einer Seite der Ansicht zeichnen."""
        a = z.ansichten[key]
        ox, oy = blatt.pos[key]
        umin, vmin, umax, vmax = a.grenzen
        W, H = (umax - umin) * s, (vmax - vmin) * s
        seite = SEITEN[(key, richtung)]
        aus = -1.0 if seite == "links" else 1.0                  # quer zur Maßlinie, von der Ansicht weg
        if richtung == "u":
            kante, lo, entlang = oy + H, umin, (1.0, 0.0)

            def papier(t: float, q: float) -> tuple[float, float]:
                return ox + t, q

            def quer(w: float) -> float:
                return oy + (vmax - w) * s
        else:
            kante, lo, entlang = (ox if seite == "links" else ox + W), vmin, (0.0, -1.0)

            def papier(t: float, q: float) -> tuple[float, float]:
                return q, oy + H - t

            def quer(w: float) -> float:
                return ox + (w - umin) * s
        ml = kante + aus * abstand                                 # Lage der Maßlinie
        ts = [(b.wert - lo) * s for b in reihe.punkte]
        duenn = stift(SCHMAL)
        enden = {i for i, _j, *_ in teile} | {j for _i, j, *_ in teile}
        for k, (b, t) in enumerate(zip(reihe.punkte, ts)):
            if k not in enden:
                continue                                           # mitten in einer Teilung: keine Hilfslinie
            start = kante + aus * 1.0 if b.quer is None else quer(b.quer) + aus * (b.r * s + 2.0 if b.r else 1.0)
            linie(papier(t, start), papier(t, ml + aus * 2.0), duenn)
        von, bis = min(ts), max(ts)
        for _i, _j, wert, m, _e in teile:                        # Zahl neben dem Pfeil: Maßlinie verlängern
            w = _textbreite(wert)
            von, bis = min(von, m - w / 2), max(bis, m + w / 2)
        letzter = len(ts) - 1
        for i, j, _text, _m, _e in teile:
            ta, tb = ts[i], ts[j]
            if tb - ta >= 6.0:                                     # Pfeile innen
                pfeil(papier(ta, ml), (-entlang[0], -entlang[1]))
                pfeil(papier(tb, ml), entlang)
                continue
            for k, tk, nach in ((i, ta, entlang), (j, tb, (-entlang[0], -entlang[1]))):
                if k in (0, letzter):                              # kurz am Ende: Pfeil von außen
                    pfeil(papier(tk, ml), nach)
                    von, bis = (min(von, tk - 5.0), bis) if k == i else (von, max(bis, tk + 5.0))
                else:                                              # kurz dazwischen: Punkt
                    punkt()(papier(tk, ml))
        linie(papier(von, ml), papier(bis, ml), duenn)
        for _i, _j, wert, m, ebene in teile:
            weg = 0.8 + EBENE * ebene
            if richtung == "u":                                    # waagerecht: Zahl über der Linie
                text(ox + m, ml - weg, wert, wo="m")
            else:                                                  # senkrecht: von rechts lesbar, links der Linie
                text(ml - weg, oy + H - m, wert, wo="m", winkel=-90)

    # Rahmen und Schriftfeld
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(stift(BREIT))
    p.drawRect(QRectF(RAHMEN[0], RAHMEN[1], RAHMEN[2] - RAHMEN[0], RAHMEN[3] - RAHMEN[1]))
    _schriftfeld(p, z, blatt, stift, text, linie)

    # Ansichten
    def abbild(key: str):
        ox, oy = blatt.pos[key]
        umin, _vmin, _umax, vmax = z.ansichten[key].grenzen
        return lambda u, v: (ox + (u - umin) * s, oy + (vmax - v) * s)

    for key, a in z.ansichten.items():
        f = abbild(key)
        for konturen, pen in ((a.verdeckt, stift(SCHMAL, "strich")) if z.verdeckte else ([], None),
                              (a.sichtbar, stift(BREIT))):
            if not konturen:
                continue
            p.setPen(pen)
            for k in konturen:
                if len(k.punkte) < 2:
                    continue
                path = QPainterPath()
                path.moveTo(QPointF(*f(*k.punkte[0])))
                for q in k.punkte[1:]:
                    path.lineTo(QPointF(*f(*q)))
                if k.geschlossen:
                    path.closeSubpath()
                p.drawPath(path)

    # Mittellinien: Kreuz in der Ansicht des Kreises, Achse in den anderen Ansichten
    def mittellinie(a: tuple[float, float], b: tuple[float, float], ueber: float):
        laenge = math.dist(a, b)
        if laenge < 1e-6:
            return
        d = ((b[0] - a[0]) / laenge, (b[1] - a[1]) / laenge)
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        halb = laenge / 2 + ueber
        pen = stift(SCHMAL, "strichpunkt") if 2 * halb > 12 else stift(SCHMAL)   # klein: durchgezogen
        for sgn in (1, -1):                            # von der Mitte nach außen: Kreuz liegt im Strich
            linie(m, (m[0] + sgn * d[0] * halb, m[1] + sgn * d[1] * halb), pen)

    for key, a in z.ansichten.items():
        f = abbild(key)
        for c in a.kreise:
            mx, my = f(c.u, c.v)
            rr = c.r * s
            mittellinie((mx - rr, my), (mx + rr, my), 2.0)
            mittellinie((mx, my - rr), (mx, my + rr), 2.0)
            for anders in SICHT:
                if anders == key:
                    continue
                g = abbild(anders)
                pa, pb = projiziere(c.achse[0], anders), projiziere(c.achse[1], anders)
                if math.hypot(pa[0] - pb[0], pa[1] - pb[1]) > 1e-6:
                    mittellinie(g(pa[0], pa[1]), g(pb[0], pb[1]), 2.0)

    # Maße: Ketten (Lage der Bohrungen, Stufen) innen, Gesamtmaße außen
    lage = blatt.lage or _lage(z, massplan(z), s)
    for (key, richtung), reihen in lage.plan.items():
        for reihe, abstand, teile in zip(reihen, lage.abstaende[(key, richtung)], lage.texte[(key, richtung)]):
            kette(key, richtung, reihe, abstand, teile)

    # Durchmesser („3× Ø5“, „Ø10, 40 tief“)
    duenn = stift(SCHMAL)
    for key, schilder in lage.schilder.items():
        ox, oy = blatt.pos[key]
        for sc in schilder:
            knick = (ox + sc.knick[0], oy + sc.knick[1])
            if sc.spitze is None:                               # Hinweis ohne Linie
                text(knick[0], knick[1], sc.text, wo="l" if sc.rechts else "r")
                continue
            spitze = (ox + sc.spitze[0], oy + sc.spitze[1])
            linie(spitze, knick, duenn)
            linie(knick, (ox + sc.ende[0], oy + sc.ende[1]), duenn)
            pfeil(spitze, (spitze[0] - knick[0], spitze[1] - knick[1]))
            text(knick[0] + (1.0 if sc.rechts else -1.0), knick[1] - 0.8, sc.text, wo="l" if sc.rechts else "r")

    # Namen der Ansichten (Lernhilfe, klein und grau): über Vorder- und Seitenansicht, unter der Draufsicht
    for key in ("vorn", "links"):
        ox, oy = blatt.pos[key]
        text(ox, oy - lage.namen[key], NAMEN[key], 2.5, farbe=grau)
    ox, oy = blatt.pos["oben"]
    t_oben = (z.ansichten["oben"].grenzen[3] - z.ansichten["oben"].grenzen[1]) * s
    text(ox, oy + t_oben + lage.namen["oben"], NAMEN["oben"], 2.5, farbe=grau)


def _schriftfeld(p, z: Zeichnung, blatt: Blatt, stift, text, linie) -> None:
    """Vereinfachtes Schriftfeld unten rechts (110 × 32 mm) mit dem Symbol für Projektionsmethode 1."""
    from PySide6.QtCore import QPointF, QRectF
    from PySide6.QtGui import QColor, QPolygonF

    x0, y0, x1, y1 = SCHRIFTFELD
    grau = QColor("#555555")
    p.setPen(stift(BREIT))
    p.drawRect(QRectF(x0, y0, x1 - x0, y1 - y0))
    duenn = stift(SCHMAL)
    xa, xb = 223.0, 255.0
    linie((x0, 180.0), (x1, 180.0), duenn)
    linie((x0, 190.0), (xb, 190.0), duenn)
    linie((xa, 180.0), (xa, y1), duenn)
    linie((xb, y0), (xb, y1), duenn)

    def feld(x: float, y: float, name: str, wert: str, hoehe: float = TEXT_MM, breite: float = 0.0):
        text(x + 1.2, y + 2.6, name, 1.8, farbe=grau)
        if wert:
            while breite and len(wert) > 3 and _ungefaehr(wert, hoehe) > breite:
                wert = wert[:-2] + "…"
            text(x + 1.2, y + (9.5 if hoehe > 4 else 8.2), wert, hoehe)

    feld(x0, y0, t("Benennung", "Title"), z.titel, 5.0, xb - x0 - 3)
    feld(xb, y0, t("Maßstab", "Scale"), massstab_text(blatt.s), 5.0)
    feld(x0, 180.0, t("Gezeichnet", "Drawn by"), z.name, TEXT_MM, xa - x0 - 3)
    feld(xa, 180.0, t("Datum", "Date"), z.datum)
    feld(x0, 190.0, t("Klasse", "Class"), z.klasse, TEXT_MM, xa - x0 - 3)
    feld(xa, 190.0, t("Werkstoff", "Material"), "")
    text(xb + 1.2, 182.6, t("Projektionsmethode 1", "First-angle projection"), 1.8, farbe=grau)
    # Symbol nach ISO 5456-2: Kegelstumpf (spitzes Ende links), rechts daneben die Ansicht von links (zwei Kreise)
    cx, cy, h = xb + 9.0, 192.5, 3.0
    breit = stift(SCHMAL)
    p.setPen(breit)
    p.drawPolygon(QPolygonF([QPointF(cx - 4, cy - h / 2), QPointF(cx + 4, cy - h), QPointF(cx + 4, cy + h),
                             QPointF(cx - 4, cy + h / 2)]))
    kx = cx + 13
    p.drawEllipse(QPointF(kx, cy), h, h)
    p.drawEllipse(QPointF(kx, cy), h / 2, h / 2)
    mitte = stift(SCHMAL, "strichpunkt")
    linie((cx - 6, cy), (kx + h + 2, cy), mitte)
    linie((kx, cy - h - 1.5), (kx, cy + h + 1.5), mitte)
    text(x1, y1 + 5.5, t(f"Maße in mm · {'Kanten aus FreeCAD' if z.quelle == 'freecad' else 'Kanten aus dem Netz'}"
           " · erstellt mit NIT-CAD",
                         "Dimensions in mm · "
                         f"{'edges from FreeCAD' if z.quelle == 'freecad' else 'edges from the mesh'} · created "
                         "with NIT-CAD"), 1.8, wo="r", farbe=grau)


def _ungefaehr(s: str, hoehe: float) -> float:
    """Geschätzte Textbreite in mm (für das Kürzen im Schriftfeld)."""
    return len(s) * hoehe * 0.72


# ---------------------------------------------------------------------- Ausgabe

def bild(z: Zeichnung, blatt: Blatt, breite_px: int = 1200):
    """Vorschau als QImage (weißes Blatt)."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter

    k = breite_px / A4[0]
    img = QImage(breite_px, round(A4[1] * k), QImage.Format.Format_RGB32)
    img.fill(Qt.GlobalColor.white)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    p.scale(k, k)
    zeichne(p, z, blatt)
    p.end()
    return img


def pdf_daten(z: Zeichnung, blatt: Blatt) -> bytes:
    """Das Blatt als PDF (A4 quer)."""
    from PySide6.QtCore import QBuffer, QIODevice, QMarginsF
    from PySide6.QtGui import QPageLayout, QPageSize, QPainter, QPdfWriter

    puffer = QBuffer()
    puffer.open(QIODevice.OpenModeFlag.WriteOnly)
    dpi = 600
    w = QPdfWriter(puffer)
    w.setResolution(dpi)
    w.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Landscape,
                                QMarginsF(0, 0, 0, 0)))
    w.setTitle(t(f"Technische Zeichnung – {z.titel}",
                 f"Technical drawing – {z.titel}") if z.titel else t("Technische Zeichnung", "Technical drawing"))
    w.setCreator("NIT-CAD")
    p = QPainter()
    if not p.begin(w):
        raise ZeichnungFehler(t("Die PDF-Datei kann nicht erzeugt werden.", "The PDF file cannot be created."))
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.scale(dpi / 25.4, dpi / 25.4)
    zeichne(p, z, blatt)
    p.end()
    del w
    puffer.close()
    return bytes(puffer.data())


def speichere_pdf(z: Zeichnung, blatt: Blatt, pfad: Path | str) -> Path:
    """Als PDF (A4 quer) speichern."""
    pfad = Path(pfad)
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(pfad.name + ".part")
    tmp.write_bytes(pdf_daten(z, blatt))
    tmp.replace(pfad)
    return pfad
