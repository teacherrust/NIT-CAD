"""Lasercutter: Umriss eines 3D-Modells als SVG oder DXF.

Zwei Arten von Umriss:
- **Schnitt:** Das Modell (STL) wird an einer Höhe durchgeschnitten – wie mit einem Messer. Die Schnittkanten
  werden zu geschlossenen Linienzügen verbunden: Außenkontur und Löcher. Gut für flache Teile aus Sperrholz,
  Pappe oder Acryl (Schnitt in der Mitte der Platte).
- **Schatten:** der ganze Umriss in Blickrichtung, wie ein Schatten – für Teile mit Schrägen oder Fasen, bei
  denen ein einzelner Schnitt zu klein wäre. Vereinigung aller projizierten Dreiecke (mit Qt).

Dazu auf Wunsch eine **Gravur** (blau): die Linien eines zweiten Schnitts knapp unter der Oberseite, soweit sie
nicht schon zum Umriss gehören – Vertiefungen, Schrift, Mulden.

Reihenfolge in der Datei: erst gravieren, dann die Löcher, zuletzt die Außenkontur. So schneidet der Laser
zuerst innen und das Teil fällt erst am Ende heraus. Maße in Millimetern, rot = schneiden, blau = gravieren
(die üblichen Farben in LightBurn, Trotec Ruby, xTool und Epilog).
"""
from __future__ import annotations

import math
import struct
from dataclasses import dataclass, field
from pathlib import Path
from sprache import t

Punkt3 = tuple[float, float, float]
Dreieck = tuple[Punkt3, Punkt3, Punkt3]
Punkt = tuple[float, float]

# Blickrichtung → (Achse nach rechts, Achse nach oben, Schnittachse); 0 = x, 1 = y, 2 = z
ACHSEN = {"oben": (0, 1, 2), "vorn": (0, 2, 1), "seite": (1, 2, 0)}
ACHSEN_TEXT = {"oben": t("von oben (waagerecht geschnitten)",
                         "from above (cut horizontally)"), "vorn": t("von vorn (senkrecht, längs geschnitten)",
                                                                      "from the front (cut vertically, lengthways)"),
               "seite": t("von der Seite (senkrecht, quer geschnitten)", "from the side (cut vertically, crossways)")}
ACHSEN_NAME = {"oben": "z", "vorn": "y", "seite": "x"}
RAND_MM = 1.0           # Rand um die Zeichnung in der SVG-Datei
LINIE_MM = 0.01         # Haarlinie: viele Laser schneiden nur Linien, die so dünn sind
FARBE = "#ff0000"       # rot = schneiden (Trotec, Epilog, LightBurn-Voreinstellung)
FARBE_GRAVUR = "#0000ff"  # blau = gravieren
ARTEN = {"schnitt": t("Schnitt an einer Stelle",
                      "Cut at one height"), "schatten": t("Schatten: ganzer Umriss (für Teile mit Schrägen)",
                                                             "Shadow: full outline (for parts with slopes)")}


class LaserFehler(Exception):
    pass


# ---------------------------------------------------------------------- STL lesen

def lade_stl(pfad: Path | str) -> list[Dreieck]:
    """STL (binär oder Text) → Liste von Dreiecken."""
    data = Path(pfad).read_bytes()
    if len(data) >= 84:
        n = struct.unpack_from("<I", data, 80)[0]
        if len(data) == 84 + 50 * n:
            return [((a, b, c), (d, e, f), (g, h, i)) for _nx, _ny, _nz, a, b, c, d, e, f, g, h, i, _attr in
                    struct.iter_unpack("<12fH", data[84:84 + 50 * n])]
    text = data.decode("ascii", errors="replace")
    if "vertex" not in text:
        raise LaserFehler(t("Die Datei ist keine lesbare STL-Datei.", "The file is not a readable STL file."))
    pts: list[Punkt3] = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[0].lower() == "vertex":
            try:
                pts.append((float(parts[1]), float(parts[2]), float(parts[3])))
            except ValueError as exc:
                raise LaserFehler(t(f"Fehler in der STL-Datei: {line.strip()}",
                                    f"Error in the STL file: {line.strip()}")) from exc
    return [(pts[i], pts[i + 1], pts[i + 2]) for i in range(0, len(pts) - 2, 3)]


