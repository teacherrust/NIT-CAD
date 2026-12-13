"""Abgabe-Paket: alles, was eine Lehrkraft zum Bewerten braucht, in einer ZIP-Datei (z. B. für Moodle).

Inhalt der ZIP-Datei:
  uebersicht.html   eine Seite zum Anschauen im Browser: Name, Aufgabe, Bild, Maße, Code und der Verlauf
                    mit Vorschaubildern (die Bilder stecken in der Seite selbst, sie braucht keine weiteren Dateien)
  info.txt          die Angaben als Text
  code.<endung>     der aktuelle Code des Reiters
  modell.stl, modell.step, ansicht.png   wenn vorhanden und gewählt
  verlauf/          alle Fassungen dieses Reiters mit Vorschaubildern (wenn gewählt)
  lernprotokoll.pdf zum Ausdrucken (wenn gewählt): Angaben, Gedanken, Bild, wie die Konstruktion entstanden ist
                    (je Fassung Vorschaubild und geänderte Zeilen) und der fertige Code – mit Qt, ohne Browser
  zeichnung.pdf     technische Zeichnung (wenn gewählt, siehe zeichnung.py)
"""
from __future__ import annotations

import base64
import difflib
import html
import re
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from version import VERSION

CODE_EXT = {"scad": ".scad", "python": ".py", "freecad": ".py", "onshape": ".fs", "solidcraft": ".json"}


@dataclass
class Fassung:
    """Eine Fassung aus dem Verlauf."""
    nr: int
    zeit: float
    quelle: str
    code: str
    bild: bytes | None = None
    masse: list = field(default_factory=list)


@dataclass
class Abgabe:
    name: str
    reiter: str               # Anzeigename, z. B. „FreeCAD“
    lang: str                 # Schlüssel des Reiters, z. B. „freecad“
    code: str
    klasse: str = ""
    aufgabe: str = ""
    kommentar: str = ""
    zeit: float = field(default_factory=time.time)
    masse: list = field(default_factory=list)     # [x, y, z] in mm
    volumen: float = 0.0                          # mm³
    hinweise: list = field(default_factory=list)  # z. B. „Code nach der letzten Berechnung geändert“


def sicherer_name(text: str, max_len: int = 40) -> str:
    """Für Dateinamen: Umlaute umschreiben, nur Buchstaben, Ziffern, - und _."""
    t = (text or "").strip()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue"), ("ß", "ss")):
        t = t.replace(a, b)
    t = re.sub(r"[^A-Za-z0-9_-]+", "_", t).strip("_")
    return t[:max_len].strip("_") or "ohne_Name"


def dateiname(a: Abgabe) -> str:
    teile = ["Abgabe", sicherer_name(a.name)]
    if a.klasse.strip():
        teile.append(sicherer_name(a.klasse, 12))
    teile += [sicherer_name(a.reiter, 20), time.strftime("%Y-%m-%d", time.localtime(a.zeit))]
    return "_".join(teile) + ".zip"


def _de(v: float, nk: int = 1) -> str:
    return f"{v:.{nk}f}".replace(".", ",")


def _masse(m: list) -> str:
    return " × ".join(_de(v) for v in m) + " mm" if m else ""


def _datum(t: float) -> str:
    return time.strftime("%d.%m.%Y, %H:%M Uhr", time.localtime(t))


def info_text(a: Abgabe, dateien: list[str]) -> str:
    zeilen = [f"Abgabe aus NIT-CAD {VERSION}", "",
              f"Name:      {a.name}"]
    if a.klasse:
        zeilen.append(f"Klasse:    {a.klasse}")
    if a.aufgabe:
        zeilen.append(f"Aufgabe:   {a.aufgabe}")
    zeilen += [f"Datum:     {_datum(a.zeit)}", f"Werkzeug:  {a.reiter}"]
    if a.masse:
        zeilen.append(f"Größe:     {_masse(a.masse)}")
    if a.volumen:
        zeilen.append(f"Volumen:   {_de(a.volumen / 1000, 2)} cm³")
    for h in a.hinweise:
        zeilen.append(f"Hinweis:   {h}")
    if a.kommentar.strip():
        zeilen += ["", "Kommentar:", a.kommentar.strip()]
    zeilen += ["", "Dateien:"] + [f"  {d}" for d in dateien]
    zeilen += ["", "uebersicht.html im Browser öffnen: Bild, Code und Verlauf auf einer Seite."]
    return "\n".join(zeilen) + "\n"


