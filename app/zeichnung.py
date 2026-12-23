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

Bemaßt werden (planen, beschriftung):
- die Gesamtmaße: Breite und Höhe in der Vorderansicht, Tiefe in der Seitenansicht,
- die Lage der Bohrungen in der Ansicht, in der sie rund sind, als Maßkette von der linken bzw. unteren Kante,
- Stufen im Umriss (achsparallele Kanten, z. B. Plattendicke), jede Koordinate des Teils nur einmal. Liefe die
  Maßhilfslinie von links oder unten quer durch das Teil, steht das Maß rechts oder oben,
- die Durchmesser, gleiche zusammengefasst („6× Ø10, 40 tief“),
- Rundungen („4× R8“) und Fasen („1×45°“) aus zeichnung_merkmale.py, schräge Kanten mit ihrem Winkel.
Drei und mehr gleiche Abstände in einer Kette werden zu einer Teilung („7× 15 (=105)“).

Freie Plätze für die Beschriftung sucht zeichnung_schilder.py, die Schnittansicht A–A macht zeichnung_schnitt.py.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

import laser
import zeichnung_merkmale as merkmale
import zeichnung_schilder as schilder_
from laser import Dreieck, Kontur, Punkt, Punkt3
from sprache import DATUM, dezimal, kuerzel, t
from zeichnung_schilder import Schild, ueberlappt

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
SCHNITT_MM = 9.0        # Platz neben der Ansicht für Pfeil und Buchstabe des Schnittverlaufs
SCHRAFFUR_MM = 2.5      # Abstand der Schraffurlinien
MAX_GRUPPEN = 6         # so viele verschiedene Radien bzw. Fasen werden höchstens bemaßt
MAX_SCHRAEGEN = 8       # mehr schräge Kanten: Schrift, Zahnrad oder Freiform – dann keine Winkelmaße
MAX_STUFEN = 5          # mehr Stufen in einer Richtung: wohl Schrift oder Muster – dann keine Stufenmaße
WINKEL_SIN = math.sin(math.radians(0.5))      # so schräg darf eine „achsparallele“ Kante sein

# Wo die Maßketten liegen: (Ansicht, Richtung) → Seite. u = waagerecht messen, v = senkrecht. „u+“ und „v+“ liegen
# gegenüber: für Maße, deren Hilfslinie sonst quer durch das Teil liefe
SEITEN = {("vorn", "u"): "unten", ("vorn", "v"): "links", ("oben", "u"): "unten", ("oben", "v"): "links",
          ("links", "u"): "unten", ("links", "v"): "rechts",
          ("vorn", "u+"): "oben", ("vorn", "v+"): "rechts", ("oben", "u+"): "oben", ("oben", "v+"): "rechts",
          ("links", "u+"): "oben", ("links", "v+"): "links"}
OBERE = ("rechts", "oben")      # hier zählt die größere Koordinate als „nah an der Maßlinie“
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
    fase: float = 0.0                     # angefaste Kante, z. B. 1 für 1×45°


@dataclass
class Ansicht:
    sichtbar: list[Kontur] = field(default_factory=list)
    verdeckt: list[Kontur] = field(default_factory=list)
    kreise: list[Kreis] = field(default_factory=list)
    grenzen: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)    # umin, vmin, umax, vmax
    umriss: list[Kontur] = field(default_factory=list)                  # wie ein Schatten: für Stufenmaße
    boegen: list[merkmale.Bogen] = field(default_factory=list)          # Rundungen
    fasen: list[merkmale.Fase] = field(default_factory=list)
    schraegen: list[merkmale.Schraege] = field(default_factory=list)
    schnittflaechen: list[Kontur] = field(default_factory=list)         # Schnittansicht: geschnittenes Material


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
    netz: Netz | None = field(default=None, repr=False)      # zum Schneiden
    schnitt: object = None                 # zeichnung_schnitt.Schnitt: eine Ansicht zeigt den Schnitt A–A

    @property
    def masse(self) -> tuple[float, float, float]:
        """Breite (x), Tiefe (y), Höhe (z) in mm."""
        return tuple(self.hi[k] - self.lo[k] for k in range(3))

    def alle_kreise(self, key: str) -> list[Kreis]:
        """Kreise in Blickrichtung der Ansicht – auch die, die ein Schnitt dort verdeckt."""
        return self.schnitt.kreise if self.schnitt is not None and self.schnitt.key == key else self.ansichten[key].kreise


def projiziere(p: Punkt3, key: str) -> tuple[float, float, float]:
    (au, su), (av, sv), (aw, sw) = SICHT[key]
    return p[au] * su, p[av] * sv, p[aw] * sw


def _grenzen(lo: Punkt3, hi: Punkt3, key: str) -> tuple[float, float, float, float]:
    a = projiziere(lo, key)
    b = projiziere(hi, key)
    return min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])


def zahl(v: float) -> str:
    """Maßzahl: höchstens zwei Nachkommastellen (11,625 → 11,63), auf Deutsch mit Komma."""
    s = f"{math.floor(v * 100 + 0.52) / 100:.2f}".rstrip("0").rstrip(".")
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


def _kanten_netz(n: Netz, key: str, diag: float,
                 deckel: list[Kontur] = ()) -> tuple[list[tuple[Punkt, Punkt]], list[tuple[Punkt, Punkt]]]:
    """Sichtbare und verdeckte Kantenstücke einer Ansicht (2D). deckel: Schnittflächen ganz vorn, sie verdecken
    alles dahinter."""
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

    ganz_vorn = max(p[2] for p in P)

    def verdeckt(u: float, v: float, w: float, eigene: list[int]) -> bool:
        if deckel and w < ganz_vorn - eps and sum(laser._innen((u, v), k.punkte) for k in deckel) % 2:
            return True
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
    if max(math.dist(p, q) for p, q in zip(pts, pts[1:] + pts[:1])) > r:       # Rechteck, Sechseck …
        return None
    return cu, cv, r


def _kreis_art(n: Netz, kanten: list[tuple[int, int]], cu: float, cv: float, r: float,
               key: str) -> tuple[int, bool, bool, bool]:
    """Was liegt an einem Kreis? → (Stimmen für Bohrung, hat einen Boden, hat eine Wand, hat eine 45°-Fase).
    Bohrung: Die Wand-Dreiecke zeigen zur Achse hin (bei einem Zapfen nach außen). Boden: Ein flaches Dreieck an
    der Kreiskante liegt innerhalb des Kreises (bei einer Durchgangsbohrung liegt die Fläche außen herum)."""
    (au, su), (av, sv), (aw, _sw) = SICHT[key]
    stimmen, boden, wand, fase = 0, False, False, False
    for i, j in kanten:
        p, q = n.punkte[i], n.punkte[j]
        du, dv = (p[au] + q[au]) / 2 * su - cu, (p[av] + q[av]) / 2 * sv - cv
        d = math.hypot(du, dv)
        if d < 1e-9 or abs(d - r) > 0.05 * r + 0.01:
            continue
        for t in n.kanten.get((i, j) if i < j else (j, i), ()):
            nn = n.normalen[t]
            if abs(nn[aw]) < 0.9:                            # Wand oder Kegel
                stimmen += 1 if nn[au] * su * du + nn[av] * sv * dv < 0 else -1
                wand = wand or abs(nn[aw]) < 0.2
                fase = fase or 0.68 < abs(nn[aw]) < 0.73
            else:                                            # Deckel oder Boden
                ecken = [n.punkte[x] for x in n.dreiecke[t]]
                mu = sum(e[au] for e in ecken) / 3 * su - cu
                mv = sum(e[av] for e in ecken) / 3 * sv - cv
                if math.hypot(mu, mv) < r * 0.999:
                    boden = True
    return stimmen, boden, wand, fase


