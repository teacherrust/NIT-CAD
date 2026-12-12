"""Technische Zeichnung: Kanten aus dem Netz, Kreise, Maßstab, Anordnung auf dem Blatt und PDF."""
from __future__ import annotations

import math
import struct

import pytest

import zeichnung
from test_laser import quader

pytestmark = pytest.mark.usefixtures("qt_app")


def rohr(ra=10.0, ri=4.0, h=5.0, n=32):
    """Rohr (Scheibe mit Bohrung) um die z-Achse, nach außen gerichtete Dreiecke."""
    def pkt(r, k, z):
        a = 2 * math.pi * k / n
        return (r * math.cos(a), r * math.sin(a), z)
    tris = []
    for k in range(n):
        a1, a2 = pkt(ra, k, 0), pkt(ra, k + 1, 0)
        b1, b2 = pkt(ra, k, h), pkt(ra, k + 1, h)
        i1, i2 = pkt(ri, k, 0), pkt(ri, k + 1, 0)
        j1, j2 = pkt(ri, k, h), pkt(ri, k + 1, h)
        tris += [(a1, a2, b2), (a1, b2, b1)]            # außen
        tris += [(i2, i1, j1), (i2, j1, j2)]            # Bohrung (Normale zur Achse hin)
        tris += [(b1, b2, j2), (b1, j2, j1)]            # oben
        tris += [(a2, a1, i1), (a2, i1, i2)]            # unten
    return tris


def lochplatte(loecher, a=10.0, h=8.0, n=32):
    """Platte aus quadratischen Kacheln (2a × 2a, nebeneinander in x), jede mit einer Bohrung in der Mitte:
    loecher = [(Radius, Tiefe)], Tiefe None: durchgehend. Die Kacheln teilen sich Ecken (dichtes Netz)."""
    def ring(cx, r, j, quadrat=False):
        w = 2 * math.pi * (j % n) / n
        f = a / max(abs(math.cos(w)), abs(math.sin(w))) if quadrat else r
        return cx + f * math.cos(w), f * math.sin(w)

    def p(q, z):
        return (q[0], q[1], z)
    tris = []
    for k, (r, tiefe) in enumerate(loecher):
        cx = 2 * a * k
        zb = h - tiefe if tiefe else 0.0
        for j in range(n):
            o1, o2 = ring(cx, r, j, True), ring(cx, r, j + 1, True)
            i1, i2 = ring(cx, r, j), ring(cx, r, j + 1)
            tris += [(p(i1, h), p(o1, h), p(o2, h)), (p(i1, h), p(o2, h), p(i2, h))]          # oben
            tris += [(p(i2, zb), p(i1, zb), p(i1, h)), (p(i2, zb), p(i1, h), p(i2, h))]      # Bohrungswand
            if tiefe:
                tris += [((cx, 0, zb), p(i1, zb), p(i2, zb)), ((cx, 0, 0), p(o2, 0), p(o1, 0))]   # Boden, unten
            else:
                tris += [(p(o2, 0), p(o1, 0), p(i1, 0)), (p(o2, 0), p(i1, 0), p(i2, 0))]      # unten
            mx = (o1[0] + o2[0]) / 2 - cx
            if (abs(mx - a) < 1e-9 and k < len(loecher) - 1) or (abs(mx + a) < 1e-9 and k > 0):
                continue                                                                   # innen: keine Wand
            tris += [(p(o1, 0), p(o2, 0), p(o2, h)), (p(o1, 0), p(o2, h), p(o1, h))]          # außen
    return tris


def l_profil(tiefe=20.0):
    """L-Profil, in y ausgezogen: Fuß 40 × 8, Schenkel 8 × 30 (in x und z)."""
    umriss = [(0, 0), (40, 0), (40, 8), (8, 8), (8, 30), (0, 30)]
    tris = []
    for k in range(1, len(umriss) - 1):                 # Fächer von (0, 0) aus: Das L ist von dort ganz sichtbar
        a, b, c = umriss[0], umriss[k], umriss[k + 1]
        tris.append(((a[0], 0, a[1]), (b[0], 0, b[1]), (c[0], 0, c[1])))
        tris.append(((a[0], tiefe, a[1]), (c[0], tiefe, c[1]), (b[0], tiefe, b[1])))
    for p, q in zip(umriss, umriss[1:] + umriss[:1]):
        p0, q0, p1, q1 = (p[0], 0, p[1]), (q[0], 0, q[1]), (p[0], tiefe, p[1]), (q[0], tiefe, q[1])
        tris += [(p0, p1, q1), (p0, q1, q0)]
    return tris


