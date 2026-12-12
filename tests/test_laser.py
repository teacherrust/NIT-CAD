"""Lasercutter-Export: Modell durchschneiden, Linienzüge verbinden, SVG und DXF schreiben."""
import struct
import xml.etree.ElementTree as ET

import pytest

import laser


def quader(x0, y0, z0, x1, y1, z1):
    """Geschlossener Quader aus 12 Dreiecken (nach außen gerichtet)."""
    p = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    flaechen = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    tris = []
    for a, b, c, d in flaechen:
        tris += [(p[a], p[b], p[c]), (p[a], p[c], p[d])]
    return tris


def rahmen():
    """Quadratischer Rahmen 40 × 40 × 3 mm mit Loch 20 × 20 mm (aus vier Leisten, ohne innere Wände)."""
    # Außen- und Innenwände, Deckel und Boden als Ring aus Vierecken
    aussen = [(0, 0), (40, 0), (40, 40), (0, 40)]
    innen = [(10, 10), (30, 10), (30, 30), (10, 30)]
    tris = []
    for i in range(4):
        a, b = aussen[i], aussen[(i + 1) % 4]
        c, d = innen[i], innen[(i + 1) % 4]
        # Wand außen, Wand innen
        tris += [((*a, 0), (*b, 0), (*b, 3)), ((*a, 0), (*b, 3), (*a, 3))]
        tris += [((*d, 0), (*c, 0), (*c, 3)), ((*d, 0), (*c, 3), (*d, 3))]
        # Deckel und Boden (Trapez zwischen außen und innen)
        tris += [((*a, 3), (*b, 3), (*d, 3)), ((*a, 3), (*d, 3), (*c, 3))]
        tris += [((*a, 0), (*d, 0), (*b, 0)), ((*a, 0), (*c, 0), (*d, 0))]
    return tris


def schreibe_binaer(pfad, tris):
    with open(pfad, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(tris)))
        for t in tris:
            f.write(struct.pack("<12fH", 0, 0, 0, *t[0], *t[1], *t[2], 0))


def schreibe_text(pfad, tris):
    zeilen = ["solid test"]
    for t in tris:
        zeilen += ["facet normal 0 0 0", " outer loop", *[f"  vertex {x} {y} {z}" for x, y, z in t],
                   " endloop", "endfacet"]
    pfad.write_text("\n".join(zeilen + ["endsolid test"]))


def test_quader_ein_rechteck():
    u = laser.schnitt(quader(0, 0, 0, 20, 10, 5), 2.5)
    assert len(u.konturen) == 1 and u.offen == 0 and u.loecher == 0
    k = u.konturen[0]
    assert len(k.punkte) == 4                          # Zwischenpunkte auf geraden Kanten sind weg
    assert u.groesse == pytest.approx((20, 10))
    assert abs(k.flaeche()) == pytest.approx(200)
    assert u.laenge() == pytest.approx(60)


def test_schnitt_genau_auf_einer_ecke_bleibt_geschlossen():
    u = laser.schnitt(quader(0, 0, 0, 20, 10, 5), 5.0 - 5.0)     # Boden: Ecken liegen genau auf der Ebene
    assert u.leer                                      # die Bodenfläche zählt als „darüber“
    tris = quader(0, 0, 0, 10, 10, 4) + quader(0, 0, 4, 10, 10, 8)
    u = laser.schnitt(tris, 4.0)                       # genau auf der Fuge zwischen zwei Quadern
    assert u.offen == 0 and len(u.konturen) == 1


def test_zwei_teile():
    u = laser.schnitt(quader(0, 0, 0, 10, 10, 3) + quader(20, 0, 0, 30, 10, 3), 1.5)
    assert len(u.konturen) == 2 and u.loecher == 0
    assert u.groesse == pytest.approx((30, 10))


def test_loch_kommt_zuerst():
    u = laser.schnitt(rahmen(), 1.5)
    assert len(u.konturen) == 2 and u.offen == 0
    assert u.loecher == 1
    assert u.konturen[0].loch and not u.konturen[1].loch   # erst innen schneiden, dann außen
    assert abs(u.konturen[0].flaeche()) == pytest.approx(400)
    assert abs(u.konturen[1].flaeche()) == pytest.approx(1600)


