"""Erzeugt die Bilder der Anleitung (app/anleitung/img) und für die README (docs/).

Startet NIT-CAD mit eigenen, leeren Test-Einstellungen (nicht deinen echten), spielt die Beispiele durch
und speichert Bildschirmfotos. Rechts wird statt des echten Chats eine neutrale Beispielseite gezeigt.
Onshape wird dabei nicht angesprochen (kein Schlüssel in den Test-Einstellungen), außer mit --onshape. Das
Browser-Profil der Test-Einstellungen schreibt Qt erst beim Beenden – es wird beim nächsten Lauf entfernt.

    python dev/anleitung_bilder.py          (dauert ein paar Minuten)
    python dev/anleitung_bilder.py ueberblick bild_fenster    (nur diese Bilder, Namen ohne .png)
    python dev/anleitung_bilder.py --sichtbar    (Fenster dabei zeigen; dann bitte nicht bedienen)
    python dev/anleitung_bilder.py --englisch    (englische Oberfläche: app/anleitung/en/img und docs/bild_…_en.png)
    Umgebungsvariable NITCAD_BILDER_FREECAD: Pfad zu einem bestimmten freecadcmd (sonst das gefundene FreeCAD)
    python dev/anleitung_bilder.py --onshape onshape_reiter onshape_ergebnis
        rechnet das Onshape-Beispiel einmal wirklich (etwa 5 API-Aufrufe) für onshape_ergebnis.png. Schlüssel aus
        den Umgebungsvariablen ONSHAPE_ACCESS_KEY und ONSHAPE_SECRET_KEY; sie werden nirgends gespeichert. Das
        Onshape-Dokument „NIT-CAD“ aus deinen echten NIT-CAD-Einstellungen wird mitbenutzt, falls vorhanden.
"""
from __future__ import annotations

import html
import json
import math
import os
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
DOCS = ROOT / "docs"
ENGLISCH = "--englisch" in sys.argv
IMG = APP / "anleitung" / ("en/img" if ENGLISCH else "img")
ORG = "NIT-CAD-Anleitung" + ("-en" if ENGLISCH else "")     # eigene Test-Einstellungen: beide Läufe gleichzeitig möglich
os.environ["NITCAD_LANG"] = "en" if ENGLISCH else "de"      # vor dem Import von main: unabhängig von diesem PC
sys.path.insert(0, str(APP))

from PySide6.QtCore import QCoreApplication, QPoint, QRectF, QStandardPaths, Qt, QTimer, QUrl  # noqa: E402
from PySide6.QtGui import QColor, QFont, QPainter, QPen  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import fem_panel  # noqa: E402
import main as M  # noqa: E402
from sprache import datei, t, zahlenformat  # noqa: E402

EN = "_en" if ENGLISCH else ""           # Bilder für die README: bild_fenster.png / bild_fenster_en.png
LOG: list[str] = []
NUR = {a.removesuffix(".png") for a in sys.argv[1:] if not a.startswith("-")}   # leer = alle Bilder
ONSHAPE = "--onshape" in sys.argv
GESPEICHERT: set[str] = set()
TMP = Path(tempfile.mkdtemp(prefix="nitcad_bilder_"))

# Rückfragen im Test automatisch beantworten
M.QMessageBox.question = lambda *a, **k: M.QMessageBox.StandardButton.No
M.QMessageBox.information = lambda p, t, text, *a, **k: LOG.append(f"INFO: {text[:160]}")
M.QMessageBox.warning = lambda p, t, text, *a, **k: (LOG.append(f"WARN: {text[:160]}"),
                                                    M.QMessageBox.StandardButton.No)[1]
fem_panel.QMessageBox.information = M.QMessageBox.information
fem_panel.QMessageBox.warning = M.QMessageBox.warning


class _NoOffer:
    def __init__(self, *a, **k): pass
    def exec(self): return 0
    def selected(self): return []


