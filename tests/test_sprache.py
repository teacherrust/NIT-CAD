"""Englische Oberfläche: kein deutscher Text ohne Übersetzung, richtige Sprache, Zahlen und Daten."""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys

import pytest

import sprache
from config import CHAT_PRESETS
from conftest import APP, ROOT

CHAT_TIPPS = [tip for _name, _url, tip in CHAT_PRESETS]       # (deutsch, englisch); config.py darf t() nicht nutzen

# Diese Dateien enthalten absichtlich nur eine Sprache
EINSPRACHIG = {
    "prompts.py": "deutsche Start-Anweisungen; englisch in prompts_en.py",
    "prompts_en.py": "englische Start-Anweisungen",
    "selbsttest.py": "Meldungen für Entwickler",
}
# Deutsche Zeichenketten, die niemand als Text in der Oberfläche sieht
INTERN = {
    "Datei", "Verlauf", "Verlauf v", "Einfügen",       # Herkunft des Codes; übersetzt sprache.herkunft()
    "ä", "ö", "ü", "Ä", "Ö", "Ü", "ß",                 # für Dateinamen umschreiben
}
UEBERSETZER = ("t", "txt")
# Umlaute, „deutsche“ Anführungszeichen oder häufige deutsche Wörter
DEUTSCH = re.compile(r"[äöüßÄÖÜ„]|\b(und|oder|nicht|ist|sind|wird|werden|der|die|das|ein|eine|einen|kein|keine|"
                     r"mit|für|von|zum|zur|bitte|Datei|Dateien|Ordner|Zeile|Fehler|Knoten|Abgabe|Lernprotokoll|"
                     r"Speichern|Öffnen|Berechnen|Verlauf|Einstellungen|Meldungen|Anleitung|Hilfe|Schritt)\b")


def _dokumentation(baum: ast.AST) -> set[int]:
    ids = set()
    for n in ast.walk(baum):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef)) and n.body:
            erster = n.body[0]
            if isinstance(erster, ast.Expr) and isinstance(erster.value, ast.Constant):
                ids.add(id(erster.value))
    return ids


def _texte(datei):
    """(Zeile, Text) aller Zeichenketten, die nicht in t(deutsch, englisch) stehen."""
    baum = ast.parse(datei.read_text(encoding="utf-8"))
    doku = _dokumentation(baum)

    def geh(n):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in UEBERSETZER:
            return
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doku:
            yield n.lineno, n.value
        for k in ast.iter_child_nodes(n):
            yield from geh(k)
    return list(geh(baum))


@pytest.mark.parametrize("datei", sorted(APP.glob("*.py")), ids=lambda d: d.name)
def test_kein_deutscher_text_ohne_uebersetzung(datei):
    if datei.name in EINSPRACHIG:
        pytest.skip(EINSPRACHIG[datei.name])
    paare = {x for zeile in CHAT_TIPPS for x in zeile}
    fehlt = [f"{datei.name}:{zeile}: {text[:90]!r}" for zeile, text in _texte(datei)
             if DEUTSCH.search(text) and text not in INTERN | paare and "(() => {" not in text]
    assert not fehlt, "\n".join(fehlt)


