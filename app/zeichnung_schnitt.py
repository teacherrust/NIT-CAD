"""Technische Zeichnung: Schnittansicht „A–A“ (Vollschnitt).

Das Teil wird an einer Ebene durchgeschnitten und die Hälfte vor der Ebene weggenommen. Die Schnittansicht ersetzt die
Vorderansicht (Ebene quer zu y) oder die Seitenansicht (Ebene quer zu x). In einer anderen Ansicht zeigt der
Schnittverlauf mit Pfeilen und Buchstaben, wo geschnitten wird. Geschnittenes Material wird schraffiert, verdeckte Kanten
entfallen (DIN ISO 128).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import laser
import zeichnung
from laser import Kontur, Punkt, Punkt3
from sprache import t

# geschnittene Ansicht → (Achse quer zur Ebene, Ansicht mit dem Schnittverlauf, Richtung dort: "u" oder "v")
EBENEN = {"vorn": (1, "oben", "v"), "links": (0, "vorn", "u")}
ACHSE = {"vorn": "y", "links": "x"}


@dataclass
class Schnitt:
    key: str                    # geschnittene Ansicht: "vorn" oder "links"
    lage: float                 # y bzw. x der Ebene in mm
    kreise: list = field(default_factory=list, repr=False)      # Kreise dieser Ansicht ohne den Schnitt


def grenzen(z: zeichnung.Zeichnung, key: str) -> tuple[float, float]:
    achse = EBENEN[key][0]
    return z.lo[achse], z.hi[achse]


def vorschlag(z: zeichnung.Zeichnung, key: str) -> float:
    """Wo sich der Schnitt lohnt: längs durch möglichst viele Bohrungen (am liebsten Sacklöcher: Man sieht den Grund),
    sonst quer durch Bohrungen, sonst durch die Mitte."""
    achse = EBENEN[key][0]
    lo, hi = grenzen(z, key)
    mitte = (lo + hi) / 2
    tol = 1e-3 * (hi - lo)
    bohrungen = [(c.achse[0][achse], c.achse[1][achse], 2.5 if c.tiefe else 1.0)
                 for a in z.ansichten.values() for c in a.kreise if c.loch]
    achsen = [(v, g) for v, w, g in bohrungen if abs(v - w) <= tol] or [((v + w) / 2, g) for v, w, g in bohrungen]
    if not achsen:
        return mitte
    return max((w for w, _g in achsen),
               key=lambda w: (round(sum(g for v, g in achsen if abs(v - w) <= tol), 3), -abs(w - mitte)))


def _halb(n: zeichnung.Netz, achse: int, lage: float) -> list[tuple[Punkt3, Punkt3, Punkt3]]:
    """Dreiecke auf der Seite mit größerer Koordinate, an der Ebene abgeschnitten."""
    d = [p[achse] - lage for p in n.punkte]
    schnittpunkte: dict[tuple[int, int], Punkt3] = {}

    def auf_ebene(i: int, j: int) -> Punkt3:
        k = (i, j) if i < j else (j, i)                   # immer gleich herum: Nachbardreiecke treffen sich genau
        if k not in schnittpunkte:
            p, q = n.punkte[k[0]], n.punkte[k[1]]
            f = d[k[0]] / (d[k[0]] - d[k[1]])
            neu = [p[m] + f * (q[m] - p[m]) for m in range(3)]
            neu[achse] = lage
            schnittpunkte[k] = (neu[0], neu[1], neu[2])
        return schnittpunkte[k]
    tris = []
    for ecken in n.dreiecke:
        drin = [d[i] >= 0 for i in ecken]
        if not any(drin):
            continue
        poly = []
        for m in range(3):
            i, j = ecken[m], ecken[(m + 1) % 3]
            if drin[m]:
                poly.append(n.punkte[i])
            if drin[m] != drin[(m + 1) % 3]:
                poly.append(auf_ebene(i, j))
        tris += [(poly[0], poly[m], poly[m + 1]) for m in range(1, len(poly) - 1)]
    return tris


def schneiden(z: zeichnung.Zeichnung, key: str, lage: float | None = None) -> zeichnung.Zeichnung:
    """Neue Zeichnung, in der die Ansicht key als Schnitt A–A erscheint. lage: y bzw. x der Ebene (None: Vorschlag)."""
    if z.netz is None:
        raise zeichnung.ZeichnungFehler(t("Für diese Zeichnung ist kein Schnitt möglich.",
                                          "A section is not possible for this drawing."))
    achse = EBENEN[key][0]
    lo, hi = grenzen(z, key)
    if lage is None:
        lage = vorschlag(z, key)
    diag = math.dist(z.lo, z.hi) or 1.0
    # ein Hauch neben der Ebene: dann liegt keine Ecke des Netzes genau darauf
    ebene = min(max(lage, lo + 1e-3 * (hi - lo)), hi - 1e-3 * (hi - lo)) + 1.7e-5 * diag
    n = zeichnung.netz(_halb(z.netz, achse, ebene))
    if not n.dreiecke:
        raise zeichnung.ZeichnungFehler(t("An dieser Stelle gibt es nichts zu schneiden.",
                                          "There is nothing to cut at this position."))
    rand = []
    for (i, j), ts in n.kanten.items():
        p, q = n.punkte[i], n.punkte[j]
        if len(ts) == 1 and abs(p[achse] - ebene) < 1e-9 and abs(q[achse] - ebene) < 1e-9:
            a, b = zeichnung.projiziere(p, key), zeichnung.projiziere(q, key)
            rand.append(((a[0], a[1]), (b[0], b[1])))
    flaechen = [k for k in map(laser._vereinfachen, laser._verketten(rand))
                if k.geschlossen and len(k.punkte) >= 3 and abs(k.flaeche()) > 1e-6]
    laser._verschachteln(flaechen)
    ansicht = zeichnung.ansicht_aus_netz(n, key, z.lo, z.hi, flaechen)
    for c in ansicht.kreise:                               # Durchmesser und Tiefe gelten für das ganze Teil
        ganz = [d for d in z.ansichten[key].kreise
                if math.dist((c.u, c.v), (d.u, d.v)) <= 0.01 * d.r and abs(c.r - d.r) <= 0.01 * d.r]
        if ganz:
            c.r, c.tiefe, c.fase = ganz[0].r, ganz[0].tiefe, ganz[0].fase
        elif any(abs(p[achse] - ebene) <= 1e-4 * diag for p in c.achse):
            c.tiefe = None                                 # Bohrung von hinten, vom Schnitt geöffnet: Tiefe unbekannt
    return replace(z, ansichten={**z.ansichten, key: ansicht}, schnitt=Schnitt(key, lage, z.ansichten[key].kreise))


def schraffur(flaechen: list[Kontur], abstand: float) -> list[tuple[Punkt, Punkt]]:
    """Linien unter 45° im Abstand abstand (mm in der Ansicht), nur dort, wo Material geschnitten ist."""
    kanten = []
    for k in flaechen:
        pts = [((p[1] - p[0]) / math.sqrt(2), (p[0] + p[1]) / math.sqrt(2)) for p in k.punkte]   # um 45° gedreht
        kanten += list(zip(pts, pts[1:] + pts[:1]))
    if not kanten:
        return []
    lo = min(min(p[0], q[0]) for p, q in kanten)
    hi = max(max(p[0], q[0]) for p, q in kanten)
    linien = []
    for nr in range(math.floor(lo / abstand), math.ceil(hi / abstand) + 1):
        c = (nr + 0.4321) * abstand                       # nicht genau durch Ecken
        ys = sorted(p[1] + (c - p[0]) / (q[0] - p[0]) * (q[1] - p[1])
                    for p, q in kanten if (p[0] > c) != (q[0] > c))
        for a, b in zip(ys[::2], ys[1::2]):
            if b - a > 1e-6:
                linien.append((((a - c) / math.sqrt(2), (a + c) / math.sqrt(2)),
                               ((b - c) / math.sqrt(2), (b + c) / math.sqrt(2))))
    return linien