M.DownloadOfferDialog = _NoOffer


# ------------------------------------------------------------------ Beispiel-Chat (neutral, keine echte Seite)
def fake_chat() -> Path:
    prompt = t("Konstruiere einen Einkaufswagenchip als Schlüsselanhänger: so groß wie eine 1-Euro-Münze "
               "(23,25 mm, 2,33 mm dick), mit Mulde, Griff, Öse und 5-mm-Loch. In die Mulde die Initialen „CAD“. "
               "Alle Maße als Parameter.",
               "Design a shopping trolley token for my key ring: as big as a €1 coin (23.25 mm, 2.33 mm thick), with a "
               "recess, a handle, a loop and a 5 mm hole. Put the initials “CAD” into the recess. "
               "All dimensions as parameters.")
    vorher = t("Gern! Hier ist dein Einkaufswagenchip als FreeCAD-Skript. Alle Maße stehen oben als Parameter. Du "
               "kannst sie links im Reiter „Parameter“ mit den Schiebereglern ändern.",
               "Sure! Here is your trolley token as a FreeCAD script. All dimensions are parameters at the top. You can "
               "change them with the sliders in the “Parameters” tab on the left.")
    nachher = t("Der Chip ist so groß wie eine 1-Euro-Münze. Möchtest du die Kanten abrunden oder andere Initialen?",
                "The token is as big as a €1 coin. Would you like to round the edges or use other initials?")
    titel = t("KI-Chat · Beispielansicht", "AI chat · sample view")
    eingabe = t("Nachricht schreiben …", "Write a message …")
    code = datei(APP / "beispiele", "chip_freecad.py").read_text(encoding="utf-8")
    page = f"""<!DOCTYPE html><html lang="{t('de', 'en')}"><head><meta charset="utf-8"><title>{titel}</title>
<style>
body {{ font: 15px/1.5 "Segoe UI", sans-serif; margin: 0; background: #f8fafc; color: #0f172a; }}
header {{ background: #334155; color: #fff; padding: 10px 16px; font-weight: 600; }}
.msg {{ max-width: 90%; margin: 12px 16px; padding: 10px 14px; border-radius: 12px; }}
.ich {{ background: #dbeafe; margin-left: auto; }}
.ki {{ background: #fff; border: 1px solid #e2e8f0; }}
pre {{ background: #0f172a; color: #e2e8f0; padding: 10px; border-radius: 8px; font-size: 12px; max-height: 230px;
       overflow: auto; }}
textarea {{ width: calc(100% - 32px); margin: 6px 16px; height: 60px; border: 1px solid #cbd5e1; border-radius: 10px;
           padding: 8px; font: inherit; }}
</style></head><body>
<header>{titel}</header>
<div class="msg ich">{html.escape(prompt)}</div>
<div class="msg ki">{vorher}
<pre><code class="language-python">{html.escape(code)}</code></pre>
{nachher}</div>
<textarea id="eingabe" placeholder="{eingabe}"></textarea>
</body></html>"""
    f = TMP / "beispiel_chat.html"
    f.write_text(page, encoding="utf-8")
    return f


# ------------------------------------------------------------------ Bilder
def save(pix, path: Path, max_w: int = 1400):
    if NUR and path.stem not in NUR:
        return
    img = pix.toImage()
    if img.width() > max_w:
        img = img.scaledToWidth(max_w, Qt.TransformationMode.SmoothTransformation)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(path), "PNG")
    LOG.append(f"Bild {path.relative_to(ROOT)} ({img.width()}×{img.height()})")
    GESPEICHERT.add(path.stem)


