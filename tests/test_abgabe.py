"""Abgabe-Paket: Dateiname und Inhalt der ZIP-Datei."""
import zipfile

import abgabe
from abgabe import Abgabe, Fassung


def _abgabe(**k):
    werte = dict(name="Jörg Müller-Lüdenscheidt", klasse="9b", aufgabe="Handyhalter", reiter="OpenSCAD",
                 lang="scad", code="cube(10); // <b>fett</b>", zeit=1765400000, masse=[10, 10, 10], volumen=1000)
    werte.update(k)
    return Abgabe(**werte)


def test_dateiname_ohne_sonderzeichen():
    name = abgabe.dateiname(_abgabe())
    assert name.startswith("Abgabe_Joerg_Mueller-Luedenscheidt_9b_OpenSCAD_")
    assert name.endswith(".zip")
    assert abgabe.sicherer_name("  ") == "ohne_Name"
    assert abgabe.sicherer_name("../../C:\\Windows") == "C_Windows"


def test_inhalt(tmp_path):
    stl = tmp_path / "m.stl"
    stl.write_bytes(b"solid x\nendsolid x\n")
    fassungen = [Fassung(1, 1765400000, "Chat", "cube(5);", b"\x89PNG-1"),
                 Fassung(2, 1765400100, "Parameter", "cube(10);", None, [10, 10, 10])]
    ziel = tmp_path / "abgabe.zip"
    dateien = abgabe.erstelle(ziel, _abgabe(hinweise=["Code nach der Berechnung geändert"]), stl=stl,
                              bild=b"\x89PNG-ansicht", fassungen=fassungen)
    with zipfile.ZipFile(ziel) as z:
        namen = set(z.namelist())
        assert {"uebersicht.html", "info.txt", "code.scad", "modell.stl", "ansicht.png",
                "verlauf/v0001.scad", "verlauf/v0001.png", "verlauf/v0002.scad"} <= namen
        assert "verlauf/v0002.png" not in namen and "modell.step" not in namen
        seite = z.read("uebersicht.html").decode()
        info = z.read("info.txt").decode()
    assert "Jörg Müller-Lüdenscheidt" in seite
    assert "&lt;b&gt;fett&lt;/b&gt;" in seite and "<b>fett</b>" not in seite      # Code wird nie als HTML gelesen
    assert "data:image/png;base64," in seite
    assert "Code nach der Berechnung geändert" in seite and "Code nach der Berechnung geändert" in info
    assert "Klasse:    9b" in info and "1,00 cm³" in info
    assert "modell.stl" in dateien
    assert not (tmp_path / "abgabe.zip.part").exists()


def test_nur_code(tmp_path):
    ziel = tmp_path / "unter" / "ordner" / "a.zip"
    abgabe.erstelle(ziel, _abgabe(lang="freecad", reiter="FreeCAD", masse=[], volumen=0))
    with zipfile.ZipFile(ziel) as z:
        assert sorted(z.namelist()) == ["code.py", "info.txt", "uebersicht.html"]