def _ebenen(n: Netz, key: str) -> tuple[dict[int, list[Kontur]], dict[int, list[tuple[int, int]]]]:
    """Knickkanten quer zur Blickrichtung, nach Tiefe (in 1/100 mm) sortiert und zu Linienzügen verbunden."""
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
    return {stufe: laser._verketten(segs) for stufe, segs in ebenen.items()}, kanten


def _kreise(n: Netz, key: str, ebenen: dict[int, list[Kontur]], kanten: dict[int, list[tuple[int, int]]],
            groesse: float) -> list[Kreis]:
    """Kreise quer zur Blickrichtung: geschlossene Kantenzüge auf gleicher Tiefe mit Ecken auf einem Kreis. Gleiche
    Kreise auf verschiedenen Tiefen (oben und unten an einer Bohrung) ergeben einen Kreis mit Achse. Von den beiden
    Kreisen einer kleinen Fase bleibt nur der eigentliche Durchmesser."""
    (au, su), (av, sv), (aw, _sw) = SICHT[key]
    gruppen: dict[tuple[int, int, int], list] = {}
    for stufe, konturen in ebenen.items():
        for k in konturen:
            if not k.geschlossen or len(k.punkte) < 7:
                continue
            fit = _kreis_fit(k.punkte)
            if fit:
                cu, cv, r = fit
                eintrag = gruppen.setdefault((round(cu * 50), round(cv * 50), round(r * 50)), [cu, cv, r, []])
                eintrag[3].append((stufe / 100, *_kreis_art(n, kanten[stufe], cu, cv, r, key)))
    fasen: dict[int, float] = {}
    alle = list(gruppen.values())
    for g in alle:                                       # Kreis am Ende einer Fase: gehört zum Nachbarn mit Wand
        if any(wand for *_x, wand, _fa in g[3]) or not any(fa for *_x, fa in g[3]):
            continue
        w = g[3][0][0]
        for h in alle:
            c = abs(h[2] - g[2])
            if (h is not g and math.dist(h[:2], g[:2]) < 0.02 and 1e-3 < c <= min(0.35 * h[2], 0.12 * groesse)
                    and any(wand and fa and abs(abs(x - w) - c) < 0.03 * c + 0.02 for x, _st, _bo, wand, fa in h[3])):
                fasen[id(h)] = c
                h[3].append((w, 0, False, False, False))         # die Bohrung reicht bis zum Anfang der Fase
                g[3] = []
                break
    kreise = []
    for g in alle:
        cu, cv, r, stufen = g
        if not stufen:
            continue
        tiefen = [e[0] for e in stufen]
        enden = []
        for w in (min(tiefen), max(tiefen)):
            p = [0.0, 0.0, 0.0]
            p[au], p[av], p[aw] = cu * su, cv * sv, w
            enden.append((p[0], p[1], p[2]))
        loch = sum(e[1] for e in stufen) > 0
        sackloch = loch and len(stufen) >= 2 and any(e[2] for e in stufen)
        tiefe = max(tiefen) - min(tiefen) if sackloch else None
        kreise.append(Kreis(cu, cv, r, (enden[0], enden[1]), loch, tiefe, fasen.get(id(g), 0.0)))
    kreise.sort(key=lambda c: (-c.r, c.u, c.v))
    return kreise


def _umriss(n: Netz, key: str, deckel: list[Kontur] = ()) -> list[Kontur]:
    """Umriss der Ansicht wie ein Schatten: Vereinigung der Dreiecke, die zum Betrachter zeigen (mit Löchern), und
    der Schnittflächen."""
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
    for k in deckel:                                     # außen gegen den Uhrzeigersinn, Löcher andersherum
        pts = [QPointF(*q) for q in (k.punkte if (k.flaeche() > 0) != k.loch else k.punkte[::-1])]
        weg.addPolygon(QPolygonF(pts + pts[:1]))
    konturen = []
    for poly in weg.simplified().toSubpathPolygons():
        pts = [(q.x(), q.y()) for q in poly]
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        k = laser._vereinfachen(Kontur(pts, True))
        if len(k.punkte) >= 3 and abs(k.flaeche()) > 1e-6:
            konturen.append(k)
    laser._verschachteln(konturen)
    return konturen


def _auf_linie(konturen: list[Kontur], p: Punkt, tol: float) -> bool:
    """Liegt p auf einer der Linien?"""
    for k in konturen:
        pts = k.punkte
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + (pts[:1] if k.geschlossen else [])):
            if min(x0, x1) - tol <= p[0] <= max(x0, x1) + tol and min(y0, y1) - tol <= p[1] <= max(y0, y1) + tol:
                dx, dy = x1 - x0, y1 - y0
                if abs((p[0] - x0) * dy - (p[1] - y0) * dx) <= tol * (math.hypot(dx, dy) or 1.0):
                    return True
    return False


def _merkmale(a: Ansicht, ebenen: dict[int, list[Kontur]], tol: float) -> None:
    """Rundungen, Fasen und Schrägen der Ansicht eintragen: aus dem Umriss, den Schnittflächen und den sichtbaren
    Kanten von Taschen, Nuten und Aufsätzen (kleine Formen wie Buchstaben zählen nicht)."""
    umin, vmin, umax, vmax = a.grenzen
    groesse = max(umax - umin, vmax - vmin)
    innen = []
    for konturen in ebenen.values():
        for k in konturen:
            if k.geschlossen and len(k.punkte) >= 3:
                us, vs = [p[0] for p in k.punkte], [p[1] for p in k.punkte]
                if max(max(us) - min(us), max(vs) - min(vs)) >= 0.25 * groesse:
                    innen.append(Kontur(k.punkte, True, 1))
    def neu(p: Punkt, vorhanden: list[Punkt]) -> bool:
        return not any(math.dist(p, q) <= 0.02 * groesse for q in vorhanden) and _auf_linie(a.sichtbar, p, tol)
    a.boegen, a.fasen, a.schraegen = merkmale.finde(a.umriss, groesse)
    for konturen in (a.schnittflaechen, innen[:60]):         # was der Umriss schon zeigt, zählt nicht noch einmal
        for alt, dazu in zip((a.boegen, a.fasen, a.schraegen), merkmale.finde(konturen, groesse)):
            alt += [x for x in dazu if neu(x.mitte, [y.mitte for y in alt])]
    # Bohrungen und runde Außenformen haben schon ihr Ø-Maß
    a.boegen = [x for x in a.boegen if x.winkel < 350 and not any(
        math.dist((x.u, x.v), (c.u, c.v)) <= 0.02 * c.r + tol and abs(x.r - c.r) <= 0.02 * c.r + tol for c in a.kreise)]


def ansicht_aus_netz(n: Netz, key: str, lo: Punkt3, hi: Punkt3, schnittflaechen: list[Kontur] = ()) -> Ansicht:
    diag = math.dist(lo, hi) or 1.0
    sicht, verd = _kanten_netz(n, key, diag, schnittflaechen)
    verd = [] if schnittflaechen else _ohne_ueberdeckte(verd, sicht, 2e-4 * diag)
    grenzen = _grenzen(lo, hi, key)
    ebenen, kanten = _ebenen(n, key)
    groesse = max(grenzen[2] - grenzen[0], grenzen[3] - grenzen[1])
    a = Ansicht(_linien(sicht), _linien(verd), _kreise(n, key, ebenen, kanten, groesse), grenzen,
                _umriss(n, key, schnittflaechen), schnittflaechen=list(schnittflaechen))
    if schnittflaechen:                                  # hinter dem geschnittenen Material sieht man keinen Kreis
        a.kreise = [c for c in a.kreise if any(_auf_linie(a.sichtbar, (c.u + c.r * math.cos(w), c.v + c.r * math.sin(w)),
                                                          0.02 * c.r + 1e-3 * diag) for w in range(6))]
    _merkmale(a, ebenen, 1e-3 * diag)
    return a


