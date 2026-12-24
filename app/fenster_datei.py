"""📁 Datei: Neu, Öffnen, Speichern, Exportieren (STL, 3MF, STEP, FCStd) und das Abgabe-Paket."""
from __future__ import annotations

import html
import shutil
import subprocess
import time
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox

import abgabe
import laser
import solidcraft
import zeichnung
from abgabe_dialog import AbgabeDialog
from codeutil import detect_mode
from config import NO_WINDOW
from fenster_basis import APP, png_bytes
from modes import BY_KEY, MODES
from sprache import t


class DateiMixin:
    """Teil von MainWindow (main.py); nutzt dessen Attribute."""

    def _export_base(self) -> str:
        return self.st.file.stem if self.st.file else t(f"modell_{time.strftime('%Y%m%d-%H%M%S')}",
                                                        f"model_{time.strftime('%Y%m%d-%H%M%S')}")

    def _update_title(self, modified=False):
        f = self.st.file
        name = f.name if f else t("unbenannt", "untitled")
        self.setWindowTitle(f"{APP} – {self.mode.title} – {name}{' *' if modified and f else ''}")

    def new_file(self):
        self.editor.set_code("")
        self._show_change_bar()
        st = self.st
        st.file, st.last_result, st.last_ok = None, None, None
        st.unconfirmed, st.findings = False, []
        self._show_check_bar()
        self.viewer.clear()
        self.error_bar.hide()
        self._update_title()
        self._update_actions()

    def open_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self, t("Öffnen", "Open"), str(self.work_dir),
            t("CAD-Code (*.py *.fs *.FCMacro *.json *.scad);;",
              "CAD code (*.py *.fs *.FCMacro *.json *.scad);;") + ";;".join(m.file_filter for m in MODES) +
            t(";;Alle Dateien (*)", ";;All files (*)"))
        if path:
            self.open_file(Path(path))

    def open_file(self, path: Path):
        try:
            code = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            code = path.read_text(encoding="latin-1")
        ext = path.suffix.lower()
        key = {".scad": "scad", ".fs": "onshape", ".fcmacro": "freecad", ".json": "solidcraft"}.get(ext) or detect_mode(code)
        if key == "scad" and ext == ".py":
            key = "python"
        if key == "scad":
            self.offer_openscad(code)
            return
        self.set_mode(key)
        self.editor.set_code(code)
        self._show_change_bar()
        self.st.file = path
        self._update_title()
        if self._accept_code(key, code, "Datei") and self.mode.live:
            self.render_now("Datei")

    def save(self):
        f = self.st.file
        if f:
            f.write_text(self.editor.toPlainText(), encoding="utf-8")
            self._update_title()
            self._status(t(f"Gespeichert: {f}", f"Saved: {f}"), 4000)
        else:
            self.save_as()

    def save_as(self):
        path = self._save_text_as(self.editor.toPlainText(), self.mode_key)
        if path:
            self.st.file = path
            self._update_title()

    def _save_text_as(self, text: str, key: str) -> Path | None:
        m = BY_KEY.get(key, self.mode)
        path, _ = QFileDialog.getSaveFileName(self, t("Speichern unter",
                                                      "Save as"), str(self.work_dir / t(f"modell{m.ext}",
                                                                                             f"model{m.ext}")),
                                              m.file_filter)
        if not path:
            return None
        p = Path(path)
        p.write_text(text, encoding="utf-8")
        self._status(t(f"Gespeichert: {p}", f"Saved: {p}"), 4000)
        return p

    def export(self, fmt: str):
        res = self.st.last_ok
        if not res:
            QMessageBox.information(self, APP, t("Es gibt noch kein berechnetes Modell.",
                                                 "No model has been built yet."))
            return
        ext = {"fcstd": "FCStd"}.get(fmt, fmt)
        path, _ = QFileDialog.getSaveFileName(self, t(f"{fmt.upper()} exportieren", f"Export {fmt.upper()}"),
                                              str(self.work_dir / f"{self._export_base()}.{ext}"),
                                              f"{fmt.upper()} (*.{ext})")
        if not path:
            return
        ready = {"stl": res.stl_path, "step": res.step_path, "fcstd": res.fcstd_path}.get(fmt)
        if ready and ready.exists():
            shutil.copyfile(ready, path)
        elif fmt == "3mf" and res.lang == "solidcraft":
            done, msg = self._solidcraft_run(res.code, "--quiet", "--chord", solidcraft.CHORD_MM, "--out", path)
            if not done or not Path(path).exists():
                QMessageBox.warning(self, APP, t("Export fehlgeschlagen:\n", "Export failed:\n") + msg)
                return
        elif fmt == "3mf" and res.lang == "python":
            tool = self.renderer.tool_for(res.lang)
            src = self.render_dir / "export.py"
            src.write_text(res.code, encoding="utf-8")
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                r = subprocess.run([*tool.cmd, "-o", path, *tool.args, str(src)], capture_output=True,
                                   text=True, timeout=self.renderer.timeout_s, creationflags=NO_WINDOW,
                                   encoding="utf-8", errors="replace")
            finally:
                QApplication.restoreOverrideCursor()
            if not Path(path).exists():
                QMessageBox.warning(self, APP, t("Export fehlgeschlagen:\n",
                                                 "Export failed:\n") + (r.stdout + r.stderr)[-800:])
                return
        else:
            QMessageBox.information(self, APP, t(f"{fmt.upper()} gibt es in diesem Reiter nicht.",
                                                 f"{fmt.upper()} is not available in this tab."))
            return
        self._status(t(f"Exportiert: {path}", f"Exported: {path}"), 6000)

    def submission_notes(self) -> list[str]:
        """Hinweise für die Lehrkraft: passt das Modell zum Code?"""
        st, code = self.st, self.editor.toPlainText()
        ok, res = st.last_ok, st.last_result
        notes = []
        if st.unconfirmed:
            notes.append(t("Der Code wurde noch nicht ausgeführt (Freigabe mit ▶ Ausführen fehlt).",
                           "The code has not been run yet (approval with ▶ Run is missing)."))
        if res and not res.ok and not res.cancelled:
            notes.append(t("Der aktuelle Code lässt sich nicht berechnen (Fehlermeldung).",
                           "The current code cannot be built (error message)."))
        if not ok:
            notes.append(t("Es gibt noch kein berechnetes Modell – das Paket enthält nur den Code.",
                           "No model has been built yet – the package only contains the code."))
        elif ok.code.strip() != code.strip():
            notes.append(t("Der Code wurde nach der letzten erfolgreichen Berechnung geändert. Modell und Bild "
                           "zeigen die letzte berechnete Fassung.",
                           "The code was changed after the last successful build. Model and picture show the last "
                           "version that was built."))
        return notes

    def _zeichnung_fuer_abgabe(self, stl: Path, step: Path | None, values: dict) -> bytes | None:
        """Technische Zeichnung für das Abgabe-Paket (genaue Kanten aus FreeCAD, wenn es geht)."""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            z = zeichnung.aus_netz(laser.lade_stl(stl), values.get("aufgabe") or self._export_base())
            z.name, z.klasse = values.get("name", ""), values.get("klasse", "")
            fc = self.tool_map()["freecad"]
            if step and fc.ok:
                try:
                    zeichnung.freecad_einsetzen(z, zeichnung.freecad_kanten(fc.cmd, step,
                                                                            self.render_dir / "zeichnung"))
                except (zeichnung.ZeichnungFehler, OSError, ValueError):
                    pass                                 # dann eben die Kanten aus dem Netz
            return zeichnung.pdf_daten(z, zeichnung.anordnen(z))
        except (OSError, laser.LaserFehler, zeichnung.ZeichnungFehler) as exc:
            self._status(t(f"Technische Zeichnung nicht möglich: {exc}",
                           f"Technical drawing not possible: {exc}"), 8000)
            return None
        finally:
            QApplication.restoreOverrideCursor()

    def create_submission(self, target: Path | None = None, values: dict | None = None):
        """Abgabe-Paket (ZIP) für die Lehrkraft. target/values: ohne Rückfragen (Selbsttest)."""
        m, st = self.mode, self.st
        code = self.editor.toPlainText()
        if not code.strip():
            QMessageBox.information(self, APP, t(f"Im Reiter {m.title} steht noch kein Code.",
                                                 f"There is no code in the {m.title} tab yet."))
            return
        ok = st.last_ok
        stl = ok.stl_path if ok and ok.stl_path and ok.stl_path.exists() else None
        step = ok.step_path if ok and ok.step_path and ok.step_path.exists() else None
        versions = [v for v in self.history.versions if v.lang == self.mode_key]
        notes = self.submission_notes()
        if values is None:
            dlg = AbgabeDialog(self, m.title, bool(stl), bool(step), len(versions), notes)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return
            values = dlg.values()
        a = abgabe.Abgabe(name=values["name"], klasse=values.get("klasse", ""), aufgabe=values.get("aufgabe", ""),
                          kommentar=values.get("kommentar", ""), reiter=m.title, lang=self.mode_key, code=code,
                          masse=list(st.stats.get("size") or []) if ok else [],
                          volumen=float(st.stats.get("volume") or 0) if ok else 0.0, hinweise=notes)
        if target is None:
            folder = self.work_dir / t("Abgaben", "Submissions")
            folder.mkdir(parents=True, exist_ok=True)
            path, _ = QFileDialog.getSaveFileName(self, t("Abgabe-Paket speichern",
                                                          "Save submission package"), str(folder / abgabe.dateiname(a)),
                                                  t("ZIP-Datei (*.zip)", "ZIP file (*.zip)"))
            if not path:
                return
            target = Path(path)
        fassungen = []
        if values.get("verlauf"):
            for v in versions:
                tp = self.history.thumb_path(v)
                fassungen.append(abgabe.Fassung(v.nr, v.time, v.source, self.history.code_of(v),
                                                tp.read_bytes() if tp and tp.exists() else None, list(v.size)))

        zeichnung_pdf = None
        if values.get("zeichnung") and stl:
            zeichnung_pdf = self._zeichnung_fuer_abgabe(stl, step, values)

        def finish(png: bytes | None):
            try:
                abgabe.erstelle(target, a, stl=stl if values.get("stl") else None,
                                step=step if values.get("step") else None, bild=png, fassungen=fassungen,
                                protokoll=bool(values.get("protokoll")), zeichnung_pdf=zeichnung_pdf)
            except OSError as exc:
                QMessageBox.warning(self, APP, t(f"Das Abgabe-Paket konnte nicht gespeichert werden:\n\n{exc}",
                                                 f"The submission package could not be saved:\n\n{exc}"))
                return
            self._status(t(f"Abgabe-Paket gespeichert: {target}", f"Submission package saved: {target}"), 10000)
            if self.selbsttest:
                return
            box = QMessageBox(self)
            box.setWindowTitle(t("Abgabe-Paket", "Submission package"))
            box.setIcon(QMessageBox.Icon.Information)
            box.setText(t(f"<b>Abgabe-Paket gespeichert.</b><br><br>{html.escape(str(target))}<br><br>"
                          "Diese ZIP-Datei jetzt abgeben, zum Beispiel in Moodle hochladen.",
                          f"<b>Submission package saved.</b><br><br>{html.escape(str(target))}<br><br>Now hand in "
                          "this ZIP file, for example by uploading it to Moodle."))
            b_folder = box.addButton(t("Ordner öffnen", "Open folder"), QMessageBox.ButtonRole.ActionRole)
            box.addButton(QMessageBox.StandardButton.Ok)
            box.exec()
            if box.clickedButton() is b_folder:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(target.parent)))

        if values.get("bild") and ok:
            self.viewer.snapshot(lambda img: finish(None if img.isNull() else png_bytes(img, 1600, 1200)))
        else:
            finish(None)
