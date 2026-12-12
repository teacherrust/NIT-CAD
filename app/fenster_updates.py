"""Updates: beim Start nachsehen (höchstens einmal am Tag), fragen, laden und einspielen (siehe updater.py)."""
from __future__ import annotations

import time
from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QMessageBox, QProgressDialog

import updater
from config import ROOT
from fenster_basis import APP
from version import VERSION


class UpdateMixin:
    """Teil von MainWindow (main.py); nutzt dessen Attribute."""

    def _auto_update_check(self):
        """Beim Start höchstens einmal am Tag nachsehen (im Hintergrund, Fehler bleiben still)."""
        if self.cfg.get("updates", "fragen") == "aus":
            return
        s = QSettings()
        if time.time() - float(s.value("update_last_check", 0) or 0) < 20 * 3600:
            return
        s.setValue("update_last_check", time.time())
        self.updater.check(manual=False)

    def check_updates_now(self):
        self._status("Suche nach einer neuen Version …", 0)
        self.updater.check(manual=True)

    def _on_update_checked(self, upd: updater.Update | None, manual: bool, error: str):
        self._status("", 1)
        if upd is None:
            if manual:
                QMessageBox.information(self, APP, f"Die Suche nach Updates hat nicht geklappt:\n\n{error}" if error
                                        else f"Du hast die neueste Version von NIT-CAD ({VERSION}).")
            return
        if not manual and QSettings().value("update_skip", "", type=str) == upd.version:
            return
        if upd.kind == "git":
            text = (f"NIT-CAD {upd.version} ist erschienen. Dieser Ordner wurde mit git geholt – "
                    "zum Aktualisieren im Ordner „git pull“ ausführen.")
            if manual:
                QMessageBox.information(self, APP, text)
            else:
                self._status(text, 20000)
            return
        if self._update_ready and self._update_ready[0].version == upd.version:
            if manual:
                QMessageBox.information(self, APP, f"NIT-CAD {upd.version} ist schon geladen und wird beim Schließen "
                                        "eingespielt.")
            return
        needs_admin = upd.kind == "installer" and updater.for_all_users() and not updater.is_admin()
        if self.cfg.get("updates") == "automatisch" and not manual and not needs_admin:
            self._update_now = False
            self._status(f"Lade NIT-CAD {upd.version} im Hintergrund …", 6000)
            self.updater.fetch(upd)
            return
        self._ask_update(upd, needs_admin)

    def _ask_update(self, upd: updater.Update, needs_admin: bool):
        box = QMessageBox(self)
        box.setWindowTitle("Update")
        box.setIcon(QMessageBox.Icon.Information)
        box.setTextFormat(Qt.TextFormat.RichText)
        if upd.kind == "installer":
            how = ("Der Installer wird geladen und spielt die neue Version ein. NIT-CAD startet danach neu.")
            if needs_admin:
                how += ("<br><br><b>NIT-CAD ist für alle Benutzer installiert.</b> Zum Einspielen sind "
                        "Administratorrechte nötig – sonst bitte die Schul-IT fragen.")
        else:
            how = ("Die Programmdateien werden ersetzt; Einstellungen, Verlauf und CAD-Programme bleiben. "
                   "Eine Sicherung des alten Stands kommt in den Benutzerordner. NIT-CAD startet danach neu.")
        box.setText(f"<b>NIT-CAD {upd.version} ist erschienen</b> (du hast {VERSION}).<br><br>{how}<br><br>"
                    f"<a href='{upd.page}'>Was ist neu?</a>")
        b_now = box.addButton("Jetzt aktualisieren", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Später", QMessageBox.ButtonRole.RejectRole)
        b_skip = box.addButton("Diese Version überspringen", QMessageBox.ButtonRole.DestructiveRole)
        box.exec()
        if box.clickedButton() is b_skip:
            QSettings().setValue("update_skip", upd.version)
        elif box.clickedButton() is b_now:
            self._update_now = True
            self._update_progress = QProgressDialog(f"Lade NIT-CAD {upd.version} …", "Abbrechen", 0, 100, self)
            self._update_progress.setWindowTitle("Update")
            self._update_progress.setMinimumDuration(0)
            self._update_progress.canceled.connect(self.updater.cancel)
            self._update_progress.show()
            self.updater.fetch(upd)

    def _close_update_progress(self):
        if self._update_progress:
            self._update_progress.canceled.disconnect(self.updater.cancel)
            self._update_progress.close()
            self._update_progress = None

    def _on_update_progress(self, pct: int, text: str):
        if self._update_progress:
            self._update_progress.setValue(pct)
            self._update_progress.setLabelText(text)

    def _on_update_failed(self, msg: str):
        self._close_update_progress()
        if self._update_now:
            QMessageBox.warning(self, APP, f"Das Update konnte nicht geladen werden:\n\n{msg}")
        else:
            self._status(f"Update konnte nicht geladen werden: {msg}", 10000)

    def _on_update_downloaded(self, upd: updater.Update, path: str):
        self._close_update_progress()
        self._update_ready = (upd, Path(path))
        if not self._update_now:
            self._status(f"NIT-CAD {upd.version} ist geladen und wird beim Schließen eingespielt.", 15000)
            return
        if not self._install_update(restart=True):
            return
        self._update_ready = None
        self.close()

    def _install_update(self, restart: bool) -> bool:
        """Geladenes Update einspielen: Installer starten bzw. Dateien ersetzen."""
        upd, path = self._update_ready
        try:
            if upd.kind == "installer":
                updater.run_installer(path, start_after=restart)
            else:
                backup = self.data_dir / "update-sicherung" / VERSION
                updater.apply_source(path, ROOT, backup)
                if restart:
                    updater.restart()
        except Exception as exc:       # Dateien gesperrt, kein Platz … – NIT-CAD läuft weiter
            if restart:
                QMessageBox.warning(self, APP, f"Das Update konnte nicht eingespielt werden:\n\n{exc}")
            return False
        return True

    def _apply_ready_update(self):
        """Beim Schließen: ein im Hintergrund geladenes Update einspielen (ohne Neustart)."""
        if self._update_ready:
            self._install_update(restart=False)
            self._update_ready = None