def _genaue_grenzen(z: Zeichnung) -> None:
    """Runde Außenformen sind im Netz ein Vieleck und damit einen Hauch zu klein (29,98 statt 30): Liegt ein Kreis
    oder Bogen fast am Rand, gilt sein Durchmesser."""
    lo, hi = list(z.lo), list(z.hi)
    for key, a in z.ansichten.items():
        rund = [(c.u, c.v, c.r) for c in a.kreise if not c.loch]
        rund += [(b.u, b.v, b.r) for b in a.boegen if not b.innen and b.winkel >= 80]
        for u, v, r in rund:
            for (achse, vz), m in ((SICHT[key][0], u), (SICHT[key][1], v)):
                for ende in (m - r, m + r):
                    w = ende * vz
                    fehlt = 0.004 * r + 1e-3
                    if 0 < lo[achse] - w <= fehlt:
                        lo[achse] = w
                    elif 0 < w - hi[achse] <= fehlt:
                        hi[achse] = w
    z.lo, z.hi = (lo[0], lo[1], lo[2]), (hi[0], hi[1], hi[2])
    for key, a in z.ansichten.items():
        a.grenzen = _grenzen(z.lo, z.hi, key)


def aus_netz(dreiecke: list[Dreieck], titel: str = "") -> Zeichnung:
    """Zeichnung aus dem Dreiecksnetz (STL) – für jeden Reiter."""
    if not dreiecke:
        raise ZeichnungFehler(t("Das Modell ist leer.", "The model is empty."))
    n = netz(dreiecke)
    if not n.dreiecke:
        raise ZeichnungFehler(t("Das Modell hat keine Flächen.", "The model has no faces."))
    lo, hi = laser.grenzen(dreiecke)
    z = Zeichnung({key: ansicht_aus_netz(n, key, lo, hi) for key in SICHT}, lo, hi, titel, netz=n)
    _genaue_grenzen(z)
    return z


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
    return SICHT[key][0] if richtung[0] == "u" else SICHT[key][1]


def _kreis_bezuege(a: Ansicht, richtung: str, seite: str, tol: float) -> list[Bezug]:
    """Lagemaße der Kreise einer Ansicht in einer Richtung (eine Koordinate je Bohrungsreihe)."""
    umin, vmin, umax, vmax = a.grenzen
    i = 0 if richtung[0] == "u" else 1
    lo, hi = (umin, umax) if i == 0 else (vmin, vmax)

    def mitte(c: Kreis) -> float:
        return c.u if i == 0 else c.v

    def quer(c: Kreis) -> float:
        return c.v if i == 0 else c.u

    runde = a.kreise + [Kreis(b.u, b.v, b.r, ((0, 0, 0), (0, 0, 0)), True) for b in a.boegen
                        if b.innen and b.winkel >= 170]              # Enden von Langlöchern
    # Füllt ein Kreis die Ansicht ganz aus (runde Scheibe), liegt alles Runde um diese Mitte: kein Lagemaß nötig
    symmetrisch = [mitte(c) for c in a.kreise
                   if abs(mitte(c) - c.r - lo) <= 0.03 * c.r + tol and abs(mitte(c) + c.r - hi) <= 0.03 * c.r + tol]
    werte: list[tuple[float, Kreis]] = []
    for c in sorted(runde, key=mitte):
        w = mitte(c)
        if abs(w - lo) <= tol or abs(w - hi) <= tol or any(abs(w - m) <= tol for m in symmetrisch):
            continue
        if werte and abs(w - werte[-1][0]) <= tol:
            alt = werte[-1][1]                         # die Hilfslinie kommt vom Kreis, der der Maßlinie am nächsten ist
            if (quer(c) + c.r > quer(alt) + alt.r) if seite in OBERE else (quer(c) - c.r < quer(alt) - alt.r):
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
    i = 0 if richtung[0] == "u" else 1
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
    zylinder, im_schnitt_weg = [], []
    for anders, b in z.ansichten.items():
        for c in z.alle_kreise(anders):
            pa, pb = projiziere(c.achse[0], key), projiziere(c.achse[1], key)
            if abs(pa[i] - pb[i]) <= tol:
                gezeigt = any(math.dist((c.u, c.v), (d.u, d.v)) <= tol and abs(c.r - d.r) <= tol for d in b.kreise)
                (zylinder if gezeigt else im_schnitt_weg).append((pa[i], c.r))
    mindestens = 0.05 * max(umax - umin, vmax - vmin)        # kürzere Kanten: Schrift, Rundungen, Kleinkram
    stufen = [g for g in gruppen
              if abs(g[0] - lo) > tol and abs(g[0] - hi) > tol and g[1] >= mindestens
              and not any(abs(abs(g[0] - m) - r) <= 0.03 * r + tol for m, r in zylinder)]
    for g in stufen:                       # Kreis im Schnitt nicht zu sehen: Dann nennt die Stufe den Durchmesser, genau
        for m, r in im_schnitt_weg:
            for w in (m - r, m + r):
                if abs(g[0] - w) <= 0.004 * r + tol:
                    g[0] = w
    if z.schnitt is not None and z.schnitt.key == key:       # nur echte Kanten, nicht wo die Ebene eine Schräge trifft
        achse, vz = _richtung_achse(key, richtung)
        stufen = [g for g in stufen if any(abs(p[achse] * vz - g[0]) <= tol for p in z.netz.punkte)]
    if len(stufen) > MAX_STUFEN:
        stufen = [g for g in stufen if g[1] >= 0.25 * quer_laenge]
    return stufen if len(stufen) <= MAX_STUFEN else []


def _kante_quer(a: Ansicht, richtung: str, wert: float, seite: str, tol: float) -> float | None:
    """Wo das Teil an der Koordinate wert der Maßlinie am nächsten ist (Anfang der Maßhilfslinie), aus dem Umriss.
    None: nicht gefunden, die Hilfslinie beginnt dann an der Kante der Ansicht."""
    i = 0 if richtung[0] == "u" else 1
    quer = [q[1 - i] for k in a.umriss for q in k.punkte if abs(q[i] - wert) <= max(tol, 1e-3)]
    if not quer:
        return None
    return max(quer) if seite in OBERE else min(quer)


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
            if (x > quer + tol) if seite in OBERE else (x < quer - tol):
                xs.append(x)
    return xs


def _erreichbar(a: Ansicht, richtung: str, wert: float, quer: float, seite: str, tol: float) -> int:
    """Kommt die Maßhilfslinie von der Maßlinie zur Kante, ohne quer durch das Teil zu laufen? Geprüft knapp neben
    der Kante. 2: frei oder nur durch eine dünne Wand (knapp ein Drittel der Ansicht). 1: einmal hinein, höchstens
    durch die halbe Ansicht oder ohne eine sichtbare Kante zu kreuzen. 0: nein, z. B. raus und wieder hinein (Deckel
    neben der Box)."""
    i = 0 if richtung[0] == "u" else 1
    umin, vmin, umax, vmax = a.grenzen
    eps = max(10 * tol, 1e-3 * max(umax - umin, vmax - vmin))
    quer_weite = (vmax - vmin) if i == 0 else (umax - umin)
    guete = 0
    for c in (wert - eps, wert + eps):
        xs = _kreuzungen(a.umriss, i, c, quer, seite, tol, geschlossen=True)
        if not xs or (len(xs) == 1 and abs(quer - xs[0]) <= 0.3 * quer_weite):
            return 2
        if len(xs) == 1 and (abs(quer - xs[0]) <= 0.5 * quer_weite
                             or len(_kreuzungen(a.sichtbar, i, c, quer, seite, tol)) <= 1):
            guete = 1
    return guete