def grenzen(dreiecke: list[Dreieck]) -> tuple[Punkt3, Punkt3]:
    """(kleinste, größte) Koordinaten aller Ecken."""
    if not dreiecke:
        raise LaserFehler(t("Das Modell ist leer.", "The model is empty."))
    lo = [math.inf] * 3
    hi = [-math.inf] * 3
    for tri in dreiecke:
        for p in tri:
            for k in range(3):
                if p[k] < lo[k]:
                    lo[k] = p[k]
                if p[k] > hi[k]:
                    hi[k] = p[k]
    return (lo[0], lo[1], lo[2]), (hi[0], hi[1], hi[2])


# ---------------------------------------------------------------------- Schneiden

@dataclass
class Kontur:
    punkte: list[Punkt]
    geschlossen: bool = True
    tiefe: int = 0              # 0 = außen, 1 = Loch, 2 = Insel im Loch …

    @property
    def loch(self) -> bool:
        return self.tiefe % 2 == 1

    def laenge(self) -> float:
        pts = self.punkte + (self.punkte[:1] if self.geschlossen else [])
        return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))

    def flaeche(self) -> float:
        """Vorzeichenbehaftete Fläche (Gaußsche Trapezformel)."""
        pts = self.punkte
        return sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts))) / 2


@dataclass
class Umriss:
    konturen: list[Kontur] = field(default_factory=list)
    hoehe: float = 0.0
    achse: str = "oben"
    art: str = "schnitt"                                    # schnitt | schatten
    gravur: list[Kontur] = field(default_factory=list)    # blau, wird vor dem Schneiden gelasert
    gravur_hoehe: float | None = None

    @property
    def leer(self) -> bool:
        return not self.konturen

    @property
    def grenzen(self) -> tuple[float, float, float, float]:
        """(x_min, y_min, x_max, y_max) der Zeichnung."""
        xs = [p[0] for k in self.konturen + self.gravur for p in k.punkte]
        ys = [p[1] for k in self.konturen + self.gravur for p in k.punkte]
        if not xs:
            return 0.0, 0.0, 0.0, 0.0
        return min(xs), min(ys), max(xs), max(ys)

    @property
    def groesse(self) -> tuple[float, float]:
        x0, y0, x1, y1 = self.grenzen
        return x1 - x0, y1 - y0

    @property
    def offen(self) -> int:
        return sum(1 for k in self.konturen if not k.geschlossen)

    @property
    def loecher(self) -> int:
        return sum(1 for k in self.konturen if k.geschlossen and k.loch)

    def laenge(self) -> float:
        return sum(k.laenge() for k in self.konturen)

    def gravur_laenge(self) -> float:
        return sum(k.laenge() for k in self.gravur)

    def beschreibung(self) -> str:
        """Kurz, für Titel und Info: „Schnitt bei z = 1,5 mm“ oder „Schatten von oben“."""
        if self.art == "schatten":
            return t(f"Schatten {ACHSEN_TEXT[self.achse].split(' (')[0]}",
                     f"Shadow {ACHSEN_TEXT[self.achse].split(' (')[0]}")
        return t(f"Schnitt bei {ACHSEN_NAME[self.achse]} = {_zahl(self.hoehe)} mm",
                 f"Cut at {ACHSEN_NAME[self.achse]} = {_zahl(self.hoehe)} mm")