def werte(plan, key, richtung):
    return [[round(b.wert, 3) for b in r.punkte] for r in plan[(key, richtung)]]


def stl(pfad, tris):
    with open(pfad, "wb") as fh:
        fh.write(b"\0" * 80 + struct.pack("<I", len(tris)))
        for t in tris:
            fh.write(struct.pack("<12fH", 0, 0, 0, *t[0], *t[1], *t[2], 0))
    return pfad


def punkte(konturen):
    return [p for k in konturen for p in k.punkte]


def test_quader_drei_ansichten():
    z = zeichnung.aus_netz(quader(0, 0, 0, 30, 20, 10), "Quader")
    assert z.masse == pytest.approx((30, 20, 10))
    erwartet = {"vorn": (0, 0, 30, 10), "oben": (0, 0, 30, 20), "links": (-20, 0, 0, 10)}
    for key, a in z.ansichten.items():
        assert a.grenzen == pytest.approx(erwartet[key])
        assert not a.verdeckt and not a.kreise
        assert len(a.sichtbar) == 1 and a.sichtbar[0].geschlossen      # ein Rechteck
        us = sorted({round(p[0], 6) for p in a.sichtbar[0].punkte})
        vs = sorted({round(p[1], 6) for p in a.sichtbar[0].punkte})
        assert (us[0], vs[0], us[-1], vs[-1]) == pytest.approx(erwartet[key])


def test_rohr_kreise_und_verdeckte_bohrung():
    z = zeichnung.aus_netz(rohr(), "Rohr")
    oben = z.ansichten["oben"]
    assert sorted(round(2 * c.r, 3) for c in oben.kreise) == [8, 20]          # Ø8 Bohrung, Ø20 außen
    for c in oben.kreise:
        assert (c.u, c.v) == pytest.approx((0, 0), abs=1e-6)
        assert [p[2] for p in c.achse] == pytest.approx([0, 5])                # Achse von unten bis oben
    vorn = z.ansichten["vorn"]
    assert not vorn.kreise
    vu = {round(p[0], 3) for p in punkte(vorn.verdeckt)}
    assert {-4.0, 4.0} <= vu                                                   # Bohrung gestrichelt
    assert all(abs(abs(p[0]) - 4) < 1e-3 for p in punkte(vorn.verdeckt))
    su = {round(p[0], 3) for p in punkte(vorn.sichtbar)}
    assert {-10.0, 10.0} <= su


def test_kreis_fit():
    kreis = [(3 + 2 * math.cos(a), -1 + 2 * math.sin(a)) for a in (i * 0.3 for i in range(21))]
    assert zeichnung._kreis_fit(kreis) == pytest.approx((3, -1, 2))
    assert zeichnung._kreis_fit([(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2), (0, 1)]) is None


@pytest.mark.parametrize("groesse, massstab", [((100, 50, 20), 1.0), ((30, 20, 10), 2.0), ((2, 2, 2), 10.0),
                                               ((900, 400, 300), 0.1)])
def test_massstab(groesse, massstab):
    z = zeichnung.aus_netz(quader(0, 0, 0, *groesse))
    blatt = zeichnung.anordnen(z)
    assert blatt.passt and blatt.s == massstab
    x0, y0, x1, y1 = zeichnung.RAHMEN
    sf = zeichnung.SCHRIFTFELD
    assert len(blatt.rechtecke) == 3
    for r in blatt.rechtecke:
        assert x0 < r[0] and r[2] < x1 and y0 < r[1] and r[3] < y1                   # im Rahmen
        assert r[2] <= sf[0] or r[0] >= sf[2] or r[3] <= sf[1] or r[1] >= sf[3]       # nicht im Schriftfeld
    assert zeichnung.anordnen(z, 50.0).passt is False                               # zu groß: wird gemeldet


