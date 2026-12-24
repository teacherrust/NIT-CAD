"""Problem melden: Der Bericht hilft beim Suchen und verrät nichts Persönliches."""
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

import problem
from version import VERSION


@pytest.fixture(autouse=True)
def fremder_rechner(monkeypatch):
    monkeypatch.setattr(problem, "_kennungen", lambda: ["lena.meier", "PC-204"])
    monkeypatch.setattr(problem.Path, "home", classmethod(lambda cls: Path(r"C:\Users\lena.meier")))
    monkeypatch.setattr(problem, "abstuerze", [])


@pytest.mark.parametrize("text, erwartet", [
    (r'File "C:\Users\lena.meier\Documents\NIT-CAD\modell.py", line 3', r'File "~\Documents\NIT-CAD\modell.py", line 3'),
    ('{"pfad": "C:\\\\Users\\\\lena.meier\\\\x.json"}', '{"pfad": "~\\\\x.json"}'),
    ("c:/users/LENA.MEIER/AppData/Local/x", "~/AppData/Local/x"),
    (r"D:\Benutzer\Max Muster\teil.stl fehlt", r"~\teil.stl fehlt"),
    ("/home/max/teil.py", "~/teil.py"), ("/Users/max/teil.py", "~/teil.py"),
    (r"Datei \\schule\homes\9b\lena\teil.py gesperrt", "Datei <Netzlaufwerk> gesperrt"),
    (r"Datei \\schule\homes\Max Muster\teil.py gesperrt", "Datei <Netzlaufwerk> gesperrt"),
    ("Rechner PC-204, Konto Lena.Meier", "Rechner <Name>, Konto <Name>"),
    ("Mail an max@schule.example schicken", "Mail an <E-Mail> schicken"),
    ("doc 0123456789abcdef01234567 fehlt", "doc <id> fehlt"),
    (r"C:\Program Files\FreeCAD 26.3\bin\freecadcmd.exe", r"C:\Program Files\FreeCAD 26.3\bin\freecadcmd.exe"),
    ("Zeile 3: loch = 4.5 // 2", "Zeile 3: loch = 4.5 // 2"),
])
def test_anonym(text, erwartet):
    assert problem.anonym(text) == erwartet


def test_ordner_und_schluessel():
    text = r"E:\Schule\9b\Lena\modell.stl mit abcDEF123 gesendet"
    assert problem.anonym(text, {r"E:\Schule\9b\Lena": "<Arbeitsordner>"}, ("abcDEF123",)) \
        == r"<Arbeitsordner>\modell.stl mit <…> gesendet"


def test_bericht():
    log = "\n".join(f"Zeile {i} aus C:\\Users\\lena.meier\\x" for i in range(100))
    b = problem.bericht("Der Knopf geht nicht.", problem.technik(
        [("Reiter", "FreeCAD"), ("leer", "")], "Zeile 3: Fehler", log, "x = 1", "python"))
    assert "Der Knopf geht nicht." in b and f"NIT-CAD: {VERSION}" in b and "- Reiter: FreeCAD" in b
    assert "leer" not in b and "lena" not in b.lower()
    assert "Zeile 99" in b and "Zeile 59 " not in b and "60 Zeilen davor weggelassen" in b
    assert "```python\nx = 1\n```" in b


def test_codeblock_im_log_bricht_nicht_aus():
    b = problem.technik([], log="davor\n```\ndanach")
    assert "````text\ndavor\n```\ndanach\n````" in b


def test_absturz_kommt_in_den_bericht(monkeypatch):
    import sys
    gesehen = []
    monkeypatch.setattr(sys, "excepthook", lambda *a: gesehen.append(a))
    problem.fehler_merken()
    try:
        raise ValueError("kaputt")
    except ValueError:
        sys.excepthook(*sys.exc_info())
    assert len(gesehen) == 1                                  # wird weiter angezeigt
    assert "ValueError: kaputt" in problem.technik([])


def test_issue_adresse():
    url, ganz = problem.issue_url("Knopf & Regler", "Erste Zeile\nzweite: ä")
    q = parse_qs(urlparse(url).query)
    assert ganz and q == {"title": ["Knopf & Regler"], "body": ["Erste Zeile\nzweite: ä"]}
    url, ganz = problem.issue_url("x", "ä" * 5000)
    assert not ganz and len(url) < problem.MAX_URL and "Zwischenablage" in parse_qs(urlparse(url).query)["body"][0]


def test_titel():
    assert problem.titel("\n Der Knopf geht nicht. \nMehr") == "Der Knopf geht nicht."
    assert problem.titel("", "Zeile 3: Fehler") == "Zeile 3: Fehler"
    assert len(problem.titel("x" * 200)) == 80 and problem.titel("") == "Problem mit NIT-CAD"
