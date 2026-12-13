"""Aufgabensammlung: Musterlösungen, Links in beiden Anleitungen und Register der Beispiele passen zusammen."""
import re

import pytest

from codeutil import detect_mode
from conftest import APP, BEISPIELE, ROOT, beispiel
from fenster_basis import BEISPIELE as REGISTER
from params import parse_params
from sicherheit import scan_python

AUFGABEN = sorted(p.name for p in BEISPIELE.glob("aufgabe*"))
HTML = (APP / "anleitung" / "aufgaben.html").read_text(encoding="utf-8")
MARKDOWN = (ROOT / "docs" / "anleitung" / "aufgaben.md").read_text(encoding="utf-8")


def test_neun_aufgaben_in_drei_stufen():
    assert len(AUFGABEN) == 9
    for stufe in ("Stufe 1", "Stufe 2", "Stufe 3"):
        assert stufe in HTML and stufe in MARKDOWN


def test_register_und_dateien():
    for key, (reiter, datei) in REGISTER.items():
        assert (BEISPIELE / datei).is_file(), key
        assert detect_mode(beispiel(datei)) == reiter, datei
    assert set(AUFGABEN) <= {datei for _r, datei in REGISTER.values()}       # jede Lösung ist ladbar


def test_links_in_der_anleitung():
    """Jeder Knopf nitcad:beispiel/… in der Anleitung lädt ein Beispiel, das es gibt."""
    for seite in (APP / "anleitung").glob("*.html"):
        for key in re.findall(r"nitcad:beispiel/([\w-]+)", seite.read_text(encoding="utf-8")):
            assert key in REGISTER, f"{seite.name}: {key}"
    geladen = set(re.findall(r"nitcad:beispiel/([\w-]+)", HTML))
    assert {k for k, (_r, d) in REGISTER.items() if d.startswith("aufgabe")} == geladen


def test_markdown_verlinkt_alle_loesungen():
    for datei in AUFGABEN:
        assert f"../../app/beispiele/{datei}" in MARKDOWN, datei


@pytest.mark.parametrize("datei", AUFGABEN)
def test_loesungen_haben_regler_und_sind_unauffaellig(datei):
    code = beispiel(datei)
    assert len(parse_params(code, detect_mode(code))) >= 4
    if datei.endswith(".py"):
        assert scan_python(code) == []
