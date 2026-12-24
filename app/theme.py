"""Hell- und Dunkelmodus.

- Einstellung „theme“ in config.json: "auto" (wie das Betriebssystem), "light" oder "dark".
- Fenster, Listen und Eingabefelder färbt Qt über die Palette. Im Dunkelmodus setzt NIT-CAD eine eigene
  Palette im Blau-Grau der Seitenleiste; im Hellmodus die helle Palette des Systems wie bisher.
- Für alle Stellen mit eigenen Farben gibt es zwei Farbtabellen mit denselben Namen. In Stylesheets stehen
  Platzhalter wie $text oder $warn_bg. style(widget, css) setzt das Stylesheet und merkt es sich, damit beim
  Umschalten alles sofort neu gefärbt wird. In Python-Code holt c("name") die aktuelle Farbe.
- Eigene Webseiten (Anleitung, Browser-Startseite) bekommen data-theme="dark" auf <html>; die 3D-Ansicht
  bekommt viewer.setTheme(). KI-Chat und fremde Webseiten dunkelt Chromium selbst ab („web_dark“).
"""
from __future__ import annotations

from string import Template

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor, QPalette

MODES = ("auto", "light", "dark")

# Hell: genau die bisherigen Farben von NIT-CAD
LIGHT = {
    "text": "#1e293b", "label": "#334155",
    "muted": "#475569", "muted2": "#64748b", "dim": "#94a3b8",
    "bar_bg": "#f8fafc", "line": "#e2e8f0", "hover": "#e2e8f0", "pressed": "#cbd5e1",
    "tab_bg": "#f1f5f9", "tab_border": "#d1d5db", "tab_sel_bg": "#ffffff", "tab_sel_text": "#1d4ed8",
    "tab_ok": "#0f172a", "tab_off": "#94a3b8",
    "accent": "#2563eb", "accent_hover": "#1d4ed8", "accent_pressed": "#1e40af",
    "btn_bg": "#ffffff",
    "warn_bg": "#fef3c7", "warn_line": "#f59e0b", "warn_text": "#78350f", "warn_btn": "#d97706",
    "err_bg": "#fee2e2", "err_line": "#f87171", "err_text": "#7f1d1d",
    "info_bg": "#eff6ff", "info_border": "#bfdbfe", "info_text": "#1e3a8a",
    "ok_bg": "#f0fdf4", "ok_border": "#bbf7d0", "ok_text": "#166534",
    "panel_bg": "#f8fafc", "panel_border": "#e2e8f0",
    "chip_bg": "#dbeafe", "chip_border": "#93c5fd",
    "red": "#b91c1c", "red2": "#dc2626", "green": "#15803d", "orange": "#c2410c", "blue": "#1d4ed8",
    # Code-Editor
    "code_kw": "#7c3aed", "code_bi": "#1d4ed8", "code_num": "#b45309", "code_str": "#15803d",
    "code_com": "#6b7280",
    "gutter_bg": "#f3f4f6", "gutter_text": "#9ca3af", "cur_line": "#f1f5f9",
    "line_err": "#fee2e2", "line_warn": "#fef9c3",
    "line_chg": "#e0edff", "line_chg2": "#a9cbfb", "chg_bar": "#2563eb",       # von der KI geändert
    "gutter_err_bg": "#fecaca", "gutter_err_text": "#b91c1c",
    "gutter_warn_bg": "#fef08a", "gutter_warn_text": "#854d0e",
    "viewer_bg": "#eef1f5",
}

