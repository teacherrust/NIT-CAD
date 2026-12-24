"""Druck-Check: Druckbett, Auflage, Einzelteile, Überhänge, Gewicht – an Körpern mit bekannten Maßen."""
import math

import pytest

import druckcheck as dc


def quader(x0, y0, z0, x1, y1, z1, innen=False):
    p = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    tris = []
    for a, b, c, d in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        tris += [(p[a], p[b], p[c]), (p[a], p[c], p[d])]
    return [(a, c, b) for a, b, c in tris] if innen else tris


def prisma(ecken, y0, y1):
    """Vieleck in der x-z-Ebene (gegen den Uhrzeigersinn, von vorn gesehen), in y gestreckt."""
    n, tris = len(ecken), []
    v = [(x, y0, z) for x, z in ecken]
    h = [(x, y1, z) for x, z in ecken]
    for i in range(1, n - 1):
        tris += [(v[0], v[i], v[i + 1]), (h[0], h[i + 1], h[i])]
    for i in range(n):
        j = (i + 1) % n
        tris += [(v[i], h[j], v[j]), (v[i], h[i], h[j])]
    return tris


def kugel(r, n=48):
    def p(i, j):
        a, b = math.pi * i / n, 2 * math.pi * (j % n) / n
        return (r * math.sin(a) * math.cos(b), r * math.sin(a) * math.sin(b), r * math.cos(a))
    tris = []
    for i in range(n):
        for j in range(n):
            a, b, c, d = p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)
            tris += [(a, b, c)] * (i < n - 1) + [(a, c, d)] * (i > 0)
    return tris


def pruefe(tris, **e):
    g = dc.untersuche(tris)
    return g, dc.bewerte(g, dc.Einstellung(**e))


def texte(r):
    return " ".join(h.text for h in r.warnungen)


def test_quader_ist_in_ordnung():
    g, r = pruefe(quader(0, 0, 0, 40, 30, 10))
    assert g.masse == (40, 30, 10)
    assert g.volumen == pytest.approx(12000) and g.oberflaeche == pytest.approx(3800)
    assert g.auflage == pytest.approx(1200) and g.beste_seite == "unten"
    assert len(g.teile) == 1 and not g.markiert
    assert [h.art for h in r.hinweise] == ["ok"] * 4


def test_lage_im_raum_ist_egal():
    """Weit weg vom Nullpunkt und unter z = 0 kommt dasselbe heraus; ein umgestülptes Netz auch."""
    for tris in (quader(1000, -500, -20, 1040, -470, -10), quader(0, 0, 0, 40, 30, 10, innen=True)):
        g, r = pruefe(tris)
        assert g.volumen == pytest.approx(12000) and g.auflage == pytest.approx(1200)
        assert not r.warnungen


def test_druckbett():
    lang = dc.untersuche(quader(0, 0, 0, 200, 20, 10))
    assert dc.passt(lang, (220, 100, 100)) == "ja"
    assert dc.passt(lang, (100, 220, 100)) == "gedreht"
    assert dc.passt(lang, (160, 160, 100)) == "gedreht"            # nur über Eck: 200·cos 45° + 20·sin 45° = 155,6
    assert dc.passt(lang, (150, 150, 150)) == "nein"
    assert dc.passt(lang, (150, 150, 210)) == "hingelegt"
    assert dc.passt(lang, (200, 20, 10)) == "ja"                   # passt genau
    r = dc.bewerte(lang, dc.Einstellung((100, 100, 100)))
    assert "auf 50 %" in texte(r)
    assert dc.verkleinern((300, 100, 10), (150, 300, 100)) == 100  # um 90° gedreht passt es ganz


def test_kugel_liegt_nicht_auf():
    g, r = pruefe(kugel(20))
    assert g.auflage < 10 and "Kante oder Spitze" in texte(r) and "Überhänge" in texte(r)
    assert g.volumen == pytest.approx(4 / 3 * math.pi * 8000, rel=0.01)


def test_besser_auf_die_grosse_seite():
    """Tisch auf vier dünnen Beinen: Die Platte liegt oben, umgedreht druckt er sich ohne Stützen."""
    platte = quader(0, 0, 20, 60, 60, 25)
    beine = [t for x in (0, 57) for y in (0, 57) for t in quader(x, y, 0, x + 3, y + 3, 20)]
    g, r = pruefe(platte + beine)
    assert g.beste_seite == "oben" and g.beste_flaeche == pytest.approx(3600)
    assert "größte flache Seite" in texte(r) and texte(r).count("größte flache Seite") == 1


def test_ueberhang_wird_gefunden_und_markiert():
    # Kragarm: Platte 40 × 20 in 20 mm Höhe auf einem Fuß 10 × 20
    g, r = pruefe(prisma_l())
    assert g.ueberhang == pytest.approx(30 * 20)
    assert "Überhänge: 6 cm²" in texte(r) or "Überhänge: 6,0 cm²" in texte(r)
    tris = prisma_l()
    assert g.markiert and all(min(p[2] for p in tris[i]) == 20 for i in g.markiert)


