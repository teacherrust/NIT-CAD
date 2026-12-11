"""Abgabe-Paket: alles, was eine Lehrkraft zum Bewerten braucht, in einer ZIP-Datei (z. B. für Moodle).

Inhalt der ZIP-Datei:
  uebersicht.html   eine Seite zum Anschauen im Browser: Name, Aufgabe, Bild, Maße, Code und der Verlauf
                    mit Vorschaubildern (die Bilder stecken in der Seite selbst, sie braucht keine weiteren Dateien)
  info.txt          die Angaben als Text
  code.<endung>     der aktuelle Code des Reiters
  modell.stl, modell.step, ansicht.png   wenn vorhanden und gewählt
  verlauf/          alle Fassungen dieses Reiters mit Vorschaubildern (wenn gewählt)
"""
from __future__ import annotations

import base64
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


def erstelle(ziel: Path, a: Abgabe, *, stl: Path | None = None, step: Path | None = None,
             bild: bytes | None = None, fassungen: list[Fassung] | None = None) -> list[str]:
    """Schreibt die ZIP-Datei. → Liste der Dateien im Paket."""
    fassungen = list(fassungen or [])
    ext = CODE_EXT.get(a.lang, ".txt")
    dateien = ["uebersicht.html", "info.txt", f"code{ext}"]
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