def callouts(win, items):
    """Fenster fotografieren und Bereiche mit nummerierten Markierungen versehen."""
    pix = win.grab()
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    font = QFont("Segoe UI", 13)
    font.setBold(True)
    p.setFont(font)
    for nr, w, where in items:
        tl = w.mapTo(win, QPoint(0, 0))
        r = QRectF(tl.x() + 2, tl.y() + 2, w.width() - 4, w.height() - 4)
        p.setPen(QPen(QColor("#f97316"), 3))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(r, 6, 6)
        d = 30 if r.height() > 40 else 24
        x = {"l": r.x() + 8, "m": r.center().x() - d / 2, "r": r.right() - d - 8, "a": r.right() + 8}[where[1]]
        y = {"o": r.y() + 8, "m": r.center().y() - d / 2}[where[0]]
        badge = QRectF(x, y, d, d)
        p.setPen(QPen(QColor("#ffffff"), 2))
        p.setBrush(QColor("#f97316"))
        p.drawEllipse(badge)
        p.drawText(badge, Qt.AlignmentFlag.AlignCenter, str(nr))
    p.end()
    return pix


# ------------------------------------------------------------------ Ablauf
class Ablauf:
    """Schritte nacheinander: Aktion, dann warten bis Bedingung erfüllt (oder Zeitlimit), dann kurz ruhen."""

    def __init__(self, win, app):
        self.win, self.app, self.steps, self.i = win, app, [], 0
        self.renders = self.fems = 0
        win.renderer.finished.connect(self._r)
        win.onshape.finished.connect(self._r)
        win.fem.runner.finished.connect(self._f)

    def _r(self, *a): self.renders += 1
    def _f(self, *a): self.fems += 1

    def add(self, action, until=None, timeout=180, settle=1200):
        self.steps.append((action, until, timeout, settle))

    def start(self):
        QTimer.singleShot(6000, self._next)      # Programme suchen, Chat laden

    def _next(self):
        if self.i >= len(self.steps) or (NUR and NUR <= GESPEICHERT):
            return self._finish()
        action, until, timeout, settle = self.steps[self.i]
        self.i += 1
        name = getattr(action, "__name__", "?")
        print("Schritt", self.i, name, flush=True)
        ctx = {"renders": self.renders, "fems": self.fems}
        try:
            action(self.win)
        except Exception as e:                    # noqa: BLE001 – Testskript: weitermachen, aber melden
            LOG.append(f"FEHLER in {name}: {e}\n{traceback.format_exc()}")
        self._wait(until, ctx, timeout * 1000, settle)

    def _wait(self, until, ctx, left, settle):
        done = until is None
        if not done:
            try:
                done = until(self, ctx)
            except Exception:                     # noqa: BLE001
                done = True
        if done or left <= 0:
            if not done:
                LOG.append(f"FEHLER: Zeitlimit in Schritt {self.i}")
            QTimer.singleShot(settle, self._next)
        else:
            QTimer.singleShot(250, lambda: self._wait(until, ctx, left - 250, settle))

    def _finish(self):
        if NUR - GESPEICHERT:
            LOG.append(f"FEHLER: unbekannte Bilder {sorted(NUR - GESPEICHERT)}")
        self.win.close()
        (TMP / "log.txt").write_text("\n".join(LOG), encoding="utf-8")
        print("\n".join(LOG), flush=True)
        self.app.quit()


def rendered(a, ctx):
    return a.renders > ctx["renders"] and not a.win.renderer.busy and not a.win.onshape.busy


def fem_done(a, ctx):
    return a.fems > ctx["fems"] and not a.win.fem.runner.busy


def left(win):
    return win.main_split.widget(0)


FEM_NEU = {"fem_kraefte", "fem_schwingung", "fem_waerme"}


