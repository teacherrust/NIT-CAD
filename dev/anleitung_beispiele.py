"""Setzt den Code aus app/beispiele in die Anleitungsseiten ein (zwischen <!--BEISPIEL:datei--> und <!--/BEISPIEL-->).

- app/anleitung/*.html (Anleitung in NIT-CAD): als <pre><code>
- docs/anleitung/*.md (Anleitung auf GitHub): als Codeblock mit Sprache
- die englischen Seiten in den Unterordnern en/ bekommen die Beispiele aus app/beispiele/en

Nach jeder Änderung an einem Beispiel einmal ausführen:   python dev/anleitung_beispiele.py
"""
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
MARK = re.compile(r"(<!--BEISPIEL:([\w.\-]+)-->)(.*?)(<!--/BEISPIEL-->)", re.S)
SPRACHE = {".py": "python", ".scad": "openscad", ".json": "json"}


def fill(page: Path) -> int:
    text = page.read_text(encoding="utf-8")
    markdown = page.suffix == ".md"
    beispiele = APP / "beispiele" / ("en" if page.parent.name == "en" else "")
    count = 0

    def repl(m):
        nonlocal count
        datei = beispiele / m.group(2)
        code = datei.read_text(encoding="utf-8").rstrip("\n")
        count += 1
        if markdown:
            zaun = "```"
            while zaun in code:
                zaun += "`"
            block = f"{zaun}{SPRACHE.get(datei.suffix, '')}\n{code}\n{zaun}"
        else:
            block = f"<pre><code>{html.escape(code, quote=False)}</code></pre>"
        return f"{m.group(1)}\n{block}\n{m.group(4)}"

    new = MARK.sub(repl, text)
    if new != text:
        page.write_text(new, encoding="utf-8", newline="\n")
    return count


if __name__ == "__main__":
    html_seiten, md_seiten = APP / "anleitung", ROOT / "docs" / "anleitung"
    seiten = [p for ordner, muster in ((html_seiten, "*.html"), (html_seiten / "en", "*.html"),
                                       (md_seiten, "*.md"), (md_seiten / "en", "*.md"))
              for p in sorted(ordner.glob(muster))]
    for p in seiten:
        n = fill(p)
        if n:
            print(f"{p.relative_to(ROOT).as_posix()}: {n} Beispiel(e) eingesetzt")
