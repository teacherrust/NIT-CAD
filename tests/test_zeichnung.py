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
    angaben, hinweis = zeichnung._kreis_angaben(z.ansichten["oben"])
    assert sorted(x.text for x in angaben) == ["2× Ø6", "2× Ø8"] and hinweis == "alle Bohrungen 5 tief"
    schilder = zeichnung.anordnen(z).lage.schilder["oben"]
    assert [sc.text for sc in schilder if sc.spitze is None] == ["alle Bohrungen 5 tief"]
    z = zeichnung.aus_netz(lochplatte([(3, 5.0), (3, 5.0)]))       # nur eine Größe: Tiefe direkt dazu
    angaben, hinweis = zeichnung._kreis_angaben(z.ansichten["oben"])
    assert [x.text for x in angaben] == ["2× Ø6, 5 tief"] and not hinweis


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


# ---------------------------------------------------------------------- Rundungen, Fasen, Winkel

def prisma(umriss, h=10.0):
    """Konvexer Umriss (gegen den Uhrzeigersinn, von oben gesehen), in z ausgezogen."""
    tris = []
    for k in range(1, len(umriss) - 1):
        a, b, c = umriss[0], umriss[k], umriss[k + 1]
        tris += [((*a, h), (*b, h), (*c, h)), ((*a, 0.0), (*c, 0.0), (*b, 0.0))]
    for p, q in zip(umriss, umriss[1:] + umriss[:1]):
        tris += [((*p, 0.0), (*q, 0.0), (*q, h)), ((*p, 0.0), (*q, h), (*p, h))]
    return tris


def ecke_rund(cx, cy, r, ab, n=8):
    return [(cx + r * math.cos(math.radians(ab + 90 * k / n)), cy + r * math.sin(math.radians(ab + 90 * k / n)))
            for k in range(n + 1)]


def texte_auf_blatt(z):
    lage = zeichnung.anordnen(z).lage
    return {key: sorted([sc.text for sc in lage.schilder[key]] + [w.text for w in lage.winkel[key]])
            for key in z.ansichten}


def test_rundungen_werden_zusammengefasst():
    umriss = ecke_rund(35, 5, 5, -90) + ecke_rund(35, 25, 5, 0) + ecke_rund(5, 25, 5, 90) + ecke_rund(5, 5, 5, 180)
    z = zeichnung.aus_netz(prisma(umriss))
    boegen = z.ansichten["oben"].boegen
    assert len(boegen) == 4 and not z.ansichten["oben"].kreise
    for b in boegen:
        assert b.r == pytest.approx(5, abs=0.05) and b.winkel == pytest.approx(90, abs=3) and not b.innen
    assert texte_auf_blatt(z) == {"vorn": [], "oben": ["4× R5"], "links": []}
    assert werte(zeichnung.massplan(z), "oben", "u") == []             # die Rundung braucht kein Stufenmaß


def test_fasen_sind_keine_winkel():
    z = zeichnung.aus_netz(prisma([(0, 0), (38, 0), (40, 2), (40, 28), (38, 30), (0, 30)]))
    fasen = z.ansichten["oben"].fasen
    assert [round(f.breite, 3) for f in fasen] == [2, 2] and not z.ansichten["oben"].schraegen
    assert texte_auf_blatt(z)["oben"] == ["2× 2×45°"]


def test_schraege_bekommt_ein_winkelmass():
    h = 20 * math.tan(math.radians(30))
    z = zeichnung.aus_netz(prisma([(0, 0), (60, 0), (60, 10), (40, 10 + h), (0, 10 + h)]))
    schraege, = z.ansichten["oben"].schraegen
    assert schraege.neigung == pytest.approx(30, abs=0.01)
    assert texte_auf_blatt(z)["oben"] == ["30°"]


def test_parallele_schraegen_zaehlen_einmal():
    v = 20 / math.tan(math.radians(60))
    z = zeichnung.aus_netz(prisma([(0, 0), (30, 0), (30 + v, 20), (v, 20)]))          # Parallelogramm
    assert texte_auf_blatt(z)["oben"] == ["60°"]
    z = zeichnung.aus_netz(prisma([(0, 0), (40, 0), (20, 20 * math.sqrt(3))]))        # gleichseitiges Dreieck
    assert texte_auf_blatt(z)["oben"] == ["2× 60°"]


def test_rechteck_ist_kein_kreis():
    assert zeichnung._kreis_fit([(0, 0), (6, 0), (6, 2.5), (0, 2.5), (0, 0)]) is None


# ---------------------------------------------------------------------- Schnitt A–A

def flaeche(konturen):
    """Fläche mit Löchern (Laufrichtung egal): größte Kontur minus die übrigen darin – hier genügt gerade/ungerade."""
    strecken = [s for k in konturen for s in zip(k.punkte, k.punkte[1:] + k.punkte[:1])]
    summe, n = 0.0, 400
    lo, hi = min(p[1] for s in strecken for p in s), max(p[1] for s in strecken for p in s)
    for i in range(n):
        y = lo + (hi - lo) * (i + 0.5) / n
        xs = sorted(p[0] + (y - p[1]) / (q[1] - p[1]) * (q[0] - p[0]) for p, q in strecken if (p[1] > y) != (q[1] > y))
        summe += sum(b - a for a, b in zip(xs[::2], xs[1::2])) * (hi - lo) / n
    return summe