def fem_neu(a: Ablauf):
    """Mehrere Kräfte am Biegebalken, Eigenfrequenzen der Stimmgabel, Wärme im Kühlkörper."""
    def laden(key):
        return lambda w: (w.viewer.set_view("iso"), w._on_guide_action("beispiel", key))

    def flaechen(w):
        w.tabs.setCurrentWidget(w.fem)
        h = sum(w.left_split.sizes())
        w.left_split.setSizes([h - 430, 430])
        w.fem._clear_selection()
        w.fem._pick("fixed")

    def flaeche(w, wert):
        F = w.fem.st.faces
        return min(range(len(F)), key=lambda i: wert(F[i]))

    def zwei_kraefte(w):
        w.fem._on_face(flaeche(w, lambda f: f["c"][0]), "fixed")
        w.fem._pick("load")
        ende = flaeche(w, lambda f: -f["c"][0])
        w.fem._on_face(ende, "load")
        w.fem.force.setValue(60)
        w.fem.dir.setCurrentIndex(0)       # ↓ −Z
        w.fem._add_load()
        w.fem._on_face(ende, "load")
        w.fem.force.setValue(80)
        w.fem.dir.setCurrentIndex(5)       # ↙ −Y
        w.fem.mat.setCurrentIndex(3)       # Baustahl
        w.viewer.set_view("iso", 1.6)       # Platz für die Pfeile F1 und F2

    def ergebnis(w):
        s = w.fem.st.result["summary"]
        LOG.append(", ".join(f"{k} {v}" for k, v in s.items() if not k.endswith("_at")))

    a.add(laden("balken"), rendered, settle=2000)
    a.add(flaechen, fem_done, settle=1500)
    a.add(zwei_kraefte, settle=1500)
    a.add(lambda w: save(left(w).grab(), IMG / "fem_kraefte.png"))
    a.add(lambda w: w.fem.solve(), fem_done, timeout=120, settle=1000)
    a.add(ergebnis, settle=300)

    a.add(laden("stimmgabel"), rendered, settle=2000)
    a.add(lambda w: (w.fem.art.setCurrentIndex(1), flaechen(w)), fem_done, settle=1500)
    a.add(lambda w: w.fem._on_face(flaeche(w, lambda f: f["c"][2]), "fixed"), settle=800)
    a.add(lambda w: w.fem.solve(), fem_done, timeout=120, settle=1000)
    a.add(lambda w: (ergebnis(w), w.fem.cb_play.setChecked(False), w.fem.modes.setCurrentIndex(2),
                     w.viewer.set_view("front", 1.4)), settle=2000)
    a.add(lambda w: save(left(w).grab(), IMG / "fem_schwingung.png"))

    a.add(laden("kuehlkoerper"), rendered, settle=2000)
    a.add(lambda w: (w.fem.art.setCurrentIndex(2), flaechen(w)), fem_done, settle=1500)

    def warm(w):
        w.fem._pick("load")
        w.fem._on_face(flaeche(w, lambda f: f["c"][2]), "load")
        w.fem.dir.setCurrentIndex(1)       # Heizleistung, 5 W
        w.fem.mat.setCurrentIndex(4)       # Aluminium

    a.add(warm, settle=800)
    a.add(lambda w: w.fem.solve(), fem_done, timeout=120, settle=1000)
    a.add(lambda w: (ergebnis(w), w.viewer.set_view("iso")), settle=2000)
    a.add(lambda w: save(left(w).grab(), IMG / "fem_waerme.png"))
    a.add(lambda w: w.fem.art.setCurrentIndex(0), settle=800)


