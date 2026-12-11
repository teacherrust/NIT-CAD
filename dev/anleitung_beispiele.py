"""Setzt den Code aus app/beispiele in die Anleitungsseiten ein (zwischen <!--BEISPIEL:datei--> und <!--/BEISPIEL-->).

Nach jeder Änderung an einem Beispiel einmal ausführen:   python dev/anleitung_beispiele.py
"""
import html
import re
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
MARK = re.compile(r"(<!--BEISPIEL:([\w.\-]+)-->)(.*?)(<!--/BEISPIEL-->)", re.S)


def fill(page: Path) -> int:
    text = page.read_text(encoding="utf-8")
    count = 0

    def repl(m):
        nonlocal count
        code = (APP / "beispiele" / m.group(2)).read_text(encoding="utf-8").rstrip("\n")
        count += 1
        return f"{m.group(1)}\n<pre><code>{html.escape(code, quote=False)}</code></pre>\n{m.group(4)}"

    new = MARK.sub(repl, text)
    if new != text:
        page.write_text(new, encoding="utf-8", newline="\n")
    return count


if __name__ == "__main__":
    for p in sorted((APP / "anleitung").glob("*.html")):
        n = fill(p)
        if n:
            print(f"{p.name}: {n} Beispiel(e) eingesetzt")