def test_lagemasse_der_bohrungen_mit_teilung():
    z = zeichnung.aus_netz(lochplatte([(3, None)] * 4))
    kreise = z.ansichten["oben"].kreise
    assert len(kreise) == 4 and all(c.loch and c.tiefe is None for c in kreise)
    plan = zeichnung.massplan(z)
    assert werte(plan, "oben", "u") == [[-10, 0, 20, 40, 60]]       # von der linken Kante zu den Mitten
    assert werte(plan, "oben", "v") == [[-10, 0]]
    assert werte(plan, "vorn", "u") == [[-10, 70]]                  # Gesamtmaße
    assert werte(plan, "vorn", "v") == [[0, 8]]
    assert werte(plan, "links", "u") == [[-10, 10]]
    assert plan[("links", "v")] == []
    loch = plan[("oben", "u")][0].punkte[1]
    assert (loch.quer, loch.r) == pytest.approx((0, 3))             # Hilfslinie verlängert die Mittellinie
    assert zeichnung._abschnitte([-10, 0, 20, 40, 60], 0.01) == [(0, 1, "10"), (1, 4, "3× 20 (=60)")]
    assert zeichnung._abschnitte([0, 5, 15], 0.01) == [(0, 1, "5"), (1, 2, "10")]


def test_sackloch_tiefe_und_gemeinsamer_hinweis():
    z = zeichnung.aus_netz(lochplatte([(3, 5.0), (4, 5.0), (3, 5.0), (4, 5.0)]))
    kreise = z.ansichten["oben"].kreise
    assert len(kreise) == 4 and all(c.loch and c.tiefe == pytest.approx(5) for c in kreise)
    schilder, _rand = zeichnung._schilder(z.ansichten["oben"], 1.0, True)
    assert sorted(sc.text for sc in schilder) == ["2× Ø6", "2× Ø8", "alle Bohrungen 5 tief"]
    assert [sc.text for sc in schilder if sc.spitze is None] == ["alle Bohrungen 5 tief"]
    z = zeichnung.aus_netz(lochplatte([(3, 5.0), (3, 5.0)]))       # nur eine Größe: Tiefe direkt dazu
    schilder, _rand = zeichnung._schilder(z.ansichten["oben"], 1.0, True)
    assert [sc.text for sc in schilder] == ["2× Ø6, 5 tief"]


def test_runde_scheibe_braucht_keine_lagemasse():
    z = zeichnung.aus_netz(rohr())
    assert {round(2 * c.r): c.loch for c in z.ansichten["oben"].kreise} == {8: True, 20: False}   # Bohrung, Rand
    plan = zeichnung.massplan(z)
    assert all(r.gesamt for reihen in plan.values() for r in reihen)


def test_stufen_im_l_profil():
    z = zeichnung.aus_netz(l_profil())
    plan = zeichnung.massplan(z)
    assert werte(plan, "vorn", "u") == [[0, 8], [0, 40]]              # Schenkeldicke, Gesamtbreite
    assert werte(plan, "vorn", "v") == [[0, 8], [0, 30]]              # Fußhöhe, Gesamthöhe
    assert plan[("oben", "u")] == [] and plan[("oben", "v")] == []    # x = 8 steht schon in der Vorderansicht
    assert plan[("vorn", "u")][0].punkte[1].quer == pytest.approx(8)  # Hilfslinie beginnt an der Stufe
    assert plan[("vorn", "v")][1].punkte[1].quer == pytest.approx(0)  # Gesamthöhe: oben am Schenkel
    blatt = zeichnung.anordnen(z)
    assert blatt.passt and blatt.s == 2.0


def test_kurze_masse_stehen_neben_dem_pfeil():
    (mitte, ebene), = zeichnung._textlagen([(0, 2.5, 2.7)])
    assert mitte - 2.7 / 2 > 2.5 and ebene == 0                       # hinter dem Pfeil
    lagen = zeichnung._textlagen([(0, 2.5, 2.7), (2.5, 30, 2.7), (30, 33, 5.4)])
    assert lagen[0][0] + 2.7 / 2 < 0 and 2.5 < lagen[1][0] < 30 and lagen[2][0] - 5.4 / 2 > 33