def schnitt(dreiecke: list[Dreieck], hoehe: float, achse: str = "oben") -> Umriss:
    """Modell bei hoehe (mm, entlang der Schnittachse) durchschneiden → Umriss.

    Eine Ecke genau auf der Schnitthöhe zählt als „darüber“. So treffen sich die Schnittkanten benachbarter
    Dreiecke immer im selben Punkt, und die Linienzüge schließen sich auch an Ecken und Kanten."""
    iu, iv, iw = ACHSEN[achse]
    segmente: list[tuple[Punkt, Punkt]] = []
    for tri in dreiecke:
        unten = [p[iw] < hoehe for p in tri]
        if unten[0] == unten[1] == unten[2]:
            continue
        pts = [_kante(tri[a], tri[b], iu, iv, iw, hoehe)
               for a, b in ((0, 1), (1, 2), (2, 0)) if unten[a] != unten[b]]
        if len(pts) == 2 and pts[0] != pts[1]:
            segmente.append((pts[0], pts[1]))
    konturen = [_vereinfachen(k) for k in _verketten(segmente)]
    konturen = [k for k in konturen if len(k.punkte) >= (3 if k.geschlossen else 2)]
    _verschachteln(konturen)
    return Umriss(konturen, hoehe, achse)


def schatten(dreiecke: list[Dreieck], achse: str = "oben") -> Umriss:
    """Ganzer Umriss in Blickrichtung (wie ein Schatten): Vereinigung aller Dreiecke, die in eine Richtung
    zeigen. Bei einem geschlossenen Modell decken sie zusammen genau die Fläche ab, die das Teil verdeckt –
    Durchgangslöcher bleiben frei, Vertiefungen nicht."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QPainterPath, QPolygonF
    iu, iv, _iw = ACHSEN[achse]
    weg = QPainterPath()
    weg.setFillRule(Qt.FillRule.WindingFill)
    for tri in dreiecke:
        (ax, ay), (bx, by), (cx, cy) = ((p[iu], p[iv]) for p in tri)
        if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) <= 1e-12:     # Rückseite oder senkrecht
            continue
        weg.addPolygon(QPolygonF([QPointF(ax, ay), QPointF(bx, by), QPointF(cx, cy), QPointF(ax, ay)]))
    konturen = []
    for poly in weg.simplified().toSubpathPolygons():
        pts = [(q.x(), q.y()) for q in poly]
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        k = _vereinfachen(Kontur(pts, True))
        if len(k.punkte) >= 3 and abs(k.flaeche()) > 1e-6:
            konturen.append(k)
    _verschachteln(konturen)
    return Umriss(konturen, 0.0, achse, "schatten")


def gravur(dreiecke: list[Dreieck], hoehe: float, umriss: Umriss) -> list[Kontur]:
    """Zweiter Schnitt bei hoehe; davon die geschlossenen Linienzüge, die nicht schon zum Umriss gehören
    (z. B. Schrift und Mulden knapp unter der Oberseite)."""
    zweit = schnitt(dreiecke, hoehe, umriss.achse)
    neu = [k for k in zweit.konturen if k.geschlossen and not any(_gleich(k, o) for o in umriss.konturen)]
    neu.sort(key=lambda k: -k.tiefe)
    return neu


def gravur_vorschlag(dreiecke: list[Dreieck], umriss: Umriss, ab: float = -math.inf,
                     abstand: float = 0.1) -> float | None:
    """Gute Höhe für den zweiten Schnitt: knapp unter einer der waagerechten Stufen des Modells (Oberseite,
    Boden einer Mulde …), und zwar unter der, die am meisten zu gravieren ergibt – bei Schrift in einer Mulde
    die Schrift, bei erhabener Schrift die Buchstaben. None, wenn es nirgends etwas zu gravieren gibt."""
    iw = ACHSEN[umriss.achse][2]
    stufen = set()
    for a, b, c in dreiecke:
        if abs(a[iw] - b[iw]) > 1e-6 or abs(a[iw] - c[iw]) > 1e-6:
            continue                                   # nicht waagerecht (in Blickrichtung)
        n = [(b[i] - a[i]) for i in range(3)], [(c[i] - a[i]) for i in range(3)]
        u, v = [k for k in range(3) if k != iw]
        nw = n[0][u] * n[1][v] - n[0][v] * n[1][u]
        if iw == 1:
            nw = -nw                                   # Rechtssystem: y-Komponente hat das andere Vorzeichen
        if nw > 1e-12 and a[iw] > ab + 1e-6:
            stufen.add(round(a[iw], 4))
    hoehen = sorted(stufen, reverse=True)[:10]
    unten = min((p[iw] for tri in dreiecke for p in tri), default=0.0)
    beste, beste_n = None, 0
    for i, stufe in enumerate(hoehen):
        darunter = hoehen[i + 1] if i + 1 < len(hoehen) else unten
        h = stufe - min(abstand, (stufe - darunter) / 2)
        n = len(gravur(dreiecke, h, umriss))
        if n > beste_n:
            beste, beste_n = h, n
    return beste


def _gleich(a: Kontur, b: Kontur, tol: float = 0.05) -> bool:
    """Gleicher Linienzug (bis auf Rundung)? Vergleicht umgebendes Rechteck und Fläche."""
    if not b.geschlossen:
        return False
    ga, gb = _rechteck(a.punkte), _rechteck(b.punkte)
    if any(abs(x - y) > tol for x, y in zip(ga, gb)):
        return False
    fa, fb = abs(a.flaeche()), abs(b.flaeche())
    return abs(fa - fb) <= max(0.01, 0.01 * max(fa, fb))


def _rechteck(pts: list[Punkt]) -> tuple[float, float, float, float]:
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _kante(a: Punkt3, b: Punkt3, iu: int, iv: int, iw: int, h: float) -> Punkt:
    """Schnittpunkt der Kante a–b mit der Ebene. Die Ecken werden sortiert, damit beide Dreiecke an
    dieser Kante bitgenau denselben Punkt ausrechnen."""
    p, q = (a, b) if a <= b else (b, a)
    t = (h - p[iw]) / (q[iw] - p[iw])
    return (p[iu] + t * (q[iu] - p[iu]), p[iv] + t * (q[iv] - p[iv]))


def _schluessel(p: Punkt) -> tuple[int, int]:
    return round(p[0] * 1e5), round(p[1] * 1e5)       # 1/100 µm: fängt Rundungsreste ab


def _verketten(segmente: list[tuple[Punkt, Punkt]]) -> list[Kontur]:
    """Einzelne Strecken zu Linienzügen verbinden."""
    nachbarn: dict[tuple[int, int], list[int]] = {}
    for i, (a, b) in enumerate(segmente):
        nachbarn.setdefault(_schluessel(a), []).append(i)
        nachbarn.setdefault(_schluessel(b), []).append(i)
    benutzt = [False] * len(segmente)

    def weiter(punkt: Punkt) -> Punkt | None:
        for i in nachbarn.get(_schluessel(punkt), ()):
            if not benutzt[i]:
                benutzt[i] = True
                a, b = segmente[i]
                return b if _schluessel(a) == _schluessel(punkt) else a
        return None

    # zuerst an offenen Enden beginnen (Modell mit Lücken), dann die geschlossenen Ringe
    starts = [i for i, (a, b) in enumerate(segmente)
              if len(nachbarn[_schluessel(a)]) == 1 or len(nachbarn[_schluessel(b)]) == 1]
    konturen = []
    for i in starts + list(range(len(segmente))):
        if benutzt[i]:
            continue
        benutzt[i] = True
        a, b = segmente[i]
        if len(nachbarn[_schluessel(b)]) == 1:       # offenes Ende vorn: andersherum laufen
            a, b = b, a
        kette = [a, b]
        while (p := weiter(kette[-1])) is not None:
            kette.append(p)
        zu = _schluessel(kette[-1]) == _schluessel(kette[0])
        if zu:
            kette.pop()
        elif math.dist(kette[0], kette[-1]) < 1e-3:   # fast zu: schließen
            zu = True
        konturen.append(Kontur(kette, zu))
    return konturen


def _vereinfachen(k: Kontur) -> Kontur:
    """Punkte mitten auf einer geraden Strecke weglassen (das STL hat davon viele)."""
    pts = k.punkte
    if len(pts) < 3:
        return k
    neu: list[Punkt] = []
    n = len(pts)
    for i in range(n):
        if not k.geschlossen and i in (0, n - 1):
            neu.append(pts[i])
            continue
        a, p, b = pts[i - 1], pts[i], pts[(i + 1) % n]
        ux, uy, vx, vy = p[0] - a[0], p[1] - a[1], b[0] - p[0], b[1] - p[1]
        lu, lv = math.hypot(ux, uy), math.hypot(vx, vy)
        if lu < 1e-9:
            continue                                   # doppelter Punkt
        if lv > 1e-9 and abs(ux * vy - uy * vx) <= 1e-9 * lu * lv and ux * vx + uy * vy > 0:
            continue                                   # liegt auf der Geraden a–b
        neu.append(p)
    return Kontur(neu, k.geschlossen, k.tiefe)


def _innen(p: Punkt, poly: list[Punkt]) -> bool:
    """Liegt p im Vieleck? (Strahl nach rechts, Kreuzungen zählen)"""
    x, y = p
    drin = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            drin = not drin
        j = i
    return drin


def _verschachteln(konturen: list[Kontur]) -> None:
    """Tiefe bestimmen (außen, Loch, Insel …) und innen zuerst sortieren: dann schneidet der Laser erst die
    Löcher und am Ende die Außenkontur."""
    zu = [k for k in konturen if k.geschlossen]
    if len(zu) <= 400:                                 # sonst würde es zu lange dauern
        for k in zu:
            k.tiefe = sum(1 for o in zu if o is not k and _innen(k.punkte[0], o.punkte))
    konturen.sort(key=lambda k: (-k.tiefe, not k.geschlossen))


# ---------------------------------------------------------------------- Dateien schreiben

def _zahl(v: float) -> str:
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def svg(u: Umriss, titel: str = "NIT-CAD") -> str:
    """SVG in Millimetern; die linke untere Ecke liegt bei (RAND_MM, RAND_MM)."""
    if u.leer:
        raise LaserFehler(t("An dieser Stelle schneidet die Ebene das Modell nicht.",
                            "The plane does not cut the model here."))
    x0, y0, x1, y1 = u.grenzen
    b, h = x1 - x0 + 2 * RAND_MM, y1 - y0 + 2 * RAND_MM

    def wege(konturen: list[Kontur], gravur: bool) -> str:
        farbe = FARBE_GRAVUR if gravur else FARBE
        zeilen = []
        for k in konturen:
            pts = [(p[0] - x0 + RAND_MM, y1 - p[1] + RAND_MM) for p in k.punkte]   # SVG: y zeigt nach unten
            d = "M" + " L".join(f"{_zahl(x)},{_zahl(y)}" for x, y in pts) + (" Z" if k.geschlossen else "")
            art = "gravur" if gravur else "offen" if not k.geschlossen else ("loch" if k.loch else "aussen")
            # Farbe und Linie an jedem Pfad: Manche Laserprogramme lesen die Angaben der Gruppe nicht
            # und würden die Form sonst schwarz gefüllt zeigen.
            zeilen.append(f'    <path class="{art}" fill="none" stroke="{farbe}" stroke-width="{LINIE_MM}" '
                          f'd="{d}"/>')
        return "\n".join(zeilen)

    def gruppe(name: str, text: str, farbe: str, inhalt: str) -> str:   # in Inkscape eine Ebene
        return (f'  <g id="{name}" inkscape:groupmode="layer" inkscape:label="{text}" fill="none" '
                f'stroke="{farbe}" stroke-width="{LINIE_MM}" stroke-linejoin="round" stroke-linecap="round">\n'
                f'{inhalt}\n  </g>\n')

    titel = titel.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    gravur = gruppe("gravieren", t("Gravieren (blau)",
                                   "Engrave (blue)"), FARBE_GRAVUR, wege(u.gravur, True)) if u.gravur else ""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
        f'width="{_zahl(b)}mm" height="{_zahl(h)}mm" '
        f'viewBox="0 0 {_zahl(b)} {_zahl(h)}">\n'
        f'  <title>{titel} – {u.beschreibung()}</title>\n'
        '  <desc>'
        + t('NIT-CAD Laser-Export. Maße in mm, rote Haarlinien = schneiden',
            'NIT-CAD laser export. Dimensions in mm, red hairlines = cut')
        + (t(', blaue = gravieren (zuerst)', ', blue = engrave (first)') if u.gravur else '')
        + t('. Löcher stehen vor der Außenkontur.', '. Holes come before the outer contour.') + '</desc>\n'
        + gravur + gruppe("schneiden", t("Schneiden (rot)", "Cut (red)"), FARBE, wege(u.konturen, False)) + "</svg>\n")


def dxf(u: Umriss) -> str:
    """DXF im ältesten, überall lesbaren Format (R12): je Kontur eine Polylinie auf der Ebene SCHNEIDEN (rot),
    die Gravur auf GRAVIEREN (blau) davor. Maße in mm, linke untere Ecke bei (0, 0)."""
    if u.leer:
        raise LaserFehler(t("An dieser Stelle schneidet die Ebene das Modell nicht.",
                            "The plane does not cut the model here."))
    x0, y0, x1, y1 = u.grenzen
    z: list[str] = []

    def g(code: int, wert) -> None:
        z.extend((f"{code:>3}", wert if isinstance(wert, str) else _zahl(wert)))

    g(0, "SECTION"), g(2, "HEADER")
    g(9, "$ACADVER"), g(1, "AC1009")
    g(9, "$INSUNITS"), g(70, "4")
    g(9, "$EXTMIN"), g(10, 0.0), g(20, 0.0), g(30, 0.0)
    g(9, "$EXTMAX"), g(10, x1 - x0), g(20, y1 - y0), g(30, 0.0)
    g(0, "ENDSEC")
    g(0, "SECTION"), g(2, "TABLES")
    ebenen = ([(t("GRAVIEREN",
                  "ENGRAVE"), "5", u.gravur)] if u.gravur else []) + [(t("SCHNEIDEN", "CUT"), "1", u.konturen)]
    g(0, "TABLE"), g(2, "LAYER"), g(70, str(len(ebenen)))
    for name, farbe, _k in ebenen:                     # 1 = rot, 5 = blau
        g(0, "LAYER"), g(2, name), g(70, "0"), g(62, farbe), g(6, "CONTINUOUS")
    g(0, "ENDTAB"), g(0, "ENDSEC")
    g(0, "SECTION"), g(2, "ENTITIES")
    for name, farbe, konturen in ebenen:               # erst gravieren, dann schneiden
        for k in konturen:
            g(0, "POLYLINE"), g(8, name), g(62, farbe), g(66, "1"), g(10, 0.0), g(20, 0.0), g(30, 0.0)
            g(70, "1" if k.geschlossen else "0")
            for x, y in k.punkte:
                g(0, "VERTEX"), g(8, name), g(10, x - x0), g(20, y - y0), g(30, 0.0)
            g(0, "SEQEND"), g(8, name)
    g(0, "ENDSEC"), g(0, "EOF")
    return "\n".join(z) + "\n"


def speichere(pfad: Path | str, u: Umriss, titel: str = "NIT-CAD") -> Path:
    """Als .svg oder .dxf speichern (nach der Endung)."""
    pfad = Path(pfad)
    endung = pfad.suffix.lower()
    if endung == ".svg":
        text = svg(u, titel)
    elif endung == ".dxf":
        text = dxf(u)
    else:
        raise LaserFehler(t(f"Unbekanntes Format: {endung or '(keine Endung)'} – möglich sind .svg und .dxf",
                            f"Unknown format: {endung or '(no extension)'} – .svg and .dxf are possible"))
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(pfad.name + ".part")
    tmp.write_text(text, encoding="utf-8", newline="\n" if endung == ".svg" else "\r\n")
    tmp.replace(pfad)
    return pfad
