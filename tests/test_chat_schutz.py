"""Schutz für den KI-Chat: Ein Codeblock ohne Sprachangabe lässt AIS.chat abstürzen („aliasOrLanguage“).
Eingefügter Code kommt deshalb immer in einen Codeblock mit Sprache, und ein abgestürzter Chat wird erkannt."""
from __future__ import annotations

import json

import pytest

pytest.importorskip("PySide6.QtWebEngineCore")

TOKEN = "@@nitcad-test:"
SEITE = """<!DOCTYPE html><html><body>
<textarea id="t" style="width:300px;height:80px"></textarea>
<div id="c" contenteditable="true" style="width:300px;height:80px"></div>
</body></html>"""

FEATURESCRIPT = """FeatureScript 2909;
import(path : "onshape/std/geometry.fs", version : "2909.0");

annotation { "Feature Type Name" : "KI-Bauteil" }
export const kiBauteil = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
    }
    {
        fCuboid(context, id + "block", { "corner1" : vector(0, 0, 0) * millimeter,
                                         "corner2" : vector(40, 20, 3) * millimeter });
    });
"""

# so sieht eine aus Onshape kopierte Meldung aus: eingerückte Zeile nach einer Leerzeile
MELDUNG = """Feature KI-Bauteil hat einen Fehler

    Cannot resolve "fCuboidd" at line 9
"""


def _warten(qt_app, bedingung, ms=60000):
    # Obergrenze, keine feste Pause: Der erste Start von Chromium dauert auf den Macs von GitHub mal 1, mal 9 s.
    from PySide6.QtCore import QDeadlineTimer, QEventLoop
    ende = QDeadlineTimer(ms)
    while not bedingung() and not ende.hasExpired():
        qt_app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
    return bedingung()


@pytest.fixture(scope="module")
def seite(qt_app):
    from PySide6.QtCore import QUrl
    from PySide6.QtWebEngineCore import QWebEngineProfile
    import chat_panel

    profil = QWebEngineProfile()          # ohne Namen: nichts wird gespeichert
    for s in chat_panel.page_scripts(TOKEN):
        profil.scripts().insert(s)
    page = chat_panel.ChatPage(profil, TOKEN)
    page.defekt = []
    page.broken_changed.connect(page.defekt.append)
    geladen = []
    page.loadFinished.connect(geladen.append)
    page.setHtml(SEITE, QUrl("https://chat.example/"))
    assert _warten(qt_app, lambda: geladen), "Testseite lädt nicht"
    assert _js(qt_app, page, "typeof window.__nitcadFix") == "function", "Schutz-Skript fehlt"
    yield page
    _aufraeumen(page, profil)


def _aufraeumen(*objekte):
    """Seite vor Profil löschen, und zwar sofort: Bleibt das bis zum Ende von Python liegen, stürzt der
    Testprozess beim Beenden ab (Qt WebEngine räumt dann in falscher Reihenfolge auf)."""
    import shiboken6
    for o in objekte:
        if shiboken6.isValid(o):
            shiboken6.delete(o)


def _js(qt_app, page, code):
    from PySide6.QtWebEngineCore import QWebEngineScript
    out = []
    page.runJavaScript(code, int(QWebEngineScript.ScriptWorldId.ApplicationWorld.value), out.append)
    assert _warten(qt_app, lambda: out), f"JavaScript antwortet nicht: {code[:60]}"
    return out[0]


def _fix(qt_app, page, text, davor=""):
    # über JSON, damit null als None ankommt (runJavaScript liefert dafür sonst "")
    return json.loads(_js(qt_app, page, f"JSON.stringify(window.__nitcadFix({json.dumps(text)}, {json.dumps(davor)}))"))


def test_roher_code_kommt_in_codeblock_mit_sprache(qt_app, seite):
    neu = _fix(qt_app, seite, FEATURESCRIPT)
    assert neu.startswith("Hier kommt mein aktueller Code:\n\n```featurescript\nFeatureScript 2909;")
    assert neu.endswith("\n```\n")
    assert FEATURESCRIPT.rstrip() in neu


@pytest.mark.parametrize("code, sprache", [
    ("cube([10, 20, 5]);\ntranslate([0, 0, 5]) sphere(3);\n", "openscad"),
    ("from openscad import *\nb = cube([10, 20, 5])\nshow(b)\n", "python"),
    ("import FreeCAD\nimport Part\nPart.show(Part.makeBox(10, 20, 5))\n", "python"),
    ('{"commands": [\n  {"command": "solid.box", "params": {}}\n]}\n', "json"),
])
def test_sprache_wird_erkannt(qt_app, seite, code, sprache):
    assert f"```{sprache}\n" in _fix(qt_app, seite, code)


def test_kopierte_meldung_mit_einrueckung(qt_app, seite):
    neu = _fix(qt_app, seite, MELDUNG)
    assert neu.startswith("Hier kommt der aktuelle Code oder die Fehlermeldung:\n\n```text\n")


def test_codeblock_ohne_sprache_bekommt_text(qt_app, seite):
    neu = _fix(qt_app, seite, "Schau mal:\n```\ncube(5);\n```\nund\n~~~\nx\n~~~\n")
    assert neu == "Schau mal:\n```text\ncube(5);\n```\nund\n~~~text\nx\n~~~\n"


def test_unveraendert_wenn_harmlos(qt_app, seite):
    assert _fix(qt_app, seite, "```featurescript\nFeatureScript 2909;\n```\n") is None   # hat schon Sprache
    assert _fix(qt_app, seite, "Mach den Würfel bitte größer.") is None                   # normaler Satz
    assert _fix(qt_app, seite, "Erste Zeile\nzweite Zeile\n") is None                     # kein Code
    assert _fix(qt_app, seite, FEATURESCRIPT, "```featurescript\n") is None               # schon im Codeblock


