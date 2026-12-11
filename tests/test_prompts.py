"""Textbausteine für den KI-Chat."""
import prompts
from codeutil import extract_code


def test_erklaer_mir_das():
    text = prompts.explain_report("cube([10, 20, 5]);", "scad", 7, 7)
    assert "Zeile 7" in text and "OpenSCAD" in text
    assert "```openscad\ncube([10, 20, 5]);\n```" in text
    assert "keinen neuen Code" in text


def test_mehrere_zeilen_mit_schwerpunkt():
    text = prompts.explain_report("a = 1\nb = 2\n", "python", 3, 4, focus="b")
    assert "Zeilen 3 bis 4" in text and "besonders dieser Teil: b" in text


def test_start_anweisungen_fuer_alle_reiter():
    assert set(prompts.START) == {"scad", "python", "freecad", "onshape", "solidcraft"}
    # Das Beispiel in der Onshape-Anweisung muss als Code erkannt werden
    assert extract_code(prompts.START["onshape"])