def _beste_seite(a: Ansicht, key: str, richtung: str, wert: float, quer: tuple[float, float],
                 tol: float) -> tuple[int, str, float] | None:
    """Seite für ein Maß: links bzw. unten, wenn die Hilfslinie dort frei läuft, sonst gegenüber. quer: Lage der Kante
    für die untere und die obere Seite → (Rang, Richtung mit oder ohne „+“, Anfang der Hilfslinie)."""
    wahl = []
    for r, zusatz in ((richtung, 0), (richtung + "+", 1)):
        seite = SEITEN[(key, r)]
        q = quer[1] if seite in OBERE else quer[0]
        guete = _erreichbar(a, r, wert, q, seite, tol)
        if guete:
            wahl.append((4 * (2 - guete) + 2 * zusatz, r, q))
    return min(wahl) if wahl else None


Plan = dict[tuple[str, str], list[Reihe]]


def planen(z: Zeichnung) -> tuple[Plan, dict[str, list[merkmale.Schraege]]]:
    """Welche Maße wohin: je Ansicht und Richtung eine Maßkette (Lage der Bohrungen und Stufen) von der linken bzw.
    unteren Kante aus, weiter außen das Gesamtmaß. Jede Koordinate des Teils wird nur einmal bemaßt. Dazu je Ansicht
    die schrägen Kanten, die ein Winkelmaß brauchen."""
    tol = _toleranz(z)
    punkte: dict[tuple[str, str], list[Bezug]] = {k: [] for k in SEITEN}
    belegt: list[tuple[int, float]] = []
    haupt = [k for k in SEITEN if not k[1].endswith("+")]

    def bekannt(achse: int, wert: float) -> bool:
        return (min(abs(wert - z.lo[achse]), abs(wert - z.hi[achse])) <= tol
                or any(a == achse and abs(w - wert) <= tol for a, w in belegt))

    for key, richtung in haupt:
        achse, vz = _richtung_achse(key, richtung)
        for b in _kreis_bezuege(z.ansichten[key], richtung, SEITEN[(key, richtung)], tol):
            punkte[(key, richtung)].append(b)
            belegt.append((achse, b.wert * vz))
    kandidaten = []
    for key, richtung in haupt:
        achse, vz = _richtung_achse(key, richtung)
        for w, _laenge, q0, q1 in _stufen(z, key, richtung, tol):
            seite = _beste_seite(z.ansichten[key], key, richtung, w, (q0, q1), tol)
            if seite:
                rang = VORRANG[achse].index(key) if key in VORRANG[achse] else 9
                kandidaten.append((rang + seite[0], achse, w * vz, key, seite[1], Bezug(w, seite[2])))
    for _rang, achse, wert, key, richtung, b in sorted(kandidaten, key=lambda k: k[0]):
        if not any(a == achse and abs(w - wert) <= tol for a, w in belegt):
            belegt.append((achse, wert))
            punkte[(key, richtung)].append(b)

    # Schräge Kanten: ein glatter Winkel (30°) und eine bekannte Ecke genügen; sonst die Lage beider Ecken
    winkel: dict[str, list[merkmale.Schraege]] = {}
    for key, a in z.ansichten.items():
        def offen(p: Punkt) -> list[str]:
            return [r for r in ("u", "v") if not bekannt(_richtung_achse(key, r)[0],
                                                         p[0 if r == "u" else 1] * _richtung_achse(key, r)[1])]

        def dazu(p: Punkt, richtung: str) -> bool:
            i = 0 if richtung == "u" else 1
            if len(punkte[(key, richtung)]) + len(punkte[(key, richtung + "+")]) > MAX_STUFEN + 2:
                return False
            # auf gleicher Höhe kann eine Ecke näher an der Maßlinie liegen (gegenüber, bei symmetrischen Teilen)
            quer = [_kante_quer(a, richtung, p[i], s, tol) for s in ("unten", "oben")]
            seite = _beste_seite(a, key, richtung, p[i], tuple(p[1 - i] if q is None else q for q in quer), tol)
            if not seite:
                return False
            achse, vz = _richtung_achse(key, richtung)
            punkte[(key, seite[1])].append(Bezug(p[i], seite[2]))
            belegt.append((achse, p[i] * vz))
            return True
        winkel[key] = []
        if len(a.schraegen) > MAX_SCHRAEGEN:              # Schrift, Zahnrad, Freiform: nicht bemaßen
            continue
        for x in a.schraegen:
            ecken = sorted((x.a, x.b), key=lambda p: len(offen(p)))
            if merkmale.rund(x.neigung):
                winkel[key].append(x)
                if offen(ecken[0]) and not any(all(dazu(p, r) for r in offen(p)) for p in ecken):
                    continue
            elif not all([dazu(p, r) for p in ecken for r in offen(p)]):
                winkel[key].append(x)

    plan: Plan = {}
    for (key, richtung), seite in SEITEN.items():
        a = z.ansichten[key]
        umin, vmin, umax, vmax = a.grenzen
        lo, hi = (umin, umax) if richtung[0] == "u" else (vmin, vmax)
        kette: list[Bezug] = []
        for b in sorted(punkte[(key, richtung)], key=lambda b: b.wert):
            if not kette or b.wert - kette[-1].wert > tol:
                kette.append(b)
        anfang = Bezug(lo, _kante_quer(a, richtung, lo, seite, tol))
        reihen = [Reihe([anfang, *kette])] if kette else []
        if len(kette) > 1 and richtung.endswith("+"):     # z. B. Breite einer Lasche: mittig, also ohne Bezugskante
            mitten = [(lo + hi) / 2] + [c.u if richtung[0] == "u" else c.v for c in a.kreise]
            if any(all(any(abs(b.wert + c.wert - 2 * m) <= 2 * tol for c in kette) for b in kette) for m in mitten):
                reihen = [Reihe(kette)]
        if (key, richtung) in GESAMT:
            reihen.append(Reihe([anfang, Bezug(hi, _kante_quer(a, richtung, hi, seite, tol))], gesamt=True))
        plan[(key, richtung)] = reihen
    return plan, winkel


def massplan(z: Zeichnung) -> Plan:
    return planen(z)[0]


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


def _ungefaehr(s: str, hoehe: float) -> float:
    """Geschätzte Breite eines Namens in mm."""
    return len(s) * hoehe * 0.72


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


def _reihen_lage(ebenen: list[int], innen: bool, frei: float = 0.0) -> tuple[list[float], float]:
    """Abstände der Maßlinien von der Ansicht und Platzbedarf dieser Seite. innen: Die Maßzahlen stehen zwischen
    Ansicht und Maßlinie (unten und rechts), sonst außen (links gedreht, oben). frei: Platz neben der Ansicht, den
    schon der Schnittverlauf braucht."""
    abstaende: list[float] = []
    for k, ebene in enumerate(ebenen):
        text = 0.8 + TEXT_MM + EBENE * ebene + 1.5
        if k == 0:
            abstaende.append(max(MASSLINIE, frei + (text if innen else 1.5)))
        else:
            vorher = 0.8 + TEXT_MM + EBENE * ebenen[k - 1] + 1.5
            abstaende.append(abstaende[-1] + max(REIHE, text if innen else vorher))
    if not abstaende:
        return [], 0.0
    return abstaende, abstaende[-1] + (2.5 if innen else 0.8 + TEXT_MM + EBENE * ebenen[-1] + 1.0)