@pytest.mark.parametrize("datei", sorted(APP.glob("*.py")), ids=lambda d: d.name)
def test_platzhalter_werden_ersetzt(datei):
    """„{name}“ ohne f davor stünde wörtlich im Fenster."""
    for n in ast.walk(ast.parse(datei.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in UEBERSETZER:
            for text in (x.value for a in n.args for x in ast.walk(a) if isinstance(x, ast.Constant)):
                assert not re.search(r"\{[A-Za-z_][\w.\[\]()]*\}", str(text)), f"{datei.name}:{n.lineno}: {text}"


# ------------------------------------------------------------------ JavaScript und 3D-Ansicht

def _js_texte(quelle: str) -> list[str]:
    """Zeichenketten in JavaScript ohne Kommentare und ohne txt(deutsch, englisch)."""
    quelle = re.sub(r"(?<![:'\"\\])//.*", "", quelle)
    text = r"""(?:'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`)"""
    quelle = re.sub(rf"txt\(\s*{text}\s*,\s*{text}\s*\)", "0", quelle)
    return re.findall(text, quelle)


@pytest.mark.parametrize("name", ["viewer.js", "Knopf im Chat", "Schutz im Chat"])
def test_javascript_ist_uebersetzt(name):
    import chat_panel
    quelle = {"viewer.js": (APP / "viewer" / "viewer.js").read_text(encoding="utf-8"),
              "Knopf im Chat": chat_panel.BUTTON_JS, "Schutz im Chat": chat_panel.GUARD_JS}[name]
    absturz = "Es ist leider ein Fehler aufgetreten"           # Meldung von AIS.chat, an der er erkannt wird
    assert "txt(" in quelle
    assert not [x for x in _js_texte(quelle) if DEUTSCH.search(x) and absturz not in x]


def test_3d_ansicht_ist_uebersetzt():
    seite = (APP / "viewer" / "index.html").read_text(encoding="utf-8")
    knoepfe = re.findall(r"<button.*?</button>", seite, re.S)
    assert len(knoepfe) >= 8
    for k in knoepfe:
        assert "data-en-title=" in k and ("data-en=" in k or ">Iso<" in k), k


# ------------------------------------------------------------------ Welche Sprache gilt

def test_einstellung(monkeypatch):
    monkeypatch.delenv("NITCAD_LANG", raising=False)
    monkeypatch.setattr(sprache, "system_sprache", lambda: "en")
    assert [sprache.bestimme(x) for x in ("de", "en", "auto", "fr", "")] == ["de", "en", "en", "en", "en"]
    monkeypatch.setenv("NITCAD_LANG", "de")                     # geht vor
    assert sprache.bestimme("en") == "de"


def _englisch(code: str, tmp_path, **einstellungen) -> str:
    """Python-Code in einem eigenen Prozess mit englischer Einstellung ausführen (die Sprache steht beim Start fest)."""
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"language": "en", **einstellungen}), encoding="utf-8")
    env = {**os.environ, "NITCAD_CONFIG": str(cfg), "PYTHONPATH": str(APP), "PYTHONUTF8": "1",
           "QT_QPA_PLATFORM": "offscreen"}
    env.pop("NITCAD_LANG", None)
    r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, encoding="utf-8",
                       timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def test_englisch_aus_config_json(tmp_path):
    aus = _englisch("""
import sprache, abgabe, modes, prompts, fem, laser, zeichnung
from renderer import RenderResult
print(sprache.kuerzel(), sprache.t("ja", "yes"), sprache.dezimal("2.5"), sprache.tausender(12345))
print(sprache.herkunft("Verlauf v3"), sprache.herkunft("Chat"), sprache.herkunft("Beispiel"))
print(prompts.START["python"][:26])
print(modes.BY_KEY["onshape"].missing_hint)
print(fem.WERKSTOFFE[0].name, fem.WERKSTOFFE[0].sicher, zeichnung.zahl(2.5), zeichnung.NAMEN["vorn"])
print(RenderResult(True, "python", seconds=1).summary())
print(abgabe.UEBERSICHT, abgabe.PROTOKOLL)
""", tmp_path)
    assert aus.splitlines() == [
        "en yes 2.5 12,345", "History v3 Chat Example", "You are my CAD assistant. ",
        "enter the Onshape API key under ⚙ Options", "PLA (3D print) 2.0 2.5 Front view", "Built in 1.0 s",
        "overview.html learning_log.pdf"]


def test_deutsch_bleibt():
    assert sprache.kuerzel() == "de"                            # conftest.py stellt für die Tests Deutsch ein
    assert (sprache.dezimal("2.5"), sprache.tausender(12345)) == ("2,5", "12.345")
    assert sprache.herkunft("Verlauf v3") == "Verlauf v3"


