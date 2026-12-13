"""Das Modell weitergeben: in FreeCAD oder SolidCraft öffnen, nach Onshape senden, an den Slicer des
3D-Druckers übergeben (Knopf 🖨), für den Lasercutter speichern und als technische Zeichnung (PDF)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QActionGroup, QDesktopServices
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

import laser
import slicer
import solidcraft
import zeichnung
from config import IS_MAC, IS_WIN, NO_WINDOW, save_config
from fenster_basis import APP
from laser_dialog import LaserDialog
from zeichnung_dialog import ZeichnungDialog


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
            return False, problem[1] if problem else "SolidCraft wurde nicht gefunden."
        src = self.render_dir / "export_solidcraft.json"
        src.write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            r = subprocess.run([*tool.cmd, "run", str(src), *args], capture_output=True, text=True,
                               timeout=self.renderer.timeout_s, creationflags=NO_WINDOW,
                               encoding="utf-8", errors="replace", cwd=str(self.render_dir))
        except subprocess.TimeoutExpired:
            return False, "Zeitüberschreitung."
        finally:
            QApplication.restoreOverrideCursor()
        return r.returncode == 0, (r.stdout + r.stderr)[-800:]

    def open_in_solidcraft(self):
        """Konstruktion als SolidCraft-Design (.sc) speichern und in der Oberfläche öffnen."""
        ok = self.states["solidcraft"].last_ok
        tool = self.tool_map()["solidcraft"]
        if not ok:
            QMessageBox.information(self, APP, "Es gibt noch kein berechnetes SolidCraft-Modell.")
            return
        if not tool.gui:
            QMessageBox.warning(self, APP, "Die SolidCraft-Programmoberfläche wurde nicht gefunden.")
            return
        target_dir = self.work_dir / "SolidCraft"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{self._export_base()}.sc"
        done, msg = self._solidcraft_run(ok.code, "--save", str(target))
        if not done or not target.exists():
            QMessageBox.warning(self, APP, "Das SolidCraft-Design konnte nicht gespeichert werden:\n\n" + msg)
            return
        if IS_MAC and tool.gui.endswith(".app"):
            subprocess.Popen(["open", "-a", tool.gui, str(target)], start_new_session=True)
        elif IS_WIN:
            subprocess.Popen([tool.gui, str(target)], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        else:
            subprocess.Popen([tool.gui, str(target)], start_new_session=True)
        self._status(f"SolidCraft wird geöffnet: {target}", 6000)

    def open_in_freecad(self):
        ok = self.states["freecad"].last_ok
        gui = self.tools[2].gui if self.tools[2].ok else ""
        if not ok or not ok.fcstd_path or not ok.fcstd_path.exists():
            QMessageBox.information(self, APP, "Es gibt noch kein berechnetes FreeCAD-Modell.")
            return
        if not gui:
            QMessageBox.warning(self, APP, "Die FreeCAD-Programmoberfläche wurde nicht gefunden.")
            return
        target_dir = self.work_dir / "FreeCAD"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{self._export_base()}.FCStd"
        shutil.copyfile(ok.fcstd_path, target)
        if IS_WIN:
            subprocess.Popen([gui, str(target)], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        else:
            subprocess.Popen([gui, str(target)], start_new_session=True)
        self._status(f"FreeCAD wird geöffnet: {target}", 6000)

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
            self.print_btn.setText("🖨 An " + s.name.replace("UltiMaker ", ""))
            self.act_slicer.setText(f"🖨 An {s.name} übergeben (3D-Druck)")
            tip = f"Modell als STL an {s.name} übergeben und dort für den 3D-Drucker vorbereiten"
        else:
            self.print_btn.setText("🖨 3D-Druck")
            self.act_slicer.setText("🖨 Mit dem Standardprogramm für STL öffnen (3D-Druck)")
            tip = "Modell als STL mit dem Standardprogramm für STL-Dateien öffnen"
        self.print_btn.setToolTip(tip + ".\nPfeil: anderen Slicer wählen oder für den Lasercutter (SVG, DXF) speichern.")
        self.viewer.place_corner()

    def _fill_print_menu(self):
        m = self.print_menu
        m.clear()
        m.addSection("Modell an den Slicer übergeben")
        group = QActionGroup(m)
        cur = self.current_slicer()
        cur_key = cur.key if cur else slicer.SYSTEM
        entries = [(s.key, s.name + (f" {s.version}" if re.fullmatch(r"[\d.]+", s.version or "") else ""), s.pfad)
                   for s in self.slicers]
        own = slicer.eigener(self.cfg.get("slicer_path", ""))
        if own:
            entries.append((slicer.EIGENES, f"{own.name} (selbst gewählt)", own.pfad))
        if not self.slicers:
            m.addAction("Kein Slicer gefunden").setEnabled(False)
        entries.append((slicer.SYSTEM, "Standardprogramm für STL-Dateien", "Das Programm, das sich beim Doppelklick "
                                                                          "auf eine STL-Datei öffnet"))
        for key, text, tip in entries:
            a = m.addAction(text, lambda k=key: self.send_to_slicer(k))
            a.setCheckable(True)
            a.setChecked(key == cur_key)
            a.setToolTip(tip)
            group.addAction(a)
        m.addAction("Anderes Programm wählen …", self.choose_slicer_program)
        m.addSeparator()
        m.addAction("Ordner „3D-Druck“ öffnen", lambda: self._open_folder(self.work_dir / "3D-Druck"))
        m.addAction("Slicer neu suchen", self._detect_slicers)
        m.addSeparator()
        m.addAction("✂ Für den Lasercutter (SVG, DXF) …", lambda: self.open_laser())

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
            self, APP, "Der Code wurde nach der letzten Berechnung geändert oder enthält einen Fehler.\n\n"
                       f"Verwendet wird das zuletzt berechnete Modell aus der 3D-Ansicht. Trotzdem {what}?")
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
                QMessageBox.warning(self, APP, f"Die Datei konnte nicht gespeichert werden:\n\n{exc}")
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
                self._status(f"Eingestellt: {s.name if s else 'Standardprogramm für STL-Dateien'}. "
                             "Erst ein Modell berechnen.", 6000)
            else:
                QMessageBox.information(self, APP, "Es gibt noch kein berechnetes Modell.\n\n"
                                                   "Erst mit ▶ Berechnen ein Modell erzeugen, dann an den Slicer geben.")
            return
        if not self._model_is_current("an den Slicer übergeben"):
            return
        target = self._copy_for(self.st.last_ok.stl_path, "3D-Druck", ".stl")
        if target is None:
            return
        s = self.current_slicer()
        if s is None:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(target))):
                QMessageBox.warning(self, APP, "Für STL-Dateien ist auf diesem Rechner kein Programm eingestellt.\n\n"
                                               "Bitte einen Slicer installieren (zum Beispiel PrusaSlicer, UltiMaker "
                                               "Cura, Bambu Studio, Creality Print oder FlashPrint) oder über den "
                                               "Pfeil neben dem Knopf „Anderes Programm wählen …“.")
                return
            self._status(f"Mit dem Standardprogramm geöffnet: {target}", 10000)
            return
        try:
            slicer.oeffne(s, target)
        except OSError as exc:
            QMessageBox.warning(self, APP, f"{s.name} konnte nicht gestartet werden:\n{s.pfad}\n\n{exc}")
            return
        self._status(f"{s.name} wird geöffnet: {target}", 10000)

    def choose_slicer_program(self):
        if IS_WIN:
            start, filt = os.environ.get("ProgramFiles", "C:\\"), "Programme (*.exe)"
        elif IS_MAC:
            start, filt = "/Applications", "Programme (*.app)"
        else:
            start, filt = "/usr/bin", "Alle Dateien (*)"
        path, _ = QFileDialog.getOpenFileName(self, "Slicer-Programm wählen", start, filt)
        if path:
            self.cfg["slicer_path"] = path
            self.send_to_slicer(slicer.EIGENES)

    def open_laser(self, target: Path | None = None) -> list[Path] | None:
        """Fenster „Für den Lasercutter“. target: ohne Rückfragen als SVG und DXF speichern (Selbsttest)."""
        if not self._has_model():
            QMessageBox.information(self, APP, "Es gibt noch kein berechnetes Modell.\n\n"
                                               "Erst mit ▶ Berechnen ein Modell erzeugen.")
            return None
        if target is None and not self._model_is_current("die Zeichnung erstellen"):
            return None
        try:
            dlg = LaserDialog(self, self.st.last_ok.stl_path, self._export_base(), self.work_dir / "Laser")
        except (OSError, laser.LaserFehler) as exc:
            QMessageBox.warning(self, APP, f"Das Modell konnte nicht gelesen werden:\n\n{exc}")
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
            QMessageBox.information(self, APP, "Es gibt noch kein berechnetes Modell.\n\n"
                                               "Erst mit ▶ Berechnen ein Modell erzeugen.")
            return None
        if target is None and not self._model_is_current("die Zeichnung erstellen"):
            return None
        ok = self.st.last_ok
        fc = self.tool_map()["freecad"]
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            dlg = ZeichnungDialog(self, ok.stl_path, self._export_base(), self.work_dir / "Zeichnung",
                                  step=ok.step_path, freecad=fc.cmd if fc.ok else None,
                                  arbeit=self.render_dir / "zeichnung", warten=target is not None)
        except (OSError, laser.LaserFehler, zeichnung.ZeichnungFehler) as exc:
            QMessageBox.warning(self, APP, f"Das Modell konnte nicht gelesen werden:\n\n{exc}")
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
            QMessageBox.information(self, APP, "Bitte zuerst ein Modell berechnen.")
            return
        if not self.onshape.configured:
            if QMessageBox.question(self, APP, "Für Onshape wird ein API-Schlüssel gebraucht.\n\n"
                                    "Jetzt die Einstellungen öffnen?") == QMessageBox.StandardButton.Yes:
                self.open_settings()
            return
        src = res.step_path if res.step_path and res.step_path.exists() else res.stl_path
        kind = ("STEP – in Onshape ein echtes Volumenmodell mit Flächen und Kanten" if src.suffix == ".step" else
                "STL – in Onshape ein Netzkörper aus Dreiecken: ansehen, messen, in Baugruppen nutzen, "
                "aber nicht mit Features bearbeiten. Echte Flächen liefern die Reiter FreeCAD und SolidCraft (STEP).")
        if QMessageBox.question(
                self, APP, f"Das aktuelle Modell wird in dein Onshape-Dokument „NIT-CAD“ importiert.\n\n"
                           f"Format: {kind}\n\nKosten: etwa 4–10 API-Aufrufe (Kontingent Education: 2.500 pro Jahr)."
                           f"\n\nJetzt senden?") != QMessageBox.StandardButton.Yes:
            return
        up_dir = self.data_dir / "upload"
        up_dir.mkdir(exist_ok=True)
        target = up_dir / f"{self._export_base()}{src.suffix}"
        shutil.copyfile(src, target)
        self._status("Sende an Onshape … (Import dauert einige Sekunden)", 0)
        self.onshape.push(target)

    def _on_pushed(self, r: dict):
        self._update_actions()
        if not r.get("ok"):
            self._status("Onshape-Import fehlgeschlagen", 6000)
            QMessageBox.warning(self, APP, f"Onshape-Import fehlgeschlagen:\n{r.get('error')}")
            return
        self._status("In Onshape importiert.", 6000)
        if QMessageBox.question(self, APP, "Das Modell ist in Onshape angekommen.\n\nIm Browser öffnen?") \
                == QMessageBox.StandardButton.Yes:
            QDesktopServices.openUrl(QUrl(r["url"]))

    def open_onshape(self):
        res = self.states["onshape"].last_result
        url = (res.onshape_url if res and res.onshape_url else "") or self.onshape.client.doc_url()
        if url:
            QDesktopServices.openUrl(QUrl(url))
        else:
            self._status("Es gibt noch kein Onshape-Dokument von NIT-CAD.", 4000)