def build(a: Ablauf):
    if NUR and NUR <= FEM_NEU:
        return fem_neu(a)
    beispiel = lambda key: (lambda w: w._on_guide_action("beispiel", key))  # noqa: E731

    def code_aus_chat(key):
        def act(w):
            w.load_code(datei(APP / "beispiele", M.BEISPIELE[key][1]).read_text(encoding="utf-8"), "Chat", key)
        act.__name__ = f"code_aus_chat_{key}"
        return act

    def tab(i):
        return lambda w: w.tabs.setCurrentIndex(i)

    # --- FreeCAD: erst „aus dem Chat“ (gelbe Leiste), dann ausführen
    a.add(lambda w: w.set_mode("freecad"), settle=800)
    a.add(code_aus_chat("freecad"), settle=1500)
    a.add(lambda w: save(left(w).grab(), IMG / "freecad_pruefen.png"))
    a.add(lambda w: w.render_now("Editor"), rendered, settle=2500)
    a.add(lambda w: save(left(w).grab(), IMG / "freecad_modell.png"))
    a.add(tab(1), settle=800)
    a.add(lambda w: save(left(w).grab(), IMG / "freecad_regler.png"))
    a.add(tab(0), settle=300)
    # Überblick mit Chat rechts
    a.add(lambda w: w.chat.view.page().runJavaScript("window.scrollTo(0, 120)"), settle=800)
    a.add(lambda w: save(callouts(w, [
        (1, w.side_buttons["chat"].parentWidget(), "mm"), (2, w.head, "mr"), (3, w.reiter_bar, "mr"),
        (4, w.viewer, "ml"), (5, w.tabs, "or"), (6, w.right, "or")]), IMG / "ueberblick.png"))
    a.add(lambda w: save(w.grab(), DOCS / f"bild_fenster{EN}.png", 1600))
    a.add(lambda w: w.chat.view.page().runJavaScript("window.scrollTo(0, document.body.scrollHeight)"), settle=800)
    a.add(lambda w: save(w.right.grab(), IMG / "chat_knopf.png"))

    # --- FEM am Chip
    def flaechen(w):
        w.tabs.setCurrentWidget(w.fem)
        h = sum(w.left_split.sizes())
        w.left_split.setSizes([h - 450, 450])
        w.fem._pick("fixed")

    def chip_auswahl(w):
        st = w.fem.st
        cyl = [(i, f) for i, f in enumerate(st.faces) if f["t"] == "Cylinder"]
        hole = min(cyl, key=lambda x: abs(x[1]["c"][0] - 20) + abs(x[1]["a"] - 2 * math.pi * 2.5 * 2.33) / 10)[0]
        outer = max(cyl, key=lambda x: x[1]["a"])[0]
        w.fem._on_face(hole, "fixed")
        w.fem._pick("load")
        w.fem._on_face(outer, "load")
        w.fem.force.setValue(50)
        w.fem.dir.setCurrentIndex(3)       # ← −X
        w.fem.mat.setCurrentIndex(0)       # PLA
        w.fem.mesh.setCurrentIndex(1)      # mittel
        LOG.append(f"Chip: {len(st.faces)} Flächen, Loch {hole}, außen {outer}")

    a.add(flaechen, fem_done, settle=2500)
    a.add(chip_auswahl, settle=1500)
    a.add(lambda w: save(left(w).grab(), IMG / "fem_flaechen.png"))
    a.add(lambda w: w.fem.solve(), fem_done, timeout=300, settle=2500)

    def chip_ergebnis(w):
        s = w.fem.st.result["summary"]
        LOG.append(f"Chip-FEM: σmax {s['vm_max']:.2f} N/mm², u {s['u_max']:.4f} mm, {s['nodes']} Knoten, "
                   f"{s['seconds']:.1f} s, S = {w.fem.safety(w.fem.st.result)[0]:.1f}")
        save(left(w).grab(), IMG / "fem_ergebnis.png")
        save(w.grab(), DOCS / f"bild_fem{EN}.png", 1600)
        w.fem.rb_u.setChecked(True)

    a.add(chip_ergebnis, settle=2000)
    a.add(lambda w: save(left(w).grab(), IMG / "fem_verschiebung.png"))
    a.add(lambda w: (w.fem.rb_vm.setChecked(True), w.tabs.setCurrentIndex(0),
                     w.left_split.setSizes([sum(w.left_split.sizes()) - 330, 330])), settle=500)

    # --- SolidCraft
    a.add(beispiel("solidcraft"), rendered, settle=2500)
    a.add(lambda w: save(left(w).grab(), IMG / "solidcraft_modell.png"))
    a.add(tab(1), settle=800)
    a.add(lambda w: save(left(w).grab(), IMG / "solidcraft_regler.png"))
    a.add(tab(0), settle=300)

    # --- PythonSCAD: gelbe Leiste, dann ausführen; danach rote Leiste
    a.add(code_aus_chat("python"), settle=1500)
    a.add(lambda w: save(left(w).grab(), IMG / "python_pruefen.png"))
    a.add(lambda w: w.render_now("Editor"), rendered, settle=2500)
    a.add(lambda w: save(left(w).grab(), IMG / "python_modell.png"))
    a.add(tab(1), settle=800)
    a.add(lambda w: save(left(w).grab(), IMG / "python_regler.png"))
    a.add(tab(0), settle=300)
    boese = t("from openscad import *\nimport os\n\nbreite = 30  # [10:1:100] Breite in mm\n"
              "os.remove(\"C:/Schule/noten.xlsx\")\nshow(cube([breite, 20, 5]))\n",
              "from openscad import *\nimport os\n\nwidth = 30  # [10:1:100] Width in mm\n"
              "os.remove(\"C:/School/marks.xlsx\")\nshow(cube([width, 20, 5]))\n")
    a.add(lambda w: w.load_code(boese, "Chat", "python"), settle=1500)
    a.add(lambda w: save(left(w).grab(), IMG / "sicherheit_rot.png"))

    # --- Onshape: laden; mit --onshape auch wirklich rechnen (etwa 5 API-Aufrufe)
    a.add(beispiel("onshape"), settle=1500)
    a.add(lambda w: save(left(w).grab(), IMG / "onshape_reiter.png"))
    if ONSHAPE:
        a.add(lambda w: w.render_now("Editor"), rendered, timeout=180, settle=3000)
        a.add(lambda w: save(left(w).grab(), IMG / "onshape_ergebnis.png"))

    # --- Biegebalken mit FEM
    a.add(beispiel("balken"), rendered, settle=2500)

    def balken_auswahl(w):
        st = w.fem.st
        planes = [(i, f) for i, f in enumerate(st.faces) if f["t"] == "Plane"]
        fix = min(planes, key=lambda x: x[1]["c"][0])[0]
        load = max(planes, key=lambda x: x[1]["c"][0])[0]
        w.fem._on_face(fix, "fixed")
        w.fem._pick("load")
        w.fem._on_face(load, "load")
        w.fem.force.setValue(100)
        w.fem.dir.setCurrentIndex(0)       # ↓ −Z
        w.fem.mat.setCurrentIndex(3)       # Baustahl
        w.fem.mesh.setCurrentIndex(1)

    a.add(flaechen, fem_done, settle=2000)
    a.add(balken_auswahl, settle=800)
    a.add(lambda w: w.fem.solve(), fem_done, timeout=300, settle=2500)

    def balken_ergebnis(w):
        s = w.fem.st.result["summary"]
        LOG.append(f"Balken-FEM: σmax {s['vm_max']:.2f} N/mm² (von Hand 60), u {s['u_max']:.4f} mm (von Hand 0,1905)")
        w.right.hide()                     # breitere 3D-Ansicht: die Legende verdeckt sonst das Balkenende

    a.add(balken_ergebnis, settle=1200)
    a.add(lambda w: w.viewer.set_view("front"), settle=1500)
    a.add(lambda w: save(left(w).grab(), IMG / "fem_balken.png"))
    a.add(lambda w: w.set_side("chat"), settle=800)
    fem_neu(a)

    # --- Anleitung und Browser (jetzt sind die Bilder da)
    a.add(lambda w: (w.left_split.setSizes([sum(w.left_split.sizes()) - 330, 330]), w.tabs.setCurrentIndex(0)),
          settle=300)
    a.add(beispiel("freecad"), rendered, settle=2000)
    a.add(lambda w: w.show_guide("freecad"), settle=3000)
    a.add(lambda w: w.viewer.set_view("iso"), settle=2500)    # nach dem Balken steht noch „Vorne“
    a.add(lambda w: save(w.grab(), DOCS / f"bild_anleitung{EN}.png", 1600))
    a.add(lambda w: w.set_side("browser"), settle=3000)
    a.add(lambda w: save(w.right.grab(), IMG / "browser.png"))


