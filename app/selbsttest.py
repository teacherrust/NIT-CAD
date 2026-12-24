"""--selbsttest: das ganze Fenster einmal durchprobieren (für die automatischen Tests und den Installer)."""
from __future__ import annotations

import os
import sys
import zipfile
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

import druckcheck
import laser
import updater
from abgabe_dialog import AbgabeDialog
from config import APP_DIR
from einstellungen_dialog import SettingsDialog
from fenster_basis import BEISPIELE
from laser_dialog import LaserDialog
from modes import BY_KEY
from problem_dialog import ProblemDialog
from sprache import datei, t
from unterschied_dialog import UnterschiedDialog
from version import VERSION

if TYPE_CHECKING:
    from main import MainWindow


SELBSTTEST = "NIT-CAD-Selbsttest"


def _test_stl(path: Path) -> Path:
    """Quader 20 × 10 × 3 mm als STL – für den Selbsttest ohne CAD-Programm."""
    p = [(x, y, z) for z in (0, 3) for y in (0, 10) for x in (0, 20)]
    lines = ["solid test"]
    for a, b, c, d in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        for tri in ((a, b, c), (a, c, d)):
            lines += ["facet normal 0 0 0", "outer loop", *(f"vertex {p[i][0]} {p[i][1]} {p[i][2]}" for i in tri),
                      "endloop", "endfacet"]
    path.write_text("\n".join(lines + ["endsolid test"]), encoding="ascii")
    return path