def prisma_l():
    """Umgedrehtes L aus einzelnen ebenen Flächen (nicht konvex, deshalb von Hand)."""
    a = quader(0, 0, 0, 10, 20, 20)
    b = quader(0, 0, 20, 40, 20, 25)
    ohne = [t for t in a if not all(p[2] == 20 for p in t)]                    # Oberseite des Fußes weg
    ohne += [t for t in b if not all(p[2] == 20 for p in t)]
    p = [(10, 0, 20), (40, 0, 20), (40, 20, 20), (10, 20, 20)]                 # freie Unterseite des Arms
    return ohne + [(p[0], p[2], p[1]), (p[0], p[3], p[2])]


@pytest.mark.parametrize("winkel, stuetzen", [(30, True), (45, False), (60, False)])
def test_schraege(winkel, stuetzen):
    """Schräge Unterseite: ab 45° gegen die Waagerechte geht es ohne Stützen."""
    b = 40
    h = b * math.tan(math.radians(winkel))
    g, _r = pruefe(prisma([(0, 0), (20, 0), (20 + b, h), (0, h)], 0, 30))
    assert bool(g.ueberhang) == stuetzen


@pytest.mark.parametrize("d, stuetzen", [(5, False), (8, False), (30, True)])
def test_waagerechte_bohrung(d, stuetzen):
    """Die Decke kleiner Bohrungen druckt sich frei, die einer großen nicht."""
    n = 48
    ring = [(25 + d / 2 * math.cos(2 * math.pi * i / n), 25 + d / 2 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    tris = []
    for i in range(n):                                   # Innenwand: Normalen zeigen in die Bohrung
        (x1, z1), (x2, z2) = ring[i], ring[(i + 1) % n]
        a, b, c, e = (x1, 0, z1), (x2, 0, z2), (x2, 40, z2), (x1, 40, z1)
        tris += [(a, b, c), (a, c, e)]
    g = dc.untersuche(quader(0, 0, 0, 50, 40, 50) + tris)
    assert bool(g.ueberhang) == stuetzen


def test_einzelteile():
    nebeneinander = quader(0, 0, 0, 10, 10, 10) + quader(20, 0, 0, 30, 10, 10)
    g, r = pruefe(nebeneinander)
    assert len(g.teile) == 2 and not g.schwebend and not r.warnungen
    assert any("2 einzelnen Teilen nebeneinander" in h.text for h in r.hinweise)

    gestapelt = quader(0, 0, 0, 20, 20, 10) + quader(5, 5, 10, 15, 15, 20) + quader(7, 7, 20, 13, 13, 25)
    g, r = pruefe(gestapelt)
    assert len(g.teile) == 3 and not g.schwebend                    # getragen vom Teil darunter
    assert any("berühren" in h.text for h in r.hinweise)

    schwebt = quader(0, 0, 0, 20, 20, 10) + quader(5, 5, 13, 15, 15, 20)
    g, r = pruefe(schwebt)
    assert g.schwebend == [pytest.approx(13)] and "Ein Teil schwebt 13,0 mm" in texte(r)


def test_hohlraum_ist_kein_einzelteil():
    g, _r = pruefe(quader(0, 0, 0, 40, 40, 40) + quader(10, 10, 10, 30, 30, 30, innen=True))
    assert len(g.teile) == 1 and g.volumen == pytest.approx(64000 - 8000)


def test_gewicht_und_filament():
    g = dc.untersuche(quader(0, 0, 0, 40, 40, 40))
    voll, faden = dc.verbrauch(g, dc.Einstellung(material="PLA", fuellung=100))
    assert voll == pytest.approx(64 * 1.24)
    assert faden == pytest.approx(64000 / (math.pi * 1.75 ** 2 / 4) / 1000)
    leicht, _ = dc.verbrauch(g, dc.Einstellung(material="PLA", fuellung=20))
    huelle = 9600 * dc.WAND_MM
    assert leicht == pytest.approx((huelle + 0.2 * (64000 - huelle)) / 1000 * 1.24)
    duenn = dc.untersuche(quader(0, 0, 0, 40, 40, 1))              # dünne Platte: nur Hülle, Füllung egal
    assert dc.verbrauch(duenn, dc.Einstellung(fuellung=0))[0] == pytest.approx(1.6 * 1.24)


def test_einstellung_aus_config():
    e = dc.Einstellung.aus_config({"druckbett": [150, 150, 140], "druck_material": "PETG", "druck_fuellung": 35})
    assert (e.bett, e.material, e.fuellung) == ((150, 150, 140), "PETG", 35)
    for kaputt in ({}, {"druckbett": [], "druck_material": "Holz", "druck_fuellung": "viel"},
                   {"druckbett": "groß"}, {"druckbett": [1, 2]}, {"druckbett": [0, 0, 0]}):
        assert dc.Einstellung.aus_config(kaputt) == dc.Einstellung()


def test_leeres_modell():
    import laser
    with pytest.raises(laser.LaserFehler):
        dc.untersuche([])
