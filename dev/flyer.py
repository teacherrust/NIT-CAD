"""Kurzvorstellung von NIT-CAD (eine Seite A4) als PDF, zum Weitergeben an Kolleginnen und Kollegen.

Quelle: dev/flyer/flyer.html (Bilder aus docs/ und app/icons/, QR-Code zur GitHub-Seite in dev/flyer/qr_github.svg).
Ziel:   docs/NIT-CAD_Kurzvorstellung.pdf

    .venv/Scripts/python.exe dev/flyer.py [--png vorschau.png]

--png legt zusätzlich ein Bild der Seite ab (zum Ansehen ohne PDF-Programm). Vor einem Release laufen lassen, damit
die Versionsnummer im Fuß stimmt.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import QEventLoop, QMarginsF, QSize, QTimer, QUrl
from PySide6.QtGui import QPageLayout, QPageSize
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import version  # noqa: E402

QUELLE = ROOT / "dev" / "flyer" / "flyer.html"
ZIEL = ROOT / "docs" / "NIT-CAD_Kurzvorstellung.pdf"


def warten(signal, ms: int = 30000):
    """Bis das Signal kommt (oder die Zeit um ist); gibt die Argumente des Signals zurück."""
    loop = QEventLoop()
    erg: list = []

    def fertig(*args):
        erg.extend(args)
        loop.quit()
    signal.connect(fertig)
    QTimer.singleShot(ms, loop.quit)
    loop.exec()
    signal.disconnect(fertig)
    return erg


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--png", type=Path, help="zusätzlich ein Bild der Seite speichern")
    args = ap.parse_args()

    app = QApplication(sys.argv)
    from PySide6.QtWebEngineCore import QWebEnginePage

    kurz = ".".join(version.VERSION.split(".")[:2]) if version.VERSION.endswith(".0") else version.VERSION
    html = QUELLE.read_text(encoding="utf-8").replace("{{VERSION}}", kurz)
    seite = QWebEnginePage(app)
    seite.setHtml(html, QUrl.fromLocalFile(str(QUELLE.parent) + "/"))
    if not warten(seite.loadFinished)[:1] == [True]:
        print("Die Seite ließ sich nicht laden.", file=sys.stderr)
        return 1
    loop = QEventLoop()
    QTimer.singleShot(800, loop.quit)                 # Schriften und Bilder fertig zeichnen lassen
    loop.exec()

    layout = QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait, QMarginsF(0, 0, 0, 0))
    seite.printToPdf(str(ZIEL), layout)
    pfad, ok = (warten(seite.pdfPrintingFinished) + [None, False])[:2]
    if not ok:
        print("Das PDF ließ sich nicht schreiben.", file=sys.stderr)
        return 1
    print(f"{ZIEL.relative_to(ROOT)} ({ZIEL.stat().st_size // 1024} KB)")

    if args.png:
        from PySide6.QtPdf import QPdfDocument
        doc = QPdfDocument()
        doc.load(str(ZIEL))
        if doc.pageCount() != 1:
            print(f"Achtung: {doc.pageCount()} Seiten statt einer.", file=sys.stderr)
        groesse = doc.pagePointSize(0)
        breite = 1240
        bild = doc.render(0, QSize(breite, round(breite * groesse.height() / groesse.width())))
        bild.save(str(args.png))
        print(f"Vorschau: {args.png}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
