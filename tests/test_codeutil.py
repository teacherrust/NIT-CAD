"""Spracherkennung und Herauslösen von Code aus Chat-Antworten."""
import pytest

from codeutil import detect_mode, extract_code, looks_like_cad
from conftest import beispiel


@pytest.mark.parametrize("datei, reiter", [
    ("chip_openscad.scad", "scad"),
    ("chip_pythonscad.py", "python"),
    ("chip_freecad.py", "freecad"),
    ("balken_freecad.py", "freecad"),
    ("chip_onshape.fs", "onshape"),
    ("chip_solidcraft.json", "solidcraft"),
])
def test_beispiele_landen_im_richtigen_reiter(datei, reiter):
    assert detect_mode(beispiel(datei)) == reiter


def test_codeblock_aus_chat_antwort():
    antwort = ("Gern! Hier ist dein Würfel:\n\n```openscad\nbreite = 20; // [5:1:50] Breite\n"
               "cube([breite, breite, breite]);\n```\n\nDer Code erzeugt einen Würfel.")
    code = extract_code(antwort)
    assert code is not None
    assert code.startswith("breite = 20;")
    assert "Gern!" not in code


def test_laengster_cad_block_gewinnt():
    antwort = ("```openscad\ncube(1);\n```\nUnd ausführlicher:\n"
               "```openscad\nh = 5;\ndifference() { cube(10); cylinder(h=h, r=2); }\n```")
    assert "difference" in extract_code(antwort)


def test_fliesstext_ist_kein_code():
    text = ("Ein Würfel entsteht in OpenSCAD mit dem Befehl cube(). Man kann ihn mit translate() verschieben "
            "und mit rotate() drehen, das ist ganz einfach und klappt immer.")
    assert extract_code(text) is None
    assert not looks_like_cad(text)


def test_block_ohne_cad_wird_ignoriert():
    assert extract_code("```\npip install requests\n```") is None
