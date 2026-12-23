"""Schieberegler aus Kommentaren im Code."""
import pytest

from conftest import beispiel
from params import fmt_value, parse_params


@pytest.mark.parametrize("datei, sprache", [
    ("chip_pythonscad.py", "python"),
    ("chip_freecad.py", "freecad"),
    ("chip_onshape.fs", "onshape"),
    ("chip_solidcraft.json", "solidcraft"),
])
def test_beispiele_haben_regler(datei, sprache):
    params = parse_params(beispiel(datei), sprache)
    namen = {p.name for p in params}
    assert "durchmesser" in namen
    durchmesser = next(p for p in params if p.name == "durchmesser")
    assert durchmesser.lo == 20 and durchmesser.hi == 30
    assert durchmesser.value == pytest.approx(23.25)


@pytest.mark.parametrize("code, sprache", [("breite = 40  # [10:1:200] Breite in mm\n", "python"),
                                           ("const breite = 40; // [10:1:200] Breite in mm\n", "onshape")])
def test_bereich_und_beschreibung(code, sprache):
    p, = parse_params(code, sprache)
    assert (p.name, p.kind, p.value) == ("breite", "num", 40)
    assert (p.lo, p.step, p.hi) == (10, 1, 200)
    assert "Breite" in p.desc


def test_hidden_wird_nicht_zum_regler():
    assert [p.name for p in parse_params("a = 1  # [0:10]\n# [Hidden]\nfn = 64\nb = 2\n", "python")] == ["a"]
    code = "const a = 1; // [0:10]\n/* [Hidden] */\nconst b = 2;\n"
    assert [p.name for p in parse_params(code, "onshape")] == ["a"]


def test_werte_in_der_richtigen_schreibweise():
    p, = parse_params("const an = true;\n", "onshape")
    assert fmt_value(p, False, "onshape") == "false"
    q, = parse_params("an = True\n", "python")
    assert fmt_value(q, False, "python") == "False"