def _img(png: bytes | None, alt: str, cls: str = "") -> str:
    if not png:
        return ""
    data = base64.b64encode(png).decode("ascii")
    return f'<img class="{cls}" alt="{html.escape(alt)}" src="data:image/png;base64,{data}">'


_CSS = """
body { font-family: "Segoe UI", system-ui, sans-serif; margin: 0; background: #f1f5f9; color: #0f172a; }
main { max-width: 980px; margin: 0 auto; padding: 24px; }
header { background: #0f172a; color: #fff; padding: 18px 24px; }
header h1 { margin: 0; font-size: 22px; }
header p { margin: 4px 0 0; color: #cbd5e1; }
section { background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px 20px; margin: 16px 0; }
h2 { font-size: 17px; margin: 0 0 10px; }
table.daten td { padding: 2px 14px 2px 0; vertical-align: top; }
table.daten td:first-child { color: #64748b; }
img.ansicht { max-width: 100%; border: 1px solid #e2e8f0; border-radius: 8px; }
pre { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px; overflow-x: auto;
      font-size: 13px; line-height: 1.4; }
.hinweis { background: #fef3c7; border: 1px solid #f59e0b; border-radius: 8px; padding: 8px 12px; margin: 8px 0; }
.fassung { display: flex; gap: 14px; border-top: 1px solid #e2e8f0; padding: 10px 0; }
.fassung img { width: 160px; height: 120px; object-fit: contain; background: #f8fafc; border-radius: 6px; }
.fassung details { flex: 1; min-width: 0; }
summary { cursor: pointer; font-weight: 600; }
.leise { color: #64748b; font-size: 13px; }
"""


def uebersicht_html(a: Abgabe, bild: bytes | None, fassungen: list[Fassung], dateien: list[str]) -> str:
    e = html.escape
    zeilen = [("Name", a.name), ("Klasse", a.klasse), ("Aufgabe", a.aufgabe), ("Datum", _datum(a.zeit)),
              ("Werkzeug", a.reiter), ("Größe", _masse(a.masse)),
              ("Volumen", f"{_de(a.volumen / 1000, 2)} cm³" if a.volumen else "")]
    daten = "".join(f"<tr><td>{e(k)}</td><td>{e(v)}</td></tr>" for k, v in zeilen if v)
    hinweise = "".join(f'<div class="hinweis">{e(h)}</div>' for h in a.hinweise)
    kommentar = (f"<section><h2>Kommentar</h2><p>{e(a.kommentar.strip()).replace(chr(10), '<br>')}</p></section>"
                 if a.kommentar.strip() else "")
    ansicht = f"<section><h2>Modell</h2>{_img(bild, 'Bild der 3D-Ansicht', 'ansicht')}</section>" if bild else ""
    verlauf = ""
    if fassungen:
        items = []
        for f in reversed(fassungen):
            kopf = f"v{f.nr} · {_datum(f.zeit)} · {f.quelle}" + (f" · {_masse(f.masse)}" if f.masse else "")
            items.append(f'<div class="fassung">{_img(f.bild, f"Fassung v{f.nr}")}'
                         f'<details><summary>{e(kopf)}</summary><pre>{e(f.code)}</pre></details></div>')
        verlauf = (f"<section><h2>Verlauf ({len(fassungen)} Fassungen, die neueste oben)</h2>"
                   f'<p class="leise">So ist die Konstruktion entstanden. Ein Klick auf eine Fassung zeigt ihren '
                   f'Code.</p>{"".join(items)}</section>')
    liste = "".join(f"<li>{e(d)}</li>" for d in dateien)
    return (f'<!DOCTYPE html>\n<html lang="de"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>Abgabe {e(a.name)} – {e(a.reiter)}</title><style>{_CSS}</style></head><body>"
            f"<header><h1>Abgabe: {e(a.name)}</h1><p>{e(a.aufgabe or a.reiter)}</p></header><main>"
            f'<section><h2>Angaben</h2><table class="daten">{daten}</table>{hinweise}</section>'
            f"{kommentar}{ansicht}"
            f"<section><h2>Code ({e(a.reiter)})</h2><pre>{e(a.code)}</pre></section>"
            f"{verlauf}"
            f'<section><h2>Dateien im Paket</h2><ul>{liste}</ul>'
            f'<p class="leise">Erstellt mit NIT-CAD {e(VERSION)}.</p></section>'
            f"</main></body></html>\n")


# ---------------------------------------------------------------------- Lernprotokoll (PDF)