# ---------------------------------------------------------------------- Beschriftung: Ø, R, Fasen, Winkel

@dataclass
class Angabe:
    """Text mit Hinweislinie und alle Stellen, auf die er zeigen darf."""
    text: str
    stellen: list                 # Kreis, Bogen oder Fase


def _glatt(v: float) -> float:
    """Maß aus dem Dreiecksnetz auf das wahrscheinlich gemeinte runden: 1,499 → 1,5, aber 3,33 bleibt."""
    return round(v, 1) if abs(v - round(v, 1)) <= 0.012 + 0.0005 * v else v


def _kreis_angaben(a: Ansicht, fasen_dazu: bool = True) -> tuple[list[Angabe], str]:
    """Durchmesser je Ansicht und Größe einmal („3× Ø5“, „Ø8, 24 tief, Fase 1×45°“). Haben alle Bohrungen dieselbe
    Tiefe, steht sie einmal als Hinweis darüber („alle Bohrungen 15 tief“) → (Angaben, Hinweis)."""
    tiefen = {round(c.tiefe, 3) if c.tiefe else None for c in a.kreise if c.loch}
    gemeinsam = next(iter(tiefen)) if len(tiefen) == 1 and None not in tiefen else None
    if gemeinsam is not None and len({zahl(2 * c.r) for c in a.kreise if c.loch}) < 2:   # eine Größe: direkt dazu
        gemeinsam = None
    gruppen: dict[str, list[Kreis]] = {}
    for c in a.kreise:
        s = f"Ø{zahl(2 * c.r)}"
        if c.tiefe and gemeinsam is None:
            s += f", {zahl(c.tiefe)} {TIEF}"
        if c.fase and fasen_dazu:
            s += t(", Fase ", ", chamfer ") + f"{zahl(_glatt(c.fase))}×45°"
        gruppen.setdefault(s, []).append(c)
    angaben = [Angabe((f"{len(cs)}× " if len(cs) > 1 else "") + s, cs) for s, cs in gruppen.items()]
    hinweis = "" if gemeinsam is None else t(f"alle Bohrungen {zahl(gemeinsam)} tief", f"all holes {zahl(gemeinsam)} deep")
    return angaben[:10], hinweis


def _einmal_je_ring(z: Zeichnung, key: str, merkmale_: list, groesse, tol: float) -> list:
    """Eine Fase oder Rundung rund um eine Achse erscheint in der Seitenansicht doppelt (oben und unten): nur einmal
    zählen."""
    achsen = []
    for anders in z.ansichten:
        for c in z.alle_kreise(anders) if anders != key else ():
            p, q = projiziere(c.achse[0], key), projiziere(c.achse[1], key)
            achsen += [(i, p[i], c.r) for i in (0, 1) if abs(p[i] - q[i]) <= tol < abs(p[1 - i] - q[1 - i])]
    out: list = []
    for m in merkmale_:
        doppelt = any(abs(m.mitte[1 - i] - n.mitte[1 - i]) <= 3 * tol and abs(m.mitte[i] + n.mitte[i] - 2 * w) <= 6 * tol
                      and abs(abs(m.mitte[i] - w) - r) <= groesse(m) + 6 * tol
                      for n in out for i, w, r in achsen)
        if not doppelt:
            out.append(m)
    return out


def _verteile(z: Zeichnung, feld: str, groesse, gewicht, text) -> tuple[dict[str, list[Angabe]], list[str]]:
    """Rundungen bzw. Fasen gleicher Größe zusammenfassen und auf die Ansichten verteilen. Kommt dieselbe Größe in
    mehreren Ansichten vor, wird sie nur in einer bemaßt; für den Rest steht ein Hinweis über dem Schriftfeld („Nicht
    bemaßte Rundungen R1“) – außer es wären mehrere Größen, dann wird überall bemaßt."""
    tol = _toleranz(z)
    alle = sorted(((groesse(m), key, m) for key, a in z.ansichten.items() for m in getattr(a, feld)), key=lambda x: x[0])
    gruppen: list[list] = []
    for g, key, m in alle:
        if gruppen and g - gruppen[-1][-1][0] <= 0.05 + 0.01 * g:
            gruppen[-1].append((g, key, m))
        else:
            gruppen.append([(g, key, m)])
    gruppen.sort(key=lambda gr: -sum(gewicht(m) for _g, _k, m in gr))
    out: dict[str, list[Angabe]] = {key: [] for key in z.ansichten}
    mehrfach = []
    for gr in gruppen[:MAX_GRUPPEN]:
        wert = max(gr, key=lambda x: gewicht(x[2]))[0]
        je = {key: ms for key in z.ansichten if (ms := [m for _g, k, m in gr if k == key])}
        anzahl = {key: len(_einmal_je_ring(z, key, ms, groesse, tol)) for key, ms in je.items()}
        for nr, key in enumerate(sorted(je, key=lambda k: -anzahl[k])):
            angabe = Angabe((f"{anzahl[key]}× " if anzahl[key] > 1 else "") + text(wert, je[key]), je[key])
            if nr == 0:
                out[key].append(angabe)
            else:
                mehrfach.append((text(wert, je[key]), key, angabe))
    texte = {s for s, _k, _a in mehrfach}
    if len(texte) > 1:
        for _s, key, angabe in mehrfach:
            out[key].append(angabe)
        texte = set()
    return out, sorted(texte)


@dataclass
class Beschriftung:
    angaben: dict[str, list[Angabe]]                  # je Ansicht: Rundungen, Fasen, Durchmesser
    ueber: dict[str, str]                             # je Ansicht: „alle Bohrungen 15 tief“
    winkel: dict[str, list[list[merkmale.Schraege]]]  # je Ansicht: gleich geneigte Kanten zusammen
    hinweise: list[str]                               # über dem Schriftfeld


def beschriftung(z: Zeichnung, schraegen: dict[str, list[merkmale.Schraege]]) -> Beschriftung:
    """Alles, was unabhängig vom Maßstab an Texten auf das Blatt kommt (außer den Maßketten)."""
    def rund_text(r: float, ms: list) -> str:
        return f"Ø{zahl(_glatt(2 * r))}" if all(m.winkel > 190 for m in ms) else f"R{zahl(_glatt(r))}"
    angaben, hinweise = _verteile(z, "boegen", lambda b: b.r, lambda b: b.r * b.winkel, rund_text)
    fasen, fasen_h = _verteile(z, "fasen", lambda f: f.breite, lambda f: 1.0,
                               lambda c, _ms: f"{zahl(_glatt(c))}×45°")
    schon = {round(_glatt(f.breite), 2) for a in z.ansichten.values() for f in a.fasen}
    lochfasen = {round(_glatt(c.fase), 2) for a in z.ansichten.values() for c in a.kreise if c.fase and c.loch}
    fasen_dazu = not lochfasen <= schon                       # sonst steht die Größe schon an einer anderen Kante
    if lochfasen and not fasen_dazu and not z.schnitt and len(lochfasen) == 1:
        fasen_h = sorted({*fasen_h, f"{zahl(lochfasen.pop())}×45°"})
    texte = [t("Nicht bemaßte Rundungen ", "Rounded edges without a dimension: ") + ", ".join(hinweise)] if hinweise else []
    if fasen_h:
        texte.append(t("Nicht bemaßte Fasen ", "Chamfers without a dimension: ") + ", ".join(fasen_h))
    ueber = {}
    for key, a in z.ansichten.items():
        kreise, ueber[key] = _kreis_angaben(replace(a, kreise=[c if c.loch else replace(c, fase=0.0) for c in a.kreise]),
                                            fasen_dazu)
        angaben[key] += fasen[key] + kreise
    winkel: dict[str, list[list[merkmale.Schraege]]] = {}
    for key, xs in schraegen.items():
        winkel[key] = []
        for x in xs:
            for gruppe in winkel[key]:
                if abs(gruppe[0].neigung - x.neigung) < 0.1:
                    if not any(math.dist(x.aus, (-y.aus[0], -y.aus[1])) < 0.02 for y in gruppe):
                        gruppe.append(x)                      # parallele Gegenkante (schräge Wand): ein Winkel genügt
                    break
            else:
                winkel[key].append([x])
    return Beschriftung(angaben, ueber, winkel, texte)


