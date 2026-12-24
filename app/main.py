"""NIT-CAD – links Konstruktion (FreeCAD · SolidCraft · PythonSCAD · Onshape) mit FEM,
rechts KI-Chat, Browser oder Anleitung (Auswahl über die Leiste ganz links)."""
from __future__ import annotations

import html
import json
import os
import shutil
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import QCoreApplication, QSettings, QSize, QStandardPaths, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication, QIcon, QKeySequence, QPixmap, QShortcut, QTextCursor
from PySide6.QtWebEngineWidgets import QWebEngineView  # noqa: F401  (vor QApplication laden)
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                               QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QProgressDialog, QPushButton,
                               QSplitter, QStackedWidget, QTabBar, QTabWidget, QToolButton, QVBoxLayout, QWidget)

import lehrer_vorlagen
import problem
import prompts
import sicherheit
import slicer
import theme
import umzug
import updater
from version import AUTOR, JAHR, LIZENZ, VERSION
from browser_panel import BrowserPanel
from chat_panel import ChatPanel
from codeutil import detect_mode, extract_code
from config import (APP_DIR, IS_WIN, TOOL_KINDS, TOOL_NAMES, ToolInfo, find_tool, load_config, portable_dirs,
                    save_config)
from druck_dialog import DruckDialog
from hilfe_dialog import DownloadOfferDialog, HilfeDialog
from portable import RELEASE_PAGES, PortableInstaller, asset_pattern
from problem_dialog import ProblemDialog
from editor import CodeEditor
from fem_panel import FemPanel
from guide_panel import GuidePanel
from history import History
from modes import BY_KEY, MODES, Mode
from onshape_client import OnshapeRenderer, OnshapeStore
from params import ParamPanel, parse_params
from renderer import Renderer, RenderResult
from viewer import Viewer

# Teile des Hauptfensters (jeweils eine eigene Datei, siehe README „Für Entwickler“)
from einstellungen_dialog import SettingsDialog
from fenster_basis import APP, BEISPIELE, ICON, PY_MODES, TRUSTED_SOURCES, ModeState, emoji_icon, png_bytes
from fenster_chat import ChatMixin
from fenster_code import CodeMixin
from fenster_datei import DateiMixin
from fenster_leisten import LeistenMixin
from fenster_updates import UpdateMixin
from fenster_weitergeben import WeitergebenMixin
from selbsttest import SELBSTTEST, run_selbsttest
from sprache import bestimme, datei, dezimal, kuerzel, t, zahlenformat


# ====================================================================== Hauptfenster

