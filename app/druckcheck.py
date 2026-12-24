"""Druck-Check: Passt das Modell auf den 3D-Drucker? (ohne Oberfläche; das Fenster dazu: druck_dialog.py)

Geprüft wird das Dreiecksnetz (STL), so wie es an den Slicer geht:
- **Druckbett:** Passt das Teil, vielleicht gedreht oder hingelegt?
- **Auflage:** Liegt es flach auf, oder steht es nur auf einer Kante oder Spitze?
- **Einzelteile:** Besteht es aus mehreren Teilen? Schwebt eines davon in der Luft?
- **Überhänge:** Flächen, die flacher als 45° in der Luft hängen, brauchen Stützen. Kleine Brücken und waagerechte
  Bohrungen schafft der Drucker allein.
- **Gewicht und Filament:** geschätzt aus Volumen und Oberfläche. Außen druckt der Slicer immer massive Wände, nur innen
  gilt die Füllung. Stützen sind nicht dabei; genau rechnet der Slicer.

Alles sind Hinweise. Der Slicer lässt sich trotzdem öffnen.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from laser import Dreieck, Punkt3, grenzen
from sprache import dezimal, t

BETT = (220.0, 220.0, 250.0)       # Breite, Tiefe, Höhe in mm: verbreitete Größe, solange niemand etwas anderes einstellt
FUELLUNG = 20                      # Prozent
MATERIAL = {"PLA": 1.24, "PETG": 1.27, "ABS": 1.04, "ASA": 1.07, "TPU": 1.21}      # Dichte in g/cm³
WAND_MM = 0.85                     # massive Hülle: zwei Bahnen mit der 0,4-mm-Düse
FILAMENT_MM = 1.75
# Druckräume laut Hersteller; (Name, (Breite, Tiefe, Höhe) in mm)
DRUCKER = (("Bambu Lab A1 mini", (180, 180, 180)), ("Bambu Lab A1 / P1 / X1", (256, 256, 256)),
           ("Creality Ender-3", (220, 220, 250)), ("Flashforge Adventurer 3", (150, 150, 150)),
           ("Flashforge Adventurer 5M", (220, 220, 220)), ("Prusa MINI", (180, 180, 180)),
           ("Prusa MK3 / MK4", (250, 210, 210)), ("UltiMaker S3", (230, 190, 200)), ("UltiMaker S5", (330, 240, 300)))

AUFLAGE_TOL = 0.05                 # so weit über der tiefsten Stelle zählt eine Fläche noch als Auflage (mm)
UEBERHANG = -math.cos(math.radians(44))     # Normale zeigt steiler nach unten: flacher als 45° (mit 1° Luft)
FLACH = -0.97                      # waagerechte Unterseite (sonst: rund oder schräg, z. B. die Decke einer Bohrung)
BREITE_FLACH, BREITE_RUND = 4.0, 7.0        # ab dieser mittleren Breite (mm) braucht ein Überhang Stützen


@dataclass
class Einstellung:
    bett: tuple[float, float, float] = BETT
    material: str = "PLA"
    fuellung: int = FUELLUNG

    @classmethod
    def aus_config(cls, cfg: dict) -> "Einstellung":
        """Fehlende und unsinnige Werte (von Hand geschriebene config.json) durch die Vorgaben ersetzen."""
        try:
            bett = tuple(float(v) for v in cfg.get("druckbett") or ())
        except (TypeError, ValueError):
            bett = ()
        if len(bett) != 3 or not all(10 <= v <= 5000 for v in bett):
            bett = BETT
        material = cfg.get("druck_material")
        try:
            fuellung = min(100, max(0, int(cfg.get("druck_fuellung", FUELLUNG))))
        except (TypeError, ValueError):
            fuellung = FUELLUNG
        return cls(bett, material if material in MATERIAL else "PLA", fuellung)


@dataclass
class Teil:
    """Ein zusammenhängendes Stück des Modells."""
    lo: Punkt3
    hi: Punkt3
    volumen: float

    def beruehrt(self, o: "Teil", luft: float = 0.02) -> bool:
        return all(self.lo[k] <= o.hi[k] + luft and o.lo[k] <= self.hi[k] + luft for k in range(3))


@dataclass
class Geometrie:
    """Was sich allein aus dem Modell ergibt – unabhängig von Drucker und Material."""
    masse: Punkt3
    umriss: list[tuple[float, float]]            # konvexe Hülle von oben gesehen
    volumen: float                               # mm³
    oberflaeche: float                           # mm²
    auflage: float                               # mm² auf dem Druckbett
    beste_seite: str = ""                        # wo die größte flache Seite liegt ("unten", "oben", "vorne" …)
    beste_flaeche: float = 0.0
    teile: list[Teil] = field(default_factory=list)
    schwebend: list[float] = field(default_factory=list)       # Höhe über dem Druckbett je schwebendem Teil
    ueberhang: float = 0.0                       # mm², die Stützen brauchen
    markiert: list[int] = field(default_factory=list)          # Nummern dieser Dreiecke in der STL-Datei


@dataclass
class Hinweis:
    art: str                 # "ok" | "info" | "warnung"
    text: str


@dataclass
class Ergebnis:
    hinweise: list[Hinweis]
    gewicht: float           # g
    filament: float          # m

    @property
    def warnungen(self) -> list[Hinweis]:
        return [h for h in self.hinweise if h.art == "warnung"]


# ---------------------------------------------------------------------- Geometrie

class _Gruppen:
    """Zusammenhängende Gruppen (Union-Find)."""

    def __init__(self, n: int):
        self.chef = list(range(n))

    def suche(self, i: int) -> int:
        chef = self.chef
        while chef[i] != i:
            chef[i] = chef[chef[i]]
            i = chef[i]
        return i

    def verbinde(self, i: int, j: int):
        a, b = self.suche(i), self.suche(j)
        if a != b:
            self.chef[b] = a


def _huelle(punkte) -> list[tuple[float, float]]:
    """Konvexe Hülle in der Ebene (Andrew)."""
    p = sorted(set(punkte))
    if len(p) < 3:
        return p

    def halb(folge):
        h: list[tuple[float, float]] = []
        for q in folge:
            while len(h) > 1 and ((h[-1][0] - h[-2][0]) * (q[1] - h[-2][1])
                                  - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0])) <= 0:
                h.pop()
            h.append(q)
        return h[:-1]
    return halb(p) + halb(reversed(p))


def _seite(n: Punkt3) -> str:
    k = max(range(3), key=lambda i: abs(n[i]))
    if abs(n[k]) < 0.98:
        return "schraeg"
    return (("links", "rechts"), ("vorne", "hinten"), ("unten", "oben"))[k][n[k] > 0]


def untersuche(dreiecke: list[Dreieck]) -> Geometrie:
    """Das Modell einmal durchrechnen. Fehler (leeres Modell) kommen als laser.LaserFehler."""
    lo, hi = grenzen(dreiecke)
    nummer: dict[tuple[int, int, int], int] = {}
    punkte: list[Punkt3] = []
    netz = []                       # (Nummer in der Datei, Ecken, Normale, Fläche, Beitrag zum Volumen)
    for nr, tri in enumerate(dreiecke):
        ecken = []
        for p in tri:
            k = (round(p[0] * 1e4), round(p[1] * 1e4), round(p[2] * 1e4))
            i = nummer.get(k)
            if i is None:
                i = nummer[k] = len(punkte)
                punkte.append(p)
            ecken.append(i)
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
        ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        lang = math.sqrt(nx * nx + ny * ny + nz * nz)
        if lang < 1e-12:
            continue
        # Volumen gegen die Ecke lo gerechnet (genauer als gegen einen weit entfernten Nullpunkt)
        netz.append((nr, ecken, (nx / lang, ny / lang, nz / lang), lang / 2,
                     ((ax - lo[0]) * nx + (ay - lo[1]) * ny + (az - lo[2]) * nz) / 6))
    if sum(d[4] for d in netz) < 0:             # Netz ist umgestülpt: alle Normalen zeigen nach innen
        netz = [(nr, e, (-n[0], -n[1], -n[2]), a, -v) for nr, e, n, a, v in netz]

    teile, schwebend = _teile(netz, punkte, lo)
    unten = lo[2] + AUFLAGE_TOL
    auflage = sum(a for _nr, e, n, a, _v in netz if n[2] < -0.99 and all(punkte[i][2] <= unten for i in e))
    beste_seite, beste_flaeche = _beste_seite(netz, punkte)
    ueberhang, markiert = _ueberhaenge(netz, punkte, unten)
    return Geometrie((hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]), _huelle((p[0], p[1]) for p in punkte),
                     abs(sum(d[4] for d in netz)), sum(d[3] for d in netz), auflage, beste_seite, beste_flaeche,
                     teile, schwebend, ueberhang, markiert)


def _teile(netz, punkte, lo) -> tuple[list[Teil], list[float]]:
    """Einzelteile und die Höhe der schwebenden. Eingeschlossene Hohlräume (Volumen negativ) zählen nicht."""
    g = _Gruppen(len(punkte))
    for _nr, (i, j, k), *_ in netz:
        g.verbinde(i, j)
        g.verbinde(j, k)
    volumen: dict[int, float] = {}
    for _nr, (i, _j, _k), _n, _a, v in netz:
        c = g.suche(i)
        volumen[c] = volumen.get(c, 0.0) + v
    kasten: dict[int, tuple[list, list]] = {}
    for i, p in enumerate(punkte):
        c = g.suche(i)
        if c not in volumen:                    # Ecke nur von entarteten Dreiecken
            continue
        a, b = kasten.setdefault(c, (list(p), list(p)))
        for k in range(3):
            a[k], b[k] = min(a[k], p[k]), max(b[k], p[k])
    teile = [Teil(tuple(kasten[c][0]), tuple(kasten[c][1]), v) for c, v in volumen.items() if v > 1e-6]
    # Was auf dem Bett steht oder etwas berührt, das dort steht, schwebt nicht
    getragen = [p for p in teile if p.lo[2] <= lo[2] + 2 * AUFLAGE_TOL]
    offen = [p for p in teile if p.lo[2] > lo[2] + 2 * AUFLAGE_TOL]
    neu = getragen
    while neu and offen:
        neu = [p for p in offen if any(p.beruehrt(q) for q in neu)]
        offen = [p for p in offen if not any(p is q for q in neu)]
    return teile, sorted(p.lo[2] - lo[2] for p in offen)


def _beste_seite(netz, punkte) -> tuple[str, float]:
    """Die größte ebene Fläche, auf die man das ganze Teil stellen könnte. Bei Gleichstand gewinnt unten."""
    ebenen: dict[tuple, list] = {}
    for _nr, (i, _j, _k), n, a, _v in netz:
        p = punkte[i]
        d = n[0] * p[0] + n[1] * p[1] + n[2] * p[2]
        e = ebenen.setdefault((round(n[0], 2), round(n[1], 2), round(n[2], 2), round(d, 1)), [0.0, n, d])
        e[0] += a
    ergebnis = ("", 0.0)
    for a, n, d in sorted(ebenen.values(), key=lambda e: (round(e[0], 2), -e[1][2]), reverse=True)[:12]:
        if a <= ergebnis[1]:
            break
        if all(n[0] * p[0] + n[1] * p[1] + n[2] * p[2] <= d + AUFLAGE_TOL for p in punkte):
            ergebnis = (_seite(n), a)
    return ergebnis


def _ueberhaenge(netz, punkte, unten: float) -> tuple[float, list[int]]:
    """Zusammenhängende Unterseiten, die Stützen brauchen → (Fläche von oben gesehen, Dreiecke)."""
    schraeg = [d for d in netz if d[2][2] < UEBERHANG and not all(punkte[i][2] <= unten for i in d[1])]
    g = _Gruppen(len(punkte))
    for _nr, (i, j, k), *_ in schraeg:
        g.verbinde(i, j)
        g.verbinde(j, k)
    gruppen: dict[int, list] = {}
    for d in schraeg:
        gruppen.setdefault(g.suche(d[1][0]), []).append(d)
    flaeche, markiert = 0.0, []
    for gruppe in gruppen.values():
        a = sum(d[3] * -d[2][2] for d in gruppe)
        rand: dict[tuple[int, int], int] = {}
        for _nr, (i, j, k), *_ in gruppe:
            for p, q in ((i, j), (j, k), (k, i)):
                e = (p, q) if p < q else (q, p)
                rand[e] = rand.get(e, 0) + 1
        umfang = sum(math.dist(punkte[p][:2], punkte[q][:2]) for (p, q), n in rand.items() if n == 1)
        breite = 2 * a / umfang if umfang > 0 else 0.0          # langer Streifen: seine Breite, Ring: die Ringbreite
        flach = all(d[2][2] < FLACH for d in gruppe)
        if a >= 20 and breite >= (BREITE_FLACH if flach else BREITE_RUND):
            flaeche += a
            markiert += [d[0] for d in gruppe]
    return flaeche, sorted(markiert)


# ---------------------------------------------------------------------- Bewertung

def passt(g: Geometrie, bett: tuple[float, float, float]) -> str:
    """"ja", "gedreht" (um die senkrechte Achse), "hingelegt" (auf eine andere Seite) oder "nein"."""
    x, y, z = g.masse
    bx, by, bz = (v + 0.01 for v in bett)
    if z <= bz:
        if x <= bx and y <= by:
            return "ja"
        for grad in range(1, 180):
            c, s = math.cos(math.radians(grad)), math.sin(math.radians(grad))
            u = [p[0] * c + p[1] * s for p in g.umriss]
            v = [p[1] * c - p[0] * s for p in g.umriss]
            if max(u) - min(u) <= bx and max(v) - min(v) <= by:
                return "gedreht"
    for a, b, c in ((y, z, x), (z, y, x), (x, z, y), (z, x, y)):
        if a <= bx and b <= by and c <= bz:
            return "hingelegt"
    return "nein"


def verkleinern(masse: Punkt3, bett: tuple[float, float, float]) -> int:
    """Auf wie viel Prozent (abgerundet) passt das Teil, so wie es liegt oder um 90° gedreht?"""
    x, y, z = masse
    return int(100 * max(min(bx / max(x, 1e-9), by / max(y, 1e-9), bett[2] / max(z, 1e-9))
                         for bx, by in ((bett[0], bett[1]), (bett[1], bett[0]))))


def _mm(werte) -> str:
    return " × ".join(dezimal(f"{v:.1f}".removesuffix(".0")) for v in werte) + " mm"


SEITEN = {"unten": t("unten", "at the bottom"), "oben": t("oben", "at the top"), "vorne": t("vorne", "at the front"),
          "hinten": t("hinten", "at the back"), "links": t("links", "on the left"),
          "rechts": t("rechts", "on the right"), "schraeg": t("schräg", "at an angle")}


def bewerte(g: Geometrie, e: Einstellung) -> Ergebnis:
    h: list[Hinweis] = []
    lage = passt(g, e.bett)
    masse, bett = _mm(g.masse), _mm(e.bett)
    if lage == "ja":
        h.append(Hinweis("ok", t(f"Passt aufs Druckbett: {masse}, Platz ist für {bett}.",
                                 f"Fits on the print bed: {masse}, there is room for {bett}.")))
    elif lage == "gedreht":
        h.append(Hinweis("info", t(f"Passt nur gedreht aufs Druckbett ({masse}, Platz ist für {bett}). Im Slicer um die "
                                   "senkrechte Achse drehen.",
                                   f"Only fits on the print bed when turned ({masse}, there is room for {bett}). Rotate it "
                                   "about the vertical axis in the slicer.")))
    elif lage == "hingelegt":
        h.append(Hinweis("warnung", t(f"Passt so nicht aufs Druckbett: {masse}, Platz ist nur für {bett}. Auf eine andere "
                                      "Seite gelegt, passt es.",
                                      f"Does not fit on the print bed like this: {masse}, there is only room for {bett}. It "
                                      "fits when laid on another side.")))
    else:
        proz = verkleinern(g.masse, e.bett)
        h.append(Hinweis("warnung", t(f"Zu groß für den Drucker: {masse}, Platz ist nur für {bett}. Im Slicer auf {proz} % "
                                      "verkleinern oder in mehrere Teile zerlegen.",
                                      f"Too big for the printer: {masse}, there is only room for {bett}. Scale it to {proz} % "
                                      "in the slicer or split it into several parts.")))

    flaeche = dezimal(f"{g.auflage / 100:.1f}")
    seite = SEITEN[g.beste_seite] if g.beste_seite else ""
    besser = g.beste_seite not in ("", "unten") and g.beste_flaeche > 1.2 * max(g.auflage, 1.0)
    rat = t(f" Besser: im Slicer auf die größte flache Seite legen (sie liegt {seite}).",
            f" Better: lay it on its largest flat side in the slicer (it is {seite}).") if besser else ""
    if g.auflage < max(20.0, 0.02 * g.masse[0] * g.masse[1]):
        h.append(Hinweis("warnung", (t("Liegt nicht flach auf, sondern nur auf einer Kante oder Spitze. Der Druck hält so "
                                       "nicht auf dem Druckbett.",
                                       "Does not lie flat, but only on an edge or a tip. The print will not stick to the "
                                       "print bed like this.") if g.auflage < 10 else
                                     t(f"Steht nur auf einer kleinen Fläche ({flaeche} cm²) und kann sich beim Drucken lösen.",
                                       f"Stands on a small area only ({flaeche} cm²) and may come loose during printing."))
                         + rat))
    else:
        h.append(Hinweis("ok", t(f"Liegt flach auf ({flaeche} cm²).", f"Lies flat ({flaeche} cm²).")))

    n = len(g.teile)
    if g.schwebend:
        k = len(g.schwebend)
        hoehe = dezimal(f"{g.schwebend[0]:.1f}")
        h.append(Hinweis("warnung", t(f"Ein Teil schwebt {hoehe} mm über dem Druckbett und ist mit nichts verbunden. Im Code "
                                      "verschieben oder mit dem Rest verbinden.",
                                      f"One part floats {hoehe} mm above the print bed and is connected to nothing. Move it "
                                      "in the code or join it to the rest.") if k == 1 else
                         t(f"{k} Teile schweben in der Luft (das unterste {hoehe} mm über dem Druckbett) und sind mit nichts "
                           "verbunden. Im Code verschieben oder mit dem Rest verbinden.",
                           f"{k} parts float in the air (the lowest one {hoehe} mm above the print bed) and are connected to "
                           "nothing. Move them in the code or join them to the rest.")))
    elif n > 1:
        dicht = any(p.beruehrt(q) for i, p in enumerate(g.teile) for q in g.teile[:i]) if n <= 200 else True
        h.append(Hinweis("info", t(f"Besteht aus {n} einzelnen Teilen, die sich berühren oder ineinander liegen. Sollen sie "
                                   "fest zusammenhalten, im Code vereinigen.",
                                   f"Consists of {n} separate parts that touch or sit inside each other. If they should hold "
                                   "together, unite them in the code.") if dicht else
                         t(f"Besteht aus {n} einzelnen Teilen nebeneinander. Sie werden zusammen gedruckt.",
                           f"Consists of {n} separate parts side by side. They will be printed together.")))
    else:
        h.append(Hinweis("ok", t("Ein zusammenhängendes Teil.", "One connected part.")))

    if g.ueberhang:
        cm2 = dezimal(f"{g.ueberhang / 100:.1f}")
        h.append(Hinweis("warnung", t(f"Überhänge: {cm2} cm² hängen flacher als 45° in der Luft. Im Slicer Stützen "
                                      "einschalten oder das Teil anders hinlegen.",
                                      f"Overhangs: {cm2} cm² hang in the air at less than 45°. Turn on supports in the slicer "
                                      "or lay the part down differently.")
                         + ("" if g.auflage < max(20.0, 0.02 * g.masse[0] * g.masse[1]) else rat)))
    else:
        h.append(Hinweis("ok", t("Keine großen Überhänge, es geht ohne Stützen.",
                                 "No large overhangs, it works without supports.")))
    gewicht, filament = verbrauch(g, e)
    return Ergebnis(h, gewicht, filament)


def verbrauch(g: Geometrie, e: Einstellung) -> tuple[float, float]:
    """(Gewicht in g, Filament in m), geschätzt ohne Stützen."""
    huelle = min(g.volumen, g.oberflaeche * WAND_MM)
    mm3 = huelle + (g.volumen - huelle) * e.fuellung / 100
    return mm3 / 1000 * MATERIAL[e.material], mm3 / (math.pi * FILAMENT_MM ** 2 / 4) / 1000


def verbrauch_text(r: Ergebnis, e: Einstellung) -> str:
    g = dezimal(f"{r.gewicht:.0f}" if r.gewicht >= 10 else f"{r.gewicht:.1f}")
    m = dezimal(f"{r.filament:.1f}")
    return t(f"etwa {g} g {e.material}, {m} m Filament", f"about {g} g of {e.material}, {m} m of filament")