_GRAD = (45, 60, 30, 75, 20, 135, 120, 105, 150, -45, -60, -30, -135)      # Richtung der Hinweislinie an Kreisen


def _stellen(angabe: Angabe, papier, s: float, nach_rechts: bool) -> list[tuple[Punkt, Punkt, float]]:
    """Mögliche Spitzen und Richtungen der Hinweislinie einer Angabe (Papier-mm)."""
    out = []
    if isinstance(angabe.stellen[0], Kreis):
        sx = 1 if nach_rechts else -1
        for nr, c in enumerate(sorted(angabe.stellen, key=lambda c: (-c.v, -sx * c.u))[:5]):
            mx, my = papier((c.u, c.v))
            for k, grad in enumerate(_GRAD):
                w = math.radians(grad)
                d = (sx * math.cos(w), -math.sin(w))
                out.append(((mx + d[0] * c.r * s, my + d[1] * c.r * s), d, 0.3 * nr + 0.25 * k))
        return out
    for nr, m in enumerate(angabe.stellen[:6]):
        for k, grad in enumerate((0, 15, -15, 30, -30)):
            w = math.radians(grad)
            d = (m.aus[0] * math.cos(w) - m.aus[1] * math.sin(w), m.aus[0] * math.sin(w) + m.aus[1] * math.cos(w))
            p = m.mitte
            if isinstance(m, merkmale.Bogen):
                if abs(grad) > m.winkel / 2 - 5:
                    continue
                vz = -1 if m.innen else 1
                p = (m.u + vz * m.r * d[0], m.v + vz * m.r * d[1])
            out.append((papier(p), (d[0], -d[1]), 0.3 * nr + 0.2 * k))
    return out


def _schenkel(gruppe: list[merkmale.Schraege], papier, s: float) -> list[schilder_.Schenkel]:
    """Mögliche Lagen eines Winkelmaßes: an jeder Ecke zur Nachbarkante oder zu ihrer Verlängerung."""
    out = []
    for nr, x in enumerate(gruppe[:4]):
        for ecke, ende, nachbar in ((x.a, x.b, x.vor), (x.b, x.a, x.nach)):
            w1 = math.atan2(-(ende[1] - ecke[1]), ende[0] - ecke[0])
            if nachbar is not None:
                n = (nachbar[0] - ecke[0], nachbar[1] - ecke[1])
                kosten = 0.0 if abs(n[0]) > abs(n[1]) else 1.5         # lieber gegen die Waagerechte
                zweite = [(math.atan2(-n[1], n[0]), math.hypot(*n) * s, kosten),
                          (math.atan2(n[1], -n[0]), 0.0, kosten + 1.0)]
            else:
                zweite = [(0.0 if ende[0] > ecke[0] else math.pi, 0.0, 3.0)]
            for w2, lang, kosten in zweite:
                d = (w2 - w1 + math.pi) % (2 * math.pi) - math.pi
                grad = abs(math.degrees(d))
                if not 4.0 < grad <= 91.0:
                    continue
                text = (f"{len(gruppe)}× " if len(gruppe) > 1 else "") + f"{zahl(round(grad, 1))}°"
                laengen = (math.dist(ecke, ende) * s, lang)
                von, bis = (w1, w1 + d) if d > 0 else (w1 + d, w1)
                out.append(schilder_.Schenkel(text, _textbreite(text), papier(ecke), von, bis,
                                              *(laengen if d > 0 else laengen[::-1]), kosten + 0.5 * nr))
    return out


@dataclass
class Lage:
    """Alles, was vom Maßstab abhängt: Maßlinien, Maßzahlen, Hinweise und der Platz um jede Ansicht."""
    abstaende: dict[tuple[str, str], list[float]]
    texte: dict[tuple[str, str], list[list[tuple[int, int, str, float, int]]]]   # je Reihe: von, bis, Text, Mitte, Ebene
    schilder: dict[str, list[Schild]]
    winkel: dict[str, list[schilder_.Winkelmass]]
    rand: dict[str, dict[str, float]]
    plan: Plan
    namen: dict[str, float]                 # Grundlinie des Ansichtsnamens: Abstand von der Ansicht
    hinweise: list[str]
    schraffur: list[tuple[Punkt, Punkt]]    # Linien der Schnittfläche (mm in der Ansicht)


NAME = 3.5      # Platz über der Grundlinie des Ansichtsnamens (2,5 mm Schrift)


def schnittverlauf(z: Zeichnung, s: float) -> tuple[str, tuple[Punkt, Punkt], Punkt] | None:
    """Wo der Schnitt A–A eingezeichnet wird → (Ansicht, Anfang und Ende der Linie, Blickrichtung), Papier-mm."""
    if z.schnitt is None:
        return None
    from zeichnung_schnitt import EBENEN
    _achse, key, richtung = EBENEN[z.schnitt.key]
    umin, vmin, umax, vmax = z.ansichten[key].grenzen
    if richtung == "v":                                    # Vorderansicht geschnitten: Blick nach hinten (oben im Bild)
        y = (vmax - z.schnitt.lage) * s
        return key, ((0.0, y), ((umax - umin) * s, y)), (0.0, -1.0)
    x = (z.schnitt.lage - umin) * s
    return key, ((x, 0.0), (x, (vmax - vmin) * s)), (1.0, 0.0)


def _achse_zeigen(z: Zeichnung, key: str, c: Kreis) -> bool:
    """Gehört die Achse des Kreises in die Ansicht key? Im Schnitt nur, wenn sie in der Schnittebene liegt."""
    if z.schnitt is None or z.schnitt.key != key:
        return True
    achse = SICHT[key][2][0]
    return all(abs(p[achse] - z.schnitt.lage) <= 5 * _toleranz(z) for p in c.achse)