def test_abgabe_paket_auf_englisch(tmp_path):
    aus = _englisch(f"""
import json, zipfile
from pathlib import Path
from abgabe import Abgabe, Fassung, dateiname, erstelle
a = Abgabe(name="Amy Smith", reiter="FreeCAD", lang="freecad", code="x = 1", klasse="9b", aufgabe="Hook",
           zeit=1765400000, masse=[10.5, 2, 3], volumen=1234, kommentar="Too small at first.")
stl = Path(r"{tmp_path}") / "m.stl"
stl.write_text("solid x")
ziel = Path(r"{tmp_path}") / "a.zip"
erstelle(ziel, a, stl=stl, bild=b"png", fassungen=[Fassung(1, 1765400000, "Beispiel", "x = 0")])
with zipfile.ZipFile(ziel) as z:
    print(json.dumps([dateiname(a), sorted(z.namelist()), z.read("overview.html").decode(), z.read("info.txt").decode()]))
""", tmp_path)
    name, dateien, seite, info = json.loads(aus)
    assert name.startswith("Submission_Amy_Smith_9b_FreeCAD_2025-12-")
    assert dateien == ["code.py", "history/v0001.py", "info.txt", "model.stl", "overview.html", "view.png"]
    assert '<html lang="en">' in seite and "· Example" in seite and "10.5 × 2.0 × 3.0 mm" in seite
    assert not DEUTSCH.search(re.sub(r"<style>.*?</style>|class=\"\w+\"", "", seite, flags=re.S))
    assert not DEUTSCH.search(info)


@pytest.mark.skipif(os.environ.get("NITCAD_OHNE_FENSTER") == "1", reason="NITCAD_OHNE_FENSTER=1")
def test_selbsttest_auf_englisch():
    r = subprocess.run([sys.executable, str(APP / "main.py"), "--selbsttest"], capture_output=True, text=True,
                       timeout=180, encoding="utf-8", errors="replace", env={**os.environ, "NITCAD_LANG": "en"})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Selbsttest OK" in r.stdout


# ------------------------------------------------------------------ Lange Texte: Anleitung, Beispiele, Dialogpartner

def _paare(ordner, muster):
    return [(d, d.parent / "en" / d.name) for d in sorted(ordner.glob(muster))]


HTML = _paare(APP / "anleitung", "*.html")
MARKDOWN = [*_paare(ROOT / "docs" / "anleitung", "*.md"), (ROOT / "README.md", ROOT / "README.en.md")]
PROGRAMME = _paare(APP / "beispiele", "*.*")
PARTNER = _paare(APP / "dialogpartner", "*.txt")
NAME = [d.name for d, _e in HTML + MARKDOWN + PROGRAMME + PARTNER]


@pytest.mark.parametrize("deutsch, englisch", HTML + MARKDOWN + PROGRAMME + PARTNER, ids=NAME)
def test_lange_texte_gibt_es_auf_englisch(deutsch, englisch):
    """Zu jeder deutschen Seite gibt es eine englische – und keine, die auf Deutsch gelöscht wurde."""
    assert englisch.is_file()
    if englisch.parent.name == "en":
        assert {p.name for p in englisch.parent.glob(f"*{englisch.suffix}")} \
            == {p.name for p in deutsch.parent.glob(f"*{deutsch.suffix}")}


def _ziele(text: str) -> list[str]:
    return re.findall(r'(?:src|href)="([^"]+)"', text) + re.findall(r"\]\(([^)\s]+)\)", text)