def _dauer(sekunden: float) -> str:
    minuten = round(sekunden / 60)
    if minuten < 60:
        return f"{minuten} min"
    return f"{minuten // 60} h {minuten % 60} min"


def aenderungen(alt: str, neu: str, max_zeilen: int = 8) -> tuple[int, int, list[str]]:
    """Geänderte Zeilen zwischen zwei Fassungen → (hinzu, weg, die ersten Zeilen mit + oder −)."""
    hinzu = weg = 0
    zeilen = []
    for z in difflib.unified_diff(alt.splitlines(), neu.splitlines(), lineterm="", n=0):
        if z.startswith(("---", "+++", "@@")):
            continue
        if z.startswith("+"):
            hinzu += 1
        elif z.startswith("-"):
            weg += 1
        else:
            continue
        if len(zeilen) < max_zeilen and z[1:].strip():
            zeilen.append(("+ " if z[0] == "+" else "− ") + z[1:].strip()[:110])
    return hinzu, weg, zeilen


def protokoll_html(a: Abgabe, bild: bool, fassungen: list[Fassung]) -> str:
    """HTML für QTextDocument (Bilder als Ressourcen nitcad:ansicht und nitcad:vNR)."""
    e = html.escape
    zeilen = [("Name", a.name), ("Klasse", a.klasse), ("Aufgabe", a.aufgabe), ("Abgegeben", _datum(a.zeit)),
              ("Werkzeug", a.reiter), ("Größe", _masse(a.masse)),
              ("Volumen", f"{_de(a.volumen / 1000, 2)} cm³" if a.volumen else "")]
    if fassungen:
        t0, t1 = fassungen[0].zeit, fassungen[-1].zeit
        zeilen.append(("Gearbeitet", f"{len(fassungen)} Fassungen vom {_datum(t0)} bis "
                                     f"{time.strftime('%d.%m.%Y, %H:%M Uhr', time.localtime(t1))}"
                                     + (f" ({_dauer(t1 - t0)} zwischen erster und letzter)" if t1 - t0 < 86400 else "")))
    daten = "".join(f'<tr><td style="color:#64748b; padding-right:14px">{e(k)}</td><td>{e(v)}</td></tr>'
                    for k, v in zeilen if v)
    teile = [f'<h1 style="font-size:20pt; margin-bottom:2px">Lernprotokoll</h1>'
             f'<p style="color:#475569; margin-top:0">{e(a.aufgabe or a.reiter)}</p>'
             f'<table cellspacing="0" cellpadding="2">{daten}</table>']
    for h in a.hinweise:
        teile.append(f'<p style="background-color:#fef3c7; color:#78350f">&nbsp;⚠ {e(h)}&nbsp;</p>')
    if a.kommentar.strip():
        teile.append(f'<h2>Meine Gedanken</h2><p>{e(a.kommentar.strip()).replace(chr(10), "<br>")}</p>')
    if bild:
        teile.append('<h2>Das Modell</h2><p><img src="nitcad:ansicht" width="320"></p>')
    if fassungen:
        teile.append("<h2>So ist die Konstruktion entstanden</h2>"
                     '<p style="color:#475569">Jede Zeile ist eine Fassung, die berechnet wurde: wann, woher der '
                     "Code kam (Editor, Chat, Regler …) und welche Zeilen sich gegenüber der Fassung davor geändert "
                     "haben (+ neu, − weg).</p>"
                     '<table width="100%" cellspacing="0" cellpadding="5" style="border-collapse:collapse">')
        vorher = ""
        for f in fassungen:
            kopf = f"v{f.nr} · {time.strftime('%d.%m. %H:%M', time.localtime(f.zeit))} · {f.quelle}"
            if f.masse:
                kopf += f" · {_masse(f.masse)}"
            hinzu, weg, diff = aenderungen(vorher, f.code)
            if f is fassungen[0]:
                was, diff = f"erste Fassung, {len(f.code.splitlines())} Zeilen", []
            elif hinzu or weg:
                was = f"+{hinzu} / −{weg} Zeilen"
            else:
                was = "Code unverändert"
            vorher = f.code
            mehr = hinzu + weg - len(diff)
            code = "<br>".join(e(z) for z in diff) + (f"<br>… {mehr} weitere" if diff and mehr > 0 else "")
            bildzelle = (f'<img src="nitcad:v{f.nr}" width="120">' if f.bild else "")
            teile.append(f'<tr><td width="130" style="border-top:1px solid #e2e8f0">{bildzelle}</td>'
                         f'<td style="border-top:1px solid #e2e8f0"><b>{e(kopf)}</b><br>'
                         f'<span style="color:#475569">{e(was)}</span>'
                         + (f'<br><span style="font-family:Consolas,monospace; font-size:8pt">{code}</span>'
                            if code else "") + "</td></tr>")
        teile.append("</table>")
    teile.append(f'<h2>Der Code ({e(a.reiter)})</h2>'
                 f'<pre style="font-family:Consolas,monospace; font-size:8pt; white-space:pre-wrap">{e(a.code)}</pre>'
                 f'<p style="color:#64748b; font-size:8pt">Erstellt mit NIT-CAD {e(VERSION)} am '
                 f'{e(_datum(a.zeit))}.</p>')
    return f'<html><body>{"".join(teile)}</body></html>'


