"""Hilfe-Fenster (Reiter „CAD-Programme“, „Anleitung“ und „Über NIT-CAD“) und das einmalige Download-Angebot."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QGridLayout, QHBoxLayout, QLabel,
                               QProgressBar, QPushButton, QTabWidget, QTextBrowser, QVBoxLayout, QWidget)

import theme
from config import APP_DIR, DOC_ROOT, TOOL_KINDS, TOOL_NAMES, ToolInfo, portable_dirs
from version import AUTOR, JAHR, LIZENZ, REPO, VERSION
from portable import PAGES, approx_size_mb, asset_pattern

HINWEIS_PORTABEL = (
    "Portable Versionen werden ohne Installation und ohne Administratorrechte in den Ordner "
    "<b>tools</b> neben NIT-CAD geladen (bei schreibgeschütztem Programmordner in den Benutzerordner). "
    "Quelle sind die offiziellen Veröffentlichungen der Projekte auf GitHub; die Prüfsumme wird kontrolliert. "
    "Auf mehreren Schulrechnern genügt es, den Ordner <b>tools</b> einmal mitzukopieren.")


def _open_folder(path: Path):
    path.mkdir(parents=True, exist_ok=True)
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


class DownloadOfferDialog(QDialog):
    """Erscheint nur einmal je Programm. Später: ❓ Hilfe → CAD-Programme."""

    def __init__(self, missing: list[str], tools: dict[str, ToolInfo], parent=None):
        super().__init__(parent)
        self.setWindowTitle("CAD-Programme fehlen")
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)
        names = ", ".join(TOOL_NAMES[k] for k in missing)
        head = QLabel(f"<b>Auf diesem Rechner wurde nicht gefunden: {names}.</b><br><br>"
                      "NIT-CAD kann eine <b>portable Version</b> herunterladen und sofort benutzen.<br>"
                      + HINWEIS_PORTABEL)
        head.setWordWrap(True)
        lay.addWidget(head)
        self.boxes: dict[str, QCheckBox] = {}
        scad_covered = tools["pythonscad"].ok or "pythonscad" in missing
        for k in missing:
            if not asset_pattern(k):
                continue
            text = f"{TOOL_NAMES[k]} – ca. {approx_size_mb(k)} MB"
            if k == "openscad" and scad_covered:
                text += "  (nicht nötig: PythonSCAD rechnet auch OpenSCAD-Code)"
            cb = QCheckBox(text)
            cb.setChecked(not (k == "openscad" and scad_covered))
            self.boxes[k] = cb
            lay.addWidget(cb)
        foot = QLabel("<i>Dieses Angebot erscheint nur einmal. Später jederzeit über "
                      "<b>Hilfe → CAD-Programme</b> (oben rechts).</i>")
        foot.setWordWrap(True)
        lay.addWidget(foot)
        bb = QDialogButtonBox()
        self.ok_btn = bb.addButton("Herunterladen", QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton("Nicht jetzt", QDialogButtonBox.ButtonRole.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def selected(self) -> list[str]:
        return [k for k, cb in self.boxes.items() if cb.isChecked()]


class HilfeDialog(QDialog):
    def __init__(self, win, parent=None):
        super().__init__(parent or win)
        self.win = win
        self.setWindowTitle(f"Hilfe – NIT-CAD {VERSION}")
        self.resize(860, 640)
        lay = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._programs_tab(), "CAD-Programme")
        self.tabs.addTab(self._guide_tab(), "Anleitung")
        self.tabs.addTab(self._about_tab(), "Über NIT-CAD")
        lay.addWidget(self.tabs)
        bb = QDialogButtonBox()
        bb.addButton("Schließen", QDialogButtonBox.ButtonRole.RejectRole)
        bb.rejected.connect(self.close)
        lay.addWidget(bb)
        win.installer.progress.connect(self._on_progress)
        win.installer.finished.connect(self._on_finished)
        win.tools_found.connect(lambda *a: self.refresh())
        self.refresh()

    # ------------------------------------------------------------------ Reiter CAD-Programme
    def _programs_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        intro = QLabel("NIT-CAD sucht jedes Programm in dieser Reihenfolge: <b>1.</b> in den Einstellungen "
                       "eingetragener Pfad, <b>2.</b> auf dem Rechner installiert, <b>3.</b> portable Version im "
                       "Ordner <b>tools</b>. Fehlt ein Programm, kann es hier als portable Version geladen werden.")
        intro.setWordWrap(True)
        v.addWidget(intro)
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(6)
        self.rows: dict[str, dict] = {}
        for r, k in enumerate(TOOL_KINDS):
            name = QLabel(f"<b>{TOOL_NAMES[k]}</b>")
            status = QLabel()
            status.setWordWrap(True)
            status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.hide()
            btn_dl = QPushButton()
            btn_dl.clicked.connect(lambda _=False, k=k: self._download(k))
            btn_web = QPushButton("Webseite")
            btn_web.setToolTip("Offizielle Seite zum normalen Installieren")
            btn_web.clicked.connect(lambda _=False, k=k: QDesktopServices.openUrl(QUrl(PAGES[k])))
            cell = QWidget()
            cl = QVBoxLayout(cell)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.addWidget(status)
            cl.addWidget(bar)
            grid.addWidget(name, r, 0, Qt.AlignmentFlag.AlignTop)
            grid.addWidget(cell, r, 1)
            grid.addWidget(btn_dl, r, 2, Qt.AlignmentFlag.AlignTop)
            grid.addWidget(btn_web, r, 3, Qt.AlignmentFlag.AlignTop)
            self.rows[k] = {"status": status, "bar": bar, "dl": btn_dl}
        grid.setColumnStretch(1, 1)
        r = len(TOOL_KINDS)
        self.onshape_status = QLabel()
        btn_keys = QPushButton("Schlüssel …")
        btn_keys.clicked.connect(self.win.open_settings)
        grid.addWidget(QLabel("<b>Onshape</b>"), r, 0, Qt.AlignmentFlag.AlignTop)
        grid.addWidget(self.onshape_status, r, 1)
        grid.addWidget(btn_keys, r, 2, Qt.AlignmentFlag.AlignTop)
        v.addLayout(grid)
        note = QLabel(HINWEIS_PORTABEL + "<br><br>OpenSCAD und PythonSCAD stehen unter der GPL, FreeCAD unter "
                      "der LGPL, SolidCraft unter MIT/Apache-2.0; sie werden unverändert von den Projektseiten geladen.")
        note.setWordWrap(True)
        theme.style(note, "color:$muted")
        v.addWidget(note)
        row = QHBoxLayout()
        b_tools = QPushButton("Ordner „tools“ öffnen")
        b_tools.clicked.connect(lambda: _open_folder(portable_dirs(self.win.data_dir)[0]))
        b_search = QPushButton("Neu suchen")
        b_search.setToolTip("Nach einer Installation oder nach dem Einkopieren in „tools“")
        b_search.clicked.connect(self.win.redetect_tools)
        row.addWidget(b_tools)
        row.addWidget(b_search)
        row.addStretch(1)
        v.addLayout(row)
        v.addStretch(1)
        return w

    def refresh(self):
        tools = self.win.tool_map()
        for k, row in self.rows.items():
            t = tools[k]
            busy = self.win.installer.is_busy(k)
            if t.ok:
                where = {"installiert": "installiert", "portabel": "portable Version",
                         "eingestellt": "Pfad aus den Einstellungen"}.get(t.source, t.source)
                row["status"].setText(f"✔ {t.label} – {where}<br><span style='color:{theme.c("muted2")}'>{t.path}</span>")
            elif not self.win._tools_ready:
                row["status"].setText("… wird gesucht")
            else:
                hint = ""
                if k == "openscad" and tools["pythonscad"].ok:
                    hint = " – nicht nötig, PythonSCAD rechnet auch OpenSCAD-Code"
                row["status"].setText(f"✖ nicht gefunden{hint}")
            possible = asset_pattern(k) is not None
            installed = t.ok and t.source in ("installiert", "eingestellt")
            row["dl"].setEnabled(possible and not busy and not installed)
            row["dl"].setText("Lädt …" if busy else
                              ("Portable Version aktualisieren" if t.source == "portabel" else
                               "Portable Version laden"))
            row["dl"].setToolTip(
                "Nicht nötig: die installierte Version wird verwendet." if installed else
                (f"ca. {approx_size_mb(k)} MB, ohne Installation" if possible else
                 "Für dieses Betriebssystem gibt es keine portable Version."))
        self.onshape_status.setText("✔ API-Schlüssel eingetragen" if self.win.onshape.configured else
                                    "– kein API-Schlüssel (nur für den Reiter Onshape nötig)")

    def _download(self, k: str):
        self.win.start_portable([k])
        self.refresh()

    def _on_progress(self, k: str, pct: int, text: str):
        row = self.rows.get(k)
        if row:
            row["bar"].show()
            row["bar"].setValue(pct)
            row["bar"].setFormat(f"{pct} %  –  {text}")
            row["dl"].setEnabled(False)
            row["dl"].setText("Lädt …")

    def _on_finished(self, k: str, ok: bool, msg: str):
        row = self.rows.get(k)
        if row:
            row["bar"].setVisible(not ok)
            if not ok:
                row["bar"].setFormat("Fehler: " + msg[:120])
        self.refresh()

    # ------------------------------------------------------------------ Reiter Anleitung
    def _guide_tab(self) -> QWidget:
        """Zeigt README.md; Links auf weitere .md-Dateien (docs/anleitung) öffnen im selben Fenster."""
        tb = QTextBrowser()
        tb.setOpenLinks(False)

        def show(f: Path):
            try:
                # Bilder und Abzeichen sind für GitHub gedacht – im kleinen Fenster weglassen
                text = "\n".join(ln for ln in f.read_text(encoding="utf-8").splitlines()
                                 if not ln.lstrip().startswith(("![", "[![")))
            except OSError:
                tb.setPlainText(f"{f.name} wurde nicht gefunden.")
                return
            tb.document().setBaseUrl(QUrl.fromLocalFile(str(f)))
            tb.setMarkdown(text)

        def clicked(url: QUrl):
            if url.scheme() in ("http", "https", "mailto"):
                QDesktopServices.openUrl(url)
                return
            if not url.path():                      # nur Sprungmarke auf derselben Seite
                tb.scrollToAnchor(url.fragment())
                return
            full = tb.document().baseUrl().resolved(url)
            path = Path(full.toLocalFile()) if full.isLocalFile() else None
            if path and path.suffix.lower() == ".md":
                show(path)
            elif path and path.exists():
                # Ordner zeigen statt die Datei zu starten (.py-Dateien würden sonst ausgeführt)
                _open_folder(path if path.is_dir() else path.parent)

        tb.anchorClicked.connect(clicked)
        show(DOC_ROOT / "README.md")
        return tb

    # ------------------------------------------------------------------ Reiter Über NIT-CAD
    def _about_tab(self) -> QWidget:
        lic = DOC_ROOT / "LICENSE"
        tb = QTextBrowser()
        tb.setOpenExternalLinks(True)
        icon = APP_DIR / "icons" / "nitcad_128.png"
        tb.setHtml(
            f"<p><img src='{QUrl.fromLocalFile(str(icon)).toString()}' width='96' height='96'></p>"
            f"<h2>NIT-CAD {VERSION}</h2><p><b>Konstruieren mit KI – sofort in 3D</b></p>"
            f"<p>© {JAHR} {AUTOR} · {LIZENZ}-Lizenz<br><a href='{REPO}'>{REPO}</a></p>"
            "<p>NIT-CAD startet FreeCAD, SolidCraft, PythonSCAD, OpenSCAD und Onshape – diese Programme gehören "
            "nicht zu NIT-CAD und haben eigene Lizenzen. Die 3D-Ansicht nutzt three.js (MIT-Lizenz).</p>"
            "<pre style='font-size:11px'>" + (lic.read_text(encoding="utf-8") if lic.exists() else "") + "</pre>")
        return tb

    def show_programs(self):
        self.tabs.setCurrentIndex(0)
        self.show()
        self.raise_()
        self.activateWindow()