def test_texte():
    assert [zeichnung.massstab_text(s) for s in (5, 1, 0.5, 0.02)] == ["5:1", "1:1", "1:2", "1:50"]
    assert [zeichnung.zahl(v) for v in (30, 36.6, 23.254, 0.001)] == ["30", "36,6", "23,25", "0"]


def test_freecad_koordinaten_werden_gedreht():
    """TechDraw liefert vorn und links um 90° gedreht: (x, y) → (y, −x)."""
    z = zeichnung.aus_netz(quader(0, 0, 0, 30, 20, 10))
    daten = {"bbox": [0, 0, 0, 30, 20, 10],
             "vorn": {"sichtbar": [[[0, 0], [-10, 0], [-10, 30], [0, 30], [0, 0]]], "verdeckt": []},
             "oben": {"sichtbar": [[[0, 0], [30, 0], [30, 20], [0, 20], [0, 0]]], "verdeckt": []},
             "links": {"sichtbar": [[[0, 0], [-10, 0]]], "verdeckt": [[[0, -5], [-10, -5]]]}}
    zeichnung.freecad_einsetzen(z, daten)
    assert z.quelle == "freecad"
    vorn = punkte(z.ansichten["vorn"].sichtbar)
    assert {(round(u), round(v)) for u, v in vorn} == {(0, 0), (0, 10), (30, 10), (30, 0)}
    assert {(round(u), round(v)) for u, v in punkte(z.ansichten["links"].verdeckt)} == {(-5, 0), (-5, 10)}
    daten["oben"]["verdeckt"] = [[[0, 0], [30, 0]], [[10, 5], [20, 5]]]       # liegt unter dem Umriss / frei
    zeichnung.freecad_einsetzen(z, daten)
    assert {(round(u), round(v)) for u, v in punkte(z.ansichten["oben"].verdeckt)} == {(10, 5), (20, 5)}


def test_pdf(tmp_path):
    from PySide6.QtPdf import QPdfDocument
    z = zeichnung.aus_netz(rohr(), "Rohr <1>")
    z.name, z.klasse = "Erika Muster", "9b"
    pfad = zeichnung.speichere_pdf(z, zeichnung.anordnen(z), tmp_path / "x" / "rohr.pdf")
    assert pfad.read_bytes()[:5] == b"%PDF-" and not list(tmp_path.glob("x/*.part"))
    doc = QPdfDocument()
    doc.load(str(pfad))
    assert doc.pageCount() == 1
    groesse = doc.pagePointSize(0)
    assert (round(groesse.width()), round(groesse.height())) == (842, 595)          # A4 quer
    from PySide6.QtGui import QFontDatabase
    if not QFontDatabase.families():
        pytest.skip("Qt kennt hier keine Schriften – Text im PDF nicht prüfbar")
    text = doc.getAllText(0).text()
    for teil in ("Ø8", "Ø20", "Erika Muster", "Rohr <1>", "Maßstab", "Projektionsmethode 1"):
        assert teil in text, teil


def test_dialog_speichert(tmp_path):
    from zeichnung_dialog import ZeichnungDialog
    dlg = ZeichnungDialog(None, stl(tmp_path / "teil.stl", rohr()), "teil", tmp_path / "Zeichnung")
    assert "2 Kreise" in dlg.info.text() and "Dreiecksnetz" in dlg.info.text()
    assert "5 Maße" in dlg.info.text()                     # Breite, Höhe, Tiefe, Ø8, Ø20
    dlg.massstab.setCurrentIndex(dlg.massstab.findData(10.0))                      # passt nicht aufs Blatt
    assert dlg.warnung.isVisibleTo(dlg) and "10:1" in dlg.warnung.text()
    dlg.massstab.setCurrentIndex(0)
    assert not dlg.warnung.isVisibleTo(dlg)
    pdf = dlg.speichern(tmp_path / "Zeichnung" / "teil")
    assert pdf.suffix == ".pdf" and pdf.stat().st_size > 3000
    dlg.close()