def main():
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    QCoreApplication.setOrganizationName(ORG)
    QCoreApplication.setApplicationName(ORG)
    app = QApplication(sys.argv)
    data = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    root = data.parent if data.parent.name == ORG else data
    if root.name == ORG:                                # Reste eines abgebrochenen Laufs
        shutil.rmtree(root, ignore_errors=True)
    zahlenformat()
    app.setStyle("Fusion")
    M.theme.init(app, "light")                          # Bilder der Anleitung immer hell
    app.setWindowIcon(M.QIcon(str(M.ICON)))
    cfg = dict(M.load_config())
    cfg.update(work_dir=str(TMP / "arbeit"), chat_url=QUrl.fromLocalFile(str(fake_chat())).toString(),
               python_auto_run=False, solidcraft_allow_files=False, auto_clipboard=False, theme="light")
    if os.environ.get("NITCAD_BILDER_FREECAD"):
        cfg["freecad_path"] = os.environ["NITCAD_BILDER_FREECAD"]
    win = M.MainWindow(cfg)
    if ONSHAPE:
        onshape_vorbereiten(win, data)
    win.resize(1600, 940)
    if "--sichtbar" not in sys.argv:               # unsichtbar fotografieren: stört nicht bei der Arbeit
        win.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    win.show()
    a = Ablauf(win, app)
    build(a)
    a.start()
    app.exec()
    # Test-Einstellungen wieder entfernen
    M.QSettings().clear()
    if sys.platform == "win32":
        import winreg
        for sub in (rf"Software\{ORG}\{ORG}", rf"Software\{ORG}"):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
            except OSError:
                pass
    del win, a
    app.processEvents()
    log = (TMP / "log.txt").read_text(encoding="utf-8")
    remove_test_data()
    print("Fertig." if "FEHLER" not in log else "Es gab Fehler – siehe Ausgabe oben.")


