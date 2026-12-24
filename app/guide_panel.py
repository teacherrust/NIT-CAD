"""Rechter Bereich, Knopf „Anleitung“: bebilderte Anleitungen (HTML im Ordner app/anleitung,
englisch in app/anleitung/en).

Links der Form  nitcad:aktion/wert  lösen Aktionen in NIT-CAD aus, z. B.
  nitcad:beispiel/freecad   Beispiel in den Reiter FreeCAD laden und berechnen
  nitcad:start/solidcraft   Start-Anweisung für SolidCraft in das Chat-Eingabefeld einfügen
  nitcad:reiter/python      zum Reiter wechseln (freecad, solidcraft, python, onshape)
  nitcad:fem/               unten den Reiter FEM öffnen
  nitcad:hilfe/             Hilfe-Fenster (Programme)
  nitcad:problem/           Fenster „Problem melden“
  nitcad:lehrer/0           Lehrkräfte-Vorlage Nr. 0 öffnen
Links auf andere Seiten (href="fem.html#netz") bleiben im Panel, Webseiten öffnen sich im eingebauten Browser.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QUrl, Signal
from PySide6.QtWebEngineCore import QWebEnginePage
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLayout, QToolButton, QVBoxLayout, QWidget

import theme
from sprache import datei, t

GUIDE_DIR = Path(__file__).resolve().parent / "anleitung"

# Seite, Knopftext
PAGES = [
    ("start", "Start"),
    ("freecad", "FreeCAD"),
    ("solidcraft", "SolidCraft"),
    ("python", "PythonSCAD"),
    ("onshape", "Onshape"),
    ("fem", "FEM"),
    ("aufgaben", t("Aufgaben", "Projects")),
]


class ZeilenLayout(QLayout):
    """Knöpfe nebeneinander; reicht der Platz nicht, geht es in der nächsten Zeile weiter (wie Wörter im Text).
    So bestimmt die Knopfleiste nicht die Mindestbreite der ganzen rechten Seite."""

    def __init__(self, parent=None, abstand: int = 2):
        super().__init__(parent)
        self._items = []
        self.setSpacing(abstand)
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, breite):
        return self._legen(QRect(0, 0, breite, 0), nur_messen=True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._legen(rect, nur_messen=False)

    def sizeHint(self):                   # alles in einer Zeile
        breite = sum(it.sizeHint().width() for it in self._items) + self.spacing() * max(len(self._items) - 1, 0)
        return QSize(breite, max((it.sizeHint().height() for it in self._items), default=0))

    def minimumSize(self):                # der breiteste Knopf
        s = QSize()
        for it in self._items:
            s = s.expandedTo(it.minimumSize())
        return s

    def _legen(self, rect: QRect, nur_messen: bool) -> int:
        x, y, zeile = rect.x(), rect.y(), 0
        for it in self._items:
            g = it.sizeHint()
            if x > rect.x() and x + g.width() > rect.right() + 1:      # passt nicht mehr: neue Zeile
                x, y, zeile = rect.x(), y + zeile + self.spacing(), 0
            if not nur_messen:
                it.setGeometry(QRect(QPoint(x, y), g))
            x += g.width() + self.spacing()
            zeile = max(zeile, g.height())
        return y + zeile - rect.y()


class GuidePage(QWebEnginePage):
    action = Signal(str, str)
    external = Signal(QUrl)

    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        if url.scheme() == "nitcad":
            what, _, value = url.path().partition("/")
            self.action.emit(what, value)
            return False
        if url.scheme() in ("http", "https"):
            self.external.emit(url)
            return False
        # Link auf eine andere Anleitungsseite (z. B. href="fem.html#netz"): über das Panel öffnen,
        # damit die Knöpfe oben mitgehen
        if (url.isLocalFile() and nav_type == QWebEnginePage.NavigationType.NavigationTypeLinkClicked
                and url.fileName().endswith(".html")):
            page = url.fileName()[:-5]
            self.action.emit("anleitung", page + ("#" + url.fragment() if url.hasFragment() else ""))
            return False
        return super().acceptNavigationRequest(url, nav_type, is_main_frame)

    def createWindow(self, wintype):
        return None


class GuidePanel(QWidget):
    action = Signal(str, str)
    external = Signal(QUrl)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.view = QWebEngineView(self)
        page = GuidePage(self.view)
        page.action.connect(self._on_action)
        page.external.connect(self.external)
        self.view.setPage(page)
        theme.apply_to_page(page)
        theme.T.changed.connect(self._on_theme)

        bar = QHBoxLayout()
        bar.setContentsMargins(4, 4, 4, 2)
        bar.setSpacing(6)
        knoepfe = ZeilenLayout()
        bar.addLayout(knoepfe, 1)
        self.buttons: dict[str, QToolButton] = {}
        for key, text in PAGES:
            b = QToolButton()
            b.setText(text)
            b.setCheckable(True)
            b.setAutoRaise(True)
            theme.style(b, "QToolButton{padding:3px 8px;} QToolButton:checked{background:$chip_bg;"
                           "border:1px solid $chip_border;border-radius:4px;}")
            b.clicked.connect(lambda _=False, k=key: self.show_page(k))
            knoepfe.addWidget(b)
            self.buttons[key] = b
        self.follow = QCheckBox(t("folgt dem Reiter", "follows the tab"))
        self.follow.setChecked(True)
        self.follow.setToolTip(t("Beim Wechsel des CAD-Reiters die passende Anleitung zeigen",
                                 "Show the matching guide when you switch to another CAD tab"))
        bar.addWidget(self.follow, 0, Qt.AlignmentFlag.AlignTop)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addLayout(bar)
        lay.addWidget(self.view, 1)
        self.current = ""

    def _on_theme(self, _dark: bool):
        theme.apply_to_page(self.view.page())

    def show_page(self, key: str, anchor: str = ""):
        f = datei(GUIDE_DIR, f"{key}.html")
        if not f.exists():
            f, key = datei(GUIDE_DIR, "start.html"), "start"
        url = QUrl.fromLocalFile(str(f))
        if anchor:
            url.setFragment(anchor)
        if key != self.current or anchor:
            self.view.load(url)
        self.current = key
        for k, b in self.buttons.items():
            b.setChecked(k == key)

    def follow_mode(self, mode_key: str):
        # FEM und Aufgaben bleiben stehen: Dort laden Knöpfe Beispiele, die den Reiter wechseln
        if self.follow.isChecked() and self.current not in ("fem", "aufgaben"):
            self.show_page(mode_key)

    def _on_action(self, what: str, value: str):
        if what == "anleitung":
            page, _, anchor = value.partition("#")
            if page == self.current and anchor:
                self.view.page().runJavaScript(
                    f"document.getElementById({anchor!r})?.scrollIntoView({{behavior:'smooth'}})")
                return
            self.show_page(page, anchor)
        else:
            self.action.emit(what, value)
