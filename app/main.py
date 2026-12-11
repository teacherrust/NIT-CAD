"""NIT-CAD – links Konstruktion (FreeCAD · SolidCraft · PythonSCAD · OpenSCAD · Onshape) mit FEM,
rechts KI-Chat, Browser oder Anleitung (Auswahl über die Leiste ganz links)."""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import (QBuffer, QByteArray, QCoreApplication, QIODevice, QSettings, QSize,
                            QStandardPaths, Qt, QTimer, QUrl, Signal)
from PySide6.QtGui import (QAction, QActionGroup, QDesktopServices, QFont, QGuiApplication, QIcon, QKeySequence,
                           QPainter, QPixmap, QShortcut, QTextCursor, QTextDocument)
from PySide6.QtWebEngineWidgets import QWebEngineView  # noqa: F401  (vor QApplication laden)
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                               QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QProgressDialog, QPushButton,
                               QSplitter, QStackedWidget, QTabBar, QTabWidget, QToolBar, QToolButton, QVBoxLayout,
                               QWidget)

import abgabe
import laser
import lehrer_vorlagen
import prompts
import sicherheit
import slicer
import solidcraft
import theme
import umzug
import updater
from version import AUTOR, JAHR, LIZENZ, VERSION
from abgabe_dialog import AbgabeDialog
from browser_panel import BrowserPanel
from chat_panel import ChatPanel
from codeutil import detect_mode, extract_code
from config import (APP_DIR, CHAT_PRESETS, IS_MAC, IS_WIN, NO_WINDOW, ROOT, TOOL_KINDS, TOOL_NAMES, ToolInfo,
                    find_tool, load_config, portable_dirs, save_config)
from hilfe_dialog import DownloadOfferDialog, HilfeDialog
from laser_dialog import LaserDialog
from portable import RELEASE_PAGES, PortableInstaller, asset_pattern
from editor import CodeEditor
from fem_panel import FemPanel
from guide_panel import GuidePanel
from history import History
from lehrer_dialog import VorlageDialog
from modes import BY_KEY, MODES, Mode
from onshape_client import OnshapeRenderer, OnshapeStore
from params import ParamPanel, parse_params
from renderer import Renderer, RenderResult
from viewer import Viewer

APP = "NIT-CAD"
ICON = APP_DIR / "icons" / "nitcad_256.png"
# Beispiele aus der Anleitung (nitcad:beispiel/<name>): Name → (Reiter, Datei in app/beispiele)
BEISPIELE = {"freecad": ("freecad", "chip_freecad.py"), "solidcraft": ("solidcraft", "chip_solidcraft.json"),
             "python": ("python", "chip_pythonscad.py"), "scad": ("scad", "chip_openscad.scad"),
             "onshape": ("onshape", "chip_onshape.fs"), "balken": ("freecad", "balken_freecad.py")}
PY_MODES = ("python", "freecad")          # Reiter, in denen Code echtes Python ist
TRUSTED_SOURCES = ("Editor", "Beispiel", "Verlauf")   # danach darf in PY_MODES automatisch gerechnet werden


