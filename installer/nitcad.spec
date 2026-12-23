# PyInstaller-Bauplan für NIT-CAD (Windows). Aufruf über  python installer/build.py
# Ergebnis: dist/NIT-CAD/NIT-CAD.exe, die Programmdateien liegen in dist/NIT-CAD/_internal.
# Die Module suchen ihre Dateien neben sich (Path(__file__).parent) – deshalb liegen anleitung/, viewer/ …
# und die beiden Skripte für FreeCAD direkt in _internal.
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
APP = ROOT / "app"

datas = [
    (str(APP / "anleitung"), "anleitung"),
    (str(APP / "beispiele"), "beispiele"),
    (str(APP / "dialogpartner"), "dialogpartner"),
    (str(APP / "icons"), "icons"),
    (str(APP / "viewer"), "viewer"),
    (str(APP / "fem_runner.py"), "."),         # laufen in freecadcmd, nicht in NIT-CAD
    (str(APP / "freecad_runner.py"), "."),
    (str(APP / "zeichnung_runner.py"), "."),
    (str(ROOT / "README.md"), "."),             # Hilfe → Anleitung und Über NIT-CAD
    (str(ROOT / "README.en.md"), "."),
    (str(ROOT / "LICENSE"), "."),
    (str(ROOT / "CHANGELOG.md"), "."),
    (str(ROOT / "docs" / "anleitung"), "docs/anleitung"),
]

a = Analysis(
    [str(APP / "main.py")],
    pathex=[str(APP)],
    datas=datas,
    hiddenimports=["py7zr"],
    excludes=["tkinter", "unittest", "pytest", "PySide6.Qt3DCore", "PySide6.QtCharts", "PySide6.QtDataVisualization",
              "PySide6.QtGraphs", "PySide6.QtMultimedia", "PySide6.QtQuick3D", "PySide6.QtSql", "PySide6.QtTest"],
    noarchive=False,
)

# Was NIT-CAD nicht braucht, bleibt draußen (spart gut die Hälfte):
# QML-Module, Debug-Dateien des Browsers, Sprachen außer Deutsch und Englisch, Qt-Bibliotheken, die von
# QtWebEngineWidgets nicht gebraucht werden (ermittelt aus den Importen der DLLs).
import re

QT_KEEP = {"Core", "Gui", "Network", "OpenGL", "OpenGLWidgets", "Pdf", "Positioning", "PrintSupport", "Qml",
           "QmlMeta", "QmlModels", "QmlWorkerScript", "Quick", "QuickWidgets", "Svg", "WebChannel",
           "WebEngineCore", "WebEngineWidgets", "Widgets"}


def _keep(dest: str) -> bool:
    d = dest.replace("\\", "/")
    name = d.rsplit("/", 1)[-1]
    if d.startswith("PySide6/qml/"):
        return False
    if name.endswith((".debug.pak", ".debug.bin")):
        return False
    if "/qtwebengine_locales/" in d:
        return name in ("de.pak", "en-US.pak", "en-GB.pak")
    if d.startswith("PySide6/translations/") and name.endswith(".qm"):
        return bool(re.search(r"_(de|en)\.qm$", name))
    m = re.fullmatch(r"Qt6(\w+)\.dll", name)
    if m and d.count("/") == 1:          # PySide6/Qt6….dll (Plugins in Unterordnern bleiben)
        return m.group(1) in QT_KEEP
    return True


a.binaries = [x for x in a.binaries if _keep(x[0])]
a.datas = [x for x in a.datas if _keep(x[0])]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="NIT-CAD",
    icon=str(APP / "icons" / "nitcad.ico"),
    version=str(ROOT / "build" / "version_info.txt"),
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="NIT-CAD", upx=False)