# Dunkel: Blau-Grau wie die Seitenleiste (#0f172a), gut lesbare helle Schrift
DARK = {
    "text": "#e2e8f0", "label": "#cbd5e1",
    "muted": "#a3b1c6", "muted2": "#94a3b8", "dim": "#64748b",
    "bar_bg": "#172133", "line": "#334155", "hover": "#2b3a52", "pressed": "#3b4d6a",
    "tab_bg": "#172133", "tab_border": "#334155", "tab_sel_bg": "#253349", "tab_sel_text": "#93c5fd",
    "tab_ok": "#e2e8f0", "tab_off": "#64748b",
    "accent": "#2563eb", "accent_hover": "#3b82f6", "accent_pressed": "#1d4ed8",
    "btn_bg": "#1e293b",
    "warn_bg": "#3b2a0a", "warn_line": "#b45309", "warn_text": "#fde68a", "warn_btn": "#d97706",
    "err_bg": "#3f1414", "err_line": "#b91c1c", "err_text": "#fecaca",
    "info_bg": "#172554", "info_border": "#1e40af", "info_text": "#bfdbfe",
    "ok_bg": "#0b2e1c", "ok_border": "#166534", "ok_text": "#86efac",
    "panel_bg": "#172133", "panel_border": "#334155",
    "chip_bg": "#1e3a8a", "chip_border": "#3b82f6",
    "red": "#f87171", "red2": "#f87171", "green": "#4ade80", "orange": "#fb923c", "blue": "#60a5fa",
    "code_kw": "#c4b5fd", "code_bi": "#93c5fd", "code_num": "#fbbf24", "code_str": "#86efac",
    "code_com": "#8b97a8",
    "gutter_bg": "#172133", "gutter_text": "#64748b", "cur_line": "#1c2940",
    "line_err": "#4a1818", "line_warn": "#3d3410",
    "line_chg": "#1b3157", "line_chg2": "#2f5aa6", "chg_bar": "#60a5fa",
    "gutter_err_bg": "#7f1d1d", "gutter_err_text": "#fecaca",
    "gutter_warn_bg": "#713f12", "gutter_warn_text": "#fde68a",
    "viewer_bg": "#1a2232",
}


def _dark_palette() -> QPalette:
    R, G = QPalette.ColorRole, QPalette.ColorGroup
    p = QPalette()
    for role, col in ((R.Window, "#1e293b"), (R.WindowText, "#e2e8f0"), (R.Base, "#111827"),
                      (R.AlternateBase, "#1a2333"), (R.ToolTipBase, "#273449"), (R.ToolTipText, "#e2e8f0"),
                      (R.PlaceholderText, "#7d8ba0"), (R.Text, "#e2e8f0"), (R.Button, "#273449"),
                      (R.ButtonText, "#e2e8f0"), (R.BrightText, "#ffffff"), (R.Light, "#475569"),
                      (R.Midlight, "#3b4a61"), (R.Mid, "#334155"), (R.Dark, "#0f172a"), (R.Shadow, "#020617"),
                      (R.Highlight, "#2563eb"), (R.HighlightedText, "#ffffff"), (R.Link, "#60a5fa"),
                      (R.LinkVisited, "#a78bfa")):
        p.setColor(role, QColor(col))
    for role in (R.WindowText, R.Text, R.ButtonText):
        p.setColor(G.Disabled, role, QColor("#64748b"))
    p.setColor(G.Disabled, R.Base, QColor("#172133"))
    p.setColor(G.Disabled, R.Button, QColor("#1e293b"))
    p.setColor(G.Disabled, R.Highlight, QColor("#334155"))
    return p