def test_blickrichtungen():
    tris = quader(0, 0, 0, 30, 20, 10)
    assert laser.schnitt(tris, 5, "oben").groesse == pytest.approx((30, 20))
    assert laser.schnitt(tris, 10, "vorn").groesse == pytest.approx((30, 10))
    assert laser.schnitt(tris, 15, "seite").groesse == pytest.approx((20, 10))
    assert laser.schnitt(tris, 50, "oben").leer        # über dem Modell


def test_offenes_modell():
    tris = [t for t in quader(0, 0, 0, 10, 10, 10) if not all(p[0] == 10 for p in t)]   # eine Seite fehlt
    u = laser.schnitt(tris, 5)
    assert u.offen == 1 and len(u.konturen[0].punkte) == 4


@pytest.mark.parametrize("schreiben", [schreibe_binaer, schreibe_text])
def test_stl_lesen(tmp_path, schreiben):
    pfad = tmp_path / "m.stl"
    schreiben(pfad, rahmen())
    tris = laser.lade_stl(pfad)
    assert len(tris) == len(rahmen())
    lo, hi = laser.grenzen(tris)
    assert lo == pytest.approx((0, 0, 0)) and hi == pytest.approx((40, 40, 3))
    assert laser.schnitt(tris, 1.5).loecher == 1


def test_kaputte_stl(tmp_path):
    pfad = tmp_path / "kaputt.stl"
    pfad.write_bytes(b"\x00\x01kein Modell")
    with pytest.raises(laser.LaserFehler):
        laser.lade_stl(pfad)
    with pytest.raises(laser.LaserFehler):
        laser.grenzen([])


def test_svg(tmp_path):
    u = laser.schnitt(rahmen(), 1.5)
    pfad = laser.speichere(tmp_path / "rahmen.svg", u, titel="Rahmen <1>")
    wurzel = ET.parse(pfad).getroot()                  # gültiges XML
    ns = {"s": "http://www.w3.org/2000/svg"}
    assert wurzel.get("width") == "42mm" and wurzel.get("height") == "42mm"
    assert wurzel.get("viewBox") == "0 0 42 42"
    wege = wurzel.findall(".//s:path", ns)
    assert [w.get("class") for w in wege] == ["loch", "aussen"]
    assert wege[1].get("d").startswith("M") and wege[1].get("d").endswith("Z")
    assert "Rahmen <1>" in wurzel.find("s:title", ns).text
    assert not list(tmp_path.glob("*.part"))


def test_svg_y_nach_unten():
    """SVG zählt y von oben: der höchste Punkt des Modells steht oben (y = Rand)."""
    u = laser.schnitt(quader(0, 0, 0, 10, 20, 2), 1)
    d = laser.svg(u)
    zahlen = [float(v) for teil in d.split('d="M')[1].split('"')[0].replace("Z", "").replace("L", "").split()
              for v in teil.split(",")]
    ys = zahlen[1::2]
    assert min(ys) == pytest.approx(laser.RAND_MM) and max(ys) == pytest.approx(20 + laser.RAND_MM)


def test_dxf(tmp_path):
    u = laser.schnitt(rahmen(), 1.5)
    pfad = laser.speichere(tmp_path / "rahmen.dxf", u)
    zeilen = pfad.read_text().splitlines()
    paare = list(zip(zeilen[::2], zeilen[1::2]))
    werte = [(c.strip(), w) for c, w in paare]
    assert werte[0] == ("0", "SECTION") and werte[-1] == ("0", "EOF")
    assert ("1", "AC1009") in werte
    assert werte.count(("0", "POLYLINE")) == 2 and werte.count(("0", "SEQEND")) == 2
    assert werte.count(("0", "VERTEX")) == 8
    xs = [float(w) for c, w in werte if c == "10"]
    assert min(xs) == 0 and max(xs) == 40
    assert pfad.read_bytes().count(b"\r\n") == len(zeilen)


def test_falsche_endung_und_leerer_schnitt(tmp_path):
    u = laser.schnitt(quader(0, 0, 0, 10, 10, 10), 5)
    with pytest.raises(laser.LaserFehler):
        laser.speichere(tmp_path / "x.pdf", u)
    with pytest.raises(laser.LaserFehler):
        laser.svg(laser.schnitt(quader(0, 0, 0, 10, 10, 10), 20))


# ---------------------------------------------------------------------- Schatten und Gravur

def stufe():
    """Zwei versetzte Quader übereinander: unten 10 × 10, oben 10 × 10 um 5 mm verschoben."""
    return quader(0, 0, 0, 10, 10, 2) + quader(5, 5, 2, 15, 15, 4)


