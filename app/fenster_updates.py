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
from sprache import t


class UpdateMixin:
    """Teil von MainWindow (main.py); nutzt dessen Attribute."""

    def _auto_update_check(self):
        """Beim Start höchstens einmal am Tag nachsehen (im Hintergrund, Fehler bleiben still)."""
        if self.cfg.get("updates", "fragen") == "aus" or updater.install_kind() == "verteilt":
            return
        s = QSettings()
        if time.time() - float(s.value("update_last_check", 0) or 0) < 20 * 3600:
            return
        s.setValue("update_last_check", time.time())
        self.updater.check(manual=False)

    def check_updates_now(self):
        self._status(t("Suche nach einer neuen Version …", "Checking for a new version …"), 0)
        self.updater.check(manual=True)

    def _on_update_checked(self, upd: updater.Update | None, manual: bool, error: str):
        self._status("", 1)
        if upd is None:
            if manual:
                QMessageBox.information(self, APP, t(f"Die Suche nach Updates hat nicht geklappt:\n\n{error}",
                                                     f"Checking for updates did not work:\n\n{error}") if error
                                        else t(f"Du hast die neueste Version von NIT-CAD ({VERSION}).",
                                               f"You have the latest version of NIT-CAD ({VERSION})."))
            return
        if not manual and QSettings().value("update_skip", "", type=str) == upd.version:
            return
        if upd.kind == "verteilt":
            if manual:
                QMessageBox.information(self, APP, t(
                    f"NIT-CAD {upd.version} ist erschienen (du hast {VERSION}).\n\nAuf diesem Rechner verteilt die Schul-IT "
                    "neue Versionen. Bitte dort nachfragen.",
                    f"NIT-CAD {upd.version} has been released (you have {VERSION}).\n\nOn this computer, the school’s IT team "
                    "distributes new versions. Please ask them."))
            return
        if upd.kind == "git":
            text = (t(f"NIT-CAD {upd.version} ist erschienen. Dieser Ordner wurde mit git geholt – "
                      "zum Aktualisieren im Ordner „git pull“ ausführen.",
                      f"NIT-CAD {upd.version} has been released. This folder was fetched with git – to update, run "
                      "“git pull” in it."))
            if manual:
                QMessageBox.information(self, APP, text)
            else:
                self._status(text, 20000)
            return
        if self._update_ready and self._update_ready[0].version == upd.version:
            if manual:
                QMessageBox.information(self, APP, t(f"NIT-CAD {upd.version} ist schon geladen und wird beim Schließen "
                                          "eingespielt.",
                                                     f"NIT-CAD {upd.version} has already been downloaded and will "
                                                     "be installed when you close the program."))
            return
        needs_admin = upd.kind == "installer" and updater.for_all_users() and not updater.is_admin()
        if self.cfg.get("updates") == "automatisch" and not manual and not needs_admin:
            self._update_now = False
            self._status(t(f"Lade NIT-CAD {upd.version} im Hintergrund …",
                           f"Downloading NIT-CAD {upd.version} in the background …"), 6000)
            self.updater.fetch(upd)
            return
        self._ask_update(upd, needs_admin)

    def _ask_update(self, upd: updater.Update, needs_admin: bool):
        box = QMessageBox(self)
        box.setWindowTitle("Update")
        box.setIcon(QMessageBox.Icon.Information)
        box.setTextFormat(Qt.TextFormat.RichText)
        if upd.kind == "installer":
            how = (t("Der Installer wird geladen und spielt die neue Version ein. NIT-CAD startet danach neu.",
                     "The installer will be downloaded and will install the new version. NIT-CAD then restarts."))
            if needs_admin:
                how += (t("<br><br><b>NIT-CAD ist für alle Benutzer installiert.</b> Zum Einspielen sind "
                          "Administratorrechte nötig – sonst bitte die Schul-IT fragen.",
                          "<br><br><b>NIT-CAD is installed for all users.</b> Installing the update needs "
                          "administrator rights – if you do not have them, please ask your school’s IT team."))
        else:
            how = (t("Die Programmdateien werden ersetzt; Einstellungen, Verlauf und CAD-Programme bleiben. "
                     "Eine Sicherung des alten Stands kommt in den Benutzerordner. NIT-CAD startet danach neu.",
                     "The program files will be replaced; settings, history and CAD programs stay. A backup of the "
                     "old version is put into the user folder. NIT-CAD then restarts."))
        box.setText(t(f"<b>NIT-CAD {upd.version} ist erschienen</b> (du hast {VERSION}).<br><br>{how}<br><br>"
                      f"<a href='{upd.page}'>Was ist neu?</a>",
                      f"<b>NIT-CAD {upd.version} has been released</b> (you have "
                      f"{VERSION}).<br><br>{how}<br><br><a href='{upd.page}'>What’s new?</a>"))
        b_now = box.addButton(t("Jetzt aktualisieren", "Update now"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(t("Später", "Later"), QMessageBox.ButtonRole.RejectRole)
        b_skip = box.addButton(t("Diese Version überspringen",
                                 "Skip this version"), QMessageBox.ButtonRole.DestructiveRole)
        box.exec()
        if box.clickedButton() is b_skip:
            QSettings().setValue("update_skip", upd.version)
        elif box.clickedButton() is b_now:
            self._update_now = True
            self._update_progress = QProgressDialog(t(f"Lade NIT-CAD {upd.version} …",
                                                      f"Downloading NIT-CAD {upd.version} …"), t("Abbrechen",
                                                                                       "Cancel"), 0, 100, self)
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
            QMessageBox.warning(self, APP, t(f"Das Update konnte nicht geladen werden:\n\n{msg}",
                                             f"The update could not be downloaded:\n\n{msg}"))
        else:
            self._status(t(f"Update konnte nicht geladen werden: {msg}",
                           f"Update could not be downloaded: {msg}"), 10000)

    def _on_update_downloaded(self, upd: updater.Update, path: str):
        self._close_update_progress()
        self._update_ready = (upd, Path(path))
        if not self._update_now:
            self._status(t(f"NIT-CAD {upd.version} ist geladen und wird beim Schließen eingespielt.",
                           f"NIT-CAD {upd.version} has been downloaded and will be installed when you close the "
                           "program."), 15000)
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
                QMessageBox.warning(self, APP, t(f"Das Update konnte nicht eingespielt werden:\n\n{exc}",
                                                 f"The update could not be installed:\n\n{exc}"))
            return False
        return True

    def _apply_ready_update(self):
        """Beim Schließen: ein im Hintergrund geladenes Update einspielen (Neustart nur nach einem Sprachwechsel)."""
        if self._update_ready:
            self._install_update(restart=self.neustart)
            self._update_ready = None
            self.neustart = False         # erledigt schon das Update