def protokoll_pdf(a: Abgabe, bild: bytes | None, fassungen: list[Fassung]) -> bytes:
    """Das Lernprotokoll als PDF (A4 hoch, mit Seitenzahlen). Braucht eine laufende QApplication."""
    from PySide6.QtCore import QBuffer, QIODevice, QMarginsF, QUrl
    from PySide6.QtGui import QFont, QImage, QPageLayout, QPageSize, QPdfWriter, QTextDocument

    doc = QTextDocument()
    schrift = QFont()
    schrift.setFamilies(["Segoe UI", "Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"])
    schrift.setPointSize(10)
    doc.setDefaultFont(schrift)

    def bild_rein(name: str, png: bytes | None) -> bool:
        img = QImage.fromData(png) if png else QImage()
        if img.isNull():
            return False
        doc.addResource(QTextDocument.ResourceType.ImageResource, QUrl(name), img)
        return True

    ansicht = bild_rein("nitcad:ansicht", bild)
    gezeigt = [Fassung(f.nr, f.zeit, f.quelle, f.code, f.bild if bild_rein(f"nitcad:v{f.nr}", f.bild) else None,
                       f.masse) for f in fassungen]
    doc.setHtml(protokoll_html(a, ansicht, gezeigt))
    puffer = QBuffer()
    puffer.open(QIODevice.OpenModeFlag.WriteOnly)
    w = QPdfWriter(puffer)
    w.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                QMarginsF(10, 10, 10, 10), QPageLayout.Unit.Millimeter))
    w.setTitle(f"Lernprotokoll {a.name}" + (f" – {a.aufgabe}" if a.aufgabe else ""))
    w.setCreator(f"NIT-CAD {VERSION}")
    doc.print_(w)
    del w
    puffer.close()
    return bytes(puffer.data())


def erstelle(ziel: Path, a: Abgabe, *, stl: Path | None = None, step: Path | None = None,
             bild: bytes | None = None, fassungen: list[Fassung] | None = None, protokoll: bool = False,
             zeichnung_pdf: bytes | None = None) -> list[str]:
    """Schreibt die ZIP-Datei. → Liste der Dateien im Paket. protokoll: lernprotokoll.pdf dazu (braucht Qt)."""
    fassungen = list(fassungen or [])
    ext = CODE_EXT.get(a.lang, ".txt")
    dateien = ["uebersicht.html", "info.txt", f"code{ext}"]
    if protokoll:
        dateien.append("lernprotokoll.pdf")
    if zeichnung_pdf:
        dateien.append("zeichnung.pdf")
    if stl and stl.exists():
        dateien.append("modell.stl")
    if step and step.exists():
        dateien.append("modell.step")
    if bild:
        dateien.append("ansicht.png")
    if fassungen:
        dateien.append(f"verlauf/ ({len(fassungen)} Fassungen)")
    ziel.parent.mkdir(parents=True, exist_ok=True)
    tmp = ziel.with_name(ziel.name + ".part")
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("uebersicht.html", uebersicht_html(a, bild, fassungen, dateien))
            z.writestr("info.txt", info_text(a, dateien))
            z.writestr(f"code{ext}", a.code)
            if protokoll:
                z.writestr("lernprotokoll.pdf", protokoll_pdf(a, bild, fassungen))
            if zeichnung_pdf:
                z.writestr("zeichnung.pdf", zeichnung_pdf)
            if "modell.stl" in dateien:
                z.write(stl, "modell.stl")
            if "modell.step" in dateien:
                z.write(step, "modell.step")
            if bild:
                z.writestr("ansicht.png", bild)
            for f in fassungen:
                z.writestr(f"verlauf/v{f.nr:04d}{ext}", f.code)
                if f.bild:
                    z.writestr(f"verlauf/v{f.nr:04d}.png", f.bild)
        tmp.replace(ziel)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return dateien
