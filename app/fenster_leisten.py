"""Die Leisten oben und über dem Code: 📁 Datei, die Reiter, die Knöpfe des aktiven Reiters (Zeile 2) und die
kleine Leiste über dem Code (Zurück, Vor, Einfügen, Auto-Übernahme, Kopieren, Erklär mir das)."""
from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QMenu, QToolBar, QToolButton, QWidget

import theme


class LeistenMixin:
    """Teil von MainWindow (main.py); nutzt dessen Attribute."""

    # Aussehen der Knöpfe in den Leisten (Zeile 2 unter den Reitern und die kleine Leiste über dem Code)
    BAR_CSS = ("QToolBar {{ background:{bg}; border:none; border-bottom:1px solid $line; padding:{pad}; spacing:3px; }}"
               "QToolBar::separator {{ width:1px; background:$line; margin:5px 6px; }}"
               "QToolBar QToolButton {{ padding:{btn}; border:1px solid transparent; border-radius:6px; color:$text; }}"
               "QToolBar QToolButton:hover {{ background:$hover; }}"
               "QToolBar QToolButton:pressed, QToolBar QToolButton:open {{ background:$pressed; }}"
               "QToolBar QToolButton:disabled {{ color:$dim; }}"
               "QToolBar QToolButton::menu-indicator {{ image:none; width:0px; }}"
               "QToolBar QToolButton#berechnen {{ background:$accent; color:#ffffff; font-weight:600; }}"
               "QToolBar QToolButton#berechnen:hover {{ background:$accent_hover; }}"
               "QToolBar QToolButton#berechnen:pressed {{ background:$accent_pressed; }}"
               "QToolBar QCheckBox {{ color:$label; spacing:5px; padding:0 6px; }}")

    @staticmethod
    def _menu_button(text: str, tip: str = "") -> tuple[QToolButton, QMenu]:
        btn = QToolButton()
        btn.setText(text + " ▾")
        btn.setToolTip(tip)
        btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(btn)
        btn.setMenu(menu)
        return btn, menu

    def _build_head(self) -> QWidget:
        """Zeile 1: 📁 Datei ganz links (wie in jedem Programm), abgesetzt daneben die fünf Reiter."""
        head = QWidget()
        head.setObjectName("kopf")
        head.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        theme.style(head, "QWidget#kopf { background:$tab_bg; }")
        hl = QHBoxLayout(head)
        hl.setContentsMargins(6, 5, 6, 0)
        hl.setSpacing(0)
        hl.addWidget(self._build_file_button(), 0, Qt.AlignmentFlag.AlignVCenter)
        sep = QWidget()
        sep.setFixedSize(1, 24)
        sep.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        theme.style(sep, "background:$tab_border;")
        hl.addSpacing(12)
        hl.addWidget(sep, 0, Qt.AlignmentFlag.AlignVCenter)
        hl.addSpacing(10)
        hl.addWidget(self.mode_bar, 0, Qt.AlignmentFlag.AlignBottom)
        hl.addStretch(1)
        return head

    def _build_file_button(self) -> QToolButton:
        file_btn, fm = self._menu_button("📁 Datei", "Neu, Öffnen, Speichern, Exportieren, 3D-Druck, Lasercutter, "
                                                    "technische Zeichnung, Abgabe-Paket")
        file_btn.setObjectName("datei")
        theme.style(file_btn,
                    "QToolButton#datei { padding:5px 12px; border:1px solid $tab_border; border-radius:6px;"
                    " background:$btn_bg; color:$text; font-weight:600; }"
                    "QToolButton#datei:hover { background:$hover; }"
                    "QToolButton#datei:pressed, QToolButton#datei:open { background:$pressed; }"
                    "QToolButton#datei::menu-indicator { image:none; width:0px; }")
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
        fm.addAction("📐 Technische Zeichnung (PDF) …", lambda: self.open_zeichnung())
        fm.addSeparator()
        fm.addAction("📦 Abgabe-Paket erstellen …", lambda: self.create_submission())
        fm.addSeparator()
        fm.addAction("Arbeitsordner öffnen",
                     lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.work_dir))))
        self.addActions(fm.actions())  # Strg+N/O/S im ganzen Fenster
        self._update_print_button()
        return file_btn

    def _build_toolbar(self) -> QToolBar:
        """Zeile 2, direkt unter den Reitern: was zum Code des aktiven Reiters gehört."""
        tb = QToolBar()
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        theme.style(tb, self.BAR_CSS.format(bg="$tab_sel_bg", pad="4px 6px", btn="4px 10px"))

        self.act_render = QAction("▶ Berechnen", self)
        self.act_render.setToolTip("Modell berechnen (F5 oder Strg+Enter)")
        self.act_render.triggered.connect(lambda: self.render_now("Editor"))
        tb.addAction(self.act_render)
        tb.widgetForAction(self.act_render).setObjectName("berechnen")
        self.cb_live = QCheckBox("Live")
        self.cb_live.setToolTip("Beim Tippen im Editor automatisch neu berechnen")
        tb.addWidget(self.cb_live)
        tb.addSeparator()

        chat_btn, self.chat_menu = self._menu_button("💬 An Chat", "Etwas in das Eingabefeld des Chats einfügen")
        self.chat_menu.aboutToShow.connect(self._fill_chat_menu)
        tb.addWidget(chat_btn)

        on_btn, om = self._menu_button("☁️ Onshape", "Modell nach Onshape senden, Onshape-Dokument öffnen")
        self.act_push = om.addAction("Aktuelles Modell nach Onshape senden …", self.push_to_onshape)
        self.act_open_onshape = om.addAction("Onshape-Dokument im Browser öffnen", self.open_onshape)
        om.addSeparator()
        om.addAction("API-Schlüssel / Verbindung …", self.open_settings)
        tb.addWidget(on_btn)

        self.act_freecad = QAction("🧩 In FreeCAD öffnen", self)
        self.act_freecad.setToolTip("Das berechnete Modell in der Programmoberfläche öffnen und dort weiterbearbeiten")
        self.act_freecad.triggered.connect(self.open_in_app)
        tb.addAction(self.act_freecad)
        return tb

    def _build_code_bar(self) -> QToolBar:
        """Kleine Leiste direkt über dem Code: Zurück/Vor, Einfügen, Auto-Übernahme, Kopieren, Erklär mir das."""
        bar = QToolBar()
        bar.setMovable(False)
        bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        theme.style(bar, self.BAR_CSS.format(bg="$panel_bg", pad="1px 4px", btn="2px 8px"))

        def act(text: str, tip: str, slot) -> QAction:
            a = QAction(text, self)
            a.setToolTip(tip)
            a.triggered.connect(lambda: (slot(), self.editor.setFocus()))
            bar.addAction(a)
            return a

        self.act_undo = act("↶ Zurück", "Letzte Änderung am Code rückgängig machen (Strg+Z) – auch nach dem "
                                       "Einfügen von neuem Code", self.editor.undo)
        self.act_redo = act("↷ Vor", "Rückgängig gemachte Änderung wiederholen (Strg+Y)", self.editor.redo)
        self.act_undo.setEnabled(False)
        self.act_redo.setEnabled(False)
        self.editor.undoAvailable.connect(self.act_undo.setEnabled)
        self.editor.redoAvailable.connect(self.act_redo.setEnabled)
        bar.addSeparator()
        act("📋 Einfügen", "Code aus der Zwischenablage übernehmen: ersetzt den Code, wechselt in den passenden "
                          "Reiter und berechnet (Strg+Umschalt+V)", self.paste_from_clipboard)
        self.cb_auto = QCheckBox("Auto-Übernahme")
        self.cb_auto.setToolTip("Wird im Chat Code kopiert, erscheint er sofort im passenden Reiter und wird berechnet.")
        self.cb_auto.setChecked(bool(self.cfg.get("auto_clipboard", True)))
        bar.addWidget(self.cb_auto)
        bar.addSeparator()
        act("📄 Kopieren", "Den ganzen Code in die Zwischenablage kopieren",
            lambda: self._to_clipboard(self.editor.toPlainText()))
        act("💬 Erklär mir das", "Die markierten Zeilen (oder die Zeile mit dem Cursor) vom KI-Chat erklären lassen",
            lambda: self.editor.request_explain())
        return bar

    def _update_undo(self):
        """Nach dem Wechsel des Reiters: Zurück/Vor passend zum Code dieses Reiters."""
        doc = self.editor.document()
        self.act_undo.setEnabled(doc.isUndoAvailable())
        self.act_redo.setEnabled(doc.isRedoAvailable())
