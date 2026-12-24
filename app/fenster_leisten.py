"""Die Leisten oben und über dem Code: 📁 Datei, die Reiter, die Knöpfe des aktiven Reiters (Zeile 2) und die
kleine Leiste über dem Code (Zurück, Vor, Einfügen, Auto-Übernahme, Kopieren, Erklär mir das)."""
from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QMenu, QToolBar, QToolButton, QWidget

import theme
from sprache import t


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
        """Zeile 1: 📁 Datei ganz links (wie in jedem Programm), abgesetzt daneben die vier Reiter."""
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
        file_btn, fm = self._menu_button(t("📁 Datei",
                                           "📁 File"), t("Neu, Öffnen, Speichern, Exportieren, 3D-Druck, Lasercutter, "
                                                      "technische Zeichnung, Abgabe-Paket",
                                                      "New, open, save, export, 3D printing, laser cutter, "
                                                      "technical drawing, submission package"))
        file_btn.setObjectName("datei")
        theme.style(file_btn,
                    "QToolButton#datei { padding:5px 12px; border:1px solid $tab_border; border-radius:6px;"
                    " background:$btn_bg; color:$text; font-weight:600; }"
                    "QToolButton#datei:hover { background:$hover; }"
                    "QToolButton#datei:pressed, QToolButton#datei:open { background:$pressed; }"
                    "QToolButton#datei::menu-indicator { image:none; width:0px; }")
        fm.addAction(t("Neu", "New"), self.new_file, QKeySequence.StandardKey.New)
        fm.addAction(t("Öffnen …", "Open …"), self.open_dialog, QKeySequence.StandardKey.Open)
        fm.addAction(t("Speichern", "Save"), self.save, QKeySequence.StandardKey.Save)
        fm.addAction(t("Speichern unter …", "Save as …"), self.save_as)
        fm.addSeparator()
        self.act_stl = fm.addAction(t("STL exportieren (3D-Druck) …",
                                      "Export STL (3D printing) …"), lambda: self.export("stl"))
        self.act_slicer = fm.addAction(t("🖨 An den Slicer übergeben (3D-Druck)",
                                         "🖨 Pass to the slicer (3D printing)"), lambda: self.send_to_slicer())
        fm.addAction(t("🔎 Druck-Check (Größe, Überhänge, Gewicht) …",
                       "🔎 Print check (size, overhangs, weight) …"), lambda: self.open_druckcheck())
        self.act_3mf = fm.addAction(t("3MF exportieren …", "Export 3MF …"), lambda: self.export("3mf"))
        self.act_step = fm.addAction(t("STEP exportieren (für andere CAD-Programme) …",
                                       "Export STEP (for other CAD programs) …"), lambda: self.export("step"))
        self.act_fcstd = fm.addAction(t("FreeCAD-Datei (FCStd) speichern …",
                                        "Save FreeCAD file (FCStd) …"), lambda: self.export("fcstd"))
        fm.addAction(t("✂ Für den Lasercutter (SVG, DXF) …",
                       "✂ For the laser cutter (SVG, DXF) …"), lambda: self.open_laser())
        fm.addAction(t("📐 Technische Zeichnung (PDF) …", "📐 Technical drawing (PDF) …"), lambda: self.open_zeichnung())
        fm.addSeparator()
        fm.addAction(t("📦 Abgabe-Paket erstellen …", "📦 Create submission package …"), lambda: self.create_submission())
        fm.addSeparator()
        fm.addAction(t("Arbeitsordner öffnen", "Open working folder"),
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

        self.act_render = QAction(t("▶ Berechnen", "▶ Build"), self)
        self.act_render.setToolTip(t("Modell berechnen (F5 oder Strg+Enter)", "Build the model (F5 or Ctrl+Enter)"))
        self.act_render.triggered.connect(lambda: self.render_now("Editor"))
        tb.addAction(self.act_render)
        tb.widgetForAction(self.act_render).setObjectName("berechnen")
        self.cb_live = QCheckBox("Live")
        self.cb_live.setToolTip(t("Beim Tippen im Editor automatisch neu berechnen",
                                  "Rebuild automatically while you type in the editor"))
        tb.addWidget(self.cb_live)
        tb.addSeparator()

        chat_btn, self.chat_menu = self._menu_button(t("💬 An Chat",
                                                       "💬 To chat"), t("Etwas in das Eingabefeld des Chats einfügen",
                                                                    "Put something into the input box of the chat"))
        self.chat_menu.aboutToShow.connect(self._fill_chat_menu)
        tb.addWidget(chat_btn)

        on_btn, om = self._menu_button("☁️ Onshape", t("Modell nach Onshape senden, Onshape-Dokument öffnen",
                                                       "Send model to Onshape, open Onshape document"))
        self.act_push = om.addAction(t("Aktuelles Modell nach Onshape senden …",
                                       "Send current model to Onshape …"), self.push_to_onshape)
        self.act_open_onshape = om.addAction(t("Onshape-Dokument im Browser öffnen",
                                               "Open Onshape document in the browser"), self.open_onshape)
        om.addSeparator()
        om.addAction(t("API-Schlüssel / Verbindung …", "API key / connection …"), self.open_settings)
        tb.addWidget(on_btn)

        self.act_freecad = QAction(t("🧩 In FreeCAD öffnen", "🧩 Open in FreeCAD"), self)
        self.act_freecad.setToolTip(t("Das berechnete Modell in der Programmoberfläche öffnen und dort weiterbearbeiten",
                                      "Open the model in the program itself and continue working on it there"))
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

        self.act_undo = act(t("↶ Zurück",
                              "↶ Undo"), t("Letzte Änderung am Code rückgängig machen (Strg+Z) – auch nach dem "
                                         "Einfügen von neuem Code",
                                          "Undo the last change to the code (Ctrl+Z) – also after pasting new code"), self.editor.undo)
        self.act_redo = act(t("↷ Vor", "↷ Redo"), t("Rückgängig gemachte Änderung wiederholen (Strg+Y)",
                                       "Redo the change you have undone (Ctrl+Y)"), self.editor.redo)
        self.act_undo.setEnabled(False)
        self.act_redo.setEnabled(False)
        self.editor.undoAvailable.connect(self.act_undo.setEnabled)
        self.editor.redoAvailable.connect(self.act_redo.setEnabled)
        bar.addSeparator()
        act(t("📋 Einfügen",
              "📋 Paste"), t("Code aus der Zwischenablage übernehmen: ersetzt den Code, wechselt in den passenden "
                            "Reiter und berechnet (Strg+Umschalt+V)",
                            "Take the code from the clipboard: replaces the code, switches to the right tab and "
                            "builds the model (Ctrl+Shift+V)"), self.paste_from_clipboard)
        self.cb_auto = QCheckBox(t("Auto-Übernahme", "Auto-paste"))
        self.cb_auto.setToolTip(t("Wird im Chat Code kopiert, erscheint er sofort im passenden Reiter und wird berechnet.",
                                  "When code is copied in the chat, it appears in the right tab straight away and "
                                  "is built."))
        self.cb_auto.setChecked(bool(self.cfg.get("auto_clipboard", True)))
        bar.addWidget(self.cb_auto)
        bar.addSeparator()
        act(t("📄 Kopieren",
              "📄 Copy"), t("Den ganzen Code in die Zwischenablage kopieren", "Copy the whole code to the clipboard"),
            lambda: self._to_clipboard(self.editor.toPlainText()))
        act(t("💬 Erklär mir das",
              "💬 Explain this"), t("Die markierten Zeilen (oder die Zeile mit dem Cursor) vom KI-Chat erklären lassen",
                                  "Have the selected lines (or the line with the cursor) explained by the AI chat"),
            lambda: self.editor.request_explain())
        return bar

    def _update_undo(self):
        """Nach dem Wechsel des Reiters: Zurück/Vor passend zum Code dieses Reiters."""
        doc = self.editor.document()
        self.act_undo.setEnabled(doc.isUndoAvailable())
        self.act_redo.setEnabled(doc.isRedoAvailable())
