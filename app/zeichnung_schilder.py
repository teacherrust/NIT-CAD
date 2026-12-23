"""Technische Zeichnung: freie Plätze für Hinweislinien („4× R8“, „Ø5“, „1×45°“) und Winkelmaße suchen.

Für jede Angabe werden mehrere Lagen durchprobiert und bewertet: Text auf einer Kante, gekreuzte Linien und lange Wege
kosten Punkte, Text auf Text ist verboten. Die günstigste Lage gewinnt. Alle Koordinaten sind Papier-mm, bezogen auf die
linke obere Ecke der Ansicht (y nach unten). Ohne Qt.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from laser import Punkt

Kasten = tuple[float, float, float, float]          # x0, y0, x1, y1
LAENGEN = (8.5, 6.5, 11.0, 14.0, 18.0, 23.0, 29.0, 36.0, 44.0)       # Hinweislinie
RADIEN = (9.0, 12.0, 15.0, 19.0, 24.0, 30.0)                          # Bogen eines Winkelmaßes
VERBOTEN = 1000.0


@dataclass
class Schild:
    """Hinweislinie mit Text, z. B. „2× Ø5“ (ohne spitze: nur ein Hinweistext)."""
    spitze: Punkt | None
    knick: Punkt
    ende: Punkt
    text: str
    rechts: bool


@dataclass
class Winkelmass:
    scheitel: Punkt
    r: float
    von: float                  # Richtungen der Schenkel auf dem Papier in rad, von < bis
    bis: float
    text: str
    mitte: Punkt                # Mitte des Texts
    hilfen: list[tuple[Punkt, Punkt]] = field(default_factory=list)      # Verlängerungen der Schenkel
    aussen: bool = False        # Pfeile von außen (kleiner Bogen)


@dataclass
class Schenkel:
    """Mögliche Lage eines Winkelmaßes: Scheitel, zwei Richtungen (rad, Papier) und wie weit die Kanten reichen."""
    text: str
    breite: float               # Textbreite
    scheitel: Punkt
    von: float
    bis: float
    lang_von: float             # Länge der Kante auf diesem Schenkel (0: nur eine Hilfslinie)
    lang_bis: float
    kosten: float = 0.0


def ueberlappt(a: Kasten, b: Kasten) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Platz:
    """Was in einer Ansicht schon belegt ist."""

    def __init__(self, groesse: tuple[float, float], text_mm: float):
        self.w, self.h = groesse
        self.text_mm = text_mm
        self.zellen: dict[tuple[int, int], float] = {}         # 1-mm-Raster: Kosten für Text auf einer Linie
        self.texte: list[Kasten] = []
        self.zonen: list[Kasten] = []                          # Maßketten, Schnittverlauf: kein Text, Linien erlaubt
        self.rand = {"oben": 0.0, "unten": 0.0, "links": 0.0, "rechts": 0.0}

    def linie(self, a: Punkt, b: Punkt, kosten: float) -> None:
        n = max(1, math.ceil(math.dist(a, b) / 0.6))
        for k in range(n + 1):
            z = (math.floor(a[0] + (b[0] - a[0]) * k / n), math.floor(a[1] + (b[1] - a[1]) * k / n))
            self.zellen[z] = max(self.zellen.get(z, 0.0), kosten)

    def _kasten_kosten(self, r: Kasten) -> float:
        if any(ueberlappt(r, q) for q in self.texte) or any(ueberlappt(r, q) for q in self.zonen):
            return VERBOTEN
        kosten = 0.0
        for i in range(math.floor(r[0] + 0.2), math.floor(r[2] - 0.2) + 1):
            for j in range(math.floor(r[1] + 0.2), math.floor(r[3] - 0.2) + 1):
                kosten += self.zellen.get((i, j), 0.0)
        # Platz außerhalb kostet wenig, macht aber die Zeichnung größer
        weiter = (max(0.0, -r[0] - self.rand["links"]) + max(0.0, r[2] - self.w - self.rand["rechts"])
                  + max(0.0, -r[1] - self.rand["oben"]) + max(0.0, r[3] - self.h - self.rand["unten"]))
        return kosten + 0.12 * weiter

    def _linien_kosten(self, a: Punkt, b: Punkt) -> float:
        n = max(1, math.ceil(math.dist(a, b) / 0.7))
        kosten, davor = 0.0, None
        for k in range(1, n + 1):
            p = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
            if any(q[0] < p[0] < q[2] and q[1] < p[1] < q[3] for q in self.texte):
                return VERBOTEN
            z = (math.floor(p[0]), math.floor(p[1]))
            if z != davor and k * math.dist(a, b) / n > 1.2:       # die Spitze berührt ihre eigene Kante
                kosten += 0.4 * self.zellen.get(z, 0.0)
            davor = z
        return kosten

    def _merke(self, r: Kasten, *punkte: Punkt) -> None:
        xs, ys = [r[0], r[2], *(p[0] for p in punkte)], [r[1], r[3], *(p[1] for p in punkte)]
        self.rand["links"] = max(self.rand["links"], -min(xs))
        self.rand["rechts"] = max(self.rand["rechts"], max(xs) - self.w)
        self.rand["oben"] = max(self.rand["oben"], -min(ys))
        self.rand["unten"] = max(self.rand["unten"], max(ys) - self.h)

    def schild(self, text: str, breite: float, stellen: list[tuple[Punkt, Punkt, float]]) -> Schild:
        """Günstigste Hinweislinie. stellen: (Spitze, Richtung vom Teil weg, Kosten dieser Stelle)."""
        best = None
        for spitze, (dx, dy), basis in stellen:
            seiten = (1.0, -1.0) if abs(dx) < 0.35 else (math.copysign(1.0, dx),)
            for laenge in LAENGEN:
                grund = basis + 0.13 * laenge
                if best and grund >= best[0]:
                    continue
                knick = (spitze[0] + dx * laenge, spitze[1] + dy * laenge)
                weg = self._linien_kosten(spitze, knick)
                for sx in seiten:
                    xa, xb = sorted((knick[0] + sx * 0.5, knick[0] + sx * (1.5 + breite)))
                    r = (xa, knick[1] - 0.8 - self.text_mm - 0.5, xb, knick[1] + 0.5)
                    kosten = grund + weg + self._kasten_kosten(r) + (0.2 if sx * dx < 0 else 0.0)
                    if best is None or kosten < best[0]:
                        best = (kosten, spitze, knick, sx, r)
        _k, spitze, knick, sx, r = best
        ende = (knick[0] + sx * (breite + 2.0), knick[1])
        self.texte.append(r)
        self.linie(spitze, knick, 8.0)
        self._merke(r, spitze, knick, ende)
        return Schild(spitze, knick, ende, text, sx > 0)

    def winkel(self, lagen: list[Schenkel]) -> Winkelmass:
        """Günstigste Lage für ein Winkelmaß."""
        best = None
        for lage in lagen:
            breite = lage.breite
            m = (lage.von + lage.bis) / 2
            dx, dy = math.cos(m), math.sin(m)
            for r in RADIEN:
                bogen = r * (lage.bis - lage.von)
                innen = bogen >= breite + 4.0                  # Text im Bogen oder dahinter
                mitte_r = r + 1.2 + abs(dx) * breite / 2 + abs(dy) * self.text_mm / 2
                q = (lage.scheitel[0] + dx * mitte_r, lage.scheitel[1] + dy * mitte_r)
                k = (q[0] - breite / 2 - 0.5, q[1] - self.text_mm / 2 - 0.5,
                     q[0] + breite / 2 + 0.5, q[1] + self.text_mm / 2 + 0.5)
                punkte = [(lage.scheitel[0] + r * math.cos(w), lage.scheitel[1] + r * math.sin(w))
                          for w in (lage.von + (lage.bis - lage.von) * j / 6 for j in range(7))]
                kosten = (lage.kosten + 0.1 * r + self._kasten_kosten(k) + (0.0 if innen else 0.4)
                          + sum(0.4 * self.zellen.get((math.floor(x), math.floor(y)), 0.0) for x, y in punkte[1:-1])
                          + 0.05 * (max(0.0, r - lage.lang_von) + max(0.0, r - lage.lang_bis)))
                if best is None or kosten < best[0]:
                    best = (kosten, lage, r, q, k, punkte, bogen)
        _k, lage, r, mitte, k, punkte, bogen = best
        hilfen = []
        for w, lang in ((lage.von, lage.lang_von), (lage.bis, lage.lang_bis)):
            if r + 2.0 > lang:
                a, b = max(lang, 0.0) + (1.0 if lang else 0.0), r + 2.0
                hilfen.append(tuple((lage.scheitel[0] + d * math.cos(w), lage.scheitel[1] + d * math.sin(w))
                                    for d in (min(a, b), b)))
        self.texte.append(k)
        for p, q in zip(punkte, punkte[1:]):
            self.linie(p, q, 8.0)
        for p, q in hilfen:
            self.linie(p, q, 4.0)
        self._merke(k, *punkte, *(p for h in hilfen for p in h))
        return Winkelmass(lage.scheitel, r, lage.von, lage.bis, lage.text, mitte, hilfen, bogen < 7.0)

    def hinweis(self, text: str, breite: float, rechts: bool) -> Schild:
        """Text ohne Hinweislinie über der Ansicht."""
        y = -max(self.rand["oben"], 2.0) - 1.5
        x = 0.0 if rechts else self.w
        r = (x - (0 if rechts else breite) - 0.5, y - self.text_mm - 0.5, x + (breite if rechts else 0) + 0.5, y + 0.5)
        self.texte.append(r)
        self._merke(r)
        return Schild(None, (x, y), (x, y), text, rechts)
