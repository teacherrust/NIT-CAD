"""Technische Zeichnung: Rundungen, Fasen und Schrägen in den Konturen einer Ansicht finden.

Eingabe sind geschlossene Linienzüge (Umriss, Löcher, Kanten von Taschen) aus dem Dreiecksnetz. Ein Kreisbogen ist dort
eine Folge kurzer Strecken, deren Ecken auf einem Kreis liegen. Eine Fase ist eine kurze 45°-Strecke zwischen einer
waagerechten und einer senkrechten Kante. Jede andere schräge Kante ist eine Schräge und bekommt ein Winkelmaß.

Reine Geometrie ohne Qt, alle Koordinaten in mm in der Ansicht (u nach rechts, v nach oben).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from laser import Kontur, Punkt

STRECKE_MAX = math.radians(40)      # so viel darf eine Strecke eines Bogens am Kreis höchstens überstreichen
ACHSE_SIN = math.sin(math.radians(0.5))
KNICK_MIN = math.radians(1.5)
BOGEN_MIN = 20.0                    # Grad: kürzere Bögen sind meist nur Kanten eines Freiform-Teils


@dataclass
class Bogen:
    u: float
    v: float
    r: float
    mitte: Punkt            # Punkt in der Mitte des Bogens
    aus: Punkt              # Einheitsvektor vom Material weg: dorthin kommt das Maß
    winkel: float           # überstrichener Winkel in Grad
    innen: bool             # hohl: Innenecke, Ende eines Langlochs (Material außen herum)


@dataclass
class Fase:
    mitte: Punkt
    aus: Punkt
    breite: float           # Fasenbreite c in „c×45°“


@dataclass
class Schraege:
    a: Punkt
    b: Punkt
    vor: Punkt | None       # Nachbarkante vor a (anderes Ende), wenn sie gerade und achsparallel ist
    nach: Punkt | None      # Nachbarkante hinter b
    aus: Punkt              # Einheitsvektor vom Material weg

    @property
    def mitte(self) -> Punkt:
        return (self.a[0] + self.b[0]) / 2, (self.a[1] + self.b[1]) / 2

    @property
    def neigung(self) -> float:
        """Winkel gegen die Waagerechte, 0 … 90 Grad."""
        return math.degrees(math.atan2(abs(self.b[1] - self.a[1]), abs(self.b[0] - self.a[0])))


def rund(winkel: float) -> bool:
    """Glatter Winkel (30°, 22,5° …)? Krumme ergeben sich meist aus zwei Längen – dann bemaßt man die Längen."""
    return abs(winkel * 2 - round(winkel * 2)) < 0.1


def _flaeche(pts: list[Punkt]) -> float:
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) / 2


def _drehung(a: Punkt, b: Punkt, c: Punkt) -> float:
    """Richtungsänderung in b auf dem Weg a → b → c (links herum positiv), in rad."""
    ux, uy, vx, vy = b[0] - a[0], b[1] - a[1], c[0] - b[0], c[1] - b[1]
    return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)


def _umkreis(a: Punkt, b: Punkt, c: Punkt) -> tuple[float, float, float] | None:
    ax, ay, bx, by = a[0] - c[0], a[1] - c[1], b[0] - c[0], b[1] - c[1]
    d = 2 * (ax * by - ay * bx)
    if abs(d) < 1e-12:
        return None
    qa, qb = ax * ax + ay * ay, bx * bx + by * by
    x, y = (by * qa - ay * qb) / d, (ax * qb - bx * qa) / d
    return x + c[0], y + c[1], math.hypot(x, y)


def _bogen_ab(pts: list[Punkt], i: int, r_max: float,
              belegt: set[int]) -> tuple[int, tuple[float, float, float]] | None:
    """Längster Kreisbogen, der bei Ecke i beginnt, ohne schon belegte Strecken → (Anzahl Strecken, Kreis)."""
    n = len(pts)
    if i % n in belegt or (i + 1) % n in belegt:
        return None

    def p(k: int) -> Punkt:
        return pts[k % n]
    sinn = _drehung(p(i), p(i + 1), p(i + 2))
    if not 0 < abs(sinn) <= STRECKE_MAX * 1.05:
        return None
    kreis = _umkreis(p(i), p(i + 1), p(i + 2))
    if kreis is None or kreis[2] > r_max:
        return None

    def passt(cu: float, cv: float, r: float, k: int) -> bool:
        """Strecke k → k + 1 liegt auf dem Kreis."""
        a, b = p(k), p(k + 1)
        return (abs(math.dist(b, (cu, cv)) - r) <= 0.01 * r + 0.003
                and math.dist(a, b) <= 2 * r * math.sin(STRECKE_MAX / 2) * 1.01)
    if not (passt(*kreis, i) and passt(*kreis, i + 1)):
        return None
    m = 2
    while m < n:
        d = _drehung(p(i + m - 1), p(i + m), p(i + m + 1))
        if (i + m) % n in belegt or d * sinn <= 0 or abs(d) > STRECKE_MAX * 1.05 or not passt(*kreis, i + m):
            break
        m += 1
        if m % 3 == 0:                                   # weiter auseinander liegende Ecken: genauerer Kreis
            besser = _umkreis(p(i), p(i + m // 2), p(i + m))
            if besser and all(abs(math.dist(p(i + k), besser[:2]) - besser[2]) <= 0.01 * besser[2] + 0.003
                              for k in range(m + 1)):
                kreis = besser
    if m < n:
        kreis = _umkreis(p(i), p(i + m // 2), p(i + m)) or kreis
    return m, kreis


def _rundung_ab(pts: list[Punkt], i: int, r_max: float) -> tuple[int, tuple[float, float, float]] | None:
    """Rundung zwischen zwei geraden Kanten, die mit der Strecke hinter Ecke i beginnt → (Anzahl Strecken, Kreis).
    Der Radius folgt aus dem Abstand der beiden Übergänge vom Schnittpunkt der Kanten. So stimmt er auch, wenn die
    Ecken dazwischen nicht genau auf dem Kreis liegen (Umriss eines runden Teils aus dem Dreiecksnetz)."""
    n = len(pts)

    def p(k: int) -> Punkt:
        return pts[k % n]
    a0, a = p(i - 1), p(i)
    vorher = math.dist(a0, a)
    d = _drehung(a0, a, p(i + 1))
    summe, m = d, 0
    while m < min(n - 2, 90):
        if abs(d) > STRECKE_MAX * 1.05 or d * summe <= 0:
            return None
        m += 1
        b, b1 = p(i + m), p(i + m + 1)
        d = _drehung(p(i + m - 1), b, b1)
        summe += d
        if m < 2 or not math.radians(BOGEN_MIN) <= abs(summe) <= math.radians(165) or d * summe <= 0:
            continue
        # b → b1 ist die zweite Kante, wenn sie deutlich länger ist als die Strecken der Rundung
        laengste = max(math.dist(p(i + k), p(i + k + 1)) for k in range(m))
        if min(vorher, math.dist(b, b1)) < 1.5 * laengste:
            continue
        ux, uy = (a[0] - a0[0]) / vorher, (a[1] - a0[1]) / vorher
        l2 = math.dist(b, b1)
        vx, vy = (b1[0] - b[0]) / l2, (b1[1] - b[1]) / l2
        det = ux * vy - uy * vx
        wx, wy = b[0] - a[0], b[1] - a[1]
        t1, t2 = (wx * vy - wy * vx) / det, (wx * uy - wy * ux) / det      # Übergänge → Schnittpunkt
        r = (t1 - t2) / 2 / math.tan(abs(summe) / 2)
        if t1 <= 0 or t2 >= 0 or abs(t1 + t2) > 0.06 * (t1 - t2) + 0.03 or not 1e-3 < r <= r_max:
            return None
        sinn = 1 if summe > 0 else -1
        cu = (a[0] - sinn * uy * r + b[0] - sinn * vy * r) / 2
        cv = (a[1] + sinn * ux * r + b[1] + sinn * vx * r) / 2
        if all(abs(math.dist(p(i + k), (cu, cv)) - r) <= 0.04 * r + 0.03 for k in range(m + 1)):
            return m, (cu, cv, r)
        return None
    return None


def _boegen(pts: list[Punkt], r_max: float) -> tuple[list[tuple[int, int, tuple[float, float, float]]], set[int]]:
    """Alle Kreisbögen eines Rings → [(erste Strecke, Anzahl, Kreis)] und die Nummern ihrer Strecken: zuerst die
    Rundungen zwischen geraden Kanten, dann die übrigen Bögen, lange vor kurzen."""
    n = len(pts)
    gefunden, belegt = [], set()

    def nimm(i: int, m: int, kreis) -> None:
        strecken = {(i + j) % n for j in range(m)}
        if not strecken & belegt:
            gefunden.append((i, m, kreis))
            belegt.update(strecken)
    for i in range(n):
        treffer = _rundung_ab(pts, i, r_max)
        if treffer:
            nimm(i, *treffer)
    for _ in range(60):                                  # den längsten nehmen, dann im Rest weitersuchen
        treffer = [(t[0], -i, t[1]) for i in range(n) if (t := _bogen_ab(pts, i, r_max, belegt))]
        if not treffer or max(treffer)[0] < 3:
            break
        m, i, kreis = max(treffer)
        nimm(-i, min(m, n), kreis)
    return gefunden, belegt


def _gerichtet(k: Kontur) -> list[Punkt]:
    """Ecken so herum, dass das Material links liegt: außen gegen den Uhrzeigersinn, Löcher im Uhrzeigersinn.
    Ecken, an denen die Linie fast gerade weiterläuft (Rechenungenauigkeit im Umriss), fallen weg."""
    pts: list[Punkt] = []
    for i, p in enumerate(k.punkte):
        a, b = pts[-1] if pts else k.punkte[-1], k.punkte[(i + 1) % len(k.punkte)]
        w = _drehung(a, p, b)
        if abs(w) > KNICK_MIN or min(math.dist(a, p), math.dist(p, b)) * abs(w) > 0.02:
            pts.append(p)
    if (_flaeche(pts) > 0) == bool(k.loch):
        pts.reverse()
    return pts


def finde(konturen: list[Kontur], groesse: float) -> tuple[list[Bogen], list[Fase], list[Schraege]]:
    """Rundungen, Fasen und Schrägen. groesse: größere Seite der Ansicht (für „klein“ und „groß“)."""
    boegen: list[Bogen] = []
    fasen: list[Fase] = []
    schraegen: list[Schraege] = []
    for k in konturen:
        pts = _gerichtet(k) if k.geschlossen else []
        n = len(pts)
        if n < 3:
            continue
        gefunden, im_bogen = _boegen(pts, 2 * groesse)
        for i, m, (cu, cv, r) in gefunden:
            ecken = [pts[(i + j) % n] for j in range(m + 1)]
            winkel = sum(2 * math.asin(min(1.0, math.dist(p, q) / (2 * r))) for p, q in zip(ecken, ecken[1:]))
            if math.degrees(winkel) < BOGEN_MIN:
                continue
            innen = _drehung(*ecken[:3]) < 0
            w0 = math.atan2(ecken[0][1] - cv, ecken[0][0] - cu) + (-1 if innen else 1) * winkel / 2
            du, dv = math.cos(w0), math.sin(w0)
            boegen.append(Bogen(cu, cv, r, (cu + r * du, cv + r * dv), (-du, -dv) if innen else (du, dv),
                                math.degrees(winkel), innen))
        for i in range(n):
            if i in im_bogen:
                continue
            o, a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            laenge = math.dist(a, b)
            du, dv = b[0] - a[0], b[1] - a[1]
            if laenge < 1e-6 or min(abs(du), abs(dv)) <= laenge * ACHSE_SIN:
                continue
            aus = (dv / laenge, -du / laenge)

            def achse(p: Punkt, q: Punkt, nr: int) -> int:
                """0: Nachbarkante waagerecht, 1: senkrecht, -1: schräg oder Bogen."""
                w = math.dist(p, q)
                if nr % n in im_bogen or w < 1e-9:
                    return -1
                return 0 if abs(q[1] - p[1]) <= w * ACHSE_SIN else 1 if abs(q[0] - p[0]) <= w * ACHSE_SIN else -1
            vor, nach = achse(o, a, i - 1), achse(b, c, i + 1)
            d1, d2 = _drehung(o, a, b), _drehung(a, b, c)
            if (abs(abs(du) - abs(dv)) <= 0.02 * laenge + 0.02 and {vor, nach} == {0, 1} and d1 * d2 > 0
                    and abs(du) <= max(5.0, 0.12 * groesse) and abs(du) <= 0.25 * groesse):
                fasen.append(Fase(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), aus, (abs(du) + abs(dv)) / 2))
            elif laenge >= max(0.5, 0.06 * groesse):
                schraegen.append(Schraege(a, b, o if vor >= 0 else None, c if nach >= 0 else None, aus))
    return boegen, fasen, schraegen