def png_bytes(img, max_w=None, max_h=None) -> bytes:
    if max_w and max_h:
        img = img.scaled(max_w, max_h, Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(ba.data())


def emoji_icon(ch: str, size: int = 52) -> QIcon:
    """Ein Emoji als Symbol (für die Leiste links)."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    f = QFont("Segoe UI Emoji" if IS_WIN else ("Apple Color Emoji" if IS_MAC else "Noto Color Emoji"))
    f.setPixelSize(int(size * 0.72))
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, ch)
    p.end()
    return QIcon(pm)


@dataclass
class ModeState:
    """Alles, was zu einem Reiter gehört."""
    doc: QTextDocument
    file: Path | None = None
    last_result: RenderResult | None = None
    last_ok: RenderResult | None = None
    stats: dict = field(default_factory=dict)
    dirty_params: bool = False      # Onshape: Parameter geändert, aber noch nicht gesendet
    unconfirmed: bool = False       # PythonSCAD/FreeCAD: fremder Code, noch nicht mit ▶ Berechnen freigegeben
    findings: list = field(default_factory=list)   # auffällige Zeilen (Sicherheitsprüfung)


# ====================================================================== Einstellungen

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


# ====================================================================== Hauptfenster

class MainWindow(QMainWindow):
    tools_found = Signal(object, object, object, object)
    slicers_found = Signal(object)

    def __init__(self, cfg: dict):
        super().__init__()
        self.cfg = cfg
        self.selbsttest = bool(cfg.get("_selbsttest"))
        docs = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        self.work_dir = Path(cfg.get("work_dir") or Path(docs) / APP)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.render_dir = self.data_dir / "render"
        self.session_file = self.data_dir / "sitzung.json"

        self.history = History(self.work_dir / "verlauf")
        self.renderer = Renderer(self.render_dir, self)
        self.renderer.timeout_s = int(cfg.get("render_timeout_s", 120))
        self.renderer.extra_args = {"openscad": list(cfg.get("openscad_extra_args", [])),
                                    "pythonscad": list(cfg.get("pythonscad_extra_args", []))}
        self.renderer.solidcraft_allow_files = bool(cfg.get("solidcraft_allow_files", False))
        self.onshape_store = OnshapeStore(self.data_dir / "onshape.json")
        self.onshape = OnshapeRenderer(self.onshape_store, self.render_dir, self)
        self.tools = (ToolInfo("openscad"), ToolInfo("pythonscad"), ToolInfo("freecad"), ToolInfo("solidcraft"))
        self.slicers: list[slicer.Slicer] = []
        self.installer = PortableInstaller(self.data_dir, self)
        self.updater = updater.Updater(self.data_dir, self)
        self._update_ready: tuple[updater.Update, Path] | None = None   # beim Schließen einspielen
        self._update_now = False             # nach dem Laden sofort einspielen (sonst beim Schließen)
        self._update_progress: QProgressDialog | None = None
        self._help: HilfeDialog | None = None
        self._renders: dict[str, RenderResult] = {}
        self._ignore_clip = ""
        self._param_edit = False
        self._switching = False
        self._tools_ready = False
        self._offer_checked = self.selbsttest     # im Selbsttest keine Rückfragen

        self._build_ui()
        theme.T.changed.connect(self._on_theme)
        self.states = {m.key: ModeState(self.editor.new_document(m.syntax)) for m in MODES}
        self.mode_key = MODES[0].key
        self.editor.use_document(self.states[self.mode_key].doc)
        self._connect()
        self._restore()
        self._detect_tools()
        self._detect_slicers()
        self.chat.set_home(cfg.get("chat_url", ""))
        if not self.selbsttest:
            self.updater.cleanup()
            QTimer.singleShot(8000, self._auto_update_check)

    # ------------------------------------------------------------------ Hilfen
    @property
    def mode(self) -> Mode:
        return BY_KEY[self.mode_key]

    @property
    def st(self) -> ModeState:
        return self.states[self.mode_key]

    def _status(self, text: str, ms: int = 5000):
        self.statusBar().showMessage(text, ms)

    # ------------------------------------------------------------------ Oberfläche
    def _build_ui(self):
        self.setWindowTitle(APP)
        self.resize(1600, 950)
        if ICON.exists():
            self.setWindowIcon(QIcon(str(ICON)))

        # --- Reiter für die Werkzeuge
        self.mode_bar = QTabBar()
        self.mode_bar.setExpanding(False)
        self.mode_bar.setDocumentMode(True)
        theme.style(
            self.mode_bar,
            "QTabBar::tab { padding:6px 16px; font-size:13px; font-weight:600; border:1px solid $tab_border;"
            " border-bottom:none; background:$tab_bg; margin-right:2px; border-top-left-radius:6px;"
            " border-top-right-radius:6px; }"
            "QTabBar::tab:selected { background:$tab_sel_bg; color:$tab_sel_text; }")
        for m in MODES:
            self.mode_bar.addTab(m.title)

        # --- linke Seite
        self.viewer = Viewer(self.render_dir)
        # Knopf unten rechts in der 3D-Ansicht: Modell direkt an den Slicer (Pfeil: Slicer wählen, Lasercutter)
        self.print_btn = QToolButton()
        self.print_btn.setObjectName("drucken")
        self.print_btn.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        self.print_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.print_btn.clicked.connect(lambda: self.send_to_slicer())
        self.print_menu = QMenu(self.print_btn)
        self.print_menu.setToolTipsVisible(True)
        self.print_menu.aboutToShow.connect(self._fill_print_menu)
        self.print_btn.setMenu(self.print_menu)
        theme.style(self.print_btn,
                    "QToolButton#drucken { background:$btn_bg; color:$text; border:1px solid $tab_border;"
                    " border-radius:8px; padding:5px 30px 5px 12px; font-weight:600; }"
                    "QToolButton#drucken:hover { background:$hover; }"
                    "QToolButton#drucken:pressed { background:$pressed; }"
                    "QToolButton#drucken::menu-button { width:22px; border:none; border-left:1px solid $tab_border;"
                    " border-top-right-radius:8px; border-bottom-right-radius:8px; }"
                    "QToolButton#drucken::menu-button:hover { background:$pressed; }")
        self.print_btn.hide()                  # erst, wenn ein Modell berechnet ist
        self.viewer.set_corner(self.print_btn)
        self.editor = CodeEditor()
        self.params = ParamPanel()
        self.history_list = QListWidget()
        self.history_list.setIconSize(QSize(120, 90))
        self.history_list.setSpacing(2)
        self.history_list.setToolTip("Doppelklick: diese Version wiederherstellen")
        self.history_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFont(self.editor.font())

        self.fem = FemPanel(self, self.render_dir)
        self.tabs = QTabWidget()
        self.tabs.addTab(self.editor, "Code")
        self.tabs.addTab(self.params, "Parameter")
        self.tabs.addTab(self.history_list, "Verlauf")
        self.tabs.addTab(self.log, "Meldungen")
        self.tabs.addTab(self.fem, "FEM")
        self.tabs.setTabToolTip(4, "Festigkeit berechnen (Finite-Elemente-Methode, Oberstufe) – FreeCAD und SolidCraft")

        # gelbe Leiste: fremder Python-Code wartet auf Freigabe
        self.check_bar = QWidget()
        theme.style(self.check_bar, "background:$warn_bg; border-bottom:1px solid $warn_line;")
        cb = QHBoxLayout(self.check_bar)
        cb.setContentsMargins(8, 4, 8, 4)
        self.check_label = QLabel()
        self.check_label.setWordWrap(True)
        theme.style(self.check_label, "color:$warn_text; border:none;")
        btn_run = QPushButton("▶ Ausführen")
        btn_run.setToolTip("Code freigeben und berechnen (F5)")
        theme.style(btn_run, "background:$btn_bg; color:$text; border:1px solid $warn_btn; padding:3px 12px;"
                             " font-weight:600;")
        btn_run.clicked.connect(lambda: self.render_now("Editor"))
        cb.addWidget(self.check_label, 1)
        cb.addWidget(btn_run)
        self.check_bar.hide()

        self.error_bar = QWidget()
        theme.style(self.error_bar, "background:$err_bg; border-top:1px solid $err_line;")
        eb = QHBoxLayout(self.error_bar)
        eb.setContentsMargins(8, 4, 8, 4)
        self.error_label = QLabel()
        self.error_label.setWordWrap(True)
        theme.style(self.error_label, "color:$err_text; border:none;")
        self.error_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.error_label.setToolTip("Klicken: zur Fehlerzeile springen")
        self.error_label.mousePressEvent = lambda e: self._goto_error()
        btn_err = QPushButton("Fehler an Chat senden")
        theme.style(btn_err, "background:$btn_bg; color:$text; border:1px solid $err_line; padding:3px 10px;")
        btn_err.clicked.connect(self.send_error)
        eb.addWidget(self.error_label, 1)
        eb.addWidget(btn_err)
        self.error_bar.hide()

        bottom = QWidget()
        bl = QVBoxLayout(bottom)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(0)
        bl.addWidget(self.check_bar)
        bl.addWidget(self.tabs, 1)
        bl.addWidget(self.error_bar)

        self.left_split = QSplitter(Qt.Orientation.Vertical)
        self.left_split.addWidget(self.viewer)
        self.left_split.addWidget(bottom)
        self.left_split.setSizes([520, 400])

        # oben die Leiste (Datei ganz links), darunter die Reiter, dann 3D-Ansicht und Code
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(0)
        toolbar = self._build_toolbar()
        top = QWidget()
        tl = QHBoxLayout(top)
        tl.setContentsMargins(6, 6, 6, 0)
        tl.setSpacing(4)
        tl.addWidget(self.mode_bar, 0, Qt.AlignmentFlag.AlignBottom)
        tl.addStretch(1)
        # Schalter für den Code des Reiters: rechts neben den Reitern
        self.cb_auto = QCheckBox("Auto-Übernahme")
        self.cb_auto.setToolTip("Wird im Chat Code kopiert, erscheint er sofort im passenden Reiter und wird berechnet.")
        self.cb_auto.setChecked(bool(self.cfg.get("auto_clipboard", True)))
        self.cb_live = QCheckBox("Live")
        self.cb_live.setToolTip("Beim Tippen im Editor automatisch neu berechnen")
        for cb in (self.cb_auto, self.cb_live):
            theme.style(cb, "QCheckBox { color:$label; spacing:5px; padding:0 4px 4px 4px; }")
            tl.addWidget(cb, 0, Qt.AlignmentFlag.AlignVCenter)
        ll.addWidget(toolbar)
        ll.addWidget(top)
        ll.addWidget(self.left_split, 1)

        # --- rechte Seite: KI-Chat, Browser oder Anleitung (Auswahl über die Leiste ganz links)
        self.chat = ChatPanel(self.data_dir, self.work_dir / "downloads")
        self.browser = BrowserPanel(self.chat.profile, self.chat.token)
        self.guide = GuidePanel()
        self.right = QStackedWidget()
        self.right.addWidget(self.chat)
        self.right.addWidget(self.browser)
        self.right.addWidget(self.guide)

        self.main_split = QSplitter(Qt.Orientation.Horizontal)
        self.main_split.addWidget(left)
        self.main_split.addWidget(self.right)
        self.main_split.setSizes([800, 800])
        self.main_split.setCollapsible(0, False)

        central = QWidget()
        cl = QHBoxLayout(central)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)
        cl.addWidget(self._build_sidebar())
        cl.addWidget(self.main_split, 1)
        self.setCentralWidget(central)

        self.onshape_label = QLabel()
        theme.style(self.onshape_label, "color:$muted2; padding-right:8px;")
        self.onshape_label.setToolTip("Onshape-API-Aufrufe von NIT-CAD (Education: 2.500 pro Jahr)")
        self.statusBar().addPermanentWidget(self.onshape_label)
        self.tool_label = QLabel("Suche CAD-Programme …")
        theme.style(self.tool_label, "color:$muted2; padding-right:8px;")
        self.statusBar().addPermanentWidget(self.tool_label)

    SIDES = [("chat", "💬", "KI-Chat", "Der KI-Chat (z. B. AIS.chat oder fobizz) – Code mit ▶ In CAD übernehmen holen"),
             ("browser", "🌐", "Browser", "Ein normaler Browser mit Adresszeile (Strg+L), z. B. für Tutorials"),
             ("guide", "📖", "Anleitung", "Bebilderte Anleitung zu jedem Reiter und zu FEM")]

    def _build_sidebar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("sidebar")
        bar.setFixedWidth(78)
        bar.setStyleSheet(
            "#sidebar { background:#0f172a; }"
            "#sidebar QToolButton { color:#cbd5e1; border:none; border-radius:8px; padding:6px 0px 5px 0px;"
            " font-size:11px; }"
            "#sidebar QToolButton:hover { background:#1e293b; color:#ffffff; }"
            "#sidebar QToolButton:checked { background:#1d4ed8; color:#ffffff; }"
            "#sidebar QToolButton::menu-indicator { image:none; width:0px; }"
            "#sidebar QLabel { color:#e2e8f0; }")
        v = QVBoxLayout(bar)
        v.setContentsMargins(6, 8, 6, 8)
        v.setSpacing(4)
        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if ICON.exists():
            logo.setPixmap(QPixmap(str(ICON)).scaled(46, 46, Qt.AspectRatioMode.KeepAspectRatio,
                                                    Qt.TransformationMode.SmoothTransformation))
        logo.setToolTip(f"NIT-CAD {VERSION} – Konstruieren mit KI\n© {JAHR} {AUTOR} · {LIZENZ}-Lizenz")
        name = QLabel("NIT-CAD")
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setStyleSheet("font-weight:700; font-size:11px; letter-spacing:0.5px;")
        v.addWidget(logo)
        v.addWidget(name)
        v.addSpacing(10)

        def side_button(icon: str, text: str, tip: str) -> QToolButton:
            b = QToolButton()
            b.setIcon(emoji_icon(icon))
            b.setIconSize(QSize(26, 26))
            b.setText(text)
            b.setToolTip(tip)
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setFixedWidth(66)
            v.addWidget(b, 0, Qt.AlignmentFlag.AlignHCenter)
            return b

        self.side_buttons: dict[str, QToolButton] = {}
        for key, icon, text, tip in self.SIDES:
            b = side_button(icon, text, tip + "\n\nNochmal klicken: rechten Bereich ein-/ausblenden")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, k=key: self.set_side(k, toggle=True))
            self.side_buttons[key] = b
        v.addStretch(1)
        teacher = side_button("🎓", "Lehrkräfte", "Kopiervorlagen für AIS.chat-Dialogpartner (ein Bot je Werkzeug)")
        teacher.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        tm = QMenu(teacher)
        for i, vorlage in enumerate(lehrer_vorlagen.VORLAGEN):
            tm.addAction(f"Dialogpartner: {vorlage['titel']}", lambda i=i: self.open_template(i))
        fertig = [v for v in lehrer_vorlagen.VORLAGEN if v.get("link")]
        if fertig:
            tm.addSeparator()
            for vorlage in fertig:
                name = dict(vorlage["felder"]).get("Name des Dialogpartners", vorlage["titel"])
                tm.addAction(f"Fertig in AIS.chat öffnen: {name}",
                             lambda u=vorlage["link"]: self.open_dialogpartner(u))
        teacher.setMenu(tm)
        side_button("❓", "Hilfe", "CAD-Programme (portable Versionen laden) und Kurzanleitung").clicked.connect(
            lambda: self.show_help())
        side_button("⚙", "Optionen", "Einstellungen: Programme, Chat-Adresse, Onshape-Schlüssel, Sicherheit"
                    ).clicked.connect(self.open_settings)
        return bar

    def set_side(self, key: str, toggle: bool = False):
        """Rechten Bereich wählen: chat | browser | guide. toggle: erneuter Klick blendet ihn aus."""
        idx = {"chat": 0, "browser": 1, "guide": 2}[key]
        # isHidden statt isVisible: stimmt auch, bevor das Fenster selbst sichtbar ist
        if toggle and not self.right.isHidden() and self.right.currentIndex() == idx:
            self.right.hide()
        else:
            self.right.setCurrentIndex(idx)
            self.right.show()
            if key == "browser":
                self.browser.ensure_started()
            elif key == "guide" and not self.guide.current:
                self.guide.show_page(self.mode_key)
        shown = not self.right.isHidden()
        for k, b in self.side_buttons.items():
            b.setChecked(shown and k == key)

    def show_guide(self, page: str, anchor: str = ""):
        self.set_side("guide")
        self.guide.show_page(page, anchor)

    def _on_guide_action(self, what: str, value: str):
        if what == "beispiel" and value in BEISPIELE:
            mode, name = BEISPIELE[value]
            code = (APP_DIR / "beispiele" / name).read_text(encoding="utf-8")
            self.load_code(code, "Beispiel", mode)
        elif what == "start" and value in prompts.START:
            self.set_side("chat")
            self.send_text(prompts.START[value])
        elif what == "reiter" and value in BY_KEY:
            self.set_mode(value)
        elif what == "fem":
            self.tabs.setCurrentWidget(self.fem)
        elif what == "hilfe":
            self.show_help(programs=True)
        elif what == "lehrer":      # Nummer oder Reiter (nitcad:lehrer/freecad)
            if value.isdigit():
                idx = int(value)
            else:
                name = BY_KEY[value].title if value in BY_KEY else value
                idx = next((i for i, v in enumerate(lehrer_vorlagen.VORLAGEN)
                            if v["titel"].startswith("Konstruktionspartner") and f"– {name} " in v["titel"]), 0)
            self.open_template(min(idx, len(lehrer_vorlagen.VORLAGEN) - 1))
        elif what == "browser":
            self.set_side("browser")
            self.browser.open(value)

    def _build_toolbar(self) -> QToolBar:
        """Obere Leiste wie üblich: Datei ganz links, dann Berechnen/Einfügen, dann Chat und die anderen
        Programme. Die Schalter Auto-Übernahme und Live stehen rechts neben den Reitern (_build_ui)."""
        tb = QToolBar()
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        theme.style(
            tb,
            "QToolBar { background:$bar_bg; border:none; border-bottom:1px solid $line;"
            " padding:3px 6px; spacing:3px; }"
            "QToolBar::separator { width:1px; background:$line; margin:5px 6px; }"
            "QToolBar QToolButton { padding:4px 10px; border:1px solid transparent; border-radius:6px;"
            " color:$text; }"
            "QToolBar QToolButton:hover { background:$hover; }"
            "QToolBar QToolButton:pressed, QToolBar QToolButton:open { background:$pressed; }"
            "QToolBar QToolButton:disabled { color:$dim; }"
            "QToolBar QToolButton::menu-indicator { image:none; width:0px; }"
            "QToolBar QToolButton#berechnen { background:$accent; color:#ffffff; font-weight:600; }"
            "QToolBar QToolButton#berechnen:hover { background:$accent_hover; }"
            "QToolBar QToolButton#berechnen:pressed { background:$accent_pressed; }"
            "QToolBar QCheckBox { color:$label; spacing:5px; padding:0 6px; }")

        def menu_button(text: str, tip: str = "") -> tuple[QToolButton, QMenu]:
            btn = QToolButton()
            btn.setText(text + " ▾")
            btn.setToolTip(tip)
            btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            menu = QMenu(btn)
            btn.setMenu(menu)
            return btn, menu

        # 1. Datei (ganz links, wie in jedem Programm)
        file_btn, fm = menu_button("📁 Datei", "Neu, Öffnen, Speichern und Exportieren")
        fm.addAction("Neu", self.new_file, QKeySequence.StandardKey.New)
        fm.addAction("Öffnen …", self.open_dialog, QKeySequence.StandardKey.Open)
        fm.addAction("Speichern", self.save, QKeySequence.StandardKey.Save)
        fm.addAction("Speichern unter …", self.save_as)
        fm.addSeparator()
        self.act_stl = fm.addAction("STL exportieren (3D-Druck) …", lambda: self.export("stl"))
        self.act_slicer = fm.addAction("🖨 An den Slicer übergeben (3D-Druck)", lambda: self.send_to_slicer())
        self.act_3mf = fm.addAction("3MF exportieren …", lambda: self.export("3mf"))
        self.act_step = fm.addAction("STEP exportieren (für andere CAD-Programme) …", lambda: self.export("step"))
        self.act_fcstd = fm.addAction("FreeCAD-Datei (FCStd) speichern …", lambda: self.export("fcstd"))
        fm.addAction("✂ Für den Lasercutter (SVG, DXF) …", lambda: self.open_laser())
        fm.addSeparator()
        fm.addAction("📦 Abgabe-Paket erstellen …", lambda: self.create_submission())
        fm.addSeparator()
        fm.addAction("Arbeitsordner öffnen",
                     lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.work_dir))))
        self.addActions(fm.actions())  # Strg+N/O/S im ganzen Fenster
        tb.addWidget(file_btn)
        tb.addSeparator()

        # 2. Rechnen und Code holen
        self.act_render = QAction("▶ Berechnen", self)
        self.act_render.setToolTip("Modell berechnen (F5 oder Strg+Enter)")
        self.act_render.triggered.connect(lambda: self.render_now("Editor"))
        tb.addAction(self.act_render)
        tb.widgetForAction(self.act_render).setObjectName("berechnen")

        act_paste = QAction("📋 Einfügen", self)
        act_paste.setToolTip("Code aus der Zwischenablage einfügen und berechnen (Strg+Umschalt+V)")
        act_paste.triggered.connect(self.paste_from_clipboard)
        tb.addAction(act_paste)
        tb.addSeparator()

        # 3. Austausch: Chat und andere Programme
        chat_btn, self.chat_menu = menu_button("💬 An Chat", "Etwas in das Eingabefeld des Chats einfügen")
        self.chat_menu.aboutToShow.connect(self._fill_chat_menu)
        tb.addWidget(chat_btn)

        on_btn, om = menu_button("☁️ Onshape", "Modell nach Onshape senden, Onshape-Dokument öffnen")
        self.act_push = om.addAction("Aktuelles Modell nach Onshape senden …", self.push_to_onshape)
        self.act_open_onshape = om.addAction("Onshape-Dokument im Browser öffnen", self.open_onshape)
        om.addSeparator()
        om.addAction("API-Schlüssel / Verbindung …", self.open_settings)
        tb.addWidget(on_btn)

        self.act_freecad = QAction("🧩 In FreeCAD öffnen", self)
        self.act_freecad.setToolTip("Das berechnete Modell in der Programmoberfläche öffnen und dort weiterbearbeiten")
        self.act_freecad.triggered.connect(self.open_in_app)
        tb.addAction(self.act_freecad)

        self._update_print_button()
        return tb

    def _fill_chat_menu(self):
        m = self.chat_menu
        m.clear()
        m.addAction("Fehlermeldung senden", self.send_error)
        m.addAction("Aktuellen Code senden (nach Parameter-Änderung)", self.send_code)
        m.addAction("Bild der 3D-Ansicht senden", self.send_image)
        m.addAction("Erklär mir das: markierte Zeilen erklären lassen", lambda: self.editor.request_explain())
        m.addSeparator()
        m.addAction(f"Start-Anweisung für {self.mode.title}", lambda: self.send_text(prompts.START[self.mode_key]))
        other = m.addMenu("Start-Anweisung für …")
        for md in MODES:
            other.addAction(md.title, lambda k=md.key: self.send_text(prompts.START[k]))

    def open_template(self, index: int):
        dlg = VorlageDialog(lehrer_vorlagen.VORLAGEN[index], self._to_clipboard, self.work_dir, self,
                            open_fn=self.open_dialogpartner)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        dlg.show()   # nicht-modal: daneben im Chat das Formular ausfüllen

    def open_dialogpartner(self, url: str):
        """Fertigen AIS.chat-Dialogpartner im Standard-Browser öffnen."""
        QDesktopServices.openUrl(QUrl(url))
        self._status("Im Browser geöffnet. Erscheint nur die Anmeldung für Schülerinnen und Schüler: dort zuerst als "
                     "Lehrkraft bei AIS.chat anmelden und den Link dann noch einmal öffnen.", 12000)

    def _connect(self):
        for eng in (self.renderer, self.onshape):
            eng.started.connect(self._on_render_started)
            eng.finished.connect(self._on_render_finished)
        self.onshape.pushed.connect(self._on_pushed)
        self.onshape.calls_changed.connect(lambda d, t: self._update_onshape_label())
        self.installer.progress.connect(self._on_portable_progress)
        self.installer.finished.connect(self._on_portable_finished)
        self.updater.checked.connect(self._on_update_checked)
        self.updater.progress.connect(self._on_update_progress)
        self.updater.downloaded.connect(self._on_update_downloaded)
        self.updater.failed.connect(self._on_update_failed)
        self.editor.explain.connect(self.send_explain)
        self.viewer.loaded.connect(self._on_model_loaded)
        self.viewer.failed.connect(lambda m: self._status(f"3D-Ansicht: {m}", 8000))
        self.chat.code_received.connect(lambda code: self.load_code(code, "Chat"))
        self.chat.file_downloaded.connect(self._on_download)
        self.browser.code_received.connect(lambda code: self.load_code(code, "Browser"))
        self.guide.action.connect(self._on_guide_action)
        self.guide.external.connect(lambda url: (self.set_side("browser"), self.browser.open(url)))
        self.tabs.currentChanged.connect(lambda i: self.fem.activate(self.tabs.widget(i) is self.fem))
        self.params.changed.connect(self._on_param_changed)
        self.history_list.itemDoubleClicked.connect(self._restore_version)
        self.history_list.customContextMenuRequested.connect(self._history_menu)
        self.mode_bar.currentChanged.connect(self._on_mode_tab)
        self.tools_found.connect(self._on_tools)
        self.slicers_found.connect(self._on_slicers)
        QGuiApplication.clipboard().dataChanged.connect(self._on_clipboard)

        self._text_timer = QTimer(self, singleShot=True, interval=300)
        self._text_timer.timeout.connect(self._after_text_change)
        self._live_timer = QTimer(self, singleShot=True, interval=900)
        self._live_timer.timeout.connect(lambda: self.render_now("Live"))
        self._param_timer = QTimer(self, singleShot=True, interval=200)
        self._param_timer.timeout.connect(lambda: self.render_now("Parameter"))
        self.editor.textChanged.connect(self._on_text_changed)

        for seq in ("F5", "Ctrl+Return", "Ctrl+Enter"):
            QShortcut(QKeySequence(seq), self, activated=lambda: self.render_now("Editor"))
        QShortcut(QKeySequence("Ctrl+Shift+V"), self, activated=self.paste_from_clipboard)
        QShortcut(QKeySequence("Escape"), self, activated=self.cancel_render)
        for i in range(len(MODES)):
            QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self, activated=lambda i=i: self.mode_bar.setCurrentIndex(i))

    # ------------------------------------------------------------------ Werkzeuge
    def _detect_tools(self):
        dirs = portable_dirs(self.data_dir)

        def run():
            o = find_tool("openscad", self.cfg.get("openscad_path", ""), dirs)
            p = find_tool("pythonscad", self.cfg.get("pythonscad_path", ""), dirs)
            f = find_tool("freecad", self.cfg.get("freecad_path", ""), dirs)
            sc = find_tool("solidcraft", self.cfg.get("solidcraft_path", ""), dirs)
            self.tools_found.emit(o, p, f, sc)
        threading.Thread(target=run, daemon=True).start()

    def redetect_tools(self):
        self._tools_ready = False
        self.tool_label.setText("Suche CAD-Programme …")
        self._detect_tools()

    def tool_map(self) -> dict[str, ToolInfo]:
        o, p, f, sc = self.tools
        return {"openscad": o, "pythonscad": p, "freecad": f, "solidcraft": sc}

    def _on_tools(self, o: ToolInfo, p: ToolInfo, f: ToolInfo, sc: ToolInfo):
        self.tools = (o, p, f, sc)
        self.renderer.set_tools(o, p, f, sc)
        parts = [t.label for t in (o, p, f, sc) if t.ok]
        self.tool_label.setText("  ·  ".join(parts) or "Kein CAD-Programm gefunden!")
        first = not self._tools_ready
        self._tools_ready = True
        self._update_mode_tabs()
        if first:
            self._show_mode_state(initial=True)
        if not self._offer_checked:
            self._offer_checked = True
            QTimer.singleShot(800, self._maybe_offer_portable)

    # ------------------------------------------------------------------ portable Programme
    def _maybe_offer_portable(self):
        """Fehlende Programme einmalig zum Herunterladen anbieten (später über ❓ Hilfe)."""
        s = QSettings()
        offered = set(s.value("portable_offered", [], type=list) or [])
        tools = self.tool_map()
        missing = [k for k in TOOL_KINDS if not tools[k].ok and k not in offered and asset_pattern(k)]
        # OpenSCAD allein ist kein Grund zu fragen, wenn PythonSCAD vorhanden ist
        if missing == ["openscad"] and tools["pythonscad"].ok:
            missing = []
        if not missing:
            if not any(t.ok for t in tools.values()) and not self.onshape.configured:
                QMessageBox.warning(self, APP, "Es wurde kein CAD-Programm gefunden und kein Onshape-Schlüssel "
                                    "eingetragen.\n\nÜber ❓ Hilfe → CAD-Programme lässt sich eine portable "
                                    "Version laden.")
            return
        dlg = DownloadOfferDialog(missing, tools, self)
        accepted = dlg.exec() == QDialog.DialogCode.Accepted
        s.setValue("portable_offered", sorted(offered | set(missing)))
        if accepted and dlg.selected():
            self.start_portable(dlg.selected())
        else:
            self._status("Portable Programme lassen sich später über ❓ Hilfe → CAD-Programme laden.", 8000)

    def start_portable(self, kinds: list[str]):
        for k in kinds:
            self.installer.enqueue(k)
        self.show_help(programs=True)

    def show_help(self, programs: bool = False):
        if self._help is None:
            self._help = HilfeDialog(self)
        if programs:
            self._help.show_programs()
        else:
            self._help.show()
            self._help.raise_()

    def _on_portable_progress(self, kind: str, pct: int, text: str):
        self._status(f"{TOOL_NAMES[kind]}: {pct} % – {text}", 0)

    def _on_portable_finished(self, kind: str, ok: bool, msg: str):
        if ok:
            self._status(msg, 8000)
            self.redetect_tools()
        else:
            self._status(f"{TOOL_NAMES[kind]}: Laden fehlgeschlagen", 8000)
            QMessageBox.warning(self, APP, f"{TOOL_NAMES[kind]} konnte nicht geladen werden:\n\n{msg}\n\n"
                                f"Alternative: von {RELEASE_PAGES[kind]} herunterladen und in den Ordner "
                                f"„tools/{kind}“ entpacken.")

    def mode_available(self, key: str) -> bool:
        if key == "onshape":
            return self.onshape.configured
        return self.renderer.tool_for(key) is not None

    def _update_mode_tabs(self):
        for i, m in enumerate(MODES):
            ok = self.mode_available(m.key)
            self.mode_bar.setTabTextColor(i, theme.qc("tab_ok") if ok else theme.qc("tab_off"))
            tip = {"scad": "OpenSCAD-Code (.scad) – rechnet mit OpenSCAD oder PythonSCAD",
                   "python": "PythonSCAD: OpenSCAD mit Python-Syntax",
                   "freecad": "FreeCAD-Python-Skript (Part) – liefert auch STEP und FCStd",
                   "onshape": "Onshape-FeatureScript über die API (kostet API-Aufrufe)",
                   "solidcraft": "SolidCraft: parametrisches CAD mit JSON-Befehlen – liefert auch STEP"}[m.key]
            self.mode_bar.setTabToolTip(i, tip + ("" if ok else f"\n\nNicht verfügbar: {m.missing_hint}") +
                                        f"\n\nStrg+{i + 1}")
        self._update_onshape_label()

    def _update_onshape_label(self):
        if self.onshape.configured:
            today, total = self.onshape_store.counts()
            self.onshape_label.setText(f"Onshape-API: heute {today} · gesamt {total}")
        else:
            self.onshape_label.setText("")

    # ------------------------------------------------------------------ Reiter wechseln
    def _on_mode_tab(self, index: int):
        key = MODES[index].key
        if key == self.mode_key:
            return
        self._live_timer.stop()
        self._param_timer.stop()
        self.mode_key = key
        self._switching = True
        try:
            self.editor.use_document(self.st.doc)
        finally:
            self._switching = False
        self._show_mode_state()

    def set_mode(self, key: str):
        self.mode_bar.setCurrentIndex(next(i for i, m in enumerate(MODES) if m.key == key))

    def _show_mode_state(self, initial: bool = False):
        """Editor, Ansicht, Meldungen und Knöpfe an den aktuellen Reiter anpassen."""
        m, st = self.mode, self.st
        self._after_text_change()
        self._refresh_history()
        self._update_title()
        self.cb_live.setEnabled(m.live)
        self.cb_live.setToolTip("Beim Tippen im Editor automatisch neu berechnen" if m.live else
                                "Bei Onshape aus – jede Berechnung kostet API-Aufrufe.")
        self._update_actions()
        if not self.renderer.busy and not self.onshape.busy:
            self.act_render.setText("▶ Berechnen  ●" if st.dirty_params else "▶ Berechnen")
        self.fem.set_mode(m.key)
        if not self.right.isHidden() and self.right.currentWidget() is self.guide:
            self.guide.follow_mode(m.key)
        res = st.last_result
        self.editor.set_markers(res.errors if res else [], res.warnings if res else [])
        self._show_check_bar()
        self._show_log(res)
        if res and not res.ok and not res.cancelled:
            self.error_label.setText("⚠ " + res.summary())
            self.error_bar.show()
        else:
            self.error_bar.hide()
        # Ansicht
        if st.last_ok and st.last_ok.stl_path and st.last_ok.stl_path.exists():
            self.viewer.load_model(st.last_ok.stl_path, fit=True)
            if res and not res.ok and not res.cancelled:
                self.viewer.set_banner("Fehler – angezeigt wird das letzte gültige Modell", "err")
            else:
                self.viewer.set_banner("", "")
        else:
            self.viewer.clear()
            if not self.mode_available(m.key) and self._tools_ready:
                self.viewer.set_banner(f"{m.title} nicht verfügbar: {m.missing_hint}", "err")
            elif self.editor.toPlainText().strip() and m.live and self._tools_ready:
                self.render_now("Sitzung")
            elif not self.editor.toPlainText().strip():
                self.viewer.set_banner(f"{m.title}: Start-Anweisung über „💬 An Chat“ senden und Code aus dem "
                                       f"Chat übernehmen – oder in der 📖 Anleitung das Beispiel laden.", "busy")
            elif m.key == "onshape":
                self.viewer.set_banner("Onshape: mit ▶ Berechnen senden (≈ 5 API-Aufrufe)", "busy")

    def _update_actions(self):
        key, st = self.mode_key, self.st
        ok = st.last_ok
        self.act_3mf.setEnabled(key in ("scad", "python", "solidcraft"))
        self.act_step.setEnabled(key in ("freecad", "solidcraft"))
        self.act_fcstd.setEnabled(key == "freecad")
        self.act_freecad.setVisible(key in ("freecad", "solidcraft"))
        has_model = bool(ok and ok.stl_path and ok.stl_path.exists())
        self.print_btn.setVisible(has_model)
        self.viewer.place_corner()
        if key == "solidcraft":
            self.act_freecad.setText("🧩 In SolidCraft öffnen")
            self.act_freecad.setEnabled(bool(ok and self.tool_map()["solidcraft"].gui))
        else:
            self.act_freecad.setText("🧩 In FreeCAD öffnen")
            self.act_freecad.setEnabled(bool(ok and ok.fcstd_path))
        self.act_push.setEnabled(key != "onshape")
        self.act_push.setText("Aktuelles Modell nach Onshape senden (STEP, echte Flächen) …"
                              if key in ("freecad", "solidcraft")
                              else "Aktuelles Modell nach Onshape senden (STL, Netzkörper) …")
        self.act_open_onshape.setEnabled(bool(self.onshape.client.doc_url()))

    # ------------------------------------------------------------------ Code laden / berechnen
    def load_code(self, code: str, source: str, key: str | None = None):
        code = code.replace("\r\n", "\n")
        key = key or detect_mode(code)
        switched = key != self.mode_key
        if switched:
            self.set_mode(key)
        st = self.st
        same = code.strip() == self.editor.toPlainText().strip()
        if not same:
            self.editor.set_code(code)
            st.file = None
            self._update_title()
        self.tabs.setCurrentWidget(self.editor)
        if key == "onshape" and same and st.last_result and st.last_result.ok:
            self._status("Dieser Code ist bereits in Onshape berechnet.", 4000)
            return
        where = f"Code übernommen → Reiter {self.mode.title}" + (" (automatisch erkannt)" if switched else "")
        if key == "onshape" and source != "Editor":
            # Jede Onshape-Berechnung kostet API-Aufrufe: nur auf ausdrücklichen Klick senden
            st.dirty_params = True
            self.act_render.setText("▶ Berechnen  ●")
            self.viewer.set_banner("Onshape: Code übernommen – mit ▶ Berechnen senden (≈ 5 API-Aufrufe)", "busy")
            self._status(where + " – mit ▶ Berechnen an Onshape senden", 8000)
            return
        if not self._accept_code(key, code, source):
            self._status(where + " – noch nicht ausgeführt: bitte durchsehen und ▶ Ausführen", 8000)
            return
        self.render_now(source)
        self._status(where, 5000)

    def _accept_code(self, key: str, code: str, source: str) -> bool:
        """Darf neuer Code sofort berechnet werden? PythonSCAD/FreeCAD-Code von außen erst nach Freigabe."""
        st = self.states[key]
        if key not in PY_MODES or source in TRUSTED_SOURCES:
            st.unconfirmed, st.findings = False, []
            self._show_check_bar()
            return True
        st.findings = sicherheit.scan_python(code)
        if self.cfg.get("python_auto_run") and not st.findings:
            st.unconfirmed = False
            self._show_check_bar()
            return True
        st.unconfirmed = True
        st.last_result = None
        if key == self.mode_key:
            self.editor.set_markers([], st.findings)
            self._show_check_bar()
            self.error_bar.hide()
            self.viewer.set_banner("Neuer Python-Code – erst durchsehen, dann ▶ Ausführen (F5)", "busy")
        return False

    def _show_check_bar(self):
        st = self.st
        if self.mode_key not in PY_MODES or not st.unconfirmed:
            self.check_bar.hide()
            return
        if st.findings:
            items = "<br>".join(f"Zeile {ln}: {html.escape(msg)}" for ln, msg in st.findings[:5])
            more = f"<br>… und {len(st.findings) - 5} weitere" if len(st.findings) > 5 else ""
            self.check_label.setText(
                "<b>⚠ Vorsicht: Dieser Code enthält Befehle, die eine Konstruktion nicht braucht.</b> "
                "Nur ausführen, wenn klar ist, was sie tun – sonst die KI um Code ohne diese Befehle bitten.<br>"
                + items + more)
            theme.style(self.check_bar, "background:$err_bg; border-bottom:1px solid $err_line;")
        else:
            self.check_label.setText(
                "<b>Neuer Python-Code – noch nicht ausgeführt.</b> Python-Code kann auf deine Dateien zugreifen, "
                "deshalb führt NIT-CAD ihn erst aus, wenn du ihn kurz durchgesehen hast: <b>▶ Ausführen</b> (F5).")
            theme.style(self.check_bar, "background:$warn_bg; border-bottom:1px solid $warn_line;")
        self.check_bar.show()

    def paste_from_clipboard(self):
        text = QGuiApplication.clipboard().text()
        code = extract_code(text) or text
        if code.strip():
            self.load_code(code, "Einfügen")

    def _on_clipboard(self):
        if not self.cb_auto.isChecked():
            return
        text = QGuiApplication.clipboard().text()
        if not text or text == self._ignore_clip:
            return
        fw = QApplication.focusWidget()
        if self.isActiveWindow() and fw is not None and not self.chat.isAncestorOf(fw):
            return  # Kopieren im eigenen Editor o. Ä. ignorieren
        code = extract_code(text)
        if code:
            self.load_code(code, "Chat")

    def render_now(self, source: str = "Editor"):
        code = self.editor.toPlainText()
        if not code.strip():
            return
        key = self.mode_key
        if key == "onshape":
            if not self.onshape.configured:
                self.viewer.set_banner("Onshape: zuerst den API-Schlüssel unter ⚙ Einstellungen eintragen.", "err")
                if QMessageBox.question(self, APP, "Für Onshape wird ein API-Schlüssel gebraucht.\n\n"
                                        "Jetzt die Einstellungen öffnen?") == QMessageBox.StandardButton.Yes:
                    self.open_settings()
                return
            self.st.dirty_params = False
            self.act_render.setText("▶ Berechnen")
            self.onshape.render(code, key, source)
            return
        st = self.st
        if key in PY_MODES and st.unconfirmed:
            if source != "Editor":
                return      # Schieberegler, Live, Sitzung: erst nach Freigabe
            if st.findings and QMessageBox.warning(
                    self, APP, "Dieser Code enthält auffällige Befehle:\n\n" +
                    "\n".join(f"Zeile {ln}: {msg}" for ln, msg in st.findings[:8]) +
                    "\n\nTrotzdem ausführen?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                return
            st.unconfirmed, st.findings = False, []
            self._show_check_bar()
            self.editor.set_markers([], [])
        if not self._tools_ready:
            self._status("Suche noch nach den CAD-Programmen …", 3000)
            return
        self.renderer.include_dir = str(self.st.file.parent) if self.st.file else ""
        self.renderer.render(code, key, source)

    def cancel_render(self):
        if self.mode_key == "onshape":
            if self.onshape.busy:
                self.onshape.cancel()
                self.act_render.setText("▶ Berechnen")
                self.viewer.set_banner("Onshape-Ergebnis wird verworfen.", "")
        else:
            self.renderer.cancel()

    def _on_render_started(self, tool: str):
        self.act_render.setText("⏳ Berechne …")
        self.viewer.set_banner(f"Berechne mit {tool} …  (Esc = abbrechen)", "busy")
        self._status(f"Berechne mit {tool} …", 0)

    def _on_render_finished(self, res: RenderResult):
        self.act_render.setText("▶ Berechnen")
        st = self.states.get(res.lang) or self.st
        st.last_result = res
        if res.ok:
            st.last_ok = res
        if res.lang != self.mode_key:
            # Ergebnis eines anderen Reiters (Reiter wurde während der Berechnung gewechselt)
            if res.ok:
                self.history.add(res.code, res.lang, res.source)
            self._status(f"{BY_KEY[res.lang].title}: {res.summary()}", 6000)
            return
        self.editor.set_markers(res.errors, res.warnings)
        self._show_log(res)
        self._update_actions()
        if res.ok:
            self.error_bar.hide()
            # neuer Code → Ansicht einpassen; Parameter/Editor-Änderungen → Kamera bleibt
            url = self.viewer.load_model(res.stl_path, fit=res.source not in ("Parameter", "Editor", "Live"))
            self.fem.model_changed(res.lang)
            self._renders[url] = res
            self.viewer.set_banner("", "")
            self._save_session()
            warn = f"  ·  {len(res.warnings)} Warnung(en)" if res.warnings else ""
            self._status(f"{res.summary()}{warn}", 6000)
        elif res.cancelled:
            self.viewer.set_banner("", "")
            self._status("Berechnung abgebrochen.", 4000)
        else:
            self.viewer.set_banner("Fehler – angezeigt wird das letzte gültige Modell" if st.last_ok else
                                   "Fehler – siehe unten", "err")
            self.error_label.setText("⚠ " + res.summary())
            self.error_bar.show()
            self._status("Fehler beim Berechnen", 6000)

    def _show_log(self, res: RenderResult | None):
        if res is None:
            self.log.setPlainText("")
            self.tabs.setTabText(3, "Meldungen")
            return
        log = res.log.strip()
        if res.echos:
            log += "\n\n--- Ausgaben ---\n" + "\n".join(res.echos)
        if res.errors and not log:
            log = "\n".join(m for _, m in res.errors)
        self.log.setPlainText(log or res.summary())
        self.tabs.setTabText(3, "Meldungen ⚠" if (res.errors or res.warnings) else "Meldungen")

    def _on_model_loaded(self, msg: dict):
        self.st.stats = msg
        res = self._renders.pop(msg.get("url"), None)
        size = msg.get("size") or []
        if size:
            dims = " × ".join(f"{v:.1f}".replace(".", ",") for v in size)
            took = f"  ·  {res.seconds:.1f} s" if res else ""
            self._status(f"{dims} mm  ·  Volumen {msg.get('volume', 0) / 1000:.2f} cm³  ·  "
                         f"{msg.get('triangles', 0)} Dreiecke{took}".replace(".", ","), 10000)
        if res is None:
            return
        version, _new = self.history.add(res.code, res.lang, res.source, size, msg.get("volume", 0.0))

        def got(img):
            if not img.isNull():
                self.history.set_thumb(version, png_bytes(img, 240, 180))
            self._refresh_history()
        self.viewer.snapshot(got)

    # ------------------------------------------------------------------ Editor / Parameter
    def _on_text_changed(self):
        if self._switching:
            return
        self._text_timer.start()
        if self.cb_live.isChecked() and self.mode.live and not self._param_edit:
            self._live_timer.start()
        self._update_title(modified=True)

    def _after_text_change(self):
        self.params.update_from_code(self.editor.toPlainText(), self.mode_key)
        n = len(self.params.params)
        self.tabs.setTabText(1, f"Parameter ({n})" if n else "Parameter")

    def _on_param_changed(self, p, new_text: str):
        current = parse_params(self.editor.toPlainText(), self.mode_key)
        match = next((q for q in current if q.name == p.name), None)
        if match is None:
            return
        block = self.editor.document().findBlockByNumber(match.line)
        cur = QTextCursor(block)
        cur.setPosition(block.position() + match.start)
        cur.setPosition(block.position() + match.end, QTextCursor.MoveMode.KeepAnchor)
        self._param_edit = True
        try:
            cur.insertText(new_text)
        finally:
            self._param_edit = False
        if self.mode.live:
            self._param_timer.start()
        else:
            self.st.dirty_params = True
            self.act_render.setText("▶ Berechnen  ●")
            self.viewer.set_banner("Parameter geändert – mit ▶ Berechnen an Onshape senden (≈ 5 API-Aufrufe)", "busy")

    # ------------------------------------------------------------------ Verlauf
    def _refresh_history(self):
        self.history_list.clear()
        versions = [v for v in self.history.versions if v.lang == self.mode_key]
        for v in reversed(versions):
            item = QListWidgetItem(v.label)
            tp = self.history.thumb_path(v)
            if tp and tp.exists():
                item.setIcon(QIcon(QPixmap(str(tp))))
            item.setData(Qt.ItemDataRole.UserRole, v.nr)
            self.history_list.addItem(item)
        self.tabs.setTabText(2, f"Verlauf ({len(versions)})" if versions else "Verlauf")

    def _version_of(self, item):
        nr = item.data(Qt.ItemDataRole.UserRole)
        return next((v for v in self.history.versions if v.nr == nr), None)

    def _restore_version(self, item):
        v = self._version_of(item)
        if not v:
            return
        if v.lang != self.mode_key:
            self.set_mode(v.lang)
        self.editor.set_code(self.history.code_of(v))
        self.st.file = None
        self._accept_code(self.mode_key, "", "Verlauf")
        self.tabs.setCurrentWidget(self.editor)
        if self.mode.live:
            self.render_now(f"Verlauf v{v.nr}")
        else:
            self.viewer.set_banner(f"Version v{v.nr} geladen – mit ▶ Berechnen an Onshape senden", "busy")

    def _history_menu(self, pos):
        item = self.history_list.itemAt(pos)
        if not item:
            return
        v = self._version_of(item)
        m = QMenu(self)
        m.addAction("Wiederherstellen", lambda: self._restore_version(item))
        m.addAction("Als Datei speichern …", lambda: self._save_text_as(self.history.code_of(v), v.lang))
        m.exec(self.history_list.mapToGlobal(pos))

    # ------------------------------------------------------------------ An den Chat
    def _to_clipboard(self, text: str):
        self._ignore_clip = text
        QGuiApplication.clipboard().setText(text)

    def _paste_into_chat(self):
        def done(ok):
            self._status("In das Chat-Eingabefeld eingefügt – prüfen und absenden." if ok else
                         "In die Zwischenablage kopiert – im Chat mit Strg+V einfügen.", 6000)
        self.chat.paste_into_input(done)

    def send_text(self, text: str):
        self._to_clipboard(text)
        self._paste_into_chat()

    def send_error(self):
        res = self.st.last_result
        if not res or res.ok:
            self._status("Es gibt gerade keinen Fehler.", 3000)
            return
        self.send_text(prompts.error_report(res, res.lang))

    def send_code(self):
        code = self.editor.toPlainText()
        if code.strip():
            self.send_text(prompts.code_report(code, self.mode_key, self.st.stats.get("size")))

    def send_explain(self, snippet: str, first: int, last: int, focus: str = ""):
        """„Erklär mir das“: markierte Zeilen mit der Bitte um eine einfache Erklärung in den Chat."""
        self.set_side("chat")
        self.send_text(prompts.explain_report(snippet, self.mode_key, first, last, focus))

    def send_image(self):
        def got(img):
            if img.isNull():
                self._status("Kein Bild verfügbar.", 3000)
                return
            self._ignore_clip = ""
            QGuiApplication.clipboard().setImage(img)
            self._paste_into_chat()
        self.viewer.snapshot(got)

    def _goto_error(self):
        res = self.st.last_result
        if res and res.errors:
            ln = next((l for l, _ in res.errors if l), None)
            self.tabs.setCurrentWidget(self.editor)
            if ln:
                self.editor.goto_line(ln)
            elif res.onshape_url:
                QDesktopServices.openUrl(QUrl(res.onshape_url))

    def _on_download(self, path: str):
        p = Path(path)
        if p.suffix.lower() in (".scad", ".py", ".fs", ".fcmacro"):
            self.open_file(p)
        elif p.suffix.lower() == ".json" and solidcraft.looks_like_script(p.read_text(encoding="utf-8-sig",
                                                                                     errors="replace")):
            self.open_file(p)
        else:
            self._status(f"Heruntergeladen: {p}", 6000)

    # ------------------------------------------------------------------ FreeCAD / Onshape
    def _export_base(self) -> str:
        return self.st.file.stem if self.st.file else f"modell_{time.strftime('%Y%m%d-%H%M%S')}"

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

    # ------------------------------------------------------------------ 3D-Druck (Slicer) und Lasercutter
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

    # ------------------------------------------------------------------ Dateien
    def _update_title(self, modified=False):
        f = self.st.file
        name = f.name if f else "unbenannt"
        self.setWindowTitle(f"{APP} – {self.mode.title} – {name}{' *' if modified and f else ''}")

    def new_file(self):
        self.editor.set_code("")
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
            self, "Öffnen", str(self.work_dir),
            "CAD-Code (*.scad *.py *.fs *.FCMacro *.json);;" + ";;".join(m.file_filter for m in MODES) +
            ";;Alle Dateien (*)")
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
        self.set_mode(key)
        self.editor.set_code(code)
        self.st.file = path
        self._update_title()
        if self._accept_code(key, code, "Datei") and self.mode.live:
            self.render_now("Datei")

    def save(self):
        f = self.st.file
        if f:
            f.write_text(self.editor.toPlainText(), encoding="utf-8")
            self._update_title()
            self._status(f"Gespeichert: {f}", 4000)
        else:
            self.save_as()

    def save_as(self):
        path = self._save_text_as(self.editor.toPlainText(), self.mode_key)
        if path:
            self.st.file = path
            self._update_title()

    def _save_text_as(self, text: str, key: str) -> Path | None:
        m = BY_KEY.get(key, self.mode)
        path, _ = QFileDialog.getSaveFileName(self, "Speichern unter", str(self.work_dir / f"modell{m.ext}"),
                                              m.file_filter)
        if not path:
            return None
        p = Path(path)
        p.write_text(text, encoding="utf-8")
        self._status(f"Gespeichert: {p}", 4000)
        return p

    def export(self, fmt: str):
        res = self.st.last_ok
        if not res:
            QMessageBox.information(self, APP, "Es gibt noch kein berechnetes Modell.")
            return
        ext = {"fcstd": "FCStd"}.get(fmt, fmt)
        path, _ = QFileDialog.getSaveFileName(self, f"{fmt.upper()} exportieren",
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
                QMessageBox.warning(self, APP, "Export fehlgeschlagen:\n" + msg)
                return
        elif fmt == "3mf" and res.lang in ("scad", "python"):
            tool = self.renderer.tool_for(res.lang)
            src = self.render_dir / ("export.py" if res.lang == "python" else "export.scad")
            src.write_text(res.code, encoding="utf-8")
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                r = subprocess.run([*tool.cmd, "-o", path, *tool.args, str(src)], capture_output=True,
                                   text=True, timeout=self.renderer.timeout_s, creationflags=NO_WINDOW,
                                   encoding="utf-8", errors="replace")
            finally:
                QApplication.restoreOverrideCursor()
            if not Path(path).exists():
                QMessageBox.warning(self, APP, "Export fehlgeschlagen:\n" + (r.stdout + r.stderr)[-800:])
                return
        else:
            QMessageBox.information(self, APP, f"{fmt.upper()} gibt es in diesem Reiter nicht.")
            return
        self._status(f"Exportiert: {path}", 6000)

    # ------------------------------------------------------------------ Abgabe-Paket
    def submission_notes(self) -> list[str]:
        """Hinweise für die Lehrkraft: passt das Modell zum Code?"""
        st, code = self.st, self.editor.toPlainText()
        ok, res = st.last_ok, st.last_result
        notes = []
        if st.unconfirmed:
            notes.append("Der Code wurde noch nicht ausgeführt (Freigabe mit ▶ Ausführen fehlt).")
        if res and not res.ok and not res.cancelled:
            notes.append("Der aktuelle Code lässt sich nicht berechnen (Fehlermeldung).")
        if not ok:
            notes.append("Es gibt noch kein berechnetes Modell – das Paket enthält nur den Code.")
        elif ok.code.strip() != code.strip():
            notes.append("Der Code wurde nach der letzten erfolgreichen Berechnung geändert. Modell und Bild "
                         "zeigen die letzte berechnete Fassung.")
        return notes

    def create_submission(self, target: Path | None = None, values: dict | None = None):
        """Abgabe-Paket (ZIP) für die Lehrkraft. target/values: ohne Rückfragen (Selbsttest)."""
        m, st = self.mode, self.st
        code = self.editor.toPlainText()
        if not code.strip():
            QMessageBox.information(self, APP, f"Im Reiter {m.title} steht noch kein Code.")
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
            folder = self.work_dir / "Abgaben"
            folder.mkdir(parents=True, exist_ok=True)
            path, _ = QFileDialog.getSaveFileName(self, "Abgabe-Paket speichern", str(folder / abgabe.dateiname(a)),
                                                  "ZIP-Datei (*.zip)")
            if not path:
                return
            target = Path(path)
        fassungen = []
        if values.get("verlauf"):
            for v in versions:
                tp = self.history.thumb_path(v)
                fassungen.append(abgabe.Fassung(v.nr, v.time, v.source, self.history.code_of(v),
                                                tp.read_bytes() if tp and tp.exists() else None, list(v.size)))

        def finish(png: bytes | None):
            try:
                abgabe.erstelle(target, a, stl=stl if values.get("stl") else None,
                                step=step if values.get("step") else None, bild=png, fassungen=fassungen)
            except OSError as exc:
                QMessageBox.warning(self, APP, f"Das Abgabe-Paket konnte nicht gespeichert werden:\n\n{exc}")
                return
            self._status(f"Abgabe-Paket gespeichert: {target}", 10000)
            if self.selbsttest:
                return
            box = QMessageBox(self)
            box.setWindowTitle("Abgabe-Paket")
            box.setIcon(QMessageBox.Icon.Information)
            box.setText(f"<b>Abgabe-Paket gespeichert.</b><br><br>{html.escape(str(target))}<br><br>"
                        "Diese ZIP-Datei jetzt abgeben, zum Beispiel in Moodle hochladen.")
            b_folder = box.addButton("Ordner öffnen", QMessageBox.ButtonRole.ActionRole)
            box.addButton(QMessageBox.StandardButton.Ok)
            box.exec()
            if box.clickedButton() is b_folder:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(target.parent)))

        if values.get("bild") and ok:
            self.viewer.snapshot(lambda img: finish(None if img.isNull() else png_bytes(img, 1600, 1200)))
        else:
            finish(None)

    # ------------------------------------------------------------------ Updates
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

    # ------------------------------------------------------------------ Einstellungen / Sitzung
    def open_settings(self):
        dlg = SettingsDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            self._update_mode_tabs()
            return
        dlg.store_keys()
        old_url = self.cfg.get("chat_url", "")
        self.cfg["chat_url"] = dlg.url.text().strip()
        self.cfg["openscad_path"] = dlg.scad.text().strip()
        self.cfg["pythonscad_path"] = dlg.pyscad.text().strip()
        self.cfg["freecad_path"] = dlg.freecad.text().strip()
        self.cfg["solidcraft_path"] = dlg.solidcraft.text().strip()
        self.cfg["work_dir"] = dlg.work.text().strip()
        self.cfg["auto_clipboard"] = self.cb_auto.isChecked()
        self.cfg["python_auto_run"] = dlg.py_auto.isChecked()
        self.cfg["solidcraft_allow_files"] = dlg.sc_files.isChecked()
        self.cfg["theme"] = dlg.theme.currentData()
        self.cfg["web_dark"] = dlg.web_dark.isChecked()
        self.cfg["updates"] = dlg.updates.currentData()
        theme.T.set_mode(self.cfg["theme"], self.cfg["web_dark"])
        self.renderer.solidcraft_allow_files = self.cfg["solidcraft_allow_files"]
        if "_config_error" in self.cfg:
            QMessageBox.warning(self, APP, "config.json ist fehlerhaft und wird nicht überschrieben.")
        else:
            save_config(self.cfg)
        if self.cfg["chat_url"] != old_url:
            self.chat.set_home(self.cfg["chat_url"])
        self._tools_ready = False
        self.tool_label.setText("Suche CAD-Programme …")
        self._update_mode_tabs()
        self._detect_tools()

    def _on_theme(self, dark: bool):
        """Hell/Dunkel umgeschaltet: alles nachfärben, was nicht über theme.style läuft."""
        self._update_mode_tabs()
        self.editor.apply_theme()
        self.viewer.set_theme(dark)
        self.fem.apply_theme()

    def _save_session(self):
        data = {"mode": self.mode_key,
                "side": ["chat", "browser", "guide"][self.right.currentIndex()] if not self.right.isHidden() else "",
                "modes": {k: {"code": st.doc.toPlainText(), "file": str(st.file) if st.file else "",
                              "trusted": not st.unconfirmed} for k, st in self.states.items()}}
        try:
            self.session_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def _restore(self):
        s = QSettings()
        if s.value("geometry"):
            self.restoreGeometry(s.value("geometry"))
        if s.value("main_split"):
            self.main_split.restoreState(s.value("main_split"))
        if s.value("left_split"):
            self.left_split.restoreState(s.value("left_split"))
        self.cb_live.setChecked(s.value("live", False, type=bool))
        mode, side = MODES[0].key, "chat"
        self._switching = True     # Laden ist keine Änderung durch die Lernenden
        if self.session_file.exists():
            try:
                data = json.loads(self.session_file.read_text(encoding="utf-8"))
                if "modes" not in data:   # ältere Sitzungsdatei: nur ein Code
                    code = data.get("code", "")
                    data = {"mode": detect_mode(code), "modes": {detect_mode(code): data}}
                for k, d in data.get("modes", {}).items():
                    if k in self.states:
                        code = d.get("code", "")
                        self.states[k].doc.setPlainText(code)
                        f = d.get("file")
                        self.states[k].file = Path(f) if f and Path(f).exists() else None
                        if k in PY_MODES and code.strip() and not d.get("trusted", True):
                            self.states[k].unconfirmed = True
                            self.states[k].findings = sicherheit.scan_python(code)
                mode = data.get("mode") if data.get("mode") in self.states else MODES[0].key
                side = data.get("side", "chat")
            except (OSError, ValueError):
                pass
        self._switching = False
        self.set_mode(mode)
        if side:
            self.set_side(side)
        else:
            self.set_side("chat")
            self.set_side("chat", toggle=True)
        self._after_text_change()
        self._update_title()
        self._refresh_history()
        self._update_mode_tabs()
        self._update_actions()

    def closeEvent(self, e):
        s = QSettings()
        s.setValue("geometry", self.saveGeometry())
        s.setValue("main_split", self.main_split.saveState())
        s.setValue("left_split", self.left_split.saveState())
        s.setValue("live", self.cb_live.isChecked())
        self._save_session()
        self.renderer.cancel(silent=True)
        self.fem.runner.cancel(silent=True)
        self.onshape.cancel()
        self.viewer.shutdown()
        self._apply_ready_update()
        super().closeEvent(e)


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
                win.editor.set_code((APP_DIR / "beispiele" / name).read_text(encoding="utf-8"))
                win._after_text_change()
                check(win.mode_key == mode, f"Reiter {mode}")
                check(len(win.params.params) > 0, f"Regler im Beispiel {name}")
            win.editor.request_explain()
            check("Erkläre mir bitte" in QGuiApplication.clipboard().text(), "Erklär mir das")
            win.create_submission(tmp / "abgabe.zip", {"name": "Selbsttest", "verlauf": True})
            check((tmp / "abgabe.zip").is_file(), "Abgabe-Paket")
            dlg = AbgabeDialog(win, win.mode.title, False, False, 0, win.submission_notes())
            dlg.close()
            laser_dlg = LaserDialog(win, _test_stl(tmp / "quader.stl"), "quader", tmp / "Laser")
            laser_dlg.show()
            laser_dlg.vorschau.grab()                                          # einmal zeichnen
            laser_files = laser_dlg.speichern(tmp / "Laser" / "quader.svg", "beide")
            check([f.suffix for f in laser_files] == [".svg", ".dxf"] and all(f.is_file() for f in laser_files),
                  "Lasercutter: SVG und DXF")
            check("20,0 × 10,0 mm" in laser_dlg.info.text(), "Lasercutter: Maße")
            laser_dlg.close()
            win._fill_print_menu()
            check(any("Anderes Programm" in a.text() for a in win.print_menu.actions()), "Menü am Knopf 3D-Druck")
            check(win.print_btn.text().startswith("🖨"), "Knopf 3D-Druck")
            SettingsDialog(win).close()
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
        mode = next((m for m in ("freecad", "python", "scad", "solidcraft") if win.mode_available(m)), None)
        if mode is None:
            finish("ohne CAD-Programm")
            return
        name = next(n for m, n in BEISPIELE.values() if m == mode)

        def loaded(msg: dict):
            check(len(msg.get("size") or []) == 3, f"3D-Ansicht zeigt das Beispiel {name}")
            res = win.states[mode].last_ok
            check(bool(res and res.stl_path and res.stl_path.exists()), f"STL für {name}")
            if mode == "freecad":
                check(bool(res and res.step_path and res.step_path.exists()), f"STEP für {name}")
            stl = win._copy_for(res.stl_path, "3D-Druck", ".stl") if res and res.stl_path else None
            check(bool(stl and stl.is_file()), f"STL für den Slicer ({name})")
            files = win.open_laser(tmp / "laser.svg") or []
            check(len(files) == 2 and all(f.stat().st_size > 200 for f in files), f"Lasercutter ({name})")
            QTimer.singleShot(500, lambda: finish(f"{BY_KEY[mode].title} gerechnet und angezeigt"))

        def failed(res):
            if res.lang == mode and not res.ok:
                errors.append(f"Beispiel {name} lässt sich nicht berechnen: {res.summary()}")
                finish()

        win.viewer.loaded.connect(loaded)
        win.renderer.finished.connect(failed)
        win.load_code((APP_DIR / "beispiele" / name).read_text(encoding="utf-8"), "Beispiel", mode)

    def timeout():
        errors.append("Zeitüberschreitung")
        finish()

    QTimer.singleShot(1500, steps)
    QTimer.singleShot(3000, render_example)
    QTimer.singleShot(150_000, timeout)


def main():
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    selbsttest = "--selbsttest" in sys.argv
    if selbsttest:
        import tempfile
        tmp = Path(tempfile.mkdtemp(prefix="nitcad-selbsttest-"))
        os.environ["NITCAD_CONFIG"] = str(tmp / "config.json")   # nie die echten Einstellungen
    cfg = load_config()
    if cfg.get("software_webgl"):
        flags = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "")
        os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (flags + " --enable-unsafe-swiftshader --ignore-gpu-blocklist").strip()
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    QCoreApplication.setOrganizationName(SELBSTTEST if selbsttest else APP)
    QCoreApplication.setApplicationName(SELBSTTEST if selbsttest else APP)
    QCoreApplication.setApplicationVersion(VERSION)
    if IS_WIN:   # eigenes Symbol in der Taskleiste statt dem von Python
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("NIT.NIT-CAD")
        except (AttributeError, OSError):
            pass
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    theme.init(app, cfg.get("theme", "auto"), bool(cfg.get("web_dark", True)))
    if ICON.exists():
        app.setWindowIcon(QIcon(str(ICON)))
    if selbsttest:
        cfg.update(_selbsttest=True, chat_url="", work_dir=str(tmp / "arbeit"), updates="aus")
        win = MainWindow(cfg)
        win.show()
        run_selbsttest(app, win, tmp)
        code = app.exec()
        shutil.rmtree(tmp, ignore_errors=True)
        sys.exit(code)
    moved = umzug.migrate(APP, cfg)
    win = MainWindow(cfg)
    if moved:
        win._status("Übernommen von „CAD-Werkbank“: " + ", ".join(moved), 10000)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