def test_schnitt_durch_sackloecher():
    import zeichnung_schnitt
    z = zeichnung.aus_netz(lochplatte([(3, 5.0), (4, 5.0)]), "Platte")
    assert zeichnung_schnitt.vorschlag(z, "vorn") == pytest.approx(0)          # beide Bohrungen liegen bei y = 0
    assert zeichnung_schnitt.vorschlag(z, "links") in (pytest.approx(0), pytest.approx(20))
    g = zeichnung_schnitt.schneiden(z, "vorn")
    assert z.schnitt is None and g.schnitt.key == "vorn" and g.schnitt.lage == pytest.approx(0)
    vorn = g.ansichten["vorn"]
    assert vorn.grenzen == pytest.approx(z.ansichten["vorn"].grenzen)
    assert flaeche(vorn.schnittflaechen) == pytest.approx(40 * 8 - 6 * 5 - 8 * 5, rel=0.01)
    assert not vorn.verdeckt and not vorn.kreise                               # keine gestrichelten Kanten, kein Kreis
    assert {-3.0, 3.0, 16.0, 24.0} <= {round(p[0], 2) for p in punkte(vorn.sichtbar)}      # Bohrungswände
    assert g.ansichten["oben"] is z.ansichten["oben"]
    blatt = zeichnung.anordnen(g)
    assert blatt.passt and blatt.lage.schraffur
    for (x0, y0), (x1, y1) in blatt.lage.schraffur:
        assert y1 - y0 == pytest.approx(x1 - x0)                               # 45°
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        assert not (my > 3 and (abs(mx) < 2.9 or abs(mx - 20) < 3.9))           # nichts in den Bohrungen


def test_schnitt_quer_zur_bohrung_behaelt_tiefe_und_durchmesser():
    """Sackloch entlang x: Der Schnitt quer dazu zeigt den Kreis, die Tiefe gilt weiter für das ganze Teil."""
    import zeichnung_schnitt
    gedreht = [tuple((8 - p[2], p[1], p[0]) for p in d) for d in lochplatte([(3, 5.0)])]
    z = zeichnung.aus_netz(gedreht)
    assert zeichnung_schnitt.vorschlag(z, "links") == pytest.approx(2.5)
    g = zeichnung_schnitt.schneiden(z, "links")
    kreis, = g.ansichten["links"].kreise
    assert (kreis.r, kreis.tiefe, kreis.loch) == (pytest.approx(3), pytest.approx(5), True)
    assert texte_auf_blatt(g)["links"] == ["Ø6, 5 tief"]
    hinten = zeichnung_schnitt.schneiden(z, "links", 7.0)                      # hinter dem Grund: nur Material
    assert not hinten.ansichten["links"].kreise
    assert flaeche(hinten.ansichten["links"].schnittflaechen) == pytest.approx(400, rel=0.01)


def test_schnitt_am_rand_und_ohne_netz():
    import zeichnung_schnitt
    z = zeichnung.aus_netz(quader(0, 0, 0, 30, 20, 10))
    assert zeichnung_schnitt.vorschlag(z, "vorn") == pytest.approx(10)          # ohne Bohrung: die Mitte
    for lage in (0.0, 20.0, -5.0, 99.0):
        g = zeichnung_schnitt.schneiden(z, "vorn", lage)
        assert flaeche(g.ansichten["vorn"].schnittflaechen) == pytest.approx(300, rel=0.01)
        assert zeichnung.anordnen(g).passt
    z.netz = None
    with pytest.raises(zeichnung.ZeichnungFehler):
        zeichnung_schnitt.schneiden(z, "vorn")


def test_dialog_mit_schnitt(tmp_path):
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtPdf import QPdfDocument
    from zeichnung_dialog import ZeichnungDialog
    dlg = ZeichnungDialog(None, stl(tmp_path / "teil.stl", lochplatte([(3, 5.0), (4, None)])), "teil", tmp_path)
    assert not dlg.schnitt_lage.isVisibleTo(dlg) and dlg.gezeichnet is dlg.z
    dlg.schnitt.setCurrentIndex(dlg.schnitt.findData("vorn"))
    assert dlg.schnitt_lage.isVisibleTo(dlg) and dlg.schnitt_name.text() == "bei y ="
    assert dlg.schnitt_lage.value() == pytest.approx(0) and dlg.gezeichnet.schnitt.key == "vorn"
    vorher = dlg.gezeichnet
    dlg.titel.setText("Lochplatte")
    dlg.aktualisieren()
    assert dlg.gezeichnet is vorher and vorher.titel == "Lochplatte"            # nicht noch einmal geschnitten
    dlg.schnitt_lage.setValue(6.0)
    assert dlg.gezeichnet is not vorher and dlg.gezeichnet.schnitt.lage == pytest.approx(6)
    pdf = dlg.speichern(tmp_path / "schnitt")
    dlg.schnitt.setCurrentIndex(0)
    assert dlg.gezeichnet is dlg.z and dlg.z.schnitt is None
    dlg.close()
    if not QFontDatabase.families():
        pytest.skip("Qt kennt hier keine Schriften – Text im PDF nicht prüfbar")
    doc = QPdfDocument()
    doc.load(str(pdf))
    text = doc.getAllText(0).text()
    assert "Schnitt A–A" in text and "Vorderansicht" not in text and "Seitenansicht von links" in text