def run_selbsttest(app: QApplication, win: MainWindow, tmp: Path) -> None:
    """--selbsttest: Fenster aufbauen, die Funktionen ohne CAD-Programme und ohne Internet durchprobieren,
    mit Rückgabewert 0 (in Ordnung) oder 1 (Fehler) beenden. Für die automatischen Tests und den Installer."""
    errors: list[str] = []
    hook = sys.excepthook

    def on_error(kind, exc, tb):
        import traceback
        errors.append("".join(traceback.format_exception(kind, exc, tb)))
        hook(kind, exc, tb)
    sys.excepthook = on_error

    def check(ok: bool, what: str):
        if not ok:
            errors.append(f"Prüfung fehlgeschlagen: {what}")

    def steps():
        try:
            for key, (mode, name) in BEISPIELE.items():
                if key == "balken":
                    continue
                win.set_mode(mode)
                win.editor.set_code(datei(APP_DIR / "beispiele", name).read_text(encoding="utf-8"))
                win._after_text_change()
                check(win.mode_key == mode, f"Reiter {mode}")
                check(len(win.params.params) > 0, f"Regler im Beispiel {name}")
            win.editor.request_explain()
            check(t("Erkläre mir bitte",
                    "Please explain") in QGuiApplication.clipboard().text(), t("Erklär mir das", "Explain this"))
            win.create_submission(tmp / "abgabe.zip", {"name": "Selbsttest", "verlauf": True, "protokoll": True})
            check((tmp / "abgabe.zip").is_file(), "Abgabe-Paket")
            with zipfile.ZipFile(tmp / "abgabe.zip") as z:
                check(z.read(t("lernprotokoll.pdf", "learning_log.pdf"))[:5] == b"%PDF-", "Lernprotokoll (PDF)")
            dlg = AbgabeDialog(win, win.mode.title, False, False, 0, win.submission_notes())
            dlg.close()
            laser_dlg = LaserDialog(win, _test_stl(tmp / "quader.stl"), "quader", tmp / "Laser")
            laser_dlg.show()
            laser_dlg.vorschau.grab()                                          # einmal zeichnen
            laser_files = laser_dlg.speichern(tmp / "Laser" / "quader.svg", "beide")
            check([f.suffix for f in laser_files] == [".svg", ".dxf"] and all(f.is_file() for f in laser_files),
                  "Lasercutter: SVG und DXF")
            check(t("20,0 × 10,0 mm", "20.0 × 10.0 mm") in laser_dlg.info.text(), "Lasercutter: Maße")
            laser_dlg.art.setCurrentIndex(laser_dlg.art.findData("schatten"))
            check(t("20,0 × 10,0 mm", "20.0 × 10.0 mm") in laser_dlg.info.text(), "Lasercutter: Schatten")
            laser_dlg.close()
            win._fill_print_menu()
            check(any(t("Anderes Programm",
                        "another program") in a.text() for a in win.print_menu.actions()), "Menü am Knopf 3D-Druck")
            check(win.print_btn.text().startswith("🖨"), "Knopf 3D-Druck")
            einstellungen = SettingsDialog(win)
            einstellungen.schrift.setValue(18)
            einstellungen.fem_farben.setCurrentIndex(einstellungen.fem_farben.findData("viridis"))
            einstellungen.close()
            # Schrift für den Beamer
            win.change_font_size(5)
            check(win.editor.font().pointSize() == win.editor.SCHRIFT + 5 == win.cfg["code_schrift"], "Schrift größer")
            check(win.log.font().pointSize() == win.editor.SCHRIFT + 5, "Schrift der Meldungen")
            win.change_font_size(0)
            # Was hat die KI geändert?
            alt = "breite = 20\nhoehe = 10\ntiefe = 5\nshow(cube([breite, tiefe, hoehe]))\n"
            win.editor.set_code(alt)
            win.editor.set_code(alt.replace("20", "35") + "# fertig\n")
            win._mark_changes(alt, "Chat")
            check(win.editor.changed_lines() == [0, 4], "Geänderte Zeilen markiert")
            check(not win.change_bar.isHidden(), "Leiste „Das ist neu im Code“")
            UnterschiedDialog(win, "Test", alt, win.editor.toPlainText(), win.editor.font()).close()
            win.editor.undo()
            win._after_text_change()
            check(win.change_bar.isHidden() and win.editor.changes is None, "Rückgängig nimmt die Markierung weg")
            # Druck-Check
            druck = win._zeige_druckcheck(druckcheck.untersuche(laser.lade_stl(tmp / "quader.stl")))
            check(not druck.ergebnis.warnungen and 0.4 < druck.ergebnis.gewicht < 0.8, "Druck-Check: Quader")
            druck.drucker.setCurrentIndex(1)
            druck._drucker_gewaehlt(1)
            druck.reject()
            check(win.cfg["druckbett"] == list(druckcheck.DRUCKER[0][1]) and win._druck_dlg is None,
                  "Druck-Check: Drucker gemerkt")
            # Problem melden
            meldung = ProblemDialog(win)
            meldung.beschreibung.setPlainText("Selbsttest")
            check(f"NIT-CAD: {VERSION}" in meldung.bericht() and "Selbsttest" in meldung.bericht(), "Problem melden")
            meldung.close()
            win.show_help()
            win._help.close()
            win._on_update_checked(None, False, "")                           # nichts Neues: still
            win._on_update_checked(updater.Update("v99.0.0", "git"), False, "")   # git-Klon: nur ein Hinweis
            check("git pull" in win.statusBar().currentMessage(), "Update-Hinweis für git")
        except Exception:
            import traceback
            errors.append(traceback.format_exc())

    done = []

    def finish(note: str = ""):
        if done:
            return
        done.append(True)
        summary = "Selbsttest OK" + (f" ({note})" if note else "") if not errors else f"Selbsttest: {len(errors)} Fehler"
        for e in errors:
            print(e, file=sys.stderr)
        print(summary)
        log = os.environ.get("NITCAD_SELBSTTEST_LOG")    # die installierte NIT-CAD.exe hat keine Konsole
        if log:
            Path(log).write_text("\n".join([*errors, summary]) + "\n", encoding="utf-8")
        QSettings().clear()
        app.exit(1 if errors else 0)

    waited = [0]

    def render_example():
        """Ist ein CAD-Programm da, ein Beispiel ganz durchrechnen und in der 3D-Ansicht anzeigen."""
        if not win._tools_ready and waited[0] < 60:
            waited[0] += 1
            QTimer.singleShot(500, render_example)
            return
        mode = next((m for m in ("freecad", "python", "solidcraft") if win.mode_available(m)), None)
        if mode is None:
            finish("ohne CAD-Programm")
            return
        name = next(n for m, n in BEISPIELE.values() if m == mode)

        def loaded(msg: dict):
            res = win.states[mode].last_ok
            if not (res and res.source == "Beispiel" and res.stl_path
                    and msg.get("url") == win.viewer.model_url(res.stl_path.name)):
                return                     # noch ein Modell aus steps(): Die Reiter rechnen beim Wechseln mit
            check(len(msg.get("size") or []) == 3, f"3D-Ansicht zeigt das Beispiel {name}")
            check(bool(res and res.stl_path and res.stl_path.exists()), f"STL für {name}")
            if mode == "freecad":
                check(bool(res and res.step_path and res.step_path.exists()), f"STEP für {name}")
            stl = win._copy_for(res.stl_path, "3D-Druck", ".stl") if res and res.stl_path else None
            check(bool(stl and stl.is_file()), f"STL für den Slicer ({name})")
            files = win.open_laser(tmp / "laser.svg") or []
            check(len(files) == 2 and all(f.stat().st_size > 200 for f in files), f"Lasercutter ({name})")
            pdf = win.open_zeichnung(tmp / "zeichnung.pdf")
            check(bool(pdf and pdf.read_bytes()[:5] == b"%PDF-" and pdf.stat().st_size > 3000),
                  f"Technische Zeichnung ({name})")
            # 📏 Messen: von Ecke zu Ecke des umgebenden Quaders = Raumdiagonale
            gemessen = []
            win.viewer.measured.connect(lambda m: gemessen.append(m["distance"]))
            win.viewer.set_measure(True)
            win.viewer.add_measure_point(msg["min"])
            win.viewer.add_measure_point(msg["max"])
            diagonale = sum((b - a) ** 2 for a, b in zip(msg["min"], msg["max"])) ** 0.5

            def fertig():
                check(bool(gemessen) and abs(gemessen[-1] - diagonale) < 1e-3, f"Messen ({name})")
                finish(f"{BY_KEY[mode].title} gerechnet und angezeigt")
            QTimer.singleShot(800, fertig)

        def failed(res):
            if res.lang == mode and not res.ok:
                errors.append(f"Beispiel {name} lässt sich nicht berechnen: {res.summary()}")
                finish()

        win.viewer.loaded.connect(loaded)
        win.renderer.finished.connect(failed)
        win.load_code(datei(APP_DIR / "beispiele", name).read_text(encoding="utf-8"), "Beispiel", mode)

    def timeout():
        errors.append("Zeitüberschreitung")
        finish()

    QTimer.singleShot(1500, steps)
    QTimer.singleShot(3000, render_example)
    QTimer.singleShot(150_000, timeout)
