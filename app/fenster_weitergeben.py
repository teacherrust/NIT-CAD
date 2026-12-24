"""Das Modell weitergeben: in FreeCAD oder SolidCraft öffnen, nach Onshape senden, an den Slicer des
3D-Druckers übergeben (Knopf 🖨), für den Lasercutter speichern und als technische Zeichnung (PDF)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from PySide6.QtCore import QPoint, Qt, QUrl
from PySide6.QtGui import QActionGroup, QDesktopServices
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

import druckcheck
import laser
import slicer
import solidcraft
import zeichnung
from config import IS_MAC, IS_WIN, NO_WINDOW, save_config
from druck_dialog import DruckDialog
from fenster_basis import APP
from laser_dialog import LaserDialog
from zeichnung_dialog import ZeichnungDialog
from sprache import t

SLICER_ORDNER = t("3D-Druck", "3D-Print")     # Unterordner des Arbeitsordners
DRUCKCHECK_MAX = 30_000_000                   # größere STL-Dateien (Bytes) nicht ungefragt prüfen: dauert Sekunden


class WeitergebenMixin:
    """Teil von MainWindow (main.py); nutzt dessen Attribute."""

    def open_in_app(self):
        if self.mode_key == "solidcraft":
            self.open_in_solidcraft()
        else:
            self.open_in_freecad()

    def _solidcraft_run(self, code: str, *args: str) -> tuple[bool, str]:
        """SolidCraft-Kommandozeile für einen Export starten (wartet). → (ok, Meldung)"""
        tool = self.tool_map()["solidcraft"]
        script, _lines, problem = solidcraft.prepare(code, self.renderer.solidcraft_allow_files)
        if not tool.ok or problem:
            return False, problem[1] if problem else t("SolidCraft wurde nicht gefunden.", "SolidCraft was not found.")
        src = self.render_dir / "export_solidcraft.json"
        src.write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            r = subprocess.run([*tool.cmd, "run", str(src), *args], capture_output=True, text=True,
                               timeout=self.renderer.timeout_s, creationflags=NO_WINDOW,
                               encoding="utf-8", errors="replace", cwd=str(self.render_dir))
        except subprocess.TimeoutExpired:
            return False, t("Zeitüberschreitung.", "Time limit exceeded.")
        finally:
            QApplication.restoreOverrideCursor()
        return r.returncode == 0, (r.stdout + r.stderr)[-800:]

    def open_in_solidcraft(self):
        """Konstruktion als SolidCraft-Design (.sc) speichern und in der Oberfläche öffnen."""
        ok = self.states["solidcraft"].last_ok
        tool = self.tool_map()["solidcraft"]
        if not ok:
            QMessageBox.information(self, APP, t("Es gibt noch kein berechnetes SolidCraft-Modell.",
                                                 "No SolidCraft model has been built yet."))
            return
        if not tool.gui:
            QMessageBox.warning(self, APP, t("Die SolidCraft-Programmoberfläche wurde nicht gefunden.",
                                             "The SolidCraft program window was not found."))
            return
        target_dir = self.work_dir / "SolidCraft"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{self._export_base()}.sc"
        done, msg = self._solidcraft_run(ok.code, "--save", str(target))
        if not done or not target.exists():
            QMessageBox.warning(self, APP, t("Das SolidCraft-Design konnte nicht gespeichert werden:\n\n",
                                             "The SolidCraft design could not be saved:\n\n") + msg)
            return
        if IS_MAC and tool.gui.endswith(".app"):
            subprocess.Popen(["open", "-a", tool.gui, str(target)], start_new_session=True)
        elif IS_WIN:
            subprocess.Popen([tool.gui, str(target)], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        else:
            subprocess.Popen([tool.gui, str(target)], start_new_session=True)
        self._status(t(f"SolidCraft wird geöffnet: {target}", f"Opening SolidCraft: {target}"), 6000)

    def open_in_freecad(self):
        ok = self.states["freecad"].last_ok
        gui = self.tools[2].gui if self.tools[2].ok else ""
        if not ok or not ok.fcstd_path or not ok.fcstd_path.exists():
            QMessageBox.information(self, APP, t("Es gibt noch kein berechnetes FreeCAD-Modell.",
                                                 "No FreeCAD model has been built yet."))
            return
        if not gui:
            QMessageBox.warning(self, APP, t("Die FreeCAD-Programmoberfläche wurde nicht gefunden.",
                                             "The FreeCAD program window was not found."))
            return
        target_dir = self.work_dir / "FreeCAD"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{self._export_base()}.FCStd"
        shutil.copyfile(ok.fcstd_path, target)
        if IS_WIN:
            subprocess.Popen([gui, str(target)], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        else:
            subprocess.Popen([gui, str(target)], start_new_session=True)
        self._status(t(f"FreeCAD wird geöffnet: {target}", f"Opening FreeCAD: {target}"), 6000)

    def _detect_slicers(self):
        def run():
            try:
                found = slicer.finde()
            except Exception:              # die Suche darf den Start nie stören
                found = []
            self.slicers_found.emit(found)
        threading.Thread(target=run, daemon=True).start()

    def _on_slicers(self, found: list):
        self.slicers = found
        self._update_print_button()

    def current_slicer(self) -> slicer.Slicer | None:
        """Slicer für den Knopf „🖨“; None = Standardprogramm für STL-Dateien."""
        return slicer.standard(self.slicers, self.cfg.get("slicer", ""), self.cfg.get("slicer_path", ""))

    def _update_print_button(self):
        s = self.current_slicer()
        if s:
            self.print_btn.setText(t("🖨 An ", "🖨 To ") + s.name.replace("UltiMaker ", ""))
            self.act_slicer.setText(t(f"🖨 An {s.name} übergeben (3D-Druck)", f"🖨 Pass to {s.name} (3D printing)"))
            tip = t(f"Modell als STL an {s.name} übergeben und dort für den 3D-Drucker vorbereiten",
                    f"Pass the model to {s.name} as STL and prepare it for the 3D printer there")
        else:
            self.print_btn.setText(t("🖨 3D-Druck", "🖨 3D print"))
            self.act_slicer.setText(t("🖨 Mit dem Standardprogramm für STL öffnen (3D-Druck)",
                                      "🖨 Open with the default program for STL (3D printing)"))
            tip = t("Modell als STL mit dem Standardprogramm für STL-Dateien öffnen",
                    "Open the model as STL with the default program for STL files")
        self.print_btn.setToolTip(tip + t(".\nPfeil: anderen Slicer wählen oder für den Lasercutter (SVG, DXF) speichern.",
                                          ".\nArrow: choose another slicer or save for the laser cutter (SVG, DXF)."))
        self.viewer.place_corner()

    def _fill_print_menu(self):
        m = self.print_menu
        m.clear()
        m.addSection(t("Modell an den Slicer übergeben", "Pass model to the slicer"))
        group = QActionGroup(m)
        cur = self.current_slicer()
        cur_key = cur.key if cur else slicer.SYSTEM
        entries = [(s.key, s.name + (f" {s.version}" if re.fullmatch(r"[\d.]+", s.version or "") else ""), s.pfad)
                   for s in self.slicers]
        own = slicer.eigener(self.cfg.get("slicer_path", ""))
        if own:
            entries.append((slicer.EIGENES, t(f"{own.name} (selbst gewählt)", f"{own.name} (chosen by you)"), own.pfad))
        if not self.slicers:
            m.addAction(t("Kein Slicer gefunden", "No slicer found")).setEnabled(False)
        entries.append((slicer.SYSTEM, t("Standardprogramm für STL-Dateien",
                                         "Default program for STL files"), t("Das Programm, das sich beim Doppelklick "
                                                                            "auf eine STL-Datei öffnet",
                                                                             "The program that opens when you "
                                                                             "double-click an STL file")))
        for key, text, tip in entries:
            a = m.addAction(text, lambda k=key: self.send_to_slicer(k))
            a.setCheckable(True)
            a.setChecked(key == cur_key)
            a.setToolTip(tip)
            group.addAction(a)
        m.addAction(t("Anderes Programm wählen …", "Choose another program …"), self.choose_slicer_program)
        m.addSeparator()
        m.addAction(t("🔎 Druck-Check: Passt das Teil auf den Drucker? …", "🔎 Print check: will the part print well? …"),
                    lambda: self.open_druckcheck())
        m.addAction(t("Ordner „3D-Druck“ öffnen",
                      "Open folder “3D-Print”"), lambda: self._open_folder(self.work_dir / SLICER_ORDNER))
        m.addAction(t("Slicer neu suchen", "Search for slicers again"), self._detect_slicers)
        m.addSeparator()
        m.addAction(t("✂ Für den Lasercutter (SVG, DXF) …",
                      "✂ For the laser cutter (SVG, DXF) …"), lambda: self.open_laser())

    def _open_folder(self, folder: Path):
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def _model_is_current(self, what: str) -> bool:
        """Passt das berechnete Modell zum Code im Editor? Sonst nachfragen."""
        st = self.st
        ok, res = st.last_ok, st.last_result
        changed = (ok.code.strip() != self.editor.toPlainText().strip() or
                   bool(res and not res.ok and not res.cancelled))
        if not changed or self.selbsttest:
            return True
        answer = QMessageBox.question(
            self, APP, t("Der Code wurde nach der letzten Berechnung geändert oder enthält einen Fehler.\n\n"
                         f"Verwendet wird das zuletzt berechnete Modell aus der 3D-Ansicht. Trotzdem {what}?",
                         "The code was changed after the last build or contains an error.\n\nThe model built last, "
                         f"as shown in the 3D view, will be used. {what[:1].upper()}{what[1:]} anyway?"))
        return answer == QMessageBox.StandardButton.Yes

    def _copy_for(self, src: Path, folder: str, ext: str) -> Path | None:
        """Datei in einen Unterordner des Arbeitsordners kopieren (Name wie die Konstruktion)."""
        d = self.work_dir / folder
        d.mkdir(parents=True, exist_ok=True)
        target = d / f"{self._export_base()}{ext}"
        try:
            shutil.copyfile(src, target)
        except OSError:                    # z. B. im Slicer noch geöffnet und gesperrt
            target = d / f"{self._export_base()}_{time.strftime('%H%M%S')}{ext}"
            try:
                shutil.copyfile(src, target)
            except OSError as exc:
                QMessageBox.warning(self, APP, t(f"Die Datei konnte nicht gespeichert werden:\n\n{exc}",
                                                 f"The file could not be saved:\n\n{exc}"))
                return None
        return target

    def _has_model(self) -> bool:
        ok = self.st.last_ok
        return bool(ok and ok.stl_path and ok.stl_path.exists())

    def send_to_slicer(self, choice: str | None = None):
        """Modell als STL in den Slicer geben. choice: Slicer wählen und merken (Menü am Knopf)."""
        if choice is not None and choice != self.cfg.get("slicer", ""):
            self.cfg["slicer"] = choice
            save_config(self.cfg)
            self._update_print_button()
        if not self._has_model():
            if choice is not None:
                s = self.current_slicer()
                self._status(t(f"Eingestellt: {s.name if s else 'Standardprogramm für STL-Dateien'}. "
                               "Erst ein Modell berechnen.",
                               f"Set to: {s.name if s else 'default program for STL files'}. Build a model first."), 6000)
            else:
                QMessageBox.information(self, APP, t("Es gibt noch kein berechnetes Modell.\n\n"
                                                     "Erst mit ▶ Berechnen ein Modell erzeugen, dann an den Slicer geben.",
                                                     "No model has been built yet.\n\nCreate a model with ▶ Build "
                                                     "first, then pass it to the slicer."))
            return
        if not self._model_is_current(t("an den Slicer übergeben", "Pass it to the slicer")):
            return
        if self.cfg.get("druckcheck", True) and not self.selbsttest:
            verbrauch = self._pruefe_vor_slicer()
            if verbrauch is None:                 # Das Fenster Druck-Check ist offen; dort geht es weiter
                return
            self._open_in_slicer(verbrauch)
        else:
            self._open_in_slicer()

    # -- Druck-Check
    def _druck_geometrie(self) -> druckcheck.Geometrie:
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            return druckcheck.untersuche(laser.lade_stl(self.st.last_ok.stl_path))
        finally:
            QApplication.restoreOverrideCursor()

    def _pruefe_vor_slicer(self) -> str | None:
        """Gewicht und Filament als Text, wenn alles passt. None: Es gibt Warnungen (oder der Drucker ist noch nicht
        eingestellt), das Fenster ist offen. Ein Fehler im Check hält den Slicer nie auf."""
        try:
            if self.st.last_ok.stl_path.stat().st_size > DRUCKCHECK_MAX:
                return t("Druck-Check ausgelassen: sehr großes Modell", "print check skipped: very large model")
            g = self._druck_geometrie()
            e = druckcheck.Einstellung.aus_config(self.cfg)
            r = druckcheck.bewerte(g, e)
        except (OSError, laser.LaserFehler):
            return ""
        except Exception:                         # Fehler im Programm: melden wie immer, aber den Slicer öffnen
            sys.excepthook(*sys.exc_info())
            return ""
        if r.warnungen or not self.cfg.get("druckbett"):
            self._zeige_druckcheck(g)
            return None
        return druckcheck.verbrauch_text(r, e)

    def open_druckcheck(self) -> DruckDialog | None:
        """Menü: Datei → Druck-Check und Pfeil am Knopf 🖨."""
        if not self._has_model():
            QMessageBox.information(self, APP, t("Es gibt noch kein berechnetes Modell.\n\n"
                                                 "Erst mit ▶ Berechnen ein Modell erzeugen.",
                                                 "No model has been built yet.\n\nCreate a model with ▶ Build "
                                                 "first."))
            return None
        if not self._model_is_current(t("prüfen", "Check it")):
            return None
        try:
            return self._zeige_druckcheck(self._druck_geometrie())
        except (OSError, laser.LaserFehler) as exc:
            QMessageBox.warning(self, APP, t(f"Das Modell konnte nicht gelesen werden:\n\n{exc}",
                                             f"The model could not be read:\n\n{exc}"))
            return None

    def _zeige_druckcheck(self, g: druckcheck.Geometrie) -> DruckDialog:
        self.close_druckcheck()
        self.viewer.show_model()                  # nicht das FEM-Ergebnis: Dort sieht man die Markierung nicht
        s = self.current_slicer()
        dlg = self._druck_dlg = DruckDialog(self, self.st.file.stem if self.st.file else "", g, self.cfg, s.name if s else "", self.viewer)
        dlg.an_slicer.connect(self._open_in_slicer)
        dlg.finished.connect(self._druckcheck_zu)
        dlg.show()
        # Neben die 3D-Ansicht stellen: über den Code, damit das Modell zu sehen bleibt
        ecke = self.tabs.mapToGlobal(QPoint(0, 0))
        platz = self.screen().availableGeometry()
        dlg.move(max(platz.left(), min(ecke.x(), platz.right() - dlg.frameGeometry().width())),
                 max(platz.top(), min(ecke.y(), platz.bottom() - dlg.frameGeometry().height())))
        return dlg

    def close_druckcheck(self):
        """Neues Modell oder anderer Reiter: Die Hinweise gelten nicht mehr."""
        if self._druck_dlg is not None:
            self._druck_dlg.close()

    def _druckcheck_zu(self):
        self._druck_dlg = None
        if "_config_error" not in self.cfg:
            save_config(self.cfg)

    def _open_in_slicer(self, verbrauch: str = ""):
        if not self._has_model():
            return
        zusatz = f"  ·  {verbrauch}" if verbrauch else ""
        target = self._copy_for(self.st.last_ok.stl_path, SLICER_ORDNER, ".stl")
        if target is None:
            return
        s = self.current_slicer()
        if s is None:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(target))):
                QMessageBox.warning(self, APP, t("Für STL-Dateien ist auf diesem Rechner kein Programm eingestellt.\n\n"
                                                 "Bitte einen Slicer installieren (zum Beispiel PrusaSlicer, UltiMaker "
                                                 "Cura, Bambu Studio, Creality Print oder FlashPrint) oder über den "
                                                 "Pfeil neben dem Knopf „Anderes Programm wählen …“.",
                                                 "No program is set for STL files on this computer.\n\nPlease "
                                                 "install a slicer (for example PrusaSlicer, UltiMaker Cura, Bambu "
                                                 "Studio, Creality Print or FlashPrint) or use the arrow next to "
                                                 "the button: “Choose another program …”."))
                return
            self._status(t(f"Mit dem Standardprogramm geöffnet: {target}",
                           f"Opened with the default program: {target}") + zusatz, 10000)
            return
        try:
            slicer.oeffne(s, target)
        except OSError as exc:
            QMessageBox.warning(self, APP, t(f"{s.name} konnte nicht gestartet werden:\n{s.pfad}\n\n{exc}",
                                             f"{s.name} could not be started:\n{s.pfad}\n\n{exc}"))
            return
        self._status(t(f"{s.name} wird geöffnet: {target}", f"Opening {s.name}: {target}") + zusatz, 10000)

    def choose_slicer_program(self):
        if IS_WIN:
            start, filt = os.environ.get("ProgramFiles", "C:\\"), t("Programme (*.exe)", "Programs (*.exe)")
        elif IS_MAC:
            start, filt = "/Applications", t("Programme (*.app)", "Programs (*.app)")
        else:
            start, filt = "/usr/bin", t("Alle Dateien (*)", "All files (*)")
        path, _ = QFileDialog.getOpenFileName(self, t("Slicer-Programm wählen", "Choose slicer program"), start, filt)
        if path:
            self.cfg["slicer_path"] = path
            self.send_to_slicer(slicer.EIGENES)

    def open_laser(self, target: Path | None = None) -> list[Path] | None:
        """Fenster „Für den Lasercutter“. target: ohne Rückfragen als SVG und DXF speichern (Selbsttest)."""
        if not self._has_model():
            QMessageBox.information(self, APP, t("Es gibt noch kein berechnetes Modell.\n\n"
                                                 "Erst mit ▶ Berechnen ein Modell erzeugen.",
                                                 "No model has been built yet.\n\nCreate a model with ▶ Build "
                                                 "first."))
            return None
        if target is None and not self._model_is_current(t("die Zeichnung erstellen", "Create the drawing")):
            return None
        try:
            dlg = LaserDialog(self, self.st.last_ok.stl_path, self._export_base(), self.work_dir / "Laser")
        except (OSError, laser.LaserFehler) as exc:
            QMessageBox.warning(self, APP, t(f"Das Modell konnte nicht gelesen werden:\n\n{exc}",
                                             f"The model could not be read:\n\n{exc}"))
            return None
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        if target is not None:
            try:
                return dlg.speichern(target, "beide")
            finally:
                dlg.close()
        dlg.exec()
        return dlg.gespeichert

    def open_zeichnung(self, target: Path | None = None) -> Path | None:
        """Fenster „Technische Zeichnung“. target: ohne Rückfragen als PDF speichern (Selbsttest)."""
        if not self._has_model():
            QMessageBox.information(self, APP, t("Es gibt noch kein berechnetes Modell.\n\n"
                                                 "Erst mit ▶ Berechnen ein Modell erzeugen.",
                                                 "No model has been built yet.\n\nCreate a model with ▶ Build "
                                                 "first."))
            return None
        if target is None and not self._model_is_current(t("die Zeichnung erstellen", "Create the drawing")):
            return None
        ok = self.st.last_ok
        fc = self.tool_map()["freecad"]
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            dlg = ZeichnungDialog(self, ok.stl_path, self._export_base(), self.work_dir / t("Zeichnung", "Drawing"),
                                  step=ok.step_path, freecad=fc.cmd if fc.ok else None,
                                  arbeit=self.render_dir / "zeichnung", warten=target is not None)
        except (OSError, laser.LaserFehler, zeichnung.ZeichnungFehler) as exc:
            QMessageBox.warning(self, APP, t(f"Das Modell konnte nicht gelesen werden:\n\n{exc}",
                                             f"The model could not be read:\n\n{exc}"))
            return None
        finally:
            QApplication.restoreOverrideCursor()
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        if target is not None:
            try:
                return dlg.speichern(target)
            finally:
                dlg.close()
        dlg.exec()
        return dlg.gespeichert

    def push_to_onshape(self):
        if self.mode_key == "onshape":
            self.open_onshape()
            return
        res = self.st.last_ok
        if not res or not res.stl_path:
            QMessageBox.information(self, APP, t("Bitte zuerst ein Modell berechnen.", "Please build a model first."))
            return
        if not self.onshape.configured:
            if QMessageBox.question(self, APP, t("Für Onshape wird ein API-Schlüssel gebraucht.\n\n"
                                      "Jetzt die Einstellungen öffnen?",
                                                 "Onshape needs an API key.\n\nOpen the settings now?")) == QMessageBox.StandardButton.Yes:
                self.open_settings()
            return
        src = res.step_path if res.step_path and res.step_path.exists() else res.stl_path
        kind = (t("STEP – in Onshape ein echtes Volumenmodell mit Flächen und Kanten",
                  "STEP – in Onshape a real solid model with faces and edges") if src.suffix == ".step" else
                t("STL – in Onshape ein Netzkörper aus Dreiecken: ansehen, messen, in Baugruppen nutzen, "
                  "aber nicht mit Features bearbeiten. Echte Flächen liefern die Reiter FreeCAD und SolidCraft (STEP).",
                  "STL – in Onshape a mesh body made of triangles: you can view it, measure it and use it in "
                  "assemblies, but not edit it with features. The FreeCAD and SolidCraft tabs give you real faces "
                  "(STEP)."))
        if QMessageBox.question(
                self, APP, t(f"Das aktuelle Modell wird in dein Onshape-Dokument „NIT-CAD“ importiert.\n\n"
                             f"Format: {kind}\n\nKosten: etwa 4–10 API-Aufrufe (Kontingent Education: 2.500 pro Jahr)."
                             f"\n\nJetzt senden?",
                             "The current model will be imported into your Onshape document “NIT-CAD”.\n\nFormat: "
                             f"{kind}\n\nCost: about 4–10 API calls (Education quota: 2,500 per year).\n\nSend it "
                             "now?")) != QMessageBox.StandardButton.Yes:
            return
        up_dir = self.data_dir / "upload"
        up_dir.mkdir(exist_ok=True)
        target = up_dir / f"{self._export_base()}{src.suffix}"
        shutil.copyfile(src, target)
        self._status(t("Sende an Onshape … (Import dauert einige Sekunden)",
                       "Sending to Onshape … (the import takes a few seconds)"), 0)
        self.onshape.push(target)

    def _on_pushed(self, r: dict):
        self._update_actions()
        if not r.get("ok"):
            self._status(t("Onshape-Import fehlgeschlagen", "Onshape import failed"), 6000)
            QMessageBox.warning(self, APP, t(f"Onshape-Import fehlgeschlagen:\n{r.get('error')}",
                                             f"Onshape import failed:\n{r.get('error')}"))
            return
        self._status(t("In Onshape importiert.", "Imported into Onshape."), 6000)
        if QMessageBox.question(self, APP, t("Das Modell ist in Onshape angekommen.\n\nIm Browser öffnen?",
                                             "The model has arrived in Onshape.\n\nOpen it in the browser?")) \
                == QMessageBox.StandardButton.Yes:
            QDesktopServices.openUrl(QUrl(r["url"]))

    def open_onshape(self):
        res = self.states["onshape"].last_result
        url = (res.onshape_url if res and res.onshape_url else "") or self.onshape.client.doc_url()
        if url:
            QDesktopServices.openUrl(QUrl(url))
        else:
            self._status(t("Es gibt noch kein Onshape-Dokument von NIT-CAD.",
                           "There is no Onshape document from NIT-CAD yet."), 4000)
