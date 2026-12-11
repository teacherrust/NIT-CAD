"""Erzeugt aus app/icons/nitcad.svg die Programmsymbole und das Banner für GitHub.

- app/icons/nitcad_16.png … nitcad_512.png
- app/icons/nitcad.ico (Windows, mehrere Größen in einer Datei)
- docs/banner.png

Nach jeder Änderung am Logo einmal ausführen:   python dev/logo.py
"""
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QLinearGradient, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent.parent
ICONS = ROOT / "app" / "icons"
GROESSEN = (16, 24, 32, 48, 64, 128, 256, 512)
ICO_GROESSEN = (16, 24, 32, 48, 64, 128, 256)

NIT_BLAU = "#0059ff"
NAVY = "#0a2a80"


def symbol(svg: QSvgRenderer, size: int) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    svg.render(p, QRectF(0, 0, size, size))
    p.end()
    return img


def png_bytes(img: QImage) -> bytes:
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(data)


def ico(bilder: list[QImage]) -> bytes:
    """ICO mit PNG-Einträgen (Windows Vista und neuer)."""
    pngs = [png_bytes(b) for b in bilder]
    kopf = struct.pack("<HHH", 0, 1, len(pngs))
    offset = 6 + 16 * len(pngs)
    eintraege = b""
    for b, data in zip(bilder, pngs):
        s = b.width()
        eintraege += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return kopf + eintraege + b"".join(pngs)


def banner(svg: QSvgRenderer) -> QImage:
    w, h = 1280, 320
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(QColor("#ffffff"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    g = QLinearGradient(0, 0, w, h)
    g.setColorAt(0, QColor("#f3f7ff"))
    g.setColorAt(1, QColor("#e6efff"))
    p.fillRect(0, 0, w, h, g)
    svg.render(p, QRectF(48, 32, 256, 256))

    titel = QFont("Segoe UI", 1)
    titel.setPixelSize(118)
    titel.setWeight(QFont.Weight.Black)
    p.setFont(titel)
    x, y = 336, 50
    p.setPen(QColor(NIT_BLAU))
    p.drawText(QRectF(x, y, 900, 140), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "NIT")
    x += p.fontMetrics().horizontalAdvance("NIT")
    p.setPen(QColor(NAVY))
    p.drawText(QRectF(x, y, 900, 140), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "-CAD")

    zeile = QFont("Segoe UI", 1)
    zeile.setPixelSize(38)
    zeile.setWeight(QFont.Weight.DemiBold)
    p.setFont(zeile)
    p.setPen(QColor("#0f172a"))
    p.drawText(QRectF(342, 186, 920, 50), Qt.AlignmentFlag.AlignLeft, "Konstruieren mit KI – sofort in 3D")
    klein = QFont("Segoe UI", 1)
    klein.setPixelSize(27)
    p.setFont(klein)
    p.setPen(QColor("#475569"))
    p.drawText(QRectF(344, 238, 920, 40), Qt.AlignmentFlag.AlignLeft,
               "FreeCAD · SolidCraft · PythonSCAD · OpenSCAD · Onshape · FEM")
    p.end()
    return img


def main():
    app = QGuiApplication(sys.argv)          # nötig für QFont und QPainter
    svg = QSvgRenderer(str(ICONS / "nitcad.svg"))
    if not svg.isValid():
        sys.exit("app/icons/nitcad.svg ist ungültig")
    bilder = {s: symbol(svg, s) for s in GROESSEN}
    for s, img in bilder.items():
        img.save(str(ICONS / f"nitcad_{s}.png"))
    (ICONS / "nitcad.ico").write_bytes(ico([bilder[s] for s in ICO_GROESSEN]))
    banner(svg).save(str(ROOT / "docs" / "banner.png"))
    print("Symbole, nitcad.ico und docs/banner.png erzeugt")
    app.quit()


if __name__ == "__main__":
    main()