class MainWindow(LeistenMixin, CodeMixin, ChatMixin, WeitergebenMixin, DateiMixin, UpdateMixin, QMainWindow):
    """Das Hauptfenster. Die Mixins davor bringen je einen Teil der Methoden mit (Leisten, Code, Chat, Weitergeben,
    Datei, Updates); sie arbeiten mit denselben Attributen (self.editor, self.cfg, …)."""
    tools_found = Signal(object, object, object)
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
        self.renderer.extra_args = {"pythonscad": list(cfg.get("pythonscad_extra_args", []))}
        self.renderer.solidcraft_allow_files = bool(cfg.get("solidcraft_allow_files", False))
        self.onshape_store = OnshapeStore(self.data_dir / "onshape.json")
        self.onshape = OnshapeRenderer(self.onshape_store, self.render_dir, self)
        self.tools = (ToolInfo("pythonscad"), ToolInfo("freecad"), ToolInfo("solidcraft"))
        self.slicers: list[slicer.Slicer] = []
        self.installer = PortableInstaller(self.data_dir, self)
        self.updater = updater.Updater(self.data_dir, self)
        self._update_ready: tuple[updater.Update, Path] | None = None   # beim Schließen einspielen
        self._update_now = False             # nach dem Laden sofort einspielen (sonst beim Schließen)
        self._update_progress: QProgressDialog | None = None
        self.neustart = False                # nach dem Schließen neu starten (Sprache gewechselt)
        self._help: HilfeDialog | None = None
        self._druck_dlg: DruckDialog | None = None       # offenes Fenster Druck-Check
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
        self._setup_font_size()              # erst jetzt: gilt für die Dokumente aller Reiter
        self.viewer.set_fem_colors(cfg.get("fem_farben", "regenbogen"))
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

        # --- Reiter für die Werkzeuge: oben neben 📁 Datei. Der aktive Reiter geht nahtlos in die Zeile mit
        # seinen Knöpfen darunter über (gleiche Farbe, blauer Strich oben), wie bei einem Menüband.
        self.mode_bar = QTabBar()
        self.mode_bar.setExpanding(False)
        self.mode_bar.setDocumentMode(True)
        self.mode_bar.setDrawBase(False)
        theme.style(
            self.mode_bar,
            "QTabBar::tab { padding:6px 16px 7px 16px; font-size:13px; font-weight:600; background:transparent;"
            " border:1px solid transparent; border-top:3px solid transparent; border-bottom:none; margin-right:2px;"
            " border-top-left-radius:7px; border-top-right-radius:7px; }"
            "QTabBar::tab:hover:!selected { background:$hover; }"
            "QTabBar::tab:selected { background:$tab_sel_bg; color:$tab_sel_text; border:1px solid $tab_border;"
            " border-top:3px solid $accent; border-bottom:none; }")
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
        self.history_list.setToolTip(t("Doppelklick: diese Version wiederherstellen",
                                       "Double-click: restore this version"))
        self.history_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)

        self.fem = FemPanel(self, self.render_dir)
        self.tabs = QTabWidget()
        self.code_page = QWidget()            # Code mit eigener kleiner Leiste (Zurück, Vor, Einfügen …)
        cpl = QVBoxLayout(self.code_page)
        cpl.setContentsMargins(0, 0, 0, 0)
        cpl.setSpacing(0)
        self.code_bar = self._build_code_bar()
        cpl.addWidget(self.code_bar)
        cpl.addWidget(self._build_change_bar())
        cpl.addWidget(self.editor, 1)
        self.tabs.addTab(self.code_page, "Code")
        self.tabs.addTab(self.params, t("Parameter", "Parameters"))
        self.tabs.addTab(self.history_list, t("Verlauf", "History"))
        self.tabs.addTab(self.log, t("Meldungen", "Messages"))
        self.tabs.addTab(self.fem, "FEM")
        self.tabs.setTabToolTip(4, t("Festigkeit berechnen (Finite-Elemente-Methode, Oberstufe) – FreeCAD und SolidCraft",
                                     "Calculate strength (finite element method, upper school) – FreeCAD and "
                                     "SolidCraft"))

        # gelbe Leiste: fremder Python-Code wartet auf Freigabe
        self.check_bar = QWidget()
        theme.style(self.check_bar, "background:$warn_bg; border-bottom:1px solid $warn_line;")
        cb = QHBoxLayout(self.check_bar)
        cb.setContentsMargins(8, 4, 8, 4)
        self.check_label = QLabel()
        self.check_label.setWordWrap(True)
        theme.style(self.check_label, "color:$warn_text; border:none;")
        btn_run = QPushButton(t("▶ Ausführen", "▶ Run"))
        btn_run.setToolTip(t("Code freigeben und berechnen (F5)", "Approve the code and build the model (F5)"))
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
        self.error_label.setToolTip(t("Klicken: zur Fehlerzeile springen", "Click: jump to the line with the error"))
        self.error_label.mousePressEvent = lambda e: self._goto_error()
        btn_err = QPushButton(t("Fehler an Chat senden", "Send error to chat"))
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

        # oben Zeile 1: 📁 Datei und die Reiter; Zeile 2: die Knöpfe des aktiven Reiters; dann 3D-Ansicht und Code
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(0)
        self.head = self._build_head()
        self.reiter_bar = self._build_toolbar()
        ll.addWidget(self.head)
        ll.addWidget(self.reiter_bar)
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
        self.onshape_label.setToolTip(t("Onshape-API-Aufrufe von NIT-CAD (Education: 2.500 pro Jahr)",
                                        "Onshape API calls made by NIT-CAD (Education: 2,500 per year)"))
        self.statusBar().addPermanentWidget(self.onshape_label)
        self.tool_label = QLabel(t("Suche CAD-Programme …", "Looking for CAD programs …"))
        theme.style(self.tool_label, "color:$muted2; padding-right:8px;")
        self.statusBar().addPermanentWidget(self.tool_label)

    SIDES = [("chat", "💬", t("KI-Chat",
                             "AI chat"), t("Der KI-Chat (z. B. AIS.chat oder fobizz) – Code mit ▶ In CAD übernehmen holen",
                                        "The AI chat (e.g. AIS.chat or fobizz) – fetch code with ▶ Send to CAD")),
             ("browser", "🌐", "Browser", t("Ein normaler Browser mit Adresszeile (Strg+L), z. B. für Tutorials",
                                           "A normal browser with an address bar (Ctrl+L), e.g. for tutorials")),
             ("guide", "📖", t("Anleitung", "Guide"), t("Bebilderte Anleitung zu jedem Reiter und zu FEM",
                                           "Illustrated guide to every tab and to FEM"))]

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
        logo.setToolTip(t(f"NIT-CAD {VERSION} – Konstruieren mit KI\n© {JAHR} {AUTOR} · {LIZENZ}-Lizenz",
                          f"NIT-CAD {VERSION} – Designing with AI\n© {JAHR} {AUTOR} · {LIZENZ} licence"))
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
            b = side_button(icon, text, tip + t("\n\nNochmal klicken: rechten Bereich ein-/ausblenden",
                                                "\n\nClick again: show/hide the right-hand side"))
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, k=key: self.set_side(k, toggle=True))
            self.side_buttons[key] = b
        v.addStretch(1)
        teacher = side_button("🎓", t("Lehrkräfte",
                                     "Teachers"), t("Kopiervorlagen für AIS.chat-Dialogpartner (ein Bot je Werkzeug)",
                                                   "Templates for AIS.chat dialogue partners (one bot per tool)"))
        teacher.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        tm = QMenu(teacher)
        for i, vorlage in enumerate(lehrer_vorlagen.VORLAGEN):
            tm.addAction(t(f"Dialogpartner: {vorlage['titel']}",
                           f"Dialogue partner: {vorlage['titel']}"), lambda i=i: self.open_template(i))
        fertig = [v for v in lehrer_vorlagen.VORLAGEN if v.get("link")]
        if fertig:
            tm.addSeparator()
            for vorlage in fertig:
                name = dict(vorlage["felder"]).get(lehrer_vorlagen.FELD_NAME, vorlage["titel"])
                tm.addAction(t(f"Fertig in AIS.chat öffnen: {name}", f"Open ready-made in AIS.chat: {name}"),
                             lambda u=vorlage["link"]: self.open_dialogpartner(u))
        teacher.setMenu(tm)
        side_button("❓", t("Hilfe", "Help"), t("CAD-Programme (portable Versionen laden) und Kurzanleitung",
                                    "CAD programs (download portable versions) and quick guide")).clicked.connect(
            lambda: self.show_help())
        side_button("⚙", t("Optionen",
                           "Options"), t("Einstellungen: Programme, Chat-Adresse, Onshape-Schlüssel, Sicherheit",
                                       "Settings: programs, chat address, Onshape key, security")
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
            code = datei(APP_DIR / "beispiele", name).read_text(encoding="utf-8")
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
        elif what == "problem":
            self.report_problem()
        elif what == "lehrer":      # Nummer oder Reiter (nitcad:lehrer/freecad)
            if value.isdigit():
                idx = int(value)
            else:
                name = BY_KEY[value].title if value in BY_KEY else value
                idx = next((i for i, v in enumerate(lehrer_vorlagen.VORLAGEN)
                            if v["titel"].startswith(t("Konstruktionspartner",
                                                       "Design partner")) and f"– {name} " in v["titel"]), 0)
            self.open_template(min(idx, len(lehrer_vorlagen.VORLAGEN) - 1))
        elif what == "browser":
            self.set_side("browser")
            self.browser.open(value)

    # Die Leisten oben und über dem Code: fenster_leisten.py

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
        self.viewer.failed.connect(lambda m: self._status(t(f"3D-Ansicht: {m}", f"3D view: {m}"), 8000))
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
            p = find_tool("pythonscad", self.cfg.get("pythonscad_path", ""), dirs)
            f = find_tool("freecad", self.cfg.get("freecad_path", ""), dirs)
            sc = find_tool("solidcraft", self.cfg.get("solidcraft_path", ""), dirs)
            self.tools_found.emit(p, f, sc)
        threading.Thread(target=run, daemon=True).start()

    def redetect_tools(self):
        self._tools_ready = False
        self.tool_label.setText(t("Suche CAD-Programme …", "Looking for CAD programs …"))
        self._detect_tools()

    def tool_map(self) -> dict[str, ToolInfo]:
        p, f, sc = self.tools
        return {"pythonscad": p, "freecad": f, "solidcraft": sc}

    def _on_tools(self, p: ToolInfo, f: ToolInfo, sc: ToolInfo):
        self.tools = (p, f, sc)
        self.renderer.set_tools(p, f, sc)
        parts = [t.label for t in (p, f, sc) if t.ok]
        self.tool_label.setText("  ·  ".join(parts) or t("Kein CAD-Programm gefunden!", "No CAD program found!"))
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
        if not missing:
            if not any(t.ok for t in tools.values()) and not self.onshape.configured:
                QMessageBox.warning(self, APP, t("Es wurde kein CAD-Programm gefunden und kein Onshape-Schlüssel "
                                      "eingetragen.\n\nÜber ❓ Hilfe → CAD-Programme lässt sich eine portable "
                                      "Version laden.",
                                                 "No CAD program was found and no Onshape key has been "
                                                 "entered.\n\nYou can download a portable version under ❓ Help → "
                                                 "CAD programs."))
            return
        dlg = DownloadOfferDialog(missing, tools, self)
        accepted = dlg.exec() == QDialog.DialogCode.Accepted
        s.setValue("portable_offered", sorted(offered | set(missing)))
        if accepted and dlg.selected():
            self.start_portable(dlg.selected())
        else:
            self._status(t("Portable Programme lassen sich später über ❓ Hilfe → CAD-Programme laden.",
                           "You can download portable programs later under ❓ Help → CAD programs."), 8000)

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

    def report_problem(self):
        dlg = ProblemDialog(self)
        dlg.exec()
        dlg.deleteLater()

    def _on_portable_progress(self, kind: str, pct: int, text: str):
        self._status(f"{TOOL_NAMES[kind]}: {pct} % – {text}", 0)

    def _on_portable_finished(self, kind: str, ok: bool, msg: str):
        if ok:
            self._status(msg, 8000)
            self.redetect_tools()
        else:
            self._status(t(f"{TOOL_NAMES[kind]}: Laden fehlgeschlagen", f"{TOOL_NAMES[kind]}: download failed"), 8000)
            QMessageBox.warning(self, APP, t(f"{TOOL_NAMES[kind]} konnte nicht geladen werden:\n\n{msg}\n\n"
                                  f"Alternative: von {RELEASE_PAGES[kind]} herunterladen und in den Ordner "
                                  f"„tools/{kind}“ entpacken.",
                                             f"{TOOL_NAMES[kind]} could not be "
                                             f"downloaded:\n\n{msg}\n\nAlternative: download it from "
                                             f"{RELEASE_PAGES[kind]} and unpack it into the folder “tools/{kind}”."))

    def mode_available(self, key: str) -> bool:
        if key == "onshape":
            return self.onshape.configured
        return self.renderer.tool_for(key) is not None

    def _update_mode_tabs(self):
        for i, m in enumerate(MODES):
            ok = self.mode_available(m.key)
            self.mode_bar.setTabTextColor(i, theme.qc("tab_ok") if ok else theme.qc("tab_off"))
            tip = {"python": t("PythonSCAD: Körper mit Python programmieren", "PythonSCAD: program bodies in Python"),
                   "freecad": t("FreeCAD-Python-Skript (Part) – liefert auch STEP und FCStd",
                                "FreeCAD Python script (Part) – also gives you STEP and FCStd"),
                   "onshape": t("Onshape-FeatureScript über die API (kostet API-Aufrufe)",
                                "Onshape FeatureScript via the API (uses up API calls)"),
                   "solidcraft": t("SolidCraft: parametrisches CAD mit JSON-Befehlen – liefert auch STEP",
                                   "SolidCraft: parametric CAD with JSON commands – also gives you STEP")}[m.key]
            self.mode_bar.setTabToolTip(i, tip + ("" if ok else t(f"\n\nNicht verfügbar: {m.missing_hint}",
                                                                  f"\n\nNot available: {m.missing_hint}")) +
                                        t(f"\n\nStrg+{i + 1}", f"\n\nCtrl+{i + 1}"))
        self._update_onshape_label()

    def _update_onshape_label(self):
        if self.onshape.configured:
            today, total = self.onshape_store.counts()
            self.onshape_label.setText(t(f"Onshape-API: heute {today} · gesamt {total}",
                                         f"Onshape API: today {today} · total {total}"))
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
        self.close_druckcheck()
        self._after_text_change()
        self._show_change_bar()
        self._refresh_history()
        self._update_title()
        self._update_undo()
        self.cb_live.setEnabled(m.live)
        self.cb_live.setToolTip(t("Beim Tippen im Editor automatisch neu berechnen",
                                  "Rebuild automatically while you type in the editor") if m.live else
                                t("Bei Onshape aus – jede Berechnung kostet API-Aufrufe.",
                                  "Off for Onshape – every build uses up API calls."))
        self._update_actions()
        if not self.renderer.busy and not self.onshape.busy:
            self.act_render.setText(t("▶ Berechnen  ●",
                                      "▶ Build  ●") if st.dirty_params else t("▶ Berechnen", "▶ Build"))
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
                self.viewer.set_banner(t("Fehler – angezeigt wird das letzte gültige Modell",
                                         "Error – showing the last valid model"), "err")
            else:
                self.viewer.set_banner("", "")
        else:
            self.viewer.clear()
            if not self.mode_available(m.key) and self._tools_ready:
                self.viewer.set_banner(t(f"{m.title} nicht verfügbar: {m.missing_hint}",
                                         f"{m.title} not available: {m.missing_hint}"), "err")
            elif self.editor.toPlainText().strip() and m.live and self._tools_ready:
                self.render_now("Sitzung")
            elif not self.editor.toPlainText().strip():
                self.viewer.set_banner(t(f"{m.title}: Start-Anweisung über „💬 An Chat“ senden und Code aus dem "
                                         f"Chat übernehmen – oder in der 📖 Anleitung das Beispiel laden.",
                                         f"{m.title}: send the start prompt with “💬 To chat” and take the code "
                                         "from the chat – or load the example in the 📖 guide."), "busy")
            elif m.key == "onshape":
                self.viewer.set_banner(t("Onshape: mit ▶ Berechnen senden (≈ 5 API-Aufrufe)",
                                         "Onshape: send with ▶ Build (≈ 5 API calls)"), "busy")

    def _update_actions(self):
        key, st = self.mode_key, self.st
        ok = st.last_ok
        self.act_3mf.setEnabled(key in ("python", "solidcraft"))
        self.act_step.setEnabled(key in ("freecad", "solidcraft"))
        self.act_fcstd.setEnabled(key == "freecad")
        self.act_freecad.setVisible(key in ("freecad", "solidcraft"))
        has_model = bool(ok and ok.stl_path and ok.stl_path.exists())
        self.print_btn.setVisible(has_model)
        self.viewer.place_corner()
        if key == "solidcraft":
            self.act_freecad.setText(t("🧩 In SolidCraft öffnen", "🧩 Open in SolidCraft"))
            self.act_freecad.setEnabled(bool(ok and self.tool_map()["solidcraft"].gui))
        else:
            self.act_freecad.setText(t("🧩 In FreeCAD öffnen", "🧩 Open in FreeCAD"))
            self.act_freecad.setEnabled(bool(ok and ok.fcstd_path))
        self.act_push.setEnabled(key != "onshape")
        self.act_push.setText(t("Aktuelles Modell nach Onshape senden (STEP, echte Flächen) …",
                                "Send current model to Onshape (STEP, real faces) …")
                              if key in ("freecad", "solidcraft")
                              else t("Aktuelles Modell nach Onshape senden (STL, Netzkörper) …",
                                     "Send current model to Onshape (STL, mesh body) …"))
        self.act_open_onshape.setEnabled(bool(self.onshape.client.doc_url()))

    # ------------------------------------------------------------------ Code laden / berechnen
    def load_code(self, code: str, source: str, key: str | None = None):
        code = code.replace("\r\n", "\n")
        key = key or detect_mode(code)
        if key == "scad":
            self.offer_openscad(code)
            return
        switched = key != self.mode_key
        if switched:
            self.set_mode(key)
        st = self.st
        same = code.strip() == self.editor.toPlainText().strip()
        if not same:
            vorher = self.editor.toPlainText()
            self.editor.set_code(code)
            self._mark_changes(vorher, source)
            st.file = None
            self._update_title()
        self.tabs.setCurrentWidget(self.code_page)
        if key == "onshape" and same and st.last_result and st.last_result.ok:
            self._status(t("Dieser Code ist bereits in Onshape berechnet.",
                           "This code has already been built in Onshape."), 4000)
            return
        where = t(f"Code übernommen → Reiter {self.mode.title}",
                  f"Code loaded → {self.mode.title} tab") + (t(" (automatisch erkannt)",
                                                                   " (detected automatically)") if switched else "")
        if key == "onshape" and source != "Editor":
            # Jede Onshape-Berechnung kostet API-Aufrufe: nur auf ausdrücklichen Klick senden
            st.dirty_params = True
            self.act_render.setText(t("▶ Berechnen  ●", "▶ Build  ●"))
            self.viewer.set_banner(t("Onshape: Code übernommen – mit ▶ Berechnen senden (≈ 5 API-Aufrufe)",
                                     "Onshape: code loaded – send it with ▶ Build (≈ 5 API calls)"), "busy")
            self._status(where + t(" – mit ▶ Berechnen an Onshape senden", " – send it to Onshape with ▶ Build"), 8000)
            return
        if not self._accept_code(key, code, source):
            self._status(where + t(" – noch nicht ausgeführt: bitte durchsehen und ▶ Ausführen",
                                   " – not run yet: please look through it, then ▶ Run"), 8000)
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
            self.viewer.set_banner(t("Neuer Python-Code – erst durchsehen, dann ▶ Ausführen (F5)",
                                     "New Python code – look through it first, then ▶ Run (F5)"), "busy")
        return False

    def _show_check_bar(self):
        st = self.st
        if self.mode_key not in PY_MODES or not st.unconfirmed:
            self.check_bar.hide()
            return
        if st.findings:
            items = "<br>".join(t(f"Zeile {ln}: {html.escape(msg)}",
                                  f"Line {ln}: {html.escape(msg)}") for ln, msg in st.findings[:5])
            more = t(f"<br>… und {len(st.findings) - 5} weitere",
                     f"<br>… and {len(st.findings) - 5} more") if len(st.findings) > 5 else ""
            self.check_label.setText(
                t("<b>⚠ Vorsicht: Dieser Code enthält Befehle, die eine Konstruktion nicht braucht.</b> "
                  "Nur ausführen, wenn klar ist, was sie tun – sonst die KI um Code ohne diese Befehle bitten.<br>",
                  "<b>⚠ Careful: this code contains commands that a design does not need.</b> Only run it if you "
                  "know what they do – otherwise ask the AI for code without these commands.<br>")
                + items + more)
            theme.style(self.check_bar, "background:$err_bg; border-bottom:1px solid $err_line;")
        else:
            self.check_label.setText(
                t("<b>Neuer Python-Code – noch nicht ausgeführt.</b> Python-Code kann auf deine Dateien zugreifen, "
                  "deshalb führt NIT-CAD ihn erst aus, wenn du ihn kurz durchgesehen hast: <b>▶ Ausführen</b> (F5).",
                  "<b>New Python code – not run yet.</b> Python code can access your files, so NIT-CAD only runs "
                  "it once you have had a quick look through it: <b>▶ Run</b> (F5)."))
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
        if code and detect_mode(code) == "scad":      # nur kopiert: nicht mit einem Fenster stören
            self._status(t("OpenSCAD-Code kopiert – NIT-CAD arbeitet mit PythonSCAD. Übersetzen lassen: mit "
                           "Strg+Umschalt+V einfügen.",
                           "OpenSCAD code copied – NIT-CAD works with PythonSCAD. To have it translated: insert it "
                           "with Ctrl+Shift+V."), 8000)
        elif code:
            self.load_code(code, "Chat")

    def render_now(self, source: str = "Editor"):
        code = self.editor.toPlainText()
        if not code.strip():
            return
        key = self.mode_key
        if key == "onshape":
            if not self.onshape.configured:
                self.viewer.set_banner(t("Onshape: zuerst den API-Schlüssel unter ⚙ Optionen eintragen.",
                                         "Onshape: enter the API key under ⚙ Options first."), "err")
                if QMessageBox.question(self, APP, t("Für Onshape wird ein API-Schlüssel gebraucht.\n\n"
                                          "Jetzt die Einstellungen öffnen?",
                                                     "Onshape needs an API key.\n\nOpen the settings now?")) == QMessageBox.StandardButton.Yes:
                    self.open_settings()
                return
            self.st.dirty_params = False
            self.act_render.setText(t("▶ Berechnen", "▶ Build"))
            self.onshape.render(code, key, source)
            return
        st = self.st
        if key in PY_MODES and st.unconfirmed:
            if source != "Editor":
                return      # Schieberegler, Live, Sitzung: erst nach Freigabe
            if st.findings and QMessageBox.warning(
                    self, APP, t("Dieser Code enthält auffällige Befehle:\n\n",
                                 "This code contains suspicious commands:\n\n") +
                    "\n".join(t(f"Zeile {ln}: {msg}", f"Line {ln}: {msg}") for ln, msg in st.findings[:8]) +
                    t("\n\nTrotzdem ausführen?",
                      "\n\nRun it anyway?"), QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                return
            st.unconfirmed, st.findings = False, []
            self._show_check_bar()
            self.editor.set_markers([], [])
        if not self._tools_ready:
            self._status(t("Suche noch nach den CAD-Programmen …", "Still looking for the CAD programs …"), 3000)
            return
        self.renderer.include_dir = str(self.st.file.parent) if self.st.file else ""
        self.renderer.render(code, key, source)

    def cancel_render(self):
        if self.mode_key == "onshape":
            if self.onshape.busy:
                self.onshape.cancel()
                self.act_render.setText(t("▶ Berechnen", "▶ Build"))
                self.viewer.set_banner(t("Onshape-Ergebnis wird verworfen.",
                                         "The Onshape result will be discarded."), "")
        else:
            self.renderer.cancel()

    def _on_render_started(self, tool: str):
        self.act_render.setText(t("⏳ Berechne …", "⏳ Building …"))
        self.viewer.set_banner(t(f"Berechne mit {tool} …  (Esc = abbrechen)",
                                 f"Building with {tool} …  (Esc = cancel)"), "busy")
        self._status(t(f"Berechne mit {tool} …", f"Building with {tool} …"), 0)

    def _on_render_finished(self, res: RenderResult):
        self.act_render.setText(t("▶ Berechnen", "▶ Build"))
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
            warn = t(f"  ·  {len(res.warnings)} Warnung(en)",
                     f"  ·  {len(res.warnings)} warning(s)") if res.warnings else ""
            self._status(f"{res.summary()}{warn}", 6000)
        elif res.cancelled:
            self.viewer.set_banner("", "")
            self._status(t("Berechnung abgebrochen.", "Build cancelled."), 4000)
        else:
            self.viewer.set_banner(t("Fehler – angezeigt wird das letzte gültige Modell",
                                     "Error – showing the last valid model") if st.last_ok else
                                   t("Fehler – siehe unten", "Error – see below"), "err")
            self.error_label.setText("⚠ " + res.summary())
            self.error_bar.show()
            self._status(t("Fehler beim Berechnen", "Error while building"), 6000)

    def _show_log(self, res: RenderResult | None):
        if res is None:
            self.log.setPlainText("")
            self.tabs.setTabText(3, t("Meldungen", "Messages"))
            return
        log = res.log.strip()
        if res.echos:
            log += t("\n\n--- Ausgaben ---\n", "\n\n--- Output ---\n") + "\n".join(res.echos)
        if res.errors and not log:
            log = "\n".join(m for _, m in res.errors)
        self.log.setPlainText(log or res.summary())
        self.tabs.setTabText(3, t("Meldungen ⚠",
                                  "Messages ⚠") if (res.errors or res.warnings) else t("Meldungen", "Messages"))

    def _on_model_loaded(self, msg: dict):
        self.close_druckcheck()
        self.st.stats = msg
        res = self._renders.pop(msg.get("url"), None)
        size = msg.get("size") or []
        if size:
            dims = " × ".join(dezimal(f"{v:.1f}") for v in size)
            took = f"  ·  {res.seconds:.1f} s" if res else ""
            self._status(t(f"{dims} mm  ·  Volumen {msg.get('volume', 0) / 1000:.2f} cm³  ·  "
                           f"{msg.get('triangles', 0)} Dreiecke{took}",
                           f"{dims} mm  ·  Volume {msg.get('volume', 0) / 1000:.2f} cm³  ·  "
                           f"{msg.get('triangles', 0)} triangles{took}").replace(".", t(",", ".")), 10000)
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
        self._check_changes()
        self.params.update_from_code(self.editor.toPlainText(), self.mode_key)
        n = len(self.params.params)
        self.tabs.setTabText(1, t(f"Parameter ({n})", f"Parameters ({n})") if n else t("Parameter", "Parameters"))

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
            self.act_render.setText(t("▶ Berechnen  ●", "▶ Build  ●"))
            self.viewer.set_banner(t("Parameter geändert – mit ▶ Berechnen an Onshape senden (≈ 5 API-Aufrufe)",
                                     "Parameter changed – send it to Onshape with ▶ Build (≈ 5 API calls)"), "busy")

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
        self.tabs.setTabText(2, t(f"Verlauf ({len(versions)})",
                                  f"History ({len(versions)})") if versions else t("Verlauf", "History"))

    def _version_of(self, item):
        nr = item.data(Qt.ItemDataRole.UserRole)
        return next((v for v in self.history.versions if v.nr == nr), None)

    def _restore_version(self, item):
        v = self._version_of(item)
        if not v:
            return
        if v.lang == "scad":
            self.offer_openscad(self.history.code_of(v))
            return
        if v.lang != self.mode_key:
            self.set_mode(v.lang)
        self.editor.set_code(self.history.code_of(v))
        self._show_change_bar()
        self.st.file = None
        self._accept_code(self.mode_key, "", "Verlauf")
        self.tabs.setCurrentWidget(self.code_page)
        if self.mode.live:
            self.render_now(f"Verlauf v{v.nr}")
        else:
            self.viewer.set_banner(t(f"Version v{v.nr} geladen – mit ▶ Berechnen an Onshape senden",
                                     f"Version v{v.nr} loaded – send it to Onshape with ▶ Build"), "busy")

    def _history_menu(self, pos):
        item = self.history_list.itemAt(pos)
        if not item:
            return
        v = self._version_of(item)
        m = QMenu(self)
        m.addAction(t("Wiederherstellen", "Restore"), lambda: self._restore_version(item))
        davor = self._version_before(v)
        if davor:
            m.addAction(t(f"Unterschied zu v{davor.nr} (Fassung davor) …", f"Difference from v{davor.nr} (version before) …"),
                        lambda: self.compare_version(v))
        m.addAction(t("Unterschied zum Code im Editor …", "Difference from the code in the editor …"),
                    lambda: self.compare_version(v, mit_editor=True))
        m.addAction(t("Als Datei speichern …",
                      "Save as file …"), lambda: self._save_text_as(self.history.code_of(v), v.lang))
        m.exec(self.history_list.mapToGlobal(pos))

    # ------------------------------------------------------------------ Fehlerstelle im Code
    def _goto_error(self):
        res = self.st.last_result
        if res and res.errors:
            ln = next((l for l, _ in res.errors if l), None)
            self.tabs.setCurrentWidget(self.code_page)
            if ln:
                self.editor.goto_line(ln)
            elif res.onshape_url:
                QDesktopServices.openUrl(QUrl(res.onshape_url))

    # An den Chat: fenster_chat.py · FreeCAD, SolidCraft, Onshape, Slicer, Lasercutter: fenster_weitergeben.py
    # Dateien und Abgabe-Paket: fenster_datei.py · Updates: fenster_updates.py

    # ------------------------------------------------------------------ Einstellungen / Sitzung
    def open_settings(self):
        dlg = SettingsDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            self._update_mode_tabs()
            return
        dlg.store_keys()
        old_url = self.cfg.get("chat_url", "")
        self.cfg["chat_url"] = dlg.url.text().strip()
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
        self.cfg["fem_farben"] = dlg.fem_farben.currentData()
        self.viewer.set_fem_colors(self.cfg["fem_farben"])
        self.fem.apply_colors()
        self.editor.set_font_size(dlg.schrift.value())      # meldet sich und merkt sich die Größe in cfg
        self.cfg["language"] = dlg.sprache.currentData()
        theme.T.set_mode(self.cfg["theme"], self.cfg["web_dark"])
        self.renderer.solidcraft_allow_files = self.cfg["solidcraft_allow_files"]
        if "_config_error" in self.cfg:
            QMessageBox.warning(self, APP, t("config.json ist fehlerhaft und wird nicht überschrieben.",
                                             "config.json is damaged and will not be overwritten."))
        else:
            save_config(self.cfg)
        if self.cfg["chat_url"] != old_url:
            self.chat.set_home(self.cfg["chat_url"])
        self._tools_ready = False
        self.tool_label.setText(t("Suche CAD-Programme …", "Looking for CAD programs …"))
        self._update_mode_tabs()
        self._detect_tools()
        if bestimme(self.cfg["language"]) != kuerzel() and "_config_error" not in self.cfg:
            self._offer_restart()

    def _offer_restart(self):
        """Neue Sprache gewählt: Alle Texte stehen beim Start fest, also neu starten (Text in beiden Sprachen)."""
        if QMessageBox.question(self, APP, "Die neue Sprache gilt nach einem Neustart. Dein Code bleibt erhalten. "
                                "NIT-CAD jetzt neu starten?\n\n"
                                "The new language takes effect after a restart. Your code is kept. "
                                "Restart NIT-CAD now?") == QMessageBox.StandardButton.Yes:
            self.neustart = True          # main() startet neu, wenn dieses Fenster ganz geschlossen ist
            self.close()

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
                    if k == "scad" and d.get("code", "").strip():      # Reiter OpenSCAD: bis 1.4
                        self._keep_openscad(d["code"], d.get("file", ""))
                    if k in self.states:
                        code = d.get("code", "")
                        self.states[k].doc.setPlainText(code)
                        f = d.get("file")
                        self.states[k].file = Path(f) if f and Path(f).exists() else None
                        if k in PY_MODES and code.strip() and not d.get("trusted", True):
                            self.states[k].unconfirmed = True
                            self.states[k].findings = sicherheit.scan_python(code)
                mode = "python" if data.get("mode") == "scad" else data.get("mode")
                mode = mode if mode in self.states else MODES[0].key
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


def main():
    problem.fehler_merken()          # für ❓ Hilfe → Problem melden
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
    zahlenformat()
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
        win._status(t("Übernommen von „CAD-Werkbank“: ", "Taken over from “CAD-Werkbank”: ") + ", ".join(moved), 10000)
    win.show()
    code = app.exec()
    if win.neustart:
        updater.restart()
    sys.exit(code)


if __name__ == "__main__":
    main()
