"""3D-Ansicht: lokale three.js-Seite in einem QWebEngineView.

Die Seite und die STL-Dateien werden über einen kleinen HTTP-Server ausgeliefert, der
nur auf 127.0.0.1 lauscht (ES-Module funktionieren nicht über file://).
"""
from __future__ import annotations

import base64
import json
import re
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QColor, QImage
from PySide6.QtWebEngineCore import QWebEnginePage
from PySide6.QtWebEngineWidgets import QWebEngineView

import theme
from sprache import kuerzel

VIEWER_DIR = Path(__file__).resolve().parent / "viewer"


class _Handler(SimpleHTTPRequestHandler):
    model_dir: Path = Path(".")
    extensions_map = {
        ".html": "text/html; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".css": "text/css",
        ".stl": "application/octet-stream",
        ".json": "application/json",
        "": "application/octet-stream",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def translate_path(self, path):
        m = re.match(r"^/model/([\w.-]+\.(?:stl|json))(\?.*)?$", path)
        if m:
            return str(self.model_dir / m.group(1))
        return super().translate_path(path)

    def log_message(self, *args):
        pass


class LocalServer:
    def __init__(self, model_dir: Path):
        handler = type("Handler", (_Handler,), {"model_dir": model_dir})
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), partial(handler, directory=str(VIEWER_DIR)))
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def url(self, path: str) -> str:
        return f"http://127.0.0.1:{self.port}{path}"

    def shutdown(self):
        self.httpd.shutdown()


class ViewerPage(QWebEnginePage):
    message = Signal(dict)

    def javaScriptConsoleMessage(self, level, text, line, source):
        if text.startswith("@@viewer:"):
            try:
                self.message.emit(json.loads(text[9:]))
            except ValueError:
                pass
        else:
            print(f"[Ansicht] {text} ({source}:{line})")


class Viewer(QWebEngineView):
    ready = Signal()
    loaded = Signal(dict)       # Maße, Volumen, url ...
    failed = Signal(str)
    face_clicked = Signal(int, str)   # FEM: Flächennummer, Auswahlart (fixed | load)
    faces_loaded = Signal(dict)
    fem_loaded = Signal(dict)
    measured = Signal(dict)           # 📏 Messen: distance, delta [dx, dy, dz], a, b (mm)

    def __init__(self, model_dir: Path, parent=None):
        super().__init__(parent)
        self.server = LocalServer(model_dir)
        self._ready = False
        self._queue: list[str] = []
        page = ViewerPage(self)
        page.message.connect(self._on_message)
        self.setPage(page)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        page.setBackgroundColor(QColor(theme.c("viewer_bg")))
        self.load(QUrl(self.server.url(f"/index.html?lang={kuerzel()}" + ("&theme=dark" if theme.is_dark() else ""))))

    # -- Knopf unten rechts (ein Qt-Knopf über der Webseite, z. B. „🖨 An den Slicer“)
    def set_corner(self, w) -> None:
        self._corner = w
        w.setParent(self)
        self.place_corner()

    def place_corner(self) -> None:
        w = getattr(self, "_corner", None)
        if w is None:
            return
        w.adjustSize()
        w.move(self.width() - w.width() - 12, self.height() - w.height() - 34)   # über der Achsen-Beschriftung
        w.raise_()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.place_corner()

    # -- Nachrichten aus JavaScript
    def _on_message(self, msg: dict):
        t = msg.get("type")
        if t == "ready":
            self._ready = True
            for js in self._queue:
                self.page().runJavaScript(js)
            self._queue.clear()
            self.ready.emit()
        elif t == "loaded":
            self.loaded.emit(msg)
        elif t == "error":
            self.failed.emit(msg.get("message", ""))
        elif t == "face":
            self.face_clicked.emit(int(msg.get("face", -1)), str(msg.get("mode", "")))
        elif t == "faces_loaded":
            self.faces_loaded.emit(msg)
        elif t == "fem_loaded":
            self.fem_loaded.emit(msg)
        elif t == "measure":
            self.measured.emit(msg)

    def _js(self, code: str):
        if self._ready:
            self.page().runJavaScript(code)
        else:
            self._queue.append(code)

    # -- API
    def model_url(self, stl_name: str) -> str:
        return f"/model/{stl_name}"

    def load_model(self, stl_path: Path, fit: bool = False) -> str:
        url = self.model_url(stl_path.name)
        self._js(f"viewer.loadModel({json.dumps(url)}, {{fit: {str(fit).lower()}}})")
        return url

    def set_view(self, name: str, rand: float = 1.15):
        self._js(f"viewer.setView({json.dumps(name)}, {rand})")

    def set_banner(self, text: str, kind: str = ""):
        self._js(f"viewer.setBanner({json.dumps(text)}, {json.dumps(kind)})")

    def clear(self):
        self._js("viewer.clear()")

    def set_theme(self, dark: bool):
        self.page().setBackgroundColor(QColor(theme.c("viewer_bg")))
        self._js(f"viewer.setTheme({str(bool(dark)).lower()})")

    # -- FEM
    def show_model(self):
        self._js("viewer.showModel()")

    def load_faces(self, path: Path, fixed=(), loads=()):
        """loads: je Kraft bzw. Wärmequelle ein dict mit faces, dir, label, arrow, active (siehe viewer.js)."""
        state = {"fixed": list(fixed), "loads": list(loads)}
        self._js(f"viewer.loadFaces({json.dumps(self.model_url(path.name))}, {json.dumps(state)})")

    def set_face_states(self, fixed=(), loads=()):
        state = {"fixed": list(fixed), "loads": list(loads)}
        self._js(f"viewer.setFaceStates({json.dumps(state)})")

    def set_pick(self, mode: str | None):
        self._js(f"viewer.setPick({json.dumps(mode)})")

    def load_fem(self, path: Path, **opts):
        """opts: q (vm | u | t | mode), scale, max, mode (Nummer der Eigenform), play (Schwingung bewegen)."""
        self._js(f"viewer.loadFem({json.dumps(self.model_url(path.name))}, {json.dumps(opts)})")

    def set_fem(self, **opts):
        self._js(f"viewer.setFem({json.dumps(opts)})")

    def set_fem_colors(self, name: str):
        """Farbskala: regenbogen oder viridis."""
        self._js(f"viewer.setFemColors({json.dumps(name)})")

    # -- Druck-Check
    def mark_triangles(self, ids: list[int]):
        """Dreiecke des Modells (Nummern in der STL-Datei) orange hervorheben; [] = wieder weg."""
        self._js(f"viewer.markTriangles({json.dumps(ids)})")

    # -- Messen (sonst nur über den Knopf 📏 Messen in der Ansicht)
    def set_measure(self, on: bool):
        self._js(f"viewer.setMeasure({str(bool(on)).lower()})")

    def add_measure_point(self, p):
        self._js(f"viewer.addMeasurePoint({json.dumps(list(p))})")

    def snapshot(self, callback):
        """Ruft callback(QImage) mit einem Bild der aktuellen Ansicht auf."""
        def done(data_url):
            img = QImage()
            if isinstance(data_url, str) and "," in data_url:
                img.loadFromData(base64.b64decode(data_url.split(",", 1)[1]), "PNG")
            callback(img)
        if not self._ready:
            callback(QImage())
            return
        self.page().runJavaScript("viewer.snapshot()", 0, done)

    def shutdown(self):
        self.server.shutdown()