class _Theme(QObject):
    changed = Signal(bool)          # True = dunkel

    def __init__(self):
        super().__init__()
        self.mode = "light"
        self.web_dark = True
        self.dark = False
        self.colors = LIGHT
        self._light_palette: QPalette | None = None
        self._app = None

    # -- Einrichten und Umschalten
    def init(self, app, mode: str = "auto", web_dark: bool = True):
        """Einmal nach QApplication() aufrufen, vor dem Bau der Fenster."""
        self._app = app
        hints = app.styleHints()
        hints.setColorScheme(Qt.ColorScheme.Light)          # helle Systempalette merken
        pal = app.palette()
        if pal.color(QPalette.ColorRole.Window).lightness() < 128:   # System kann nicht auf hell schalten
            pal = app.style().standardPalette()
        self._light_palette = QPalette(pal)
        hints.colorSchemeChanged.connect(self._system_changed)
        self.set_mode(mode, web_dark, force=True)

    def set_mode(self, mode: str, web_dark: bool | None = None, force: bool = False):
        mode = mode if mode in MODES else "auto"
        web_changed = web_dark is not None and web_dark != self.web_dark
        if web_dark is not None:
            self.web_dark = web_dark
        if mode == self.mode and not force and not web_changed:
            return
        self.mode = mode
        self._apply(force or web_changed)

    def _system_changed(self, _scheme=None):
        if self.mode == "auto" and self._app is not None:
            self._apply()

    def _apply(self, force: bool = False):
        app = self._app
        if app is None:
            return
        hints = app.styleHints()
        want = {"light": Qt.ColorScheme.Light, "dark": Qt.ColorScheme.Dark}.get(self.mode, Qt.ColorScheme.Unknown)
        hints.blockSignals(True)                 # setColorScheme meldet sich sonst selbst zurück
        hints.setColorScheme(want)               # auch für die Titelleiste unter Windows
        hints.blockSignals(False)
        dark = hints.colorScheme() == Qt.ColorScheme.Dark
        if dark == self.dark and not force:
            return
        self.dark = dark
        self.colors = DARK if dark else LIGHT
        app.setPalette(_dark_palette() if dark else self._light_palette)
        self._restyle()
        self.changed.emit(dark)

    def _restyle(self):
        from PySide6.QtWidgets import QApplication
        for w in QApplication.allWidgets():
            css = w.property("nitcad_css")
            if isinstance(css, str):
                w.setStyleSheet(self.fill(css))

    # -- Farben
    def fill(self, css: str) -> str:
        return Template(css).substitute(self.colors)

    @property
    def web_force_dark(self) -> bool:
        return self.dark and self.web_dark


T = _Theme()


def init(app, mode: str = "auto", web_dark: bool = True):
    T.init(app, mode, web_dark)


def c(name: str) -> str:
    """Aktuelle Farbe als Text (#rrggbb), z. B. für HTML in Beschriftungen."""
    return T.colors[name]


def qc(name: str) -> QColor:
    return QColor(T.colors[name])


def style(widget, css: str):
    """Stylesheet mit Platzhaltern ($text, $warn_bg …) setzen; beim Umschalten wird es neu gefärbt."""
    widget.setProperty("nitcad_css", css)
    widget.setStyleSheet(T.fill(css))


def is_dark() -> bool:
    return T.dark


# -- Webseiten
PAGE_SCRIPT_NAME = "nitcad-theme"
WEB_BG_DARK = "#111827"          # Hintergrund der dunklen Anleitungsseiten (style.css)


def page_theme_js(dark: bool) -> str:
    """Setzt data-theme auf eigenen (lokalen) Seiten; fremde Webseiten bleiben unberührt.
    Beim Anlegen der Seite gibt es <html> noch nicht – dann wird darauf gewartet."""
    return """(() => {
  if (location.protocol !== 'file:') return;
  const set = () => { const e = document.documentElement; if (e) e.dataset.theme = '%s'; return !!e; };
  if (!set()) { const mo = new MutationObserver(() => { if (set()) mo.disconnect(); });
                mo.observe(document, { childList: true }); }
})();""" % ("dark" if dark else "light")


def apply_to_page(page, force_dark_web: bool = False):
    """Eigene Seiten über data-theme umfärben; mit force_dark_web dunkelt Chromium fremde Seiten ab."""
    from PySide6.QtWebEngineCore import QWebEngineScript, QWebEngineSettings
    scripts = page.scripts()
    for s in scripts.find(PAGE_SCRIPT_NAME):
        scripts.remove(s)
    s = QWebEngineScript()
    s.setName(PAGE_SCRIPT_NAME)
    s.setSourceCode(page_theme_js(T.dark))
    s.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
    s.setWorldId(QWebEngineScript.ScriptWorldId.ApplicationWorld)
    s.setRunsOnSubFrames(False)
    scripts.insert(s)
    page.runJavaScript(page_theme_js(T.dark), int(QWebEngineScript.ScriptWorldId.ApplicationWorld.value))
    page.setBackgroundColor(QColor(WEB_BG_DARK if T.dark else "#ffffff"))   # kein weißes Aufblitzen
    if hasattr(QWebEngineSettings.WebAttribute, "ForceDarkMode"):
        page.settings().setAttribute(QWebEngineSettings.WebAttribute.ForceDarkMode,
                                     bool(force_dark_web and T.web_force_dark))
