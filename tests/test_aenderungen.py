"""Was hat die KI geändert? Vergleich zweier Fassungen."""
from aenderungen import gegenueber, vergleiche

ALT = """from openscad import *

breite = 40      # [10:100]
hoehe = 20
loch = 4.5

platte = cube([breite, 20, hoehe])
bohrer = cylinder(d=loch, h=30)
show(platte - bohrer)
"""


def test_gleicher_code_zeigt_nichts():
    assert vergleiche(ALT, ALT) is None
    assert vergleiche(ALT, ALT.replace("\n", "\r\n") + "\n\n") is None      # Zeilenenden und Leerzeilen am Ende
    assert vergleiche(ALT, ALT.replace("hoehe = 20", "hoehe = 20   ")) is None
    assert vergleiche("", ALT) is None and vergleiche("  \n", ALT) is None


def test_geaenderte_zahl():
    v = vergleiche(ALT, ALT.replace("loch = 4.5", "loch = 6.5"))
    assert (v.geaendert, v.neu, v.weg) == (1, 0, 0)
    z = v.zeilen[0]
    assert z.nr == 4 and z.alt == "loch = 4.5"
    assert ["loch = 6.5"[a:b] for a, b in z.teile] == ["6.5"]


def test_neue_und_geloeschte_zeilen():
    neu = ALT.replace("hoehe = 20\n", "").replace("show(", "ecke = sphere(3)\nshow(").replace("hoehe]", "20]")
    v = vergleiche(ALT, neu)
    zeilen = neu.split("\n")
    assert [zeilen[z.nr] for z in v.zeilen if z.alt is None] == ["ecke = sphere(3)"]
    assert [zeilen[z.nr] for z in v.zeilen if z.alt] == ["platte = cube([breite, 20, 20])"]
    assert v.geloescht == [(3, ["hoehe = 20"])]


def test_ersetzter_block_findet_die_passende_zeile():
    neu = ALT.replace("bohrer = cylinder(d=loch, h=30)", "# Senkung\nkopf = cylinder(d1=loch, d2=9, h=4)\n"
                                                        "bohrer = cylinder(d=loch, h=50)")
    v = vergleiche(ALT, neu)
    alt = {neu.split("\n")[z.nr]: z.alt for z in v.zeilen}
    assert alt["bohrer = cylinder(d=loch, h=50)"] == "bohrer = cylinder(d=loch, h=30)" or \
        alt["kopf = cylinder(d1=loch, d2=9, h=4)"] == "bohrer = cylinder(d=loch, h=30)"
    assert v.neu == 2 and v.geaendert == 1 and v.weg == 0


def test_neues_bauteil_wird_nicht_markiert():
    assert vergleiche(ALT, "from openscad import *\n\nr = 5\nkugel = sphere(r)\nshow(kugel)\n") is None


def test_viel_ergaenzt_wird_markiert():
    """Der alte Code steht noch ganz da: Auch viele neue Zeilen sind eine Erweiterung, kein neues Bauteil."""
    v = vergleiche(ALT, ALT + "\n".join(f"teil{i} = cube({i})" for i in range(40)))
    assert v.neu == 40 and v.geaendert == 0


def test_nur_leerzeilen():
    assert vergleiche(ALT, ALT.replace("loch = 4.5\n", "loch = 4.5\n\n")) is None


def test_gegenueber():
    zeilen = gegenueber(ALT, ALT.replace("show(platte - bohrer)", "show(platte)"), rand=2)
    assert zeilen[0] == ("…", 6, "")
    assert [z[0] for z in zeilen] == ["…", " ", " ", "-", "+"]
    assert zeilen[-2:] == [("-", 9, "show(platte - bohrer)"), ("+", 9, "show(platte)")]