def _belegen(z: Zeichnung, key: str, s: float, ketten: list, schraffur_: list, verlauf) -> schilder_.Platz:
    """Kanten, Mittellinien, Maßketten und Schnittverlauf einer Ansicht eintragen."""
    a = z.ansichten[key]
    umin, vmin, umax, vmax = a.grenzen
    W, H = (umax - umin) * s, (vmax - vmin) * s
    platz = schilder_.Platz((W, H), TEXT_MM)

    def f(p) -> Punkt:
        return (p[0] - umin) * s, (vmax - p[1]) * s
    for konturen, kosten in ((a.verdeckt if z.verdeckte else [], 1.5), (a.sichtbar, 3.0)):
        for k in konturen:
            pts = [f(p) for p in k.punkte]
            for p, q in zip(pts, pts[1:] + (pts[:1] if k.geschlossen else [])):
                platz.linie(p, q, kosten)
    for p, q in schraffur_:
        platz.linie(f(p), f(q), 1.0)
    for anders in z.ansichten:
        for c in a.kreise if anders == key else z.alle_kreise(anders):
            if anders == key:
                x, y, r = *f((c.u, c.v)), c.r * s + 2.0
                platz.linie((x - r, y), (x + r, y), 1.0)
                platz.linie((x, y - r), (x, y + r), 1.0)
            elif _achse_zeigen(z, key, c):
                platz.linie(f(projiziere(c.achse[0], key)), f(projiziere(c.achse[1], key)), 1.0)
    for seite, richtung, reihen, abstaende, breite, (von, bis), zahlen in ketten:
        waagerecht = richtung[0] == "u"
        zone = {"unten": (von, H + 0.5, bis, H + breite), "oben": (von, -breite, bis, -0.5),
                "links": (-breite, H - bis, -0.5, H - von), "rechts": (W + 0.5, H - bis, W + breite, H - von)}[seite]
        platz.zonen.append(zone)
        platz.rand[seite] = max(platz.rand[seite], breite)
        for abstand, teile in zip(abstaende, zahlen):          # keine Hinweislinie durch eine Maßzahl
            ml = {"unten": H + abstand, "oben": -abstand, "links": -abstand, "rechts": W + abstand}[seite]
            for _i, _j, wert, m, ebene in teile:
                b, weg = _textbreite(wert) / 2 + 0.4, ml - 0.8 - EBENE * ebene
                platz.texte.append((m - b, weg - TEXT_MM - 0.4, m + b, weg + 0.4) if waagerecht else
                                   (weg - TEXT_MM - 0.4, H - m - b, weg + 0.4, H - m + b))
        ml = {"unten": H + abstaende[-1], "oben": -abstaende[-1], "links": -abstaende[-1], "rechts": W + abstaende[-1]}[seite]
        for reihe in reihen:
            for b in reihe.punkte:
                if b.quer is not None:
                    x, y = f((b.wert, b.quer) if waagerecht else (b.quer, b.wert))
                    platz.linie((x, y), (x, ml) if waagerecht else (ml, y), 1.2)
    if verlauf and verlauf[0] == key:
        _key, ((x0, y0), (x1, y1)), (dx, dy) = verlauf
        platz.linie((x0, y0), (x1, y1), 1.5)
        for x, y in ((x0, y0), (x1, y1)):
            if dx:                                         # senkrechte Linie: Pfeile oben und unten
                platz.zonen.append((x - 8.0, y - SCHNITT_MM, x + 1.0, y) if y == y0 else (x - 8.0, y, x + 1.0, y + SCHNITT_MM))
            else:
                platz.zonen.append((x - SCHNITT_MM, y - 1.0, x, y + 8.0) if x == x0 else (x, y - 1.0, x + SCHNITT_MM, y + 8.0))
        for seite in ("oben", "unten") if dx else ("links", "rechts"):
            platz.rand[seite] = max(platz.rand[seite], SCHNITT_MM)
        if dx:
            platz.rand["links"] = max(platz.rand["links"], 8.0 - x0)
        else:
            platz.rand["unten"] = max(platz.rand["unten"], y0 + 8.0 - H)
    return platz


def _lage(z: Zeichnung, plan: Plan, texte_: Beschriftung, s: float) -> Lage:
    tol = _toleranz(z)
    abstaende, texte = {}, {}
    laengs = {key: {"oben": 0.0, "unten": 0.0, "links": 0.0, "rechts": 0.0} for key in SICHT}
    ketten: dict[str, list] = {key: [] for key in SICHT}
    verlauf = schnittverlauf(z, s)
    for (key, richtung), reihen in plan.items():
        umin, vmin, umax, vmax = z.ansichten[key].grenzen
        lo, laenge = (umin, (umax - umin) * s) if richtung[0] == "u" else (vmin, (vmax - vmin) * s)
        alle, ebenen = [], []
        vor = nach = 0.0                         # wie weit Pfeile und Zahlen längs über die Ansicht hinausgehen
        von, bis = math.inf, -math.inf
        for reihe in reihen:
            werte = [b.wert for b in reihe.punkte]
            teile = _abschnitte(werte, tol)
            abschnitte = [((werte[i] - lo) * s, (werte[j] - lo) * s, _textbreite(t)) for i, j, t in teile]
            lagen = _textlagen(abschnitte)
            alle.append([(i, j, t, m, e) for (i, j, t), (m, e) in zip(teile, lagen)])
            ebenen.append(max([e for _m, e in lagen], default=0))
            for k, ((a, b, w), (m, _e)) in enumerate(zip(abschnitte, lagen)):
                kurz = b - a < 6.0
                anfang = min(m - w / 2, a - 5.0 if kurz and k == 0 else a)
                ende = max(m + w / 2, b + 5.0 if kurz and k == len(teile) - 1 else b)
                von, bis = min(von, anfang), max(bis, ende)
                vor, nach = max(vor, -anfang), max(nach, ende - laenge)
        seite = SEITEN[(key, richtung)]
        frei = 0.0
        if verlauf and verlauf[0] == key and (seite in ("oben", "unten")) == bool(verlauf[2][0]):
            frei = SCHNITT_MM
        abstaende[(key, richtung)], platz = _reihen_lage(ebenen, seite in ("unten", "rechts"), frei)
        texte[(key, richtung)] = alle
        if reihen:
            ketten[key].append((seite, richtung, reihen, abstaende[(key, richtung)], platz, (von - 1.0, bis + 1.0), alle))
        davor, dahinter = ("links", "rechts") if richtung[0] == "u" else ("unten", "oben")
        laengs[key][davor] = max(laengs[key][davor], vor)
        laengs[key][dahinter] = max(laengs[key][dahinter], nach)
    schilder, winkel, rand, linien = {}, {}, {}, []
    for key, a in z.ansichten.items():
        schraffiert = []
        if a.schnittflaechen:
            from zeichnung_schnitt import schraffur
            linien = schraffiert = schraffur(a.schnittflaechen, SCHRAFFUR_MM / s)
        platz = _belegen(z, key, s, ketten[key], schraffiert, verlauf)
        umin, _vmin, _umax, vmax = a.grenzen

        def papier(p: Punkt) -> Punkt:
            return (p[0] - umin) * s, (vmax - p[1]) * s
        winkel[key] = [platz.winkel(lagen) for g in texte_.winkel[key] if (lagen := _schenkel(g, papier, s))]
        nach_rechts = key != "links"                         # Seitenansicht: rechts liegen die Maße
        schilder[key] = [platz.schild(x.text, _textbreite(x.text), _stellen(x, papier, s, nach_rechts))
                         for x in texte_.angaben[key]]
        if texte_.ueber[key]:
            schilder[key].append(platz.hinweis(texte_.ueber[key], _textbreite(texte_.ueber[key]), nach_rechts))
        rand[key] = platz.rand
    # Namen: über Vorder- und Seitenansicht, unter der Draufsicht – über den Mittellinien (2 mm über dem Teil)
    namen = {"vorn": rand["vorn"]["oben"] + 2.8, "links": rand["links"]["oben"] + 2.8,
             "oben": rand["oben"]["unten"] + 5.5}
    rand["vorn"]["oben"] = namen["vorn"] + NAME
    rand["links"]["oben"] = namen["links"] + NAME
    rand["oben"]["unten"] = namen["oben"] + 0.5
    for key in SICHT:
        for seite in rand[key]:
            rand[key][seite] = max(rand[key][seite], laengs[key][seite])
        umin, _vmin, umax, _vmax = z.ansichten[key].grenzen      # schmales Teil: Der Name darf nicht an den nächsten stoßen
        rand[key]["rechts"] = max(rand[key]["rechts"], _ungefaehr(NAMEN[key], 2.5) - 2.0 - (umax - umin) * s)
    return Lage(abstaende, texte, schilder, winkel, rand, plan, namen, texte_.hinweise, linien)