def test_ohne_einleitung_wenn_schon_text_im_feld(qt_app, seite):
    neu = _fix(qt_app, seite, FEATURESCRIPT, "Warum geht das nicht?")
    assert neu.startswith("\n\n```featurescript\n")
    assert "Hier kommt" not in neu


def _einfuegen(qt_app, seite, sel, text):
    return _js(qt_app, seite, f"""(() => {{
      const el = document.querySelector({json.dumps(sel)});
      if (el.tagName === 'TEXTAREA') el.value = ''; else el.textContent = '';
      el.focus();
      const d = new DataTransfer();
      d.setData('text/plain', {json.dumps(text)});
      el.dispatchEvent(new ClipboardEvent('paste', {{ clipboardData: d, bubbles: true, cancelable: true }}));
      return el.tagName === 'TEXTAREA' ? el.value : el.innerText;
    }})()""")


def test_einfuegen_ins_textfeld(qt_app, seite):
    wert = _einfuegen(qt_app, seite, "#t", FEATURESCRIPT)
    assert wert.startswith("Hier kommt mein aktueller Code:\n\n```featurescript\n")
    assert wert.rstrip().endswith("```")


def test_einfuegen_in_editierbaren_bereich(qt_app, seite):
    wert = _einfuegen(qt_app, seite, "#c", MELDUNG)
    assert "```text" in wert and "Cannot resolve" in wert


def test_ein_knopf_bei_verschachtelten_codebloecken(qt_app, seite):
    """AIS.chat legt den Codeblock in ein zweites pre (mit Sprach-Kopfzeile): nur ein Knopf, am inneren Block."""
    anzahl = _js(qt_app, seite, """document.body.insertAdjacentHTML('beforeend',
        '<pre id="aussen"><div>featurescript</div><pre id="innen"><code class="language-text">' +
        'FeatureScript 2909;\\ndefineFeature(function(context is Context, id is Id, definition is map) {});' +
        '</code></pre></pre>'); true""")
    assert anzahl is True
    assert _warten(qt_app, lambda: _js(qt_app, seite, "document.querySelectorAll('.cadwb-btn').length") >= 1)
    _warten(qt_app, lambda: False, 1000)    # keinen zweiten Knopf nachliefern
    assert _js(qt_app, seite, "[...document.querySelectorAll('.cadwb-btn')].map(b => b.parentElement.id).join()") \
        == "innen"


def test_website_zum_rechnernamen():
    import chat_panel
    assert chat_panel.site_of("app.ais-chat.schule") == "ais-chat.schule"
    assert chat_panel.site_of("ais-chat.schule") == "ais-chat.schule"
    assert chat_panel.site_of("127.0.0.1") == "127.0.0.1"


def test_zuruecksetzen_loescht_nur_die_chat_seite(qt_app, tmp_path):
    """🧹: Anmeldung (Cookies) und Speicher der Chat-Seite weg, andere Seiten im Browser bleiben angemeldet."""
    from PySide6.QtCore import QUrl
    from PySide6.QtNetwork import QNetworkCookie
    import chat_panel

    panel = chat_panel.ChatPanel(tmp_path, tmp_path)
    panel.home_url = "https://app.chat.example/"
    store = panel.profile.cookieStore()
    for name, domain in ((b"sitzung", "app.chat.example"), (b"auth", ".chat.example"),
                         (b"moodle", "moodle.schule.example")):
        c = QNetworkCookie(name, b"1")
        c.setDomain(domain)
        c.setPath("/")
        store.setCookie(c, QUrl(f"https://{domain.lstrip('.')}/"))
    assert _warten(qt_app, lambda: len(panel._cookies) == 3)

    geladen = []
    panel.view.loadFinished.connect(geladen.append)
    panel.view.setHtml(SEITE, QUrl("https://app.chat.example/chat/123"))
    assert _warten(qt_app, lambda: geladen)
    assert _js(qt_app, panel.view.page(), "localStorage.setItem('letzterChat', '123'); localStorage.length") == 1

    geleert, gestartet = [], []
    panel.view.page().storage_cleared.connect(lambda: geleert.append(True))
    panel.view.loadStarted.connect(lambda: gestartet.append(panel.view.url().toString()))
    panel.reset_session()
    assert _warten(qt_app, lambda: geleert), "Die Seite hat ihren Speicher nicht geleert"
    assert _warten(qt_app, lambda: gestartet), "Startseite wird nicht geladen"
    assert not panel._resetting
    assert _warten(qt_app, lambda: sorted(bytes(c.name()) for c in panel._cookies.values()) == [b"moodle"])

    geladen.clear()
    panel.view.setHtml(SEITE, QUrl("https://app.chat.example/"))
    assert _warten(qt_app, lambda: geladen)
    assert _js(qt_app, panel.view.page(), "localStorage.length") == 0
    _aufraeumen(panel.view, panel)          # die Ansicht samt Seite vor dem Panel mit dem Profil


def test_abgestuerzter_chat_wird_erkannt(qt_app, seite):
    _js(qt_app, seite, """document.body.innerHTML = '<h1>Es ist leider ein Fehler aufgetreten</h1>' +
        '<p>Expected `string` for `aliasOrLanguage`, got `undefined`</p>'; true""")
    assert _warten(qt_app, lambda: seite.defekt[-1:] == [True])
    _js(qt_app, seite, "document.body.innerHTML = '<textarea></textarea><p>Neuer Chat</p>'; true")
    assert _warten(qt_app, lambda: seite.defekt[-1:] == [False])