def _anker(ueberschrift: str) -> str:
    """Anker, den GitHub aus einer Überschrift macht."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", ueberschrift).replace("`", "").replace("*", "").strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


@pytest.mark.parametrize("seite", [s for paar in HTML + MARKDOWN for s in paar],
                         ids=lambda s: s.relative_to(ROOT).as_posix())
def test_links_und_bilder_der_anleitung(seite):
    text = re.sub(r"<!--BEISPIEL:.*?<!--/BEISPIEL-->", "", seite.read_text(encoding="utf-8"), flags=re.S)
    text = re.sub(r"^(```+).*?^\1\s*$", "", text, flags=re.S | re.M)
    for ziel in _ziele(text):
        if re.match(r"\w+:", ziel):                             # https:, nitcad:
            continue
        name, _, anker = ziel.partition("#")
        datei = seite.parent / name.split("?")[0] if name else seite
        assert datei.exists(), ziel
        if anker and datei.suffix == ".md":
            ueberschriften = re.findall(r"^#{1,6} (.*)$", datei.read_text(encoding="utf-8"), re.M)
            assert anker in map(_anker, ueberschriften), ziel
        elif anker:
            assert f'id="{anker}"' in datei.read_text(encoding="utf-8"), ziel


@pytest.mark.parametrize("deutsch, englisch", HTML, ids=lambda d: d.name)
def test_englische_seiten_koennen_dasselbe(deutsch, englisch):
    """Dieselben Knöpfe (nitcad:…), Sprungmarken und Bilder wie auf Deutsch."""
    de, en = deutsch.read_text(encoding="utf-8"), englisch.read_text(encoding="utf-8")
    assert '<html lang="en">' in en
    for muster in (r'href="(nitcad:[^"]+)"', r'id="([^"]+)"', r'src="(?:\.\./)*(?:img/)?([^"/]+\.png)"'):
        assert re.findall(muster, de) == re.findall(muster, en), muster


@pytest.mark.parametrize("deutsch, englisch", PROGRAMME, ids=lambda d: d.name)
def test_englische_beispiele(deutsch, englisch):
    """Dieselben Regler mit denselben Werten und Bereichen; die KI-Sprache wird am Code erkannt."""
    from codeutil import detect_mode
    from params import parse_params
    from sicherheit import scan_python
    de, en = deutsch.read_text(encoding="utf-8"), englisch.read_text(encoding="utf-8")
    modus = detect_mode(en)
    assert modus == detect_mode(de)

    def werte(code):
        return [(p.value, p.lo, p.hi, p.step) for p in parse_params(code, modus)]
    assert werte(de) == werte(en)
    assert not re.search(r"[äöüß„]", en.replace("Einfache Körper erstellen", ""))
    if deutsch.suffix == ".py":
        assert scan_python(en) == []


@pytest.mark.parametrize("code", [(APP / "beispiele" / "en" / "chip_onshape.fs"), "Start-Anweisung"],
                         ids=["Beispiel", "Start-Anweisung"])
def test_onshape_namen_sind_nicht_vergeben(code):
    """Die Onshape-Bibliothek bringt selbst Namen wie hole oder length mit; ein Parameter darf nicht so heißen."""
    import prompts_en
    text = prompts_en.START["onshape"] if isinstance(code, str) else code.read_text(encoding="utf-8")
    namen = set(re.findall(r"^const (\w+)", text, re.M))
    assert len(namen) >= 4
    assert not namen & {"hole", "length", "size", "round", "floor", "min", "max", "range", "line", "plane", "circle",
                        "cylinder", "sphere", "box", "shell", "fillet", "chamfer", "rib", "mirror", "loft", "foot"}


@pytest.mark.parametrize("deutsch, englisch", PARTNER, ids=lambda d: d.name)
def test_englische_dialogpartner(deutsch, englisch):
    de, en = deutsch.read_text(encoding="utf-8"), englisch.read_text(encoding="utf-8")
    assert len(en) <= 50_000                                    # Grenze von AIS.chat
    assert de.count("```") == en.count("```") and de.count("\n") == en.count("\n")
    for satz in ("Here is my current code:", "Here is the current code or the error message:"):
        assert satz in en                                       # so leitet NIT-CAD eingefügten Code ein (chat_panel.py)


def test_beispiele_stehen_richtig_in_der_anleitung():
    """dev/anleitung_beispiele.py wurde nach der letzten Änderung an einem Beispiel ausgeführt."""
    import html
    for seite in [s for paar in HTML + MARKDOWN for s in paar]:
        ordner = APP / "beispiele" / ("en" if seite.parent.name == "en" else "")
        for name, block in re.findall(r"<!--BEISPIEL:([\w.\-]+)-->(.*?)<!--/BEISPIEL-->",
                                      seite.read_text(encoding="utf-8"), re.S):
            code = (ordner / name).read_text(encoding="utf-8").rstrip("\n")
            assert (code if seite.suffix == ".md" else html.escape(code, quote=False)) in block, (seite.name, name)


def test_zahlenfelder_folgen_der_sprache(tmp_path):
    aus = _englisch("""
from PySide6.QtWidgets import QApplication, QDoubleSpinBox
import sprache
app = QApplication([])
sprache.zahlenformat()
feld = QDoubleSpinBox()
feld.setValue(2.5)
print(feld.text())
""", tmp_path)
    assert aus.strip() == "2.50"