# ---------------------------------------------------------------------- Blatt aufteilen

@dataclass
class Blatt:
    s: float                                  # Maßstab (Papier-mm je Modell-mm)
    pos: dict[str, tuple[float, float]]       # linke obere Ecke jeder Ansicht auf dem Papier
    lage: Lage
    passt: bool = True
    rechtecke: list[tuple[float, float, float, float]] = field(default_factory=list)   # Ansichten mit Maßen


def anordnen(z: Zeichnung, massstab: float | None = None) -> Blatt:
    """Größten Maßstab wählen, bei dem alles aufs Blatt passt (oder den vorgegebenen)."""
    x0, y0, x1, y1 = RAHMEN[0] + 4, RAHMEN[1] + 4, RAHMEN[2] - 4, RAHMEN[3] - 4
    plan, schraegen = planen(z)
    texte = beschriftung(z, schraegen)
    schriftfeld = (*SCHRIFTFELD[:1], SCHRIFTFELD[1] - (len(texte.hinweise) * 5.0 + 1.0 if texte.hinweise else 0.0),
                   *SCHRIFTFELD[2:])

    def versuch(s: float, immer: bool = False) -> Blatt | None:
        lage = _lage(z, plan, texte, s)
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
                            or ueberlappt(q, schriftfeld) for q in r.values())
            if passt or immer:
                return Blatt(s, {"vorn": (fx, fy), "links": (fx + b + luecke_h, fy), "oben": (fx, fy + h + luecke_v)},
                             lage, passt, list(r.values()))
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
    s, lage = blatt.s, blatt.lage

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
        aus = -1.0 if seite in ("links", "oben") else 1.0        # quer zur Maßlinie, von der Ansicht weg
        if richtung[0] == "u":
            kante, lo, entlang = (oy if seite == "oben" else oy + H), umin, (1.0, 0.0)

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
            if richtung[0] == "u":                                 # waagerecht: Zahl über der Linie
                text(ox + m, ml - weg, wert, wo="m")
            else:                                                  # senkrecht: von rechts lesbar, links der Linie
                text(ml - weg, oy + H - m, wert, wo="m", winkel=-90)

    # Rahmen und Schriftfeld
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(stift(BREIT))
    p.drawRect(QRectF(RAHMEN[0], RAHMEN[1], RAHMEN[2] - RAHMEN[0], RAHMEN[3] - RAHMEN[1]))
    _schriftfeld(p, z, blatt, stift, text, linie, lambda s_, hoehe: fm.horizontalAdvance(s_) * hoehe / cap)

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
        for c in z.alle_kreise(key):
            for anders in SICHT:
                if anders == key or not _achse_zeigen(z, anders, c):
                    continue
                g = abbild(anders)
                pa, pb = projiziere(c.achse[0], anders), projiziere(c.achse[1], anders)
                if math.hypot(pa[0] - pb[0], pa[1] - pb[1]) > 1e-6:
                    mittellinie(g(pa[0], pa[1]), g(pb[0], pb[1]), 2.0)

    # Schnitt A–A: Schraffur in der Schnittansicht, Verlauf mit Pfeilen und Buchstaben in der anderen
    if z.schnitt is not None:
        f = abbild(z.schnitt.key)
        for a, b in lage.schraffur:
            linie(f(*a), f(*b), stift(SCHMAL))
        key, ((xa, ya), (xb, yb)), (dx, dy) = schnittverlauf(z, s)
        ox, oy = blatt.pos[key]
        lx, ly = (0.0, 1.0) if dx else (1.0, 0.0)              # Richtung der Schnittlinie
        a, b = (ox + xa, oy + ya), (ox + xb, oy + yb)
        linie(a, b, stift(SCHMAL, "strichpunkt"))
        for (x, y), sgn in ((a, -1.0), (b, 1.0)):
            aussen = (x + sgn * lx * 7.5, y + sgn * ly * 7.5)
            linie((x + sgn * lx * 1.5, y + sgn * ly * 1.5), aussen, stift(0.7))
            spitze = (aussen[0] - sgn * lx * 1.5, aussen[1] - sgn * ly * 1.5)
            hinten = (spitze[0] - dx * 7.0, spitze[1] - dy * 7.0)
            linie(hinten, (spitze[0] - dx * 2.0, spitze[1] - dy * 2.0), stift(SCHMAL))
            pfeil(spitze, (dx, dy), 3.5)
            m = (spitze[0] - dx * 3.8 - sgn * lx * 3.2, spitze[1] - dy * 3.8 - sgn * ly * 3.2)      # neben dem Pfeil
            text(m[0], m[1] + 2.1, "A", 4.2, wo="m")

    # Maße: Ketten (Lage der Bohrungen, Stufen) innen, Gesamtmaße außen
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

    # Winkel: Bogen mit Pfeilen, kleine Winkel mit Pfeilen von außen
    for key, masse in lage.winkel.items():
        ox, oy = blatt.pos[key]
        for w in masse:
            sx, sy = ox + w.scheitel[0], oy + w.scheitel[1]
            for a, b in w.hilfen:
                linie((ox + a[0], oy + a[1]), (ox + b[0], oy + b[1]), duenn)
            mehr = 4.0 / w.r if w.aussen else 0.0
            path = QPainterPath()
            for k in range(33):
                grad = w.von - mehr + (w.bis - w.von + 2 * mehr) * k / 32
                q = QPointF(sx + w.r * math.cos(grad), sy + w.r * math.sin(grad))
                path.lineTo(q) if k else path.moveTo(q)
            p.setPen(duenn)
            p.drawPath(path)
            schief = 1.25 / w.r                                  # der Pfeil ist gerade, der Bogen nicht
            for ende, sgn in ((w.von, -1.0), (w.bis, 1.0)):
                sgn = -sgn if w.aussen else sgn
                grad = ende - sgn * schief
                pfeil((sx + w.r * math.cos(ende), sy + w.r * math.sin(ende)), (-sgn * math.sin(grad), sgn * math.cos(grad)))
            text(ox + w.mitte[0], oy + w.mitte[1] + TEXT_MM / 2, w.text, wo="m")

    # Hinweise über dem Schriftfeld („Nicht bemaßte Rundungen R1“)
    for k, hinweis in enumerate(reversed(lage.hinweise)):
        text(SCHRIFTFELD[0], SCHRIFTFELD[1] - 2.0 - 5.0 * k, hinweis, 3.0)

    # Namen der Ansichten (Lernhilfe, klein und grau): über Vorder- und Seitenansicht, unter der Draufsicht
    for key in ("vorn", "links"):
        ox, oy = blatt.pos[key]
        if z.schnitt is not None and z.schnitt.key == key:
            text(ox, oy - lage.namen[key], t("Schnitt A–A", "Section A–A"), TEXT_MM)
            continue
        text(ox, oy - lage.namen[key], NAMEN[key], 2.5, farbe=grau)
    ox, oy = blatt.pos["oben"]
    t_oben = (z.ansichten["oben"].grenzen[3] - z.ansichten["oben"].grenzen[1]) * s
    text(ox, oy + t_oben + lage.namen["oben"], NAMEN["oben"], 2.5, farbe=grau)


def _schriftfeld(p, z: Zeichnung, blatt: Blatt, stift, text, linie, weite) -> None:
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
            while breite and len(wert) > 3 and weite(wert, hoehe) > breite:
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
