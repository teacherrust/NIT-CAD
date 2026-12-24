"""Fenster ⚙ Optionen: Chat-Adresse, Arbeitsordner, Programme, Darstellung, Updates, Sicherheit, Onshape."""
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QGroupBox,
                               QFrame, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QSpinBox,
                               QVBoxLayout, QWidget)

import theme
import updater
from config import CHAT_PRESETS, IS_MAC, IS_WIN, ToolInfo
from fenster_basis import APP
from version import VERSION
from sprache import t

if TYPE_CHECKING:
    from main import MainWindow


class SettingsDialog(QDialog):
    def __init__(self, win: "MainWindow"):
        super().__init__(win)
        self.win = win
        cfg = win.cfg
        self.setWindowTitle(t("Einstellungen", "Settings"))
        self.setMinimumWidth(680)
        aussen = QVBoxLayout(self)
        rollen = QScrollArea()                 # auf kleinen Bildschirmen scrollen statt Texte abzuschneiden
        rollen.setWidgetResizable(True)
        rollen.setFrameShape(QFrame.Shape.NoFrame)
        inhalt = QWidget()
        rollen.setWidget(inhalt)
        aussen.addWidget(rollen, 1)
        lay = QVBoxLayout(inhalt)
        lay.setContentsMargins(0, 0, 6, 0)

        form = QFormLayout()
        chat_row = QWidget()
        cl = QHBoxLayout(chat_row)
        cl.setContentsMargins(0, 0, 0, 0)
        self.url = QLineEdit(cfg.get("chat_url", ""))
        self.url.setPlaceholderText(t("https://… (Adresse des KI-Chats)", "https://… (address of the AI chat)"))
        cl.addWidget(self.url, 1)
        for name, url, tip in CHAT_PRESETS:   # ein Klick trägt die fertige Adresse ein
            b = QPushButton(name)
            b.setToolTip(f"{t(*tip)}\n{url}")
            b.clicked.connect(lambda _=False, u=url: self.url.setText(u))
            cl.addWidget(b)
        form.addRow(t("KI-Chat-Adresse:", "AI chat address:"), chat_row)
        p, f, sc = win.tools
        self.pyscad = self._path_row(form, "PythonSCAD:", cfg.get("pythonscad_path", ""), p)
        self.freecad = self._path_row(form, "FreeCAD:", cfg.get("freecad_path", ""), f)
        self.solidcraft = self._path_row(form, "SolidCraft:", cfg.get("solidcraft_path", ""), sc)
        self.work = QLineEdit(cfg.get("work_dir", ""))
        self.work.setPlaceholderText(t("leer = Dokumente\\NIT-CAD", "empty = Documents\\NIT-CAD"))
        form.addRow(t("Arbeitsordner:", "Working folder:"), self.work)
        lay.addLayout(form)

        # --- Darstellung
        look = QGroupBox(t("Darstellung", "Appearance"))
        ll = QFormLayout(look)
        system = "Windows" if IS_WIN else ("macOS" if IS_MAC else t("das System", "the system"))
        self.sprache = QComboBox()
        for key, text in (("auto", t(f"Automatisch (wie {system})", f"Automatic (like {system})")),
                          ("de", "Deutsch"), ("en", "English")):
            self.sprache.addItem(text, key)
        self.sprache.setCurrentIndex(max(0, self.sprache.findData(cfg.get("language", "auto"))))
        self.sprache.setToolTip(t("Nach dem Umstellen startet NIT-CAD neu.",
                                  "NIT-CAD restarts after you change the language."))
        ll.addRow("Sprache / Language:", self.sprache)
        self.theme = QComboBox()
        for key, text in (("auto", t(f"Automatisch (wie {system})", f"Automatic (like {system})")),
                          ("light", t("Hell", "Light")), ("dark", t("Dunkel", "Dark"))):
            self.theme.addItem(text, key)
        self.theme.setCurrentIndex(max(0, self.theme.findData(cfg.get("theme", "auto"))))
        ll.addRow(t("Farben:", "Colours:"), self.theme)
        self.web_dark = QCheckBox(t("Im Dunkelmodus auch KI-Chat und Webseiten abdunkeln",
                                    "In dark mode, also darken the AI chat and web pages"))
        self.web_dark.setChecked(bool(cfg.get("web_dark", True)))
        self.web_dark.setToolTip(t("Der eingebaute Browser dunkelt Webseiten ohne eigenen Dunkelmodus selbst ab. "
                                   "Ist dabei etwas schlecht lesbar, den Haken entfernen.",
                                   "The built-in browser darkens web pages that have no dark mode of their own. If "
                                   "something becomes hard to read, remove the tick."))
        ll.addRow(self.web_dark)
        ed = win.editor
        self.schrift = QSpinBox()
        self.schrift.setRange(ed.SCHRIFT_MIN, ed.SCHRIFT_MAX)
        self.schrift.setValue(ed.font().pointSize())
        self.schrift.setSuffix(t(" Punkt", " pt"))
        self.schrift.setToolTip(t("Für den Beamer sind 16 bis 20 Punkt gut lesbar. Schneller geht es mit Strg + Mausrad über "
                                  "dem Code; Strg+0 stellt die normale Größe her.",
                                  "For the projector, 16 to 20 pt are easy to read. It is quicker with Ctrl + mouse wheel "
                                  "over the code; Ctrl+0 restores the normal size."))
        ll.addRow(t("Schrift im Code:", "Font in the code:"), self.schrift)
        self.fem_farben = QComboBox()
        for key, text in (("regenbogen", t("Regenbogen: blau bis rot (üblich)", "Rainbow: blue to red (usual)")),
                          ("viridis", t("Viridis: violett bis gelb (gut bei Rot-Grün-Schwäche)",
                                        "Viridis: purple to yellow (good for red-green colour blindness)"))):
            self.fem_farben.addItem(text, key)
        self.fem_farben.setCurrentIndex(max(0, self.fem_farben.findData(cfg.get("fem_farben", "regenbogen"))))
        ll.addRow(t("FEM-Farben:", "FEM colours:"), self.fem_farben)
        lay.addWidget(look)

        # --- Updates
        upd = QGroupBox("Updates")
        ul = QHBoxLayout(upd)
        self.updates = QComboBox()
        for key, text in (("fragen", t("Neue Version melden und fragen (empfohlen)",
                                       "Tell me about new versions and ask (recommended)")),
                          ("automatisch", t("Automatisch laden und beim Schließen einspielen",
                                            "Download automatically and install on closing")),
                          ("aus", t("Nicht nach Updates suchen", "Do not check for updates"))):
            self.updates.addItem(text, key)
        self.updates.setCurrentIndex(max(0, self.updates.findData(cfg.get("updates", "fragen"))))
        self.updates.setToolTip(t("NIT-CAD schaut höchstens einmal am Tag auf GitHub nach einer neuen Version.",
                                  "NIT-CAD checks GitHub for a new version once a day at most."))
        if updater.install_kind() == "verteilt":
            self.updates.setEnabled(False)
            self.updates.setToolTip(t("Auf diesem Rechner verteilt die Schul-IT neue Versionen.",
                                      "On this computer, the school’s IT team distributes new versions."))
        b_now = QPushButton(t("Jetzt suchen", "Check now"))
        b_now.clicked.connect(win.check_updates_now)
        ul.addWidget(QLabel(f"Version {VERSION}:"))
        ul.addWidget(self.updates, 1)
        ul.addWidget(b_now)
        lay.addWidget(upd)

        # --- Sicherheit (für Lehrkräfte)
        sec = QGroupBox(t("Sicherheit (für Lehrkräfte – die Voreinstellung ist die sichere)",
                          "Security (for teachers – the default setting is the safe one)"))
        sl = QVBoxLayout(sec)
        warum = QLabel(
            t("<b>Empfehlung: beide Kästchen leer lassen.</b> PythonSCAD- und FreeCAD-Skripte sind echtes Python. "
              "Sie dürfen auf diesem Rechner alles, was das angemeldete Konto darf: Dateien löschen, Programme "
              "starten, Daten ins Internet schicken. Eine KI kann sich irren, und ein eingefügter Text oder eine "
              "Webseite kann ihr schädlichen Code unterschieben. Der Klick auf „▶ Ausführen“ gibt den Lernenden einen "
              "Moment zum Hinschauen, und die Prüfung markiert auffällige Befehle rot. Die SolidCraft-Datei-Befehle "
              "braucht eine Konstruktion nie, denn Speichern und Exportieren erledigt NIT-CAD selbst.",
              "<b>Recommendation: leave both boxes empty.</b> PythonSCAD and FreeCAD scripts are real Python. On "
              "this computer they may do anything the logged-in account may do: delete files, start programs, send "
              "data to the internet. An AI can make mistakes, and pasted text or a web page can slip harmful code "
              "past it. Clicking “▶ Run” gives learners a moment to look, and the check marks suspicious commands "
              "in red. A design never needs the SolidCraft file commands, because NIT-CAD takes care of saving and "
              "exporting itself."))
        warum.setWordWrap(True)
        theme.style(warum, "color:$muted;")
        sl.addWidget(warum)
        self.py_auto = QCheckBox(t("PythonSCAD und FreeCAD: Code aus Chat und Browser sofort ausführen "
                                   "(sonst erst nach Klick auf ▶ Ausführen)",
                                   "PythonSCAD and FreeCAD: run code from chat and browser straight away "
                                   "(otherwise only after clicking ▶ Run)"))
        self.py_auto.setChecked(bool(cfg.get("python_auto_run", False)))
        self.py_auto.setToolTip(t("Python-Code kann alles, was das angemeldete Konto darf (Dateien löschen, Programme "
                                  "starten). Auffälliger Code wird auch mit diesem Haken nie automatisch ausgeführt.",
                                  "Python code can do anything the logged-in account may do (delete files, start "
                                  "programs). Suspicious code is never run automatically, even with this box "
                                  "ticked."))
        self.sc_files = QCheckBox(t("SolidCraft: Datei-Befehle erlauben (file.…, doc.…, settings.…, plugin.…)",
                                    "SolidCraft: allow file commands (file.…, doc.…, settings.…, plugin.…)"))
        self.sc_files.setChecked(bool(cfg.get("solidcraft_allow_files", False)))
        self.sc_files.setToolTip(t("Gesperrt, weil ein KI-Skript damit Dateien überschreiben oder SolidCraft "
                                   "dauerhaft verstellen könnte. Speichern und Exportieren erledigt NIT-CAD selbst.",
                                   "Blocked because an AI script could use them to overwrite files or change "
                                   "SolidCraft permanently. NIT-CAD takes care of saving and exporting itself."))
        sl.addWidget(self.py_auto)
        sl.addWidget(self.sc_files)
        lay.addWidget(sec)

        # --- Onshape
        box = QGroupBox(t("Onshape (API-Schlüssel des angemeldeten Benutzers)",
                          "Onshape (API key of the logged-in user)"))
        bl = QFormLayout(box)
        info = QLabel(t('Schlüssel erzeugen: in Onshape anmelden → <a href="https://dev-portal.onshape.com/keys">'
                        'dev-portal.onshape.com/keys</a> → „Create new API key“ (Rechte: Lesen, Schreiben, Löschen). '
                        f'Die Schlüssel werden {win.onshape_store.storage_note()}.',
                        'To create a key: log in to Onshape → <a href="https://dev-portal.onshape.com/keys">'
                        'dev-portal.onshape.com/keys</a> → “Create new API key” (permissions: read, write, '
                        'delete). '
                        f'The keys are {win.onshape_store.storage_note()}.'))
        info.setWordWrap(True)
        info.setOpenExternalLinks(True)
        bl.addRow(info)
        has = win.onshape_store.keys() is not None
        self.access = QLineEdit()
        self.access.setPlaceholderText(t("gespeichert – leer lassen = unverändert",
                                         "saved – leave empty = unchanged") if has else "Access Key")
        self.secret = QLineEdit()
        self.secret.setEchoMode(QLineEdit.EchoMode.Password)
        self.secret.setPlaceholderText(t("gespeichert – leer lassen = unverändert",
                                         "saved – leave empty = unchanged") if has else "Secret Key")
        bl.addRow("Access Key:", self.access)
        bl.addRow("Secret Key:", self.secret)
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 0, 0, 0)
        b_test = QPushButton(t("Verbindung testen (1 Aufruf)", "Test connection (1 call)"))
        b_test.clicked.connect(self._test)
        b_del = QPushButton(t("Schlüssel löschen", "Delete keys"))
        b_del.clicked.connect(self._delete)
        b_reset = QPushButton(t("Neues Onshape-Dokument anlegen", "Create new Onshape document"))
        b_reset.setToolTip(t("Beim nächsten Berechnen wird ein neues Onshape-Dokument angelegt.",
                             "A new Onshape document will be created at the next build."))
        b_reset.clicked.connect(self._reset)
        rl.addWidget(b_test)
        rl.addWidget(b_del)
        rl.addWidget(b_reset)
        rl.addStretch(1)
        bl.addRow(row)
        today, total = win.onshape_store.counts()
        self.status = QLabel(t(f"API-Aufrufe von NIT-CAD: heute {today}, insgesamt {total} "
                               f"(Kontingent Education: 2.500 pro Jahr und Benutzer).",
                               f"API calls made by NIT-CAD: {today} today, {total} in total (Education quota: "
                               "2,500 per year and user)."))
        self.status.setWordWrap(True)
        bl.addRow(self.status)
        lay.addWidget(box)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        aussen.addWidget(bb)
        win.onshape.checked.connect(self._checked)
        breite = 720
        rand = aussen.contentsMargins()
        hoehe = lay.totalHeightForWidth(breite) + bb.sizeHint().height() + aussen.spacing() + rand.top() + rand.bottom()
        self.resize(breite + 40, min(hoehe + 8, int(self.screen().availableGeometry().height() * 0.9)))

    def _path_row(self, form, label, value, info: ToolInfo):
        row = QWidget()
        hl = QHBoxLayout(row)
        hl.setContentsMargins(0, 0, 0, 0)
        le = QLineEdit(value)
        le.setPlaceholderText(t(f"automatisch – gefunden: {info.path}",
                                f"automatic – found: {info.path}") if info.ok else t("automatisch – nicht gefunden",
                                                                                       "automatic – not found"))
        b = QPushButton("…")
        b.setFixedWidth(30)
        b.clicked.connect(lambda: self._browse(le))
        hl.addWidget(le, 1)
        hl.addWidget(b)
        form.addRow(label, row)
        return le

    def _browse(self, le):
        filt = t("Programme (*.exe *.com)",
                 "Programs (*.exe *.com)") if IS_WIN else (t("Programme (*.app);;Alle Dateien (*)",
                                                           "Programs (*.app);;All files (*)") if IS_MAC
                                                         else t("Alle Dateien (*)", "All files (*)"))
        path, _ = QFileDialog.getOpenFileName(self, t("Programm wählen", "Choose program"), "", filt)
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
            QMessageBox.warning(self, APP, t("Bitte beide Schlüssel eintragen (Access Key und Secret Key).",
                                             "Please enter both keys (Access Key and Secret Key)."))
        return False

    def _test(self):
        self.store_keys()
        if self.win.onshape_store.keys() is None:
            self.status.setText(t("Noch kein Schlüssel gespeichert.", "No key saved yet."))
            return
        self.status.setText(t("Teste Verbindung …", "Testing connection …"))
        self.win.onshape.check()

    def _checked(self, r: dict):
        try:
            self.status.setText(t(f"✔ Verbunden als {r['name']}.",
                                  f"✔ Connected as {r['name']}.") if r.get("ok") else f"✖ {r.get('error')}")
        except RuntimeError:
            pass  # Dialog bereits geschlossen

    def _delete(self):
        self.win.onshape_store.clear_keys()
        self.access.setPlaceholderText("Access Key")
        self.secret.setPlaceholderText("Secret Key")
        self.status.setText(t("Schlüssel gelöscht.", "Keys deleted."))

    def _reset(self):
        self.win.onshape_store.reset_workspace()
        self.status.setText(t("Beim nächsten Berechnen wird ein neues Onshape-Dokument angelegt.",
                              "A new Onshape document will be created at the next build."))

    def done(self, r):
        try:
            self.win.onshape.checked.disconnect(self._checked)
        except (RuntimeError, TypeError):
            pass
        super().done(r)
