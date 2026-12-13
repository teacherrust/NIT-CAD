"""Fenster ⚙ Optionen: Chat-Adresse, Arbeitsordner, Programme, Darstellung, Updates, Sicherheit, Onshape."""
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QGroupBox,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget)

import theme
from config import CHAT_PRESETS, IS_MAC, IS_WIN, ToolInfo
from fenster_basis import APP
from version import VERSION

if TYPE_CHECKING:
    from main import MainWindow


class SettingsDialog(QDialog):
    def __init__(self, win: "MainWindow"):
        super().__init__(win)
        self.win = win
        cfg = win.cfg
        self.setWindowTitle("Einstellungen")
        self.setMinimumWidth(680)
        lay = QVBoxLayout(self)

        form = QFormLayout()
        chat_row = QWidget()
        cl = QHBoxLayout(chat_row)
        cl.setContentsMargins(0, 0, 0, 0)
        self.url = QLineEdit(cfg.get("chat_url", ""))
        self.url.setPlaceholderText("https://… (Adresse des KI-Chats)")
        cl.addWidget(self.url, 1)
        for name, url, tip in CHAT_PRESETS:   # ein Klick trägt die fertige Adresse ein
            b = QPushButton(name)
            b.setToolTip(f"{tip}\n{url}")
            b.clicked.connect(lambda _=False, u=url: self.url.setText(u))
            cl.addWidget(b)
        form.addRow("KI-Chat-Adresse:", chat_row)
        o, p, f, sc = win.tools
        self.scad = self._path_row(form, "OpenSCAD:", cfg.get("openscad_path", ""), o)
        self.pyscad = self._path_row(form, "PythonSCAD:", cfg.get("pythonscad_path", ""), p)
        self.freecad = self._path_row(form, "FreeCAD:", cfg.get("freecad_path", ""), f)
        self.solidcraft = self._path_row(form, "SolidCraft:", cfg.get("solidcraft_path", ""), sc)
        self.work = QLineEdit(cfg.get("work_dir", ""))
        self.work.setPlaceholderText("leer = Dokumente\\NIT-CAD")
        form.addRow("Arbeitsordner:", self.work)
        lay.addLayout(form)

        # --- Darstellung
        look = QGroupBox("Darstellung")
        ll = QFormLayout(look)
        self.theme = QComboBox()
        system = "Windows" if IS_WIN else ("macOS" if IS_MAC else "das System")
        for key, text in (("auto", f"Automatisch (wie {system})"), ("light", "Hell"), ("dark", "Dunkel")):
            self.theme.addItem(text, key)
        self.theme.setCurrentIndex(max(0, self.theme.findData(cfg.get("theme", "auto"))))
        ll.addRow("Farben:", self.theme)
        self.web_dark = QCheckBox("Im Dunkelmodus auch KI-Chat und Webseiten abdunkeln")
        self.web_dark.setChecked(bool(cfg.get("web_dark", True)))
        self.web_dark.setToolTip("Der eingebaute Browser dunkelt Webseiten ohne eigenen Dunkelmodus selbst ab. "
                                 "Ist dabei etwas schlecht lesbar, den Haken entfernen.")
        ll.addRow(self.web_dark)
        lay.addWidget(look)

        # --- Updates
        upd = QGroupBox("Updates")
        ul = QHBoxLayout(upd)
        self.updates = QComboBox()
        for key, text in (("fragen", "Neue Version melden und fragen (empfohlen)"),
                          ("automatisch", "Automatisch laden und beim Schließen einspielen"),
                          ("aus", "Nicht nach Updates suchen")):
            self.updates.addItem(text, key)
        self.updates.setCurrentIndex(max(0, self.updates.findData(cfg.get("updates", "fragen"))))
        self.updates.setToolTip("NIT-CAD schaut höchstens einmal am Tag auf GitHub nach einer neuen Version.")
        b_now = QPushButton("Jetzt suchen")
        b_now.clicked.connect(win.check_updates_now)
        ul.addWidget(QLabel(f"Version {VERSION}:"))
        ul.addWidget(self.updates, 1)
        ul.addWidget(b_now)
        lay.addWidget(upd)

        # --- Sicherheit (für Lehrkräfte)
        sec = QGroupBox("Sicherheit (für Lehrkräfte – die Voreinstellung ist die sichere)")
        sl = QVBoxLayout(sec)
        warum = QLabel(
            "<b>Empfehlung: beide Kästchen leer lassen.</b> PythonSCAD- und FreeCAD-Skripte sind echtes Python. "
            "Sie dürfen auf diesem Rechner alles, was das angemeldete Konto darf: Dateien löschen, Programme "
            "starten, Daten ins Internet schicken. Eine KI kann sich irren, und ein eingefügter Text oder eine "
            "Webseite kann ihr schädlichen Code unterschieben. Der Klick auf „▶ Ausführen“ gibt den Lernenden einen "
            "Moment zum Hinschauen, und die Prüfung markiert auffällige Befehle rot. Die SolidCraft-Datei-Befehle "
            "braucht eine Konstruktion nie, denn Speichern und Exportieren erledigt NIT-CAD selbst.")
        warum.setWordWrap(True)
        theme.style(warum, "color:$muted;")
        sl.addWidget(warum)
        self.py_auto = QCheckBox("PythonSCAD und FreeCAD: Code aus Chat und Browser sofort ausführen "
                                 "(sonst erst nach Klick auf ▶ Ausführen)")
        self.py_auto.setChecked(bool(cfg.get("python_auto_run", False)))
        self.py_auto.setToolTip("Python-Code kann alles, was das angemeldete Konto darf (Dateien löschen, Programme "
                                "starten). Auffälliger Code wird auch mit diesem Haken nie automatisch ausgeführt.")
        self.sc_files = QCheckBox("SolidCraft: Datei-Befehle erlauben (file.…, doc.…, settings.…, plugin.…)")
        self.sc_files.setChecked(bool(cfg.get("solidcraft_allow_files", False)))
        self.sc_files.setToolTip("Gesperrt, weil ein KI-Skript damit Dateien überschreiben oder SolidCraft "
                                 "dauerhaft verstellen könnte. Speichern und Exportieren erledigt NIT-CAD selbst.")
        sl.addWidget(self.py_auto)
        sl.addWidget(self.sc_files)
        lay.addWidget(sec)

        # --- Onshape
        box = QGroupBox("Onshape (API-Schlüssel des angemeldeten Benutzers)")
        bl = QFormLayout(box)
        info = QLabel('Schlüssel erzeugen: in Onshape anmelden → <a href="https://dev-portal.onshape.com/keys">'
                      'dev-portal.onshape.com/keys</a> → „Create new API key“ (Rechte: Lesen, Schreiben, Löschen). '
                      f'Die Schlüssel werden {win.onshape_store.storage_note()}.')
        info.setWordWrap(True)
        info.setOpenExternalLinks(True)
        bl.addRow(info)
        has = win.onshape_store.keys() is not None
        self.access = QLineEdit()
        self.access.setPlaceholderText("gespeichert – leer lassen = unverändert" if has else "Access Key")
        self.secret = QLineEdit()
        self.secret.setEchoMode(QLineEdit.EchoMode.Password)
        self.secret.setPlaceholderText("gespeichert – leer lassen = unverändert" if has else "Secret Key")
        bl.addRow("Access Key:", self.access)
        bl.addRow("Secret Key:", self.secret)
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 0, 0, 0)
        b_test = QPushButton("Verbindung testen (1 Aufruf)")
        b_test.clicked.connect(self._test)
        b_del = QPushButton("Schlüssel löschen")
        b_del.clicked.connect(self._delete)
        b_reset = QPushButton("Neues Onshape-Dokument anlegen")
        b_reset.setToolTip("Beim nächsten Berechnen wird ein neues Onshape-Dokument angelegt.")
        b_reset.clicked.connect(self._reset)
        rl.addWidget(b_test)
        rl.addWidget(b_del)
        rl.addWidget(b_reset)
        rl.addStretch(1)
        bl.addRow(row)
        today, total = win.onshape_store.counts()
        self.status = QLabel(f"API-Aufrufe von NIT-CAD: heute {today}, insgesamt {total} "
                             f"(Kontingent Education: 2.500 pro Jahr und Benutzer).")
        self.status.setWordWrap(True)
        bl.addRow(self.status)
        lay.addWidget(box)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        win.onshape.checked.connect(self._checked)

    def _path_row(self, form, label, value, info: ToolInfo):
        row = QWidget()
        hl = QHBoxLayout(row)
        hl.setContentsMargins(0, 0, 0, 0)
        le = QLineEdit(value)
        le.setPlaceholderText(f"automatisch – gefunden: {info.path}" if info.ok else "automatisch – nicht gefunden")
        b = QPushButton("…")
        b.setFixedWidth(30)
        b.clicked.connect(lambda: self._browse(le))
        hl.addWidget(le, 1)
        hl.addWidget(b)
        form.addRow(label, row)
        return le

    def _browse(self, le):
        filt = "Programme (*.exe *.com)" if IS_WIN else ("Programme (*.app);;Alle Dateien (*)" if IS_MAC
                                                         else "Alle Dateien (*)")
        path, _ = QFileDialog.getOpenFileName(self, "Programm wählen", "", filt)
        if path:
            le.setText(path)

    def store_keys(self) -> bool:
        a, s = self.access.text().strip(), self.secret.text().strip()
        if a and s:
            self.win.onshape_store.set_keys(a, s)
            self.access.clear()
            self.secret.clear()
            return True
        if a or s:
            QMessageBox.warning(self, APP, "Bitte beide Schlüssel eintragen (Access Key und Secret Key).")
        return False

    def _test(self):
        self.store_keys()
        if self.win.onshape_store.keys() is None:
            self.status.setText("Noch kein Schlüssel gespeichert.")
            return
        self.status.setText("Teste Verbindung …")
        self.win.onshape.check()

    def _checked(self, r: dict):
        try:
            self.status.setText(f"✔ Verbunden als {r['name']}." if r.get("ok") else f"✖ {r.get('error')}")
        except RuntimeError:
            pass  # Dialog bereits geschlossen

    def _delete(self):
        self.win.onshape_store.clear_keys()
        self.access.setPlaceholderText("Access Key")
        self.secret.setPlaceholderText("Secret Key")
        self.status.setText("Schlüssel gelöscht.")

    def _reset(self):
        self.win.onshape_store.reset_workspace()
        self.status.setText("Beim nächsten Berechnen wird ein neues Onshape-Dokument angelegt.")

    def done(self, r):
        try:
            self.win.onshape.checked.disconnect(self._checked)
        except (RuntimeError, TypeError):
            pass
        super().done(r)
