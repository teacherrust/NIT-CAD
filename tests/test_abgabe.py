"""Abgabe-Paket: Dateiname und Inhalt der ZIP-Datei."""
import zipfile

import abgabe
from abgabe import Abgabe, Fassung


def _abgabe(**k):
    werte = dict(name="Jörg Müller-Lüdenscheidt", klasse="9b", aufgabe="Handyhalter", reiter="PythonSCAD",
                 lang="python", code="show(cube(10))  # <b>fett</b>", zeit=1765400000, masse=[10, 10, 10], volumen=1000)
    werte.update(k)
    return Abgabe(**werte)


def test_dateiname_ohne_sonderzeichen():
    name = abgabe.dateiname(_abgabe())
    assert name.startswith("Abgabe_Joerg_Mueller-Luedenscheidt_9b_PythonSCAD_")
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
        assert {"uebersicht.html", "info.txt", "code.py", "modell.stl", "ansicht.png",
                "verlauf/v0001.py", "verlauf/v0001.png", "verlauf/v0002.py"} <= namen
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


def test_aenderungen():
    hinzu, weg, zeilen = abgabe.aenderungen("a = 1;\ncube(a);\n", "a = 2;\ncube(a);\nsphere(3);\n")
    assert (hinzu, weg) == (2, 1)
    assert zeilen == ["− a = 1;", "+ a = 2;", "+ sphere(3);"]
    assert abgabe.aenderungen("x", "x") == (0, 0, [])


def _png(farbe: str) -> bytes:
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QColor, QImage
    img = QImage(160, 120, QImage.Format.Format_RGB32)
    img.fill(QColor(farbe))
    puffer = QBuffer()
    puffer.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(puffer, "PNG")
    return bytes(puffer.data())


def test_lernprotokoll_pdf(tmp_path, qt_app):
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtPdf import QPdfDocument
    fassungen = [Fassung(1, 1765400000, "Chat", "cube(5);", _png("#2563eb"), [5, 5, 5]),
                 Fassung(2, 1765400600, "Editor", "cube(10);\nsphere(2);", _png("#16a34a"), [10, 10, 10]),
                 Fassung(3, 1765401200, "Parameter", "cube(12);\nsphere(2);", b"kein Bild")]
    ziel = tmp_path / "abgabe.zip"
    dateien = abgabe.erstelle(ziel, _abgabe(kommentar="Erst zu klein, dann größer.",
                                            hinweise=["Code nach der Berechnung geändert"]),
                              bild=_png("#f59e0b"), fassungen=fassungen, protokoll=True, zeichnung_pdf=b"%PDF-1.4 x")
    assert "lernprotokoll.pdf" in dateien and "zeichnung.pdf" in dateien
    with zipfile.ZipFile(ziel) as z:
        pdf = z.read("lernprotokoll.pdf")
        assert z.read("zeichnung.pdf") == b"%PDF-1.4 x"
        assert "lernprotokoll.pdf" in z.read("info.txt").decode()
    assert pdf[:5] == b"%PDF-"
    (tmp_path / "p.pdf").write_bytes(pdf)
    doc = QPdfDocument()
    doc.load(str(tmp_path / "p.pdf"))
    assert doc.pageCount() >= 1
    groesse = doc.pagePointSize(0)
    assert (round(groesse.width()), round(groesse.height())) == (595, 842)          # A4 hoch
    if QFontDatabase.families():
        text = "".join(doc.getAllText(i).text() for i in range(doc.pageCount()))
        for teil in ("Lernprotokoll", "Jörg Müller-Lüdenscheidt", "Erst zu klein, dann größer.", "erste Fassung",
                     "+2 / −1 Zeilen", "+ sphere(2);", "+1 / −1 Zeilen",
                     "Code nach der Berechnung geändert", "<b>fett</b>"):
            assert teil in text, teil
