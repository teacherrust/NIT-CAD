"""Spracherkennung und Herauslösen von Code aus Chat-Antworten."""
import pytest

from codeutil import detect_mode, extract_code, looks_like_cad
from conftest import beispiel


@pytest.mark.parametrize("datei, reiter", [
    ("chip_pythonscad.py", "python"),
    ("chip_freecad.py", "freecad"),
    ("balken_freecad.py", "freecad"),
    ("chip_onshape.fs", "onshape"),
    ("chip_solidcraft.json", "solidcraft"),
])
def test_beispiele_landen_im_richtigen_reiter(datei, reiter):
    assert detect_mode(beispiel(datei)) == reiter


@pytest.mark.parametrize("code, reiter", [
    ("cube([10, 20, 5]);\n", "scad"),
    ("module fuss(h) {\n  cylinder(d=5, h=h);\n}\nfuss(3);\n", "scad"),
    ("difference() {\n  cube(10);\n  sphere(4);\n}\n", "scad"),
    ("w = cube([10, 20, 5])\nshow(w)\n", "python"),                    # PythonSCAD ohne import
    ("w = cube([10, 20, 5]);\nshow(w);\nfrom openscad import *", "python"),
    ("breite = 5\n", "python"),
])
def test_openscad_wird_von_pythonscad_unterschieden(code, reiter):
    assert detect_mode(code) == reiter


def test_codeblock_aus_chat_antwort():
    antwort = ("Gern! Hier ist dein Würfel:\n\n```python\nbreite = 20  # [5:1:50] Breite\n"
               "show(cube([breite, breite, breite]))\n```\n\nDer Code erzeugt einen Würfel.")
    code = extract_code(antwort)
    assert code is not None
    assert code.startswith("breite = 20 ")
    assert "Gern!" not in code


def test_laengster_cad_block_gewinnt():
    antwort = ("```openscad\ncube(1);\n```\nUnd ausführlicher:\n"
               "```openscad\nh = 5;\ndifference() { cube(10); cylinder(h=h, r=2); }\n```")
    assert "difference" in extract_code(antwort)


def test_fliesstext_ist_kein_code():
    text = ("Ein Würfel entsteht in PythonSCAD mit dem Befehl cube(). Man kann ihn mit translate() verschieben "
            "und mit rotate() drehen, das ist ganz einfach und klappt immer.")
    assert extract_code(text) is None
    assert not looks_like_cad(text)


def test_block_ohne_cad_wird_ignoriert():
    assert extract_code("```\npip install requests\n```") is None