def platte_mit_mulde():
    """Platte 40 × 40 × 2 mm, darauf ein Rahmen 3 mm hoch: oben eine Mulde 20 × 20 × 3 mm."""
    oben = [tuple((x, y, z + 2) for x, y, z in tri) for tri in rahmen()]
    return quader(0, 0, 0, 40, 40, 2) + oben


def test_schatten_ist_der_ganze_umriss():
    u = laser.schatten(stufe())
    assert u.art == "schatten" and len(u.konturen) == 1 and u.loecher == 0
    assert abs(u.konturen[0].flaeche()) == pytest.approx(175)          # 100 + 100 − 25 (Überlappung)
    assert u.groesse == pytest.approx((15, 15))
    assert abs(laser.schnitt(stufe(), 1).konturen[0].flaeche()) == pytest.approx(100)


def test_schatten_durchgangsloch_bleibt_vertiefung_nicht():
    u = laser.schatten(rahmen())
    assert len(u.konturen) == 2 and u.loecher == 1
    assert u.konturen[0].loch                                           # Loch zuerst
    u = laser.schatten(platte_mit_mulde())
    assert len(u.konturen) == 1 and abs(u.konturen[0].flaeche()) == pytest.approx(1600)


def test_schatten_blickrichtungen():
    tris = quader(0, 0, 0, 20, 10, 5)
    assert laser.schatten(tris, "vorn").groesse == pytest.approx((20, 5))
    assert laser.schatten(tris, "seite").groesse == pytest.approx((10, 5))


def test_gravur_mulde():
    tris = platte_mit_mulde()
    u = laser.schnitt(tris, 1.0)
    assert len(u.konturen) == 1                                         # nur die Platte
    u.gravur = laser.gravur(tris, 4.9, u)
    assert len(u.gravur) == 1 and abs(u.gravur[0].flaeche()) == pytest.approx(400)
    assert u.gravur_laenge() == pytest.approx(80)
    assert laser.gravur(quader(0, 0, 0, 10, 10, 3), 2.9, laser.schnitt(quader(0, 0, 0, 10, 10, 3), 1.5)) == []


def test_gravur_in_svg_und_dxf(tmp_path):
    tris = platte_mit_mulde()
    u = laser.schnitt(tris, 1.0)
    u.gravur = laser.gravur(tris, 4.9, u)
    root = ET.parse(laser.speichere(tmp_path / "m.svg", u)).getroot()
    ns = {"s": "http://www.w3.org/2000/svg"}
    gruppen = root.findall("s:g", ns)
    assert [g.get("id") for g in gruppen] == ["gravieren", "schneiden"]          # erst gravieren
    assert gruppen[0].get("stroke") == laser.FARBE_GRAVUR and gruppen[1].get("stroke") == laser.FARBE
    for g, farbe in zip(gruppen, (laser.FARBE_GRAVUR, laser.FARBE)):             # Farbe auch an jedem Pfad
        assert {(w.get("stroke"), w.get("fill")) for w in g.findall("s:path", ns)} == {(farbe, "none")}
    text = laser.speichere(tmp_path / "m.dxf", u).read_text()
    zeilen = [z.strip() for z in text.splitlines()]
    assert "GRAVIEREN" in zeilen and "SCHNEIDEN" in zeilen
    ebenen = [zeilen[i + 1] for i, z in enumerate(zeilen) if z == "8"]
    assert ebenen.index("GRAVIEREN") < ebenen.index("SCHNEIDEN")
    i = zeilen.index("GRAVIEREN")                        # Ebenentabelle: GRAVIEREN blau (Farbe 5)
    assert zeilen[i + 1:i + 5] == ["70", "0", "62", "5"]


def test_gravur_vorschlag():
    tris = platte_mit_mulde()                                           # Mulde: knapp unter dem Rand
    assert laser.gravur_vorschlag(tris, laser.schnitt(tris, 1.0), 1.0) == pytest.approx(4.9)
    erhaben = quader(0, 0, 0, 40, 40, 2) + quader(10, 10, 2, 20, 20, 3)  # erhabener Block: knapp unter seiner Oberseite
    assert laser.gravur_vorschlag(erhaben, laser.schnitt(erhaben, 1.0), 1.0) == pytest.approx(2.9)
    eben = quader(0, 0, 0, 10, 10, 3)                                   # nichts zu gravieren
    assert laser.gravur_vorschlag(eben, laser.schnitt(eben, 1.5), 1.5) is None