def onshape_vorbereiten(win, data: Path):
    """Schlüssel nur im Speicher an die Test-Einstellungen geben; das vorhandene Dokument „NIT-CAD“ mitbenutzen,
    damit nicht bei jedem Lauf ein neues entsteht. Die Test-Einstellungen werden am Ende gelöscht."""
    keys = (os.environ.get("ONSHAPE_ACCESS_KEY", "").strip(), os.environ.get("ONSHAPE_SECRET_KEY", "").strip())
    if not all(keys):
        sys.exit("--onshape braucht die Umgebungsvariablen ONSHAPE_ACCESS_KEY und ONSHAPE_SECRET_KEY.")
    store = win.onshape_store
    echt = data.parent.parent / M.APP / M.APP / "onshape.json"       # die echten NIT-CAD-Einstellungen
    if echt.is_file():
        try:
            ids = json.loads(echt.read_text(encoding="utf-8"))
            store.data.update({k: ids[k] for k in ("did", "wid", "ps_eid", "fs_eid", "feature_id", "std_version",
                                                   "fs_ser", "fs_mv") if ids.get(k)})
        except (OSError, ValueError):
            pass
    store.keys = lambda: keys
    win._update_mode_tabs()
    win._update_onshape_label()


def remove_test_data():
    """Ordner der Test-Einstellungen (Browser-Profil, Zwischendateien) und den Arbeitsordner löschen."""
    data = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    root = data.parent if data.parent.name == ORG else data
    if root.name == ORG:                                # nur den eigenen Test-Ordner, nie etwas anderes
        shutil.rmtree(root, ignore_errors=True)
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")    # Konsole unter Windows: cp1252 kennt σ nicht
    main()
