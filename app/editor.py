"""Code-Editor mit Zeilennummern, Syntaxfarben und Fehlermarkierung."""
from __future__ import annotations

import re

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import (QAction, QColor, QFont, QFontDatabase, QPainter, QSyntaxHighlighter,
                           QTextCharFormat, QTextCursor, QTextDocument, QTextFormat)
from PySide6.QtWidgets import QPlainTextDocumentLayout, QPlainTextEdit, QTextEdit, QWidget
from shiboken6 import isValid

import theme
from sprache import t


def _fmt(color: str, bold: bool = False, italic: bool = False) -> QTextCharFormat:
    f = QTextCharFormat()
    f.setForeground(QColor(color))
    if bold:
        f.setFontWeight(QFont.Weight.Bold)
    f.setFontItalic(italic)
    return f


SCAD_KEYWORDS = r"\b(module|function|if|else|for|let|each|include|use|true|false|undef|intersection_for|assert|echo)\b"
SCAD_BUILTINS = (r"\b(cube|sphere|cylinder|polyhedron|square|circle|polygon|text|import|surface|"
                 r"translate|rotate|scale|resize|mirror|multmatrix|color|offset|hull|minkowski|"
                 r"union|difference|intersection|linear_extrude|rotate_extrude|projection|render|children|"
                 r"sin|cos|tan|asin|acos|atan|atan2|abs|ceil|floor|round|sqrt|pow|len|concat|min|max|norm|cross|str)\b")
PY_KEYWORDS = (r"\b(def|class|return|if|elif|else|for|while|in|import|from|as|with|lambda|"
               r"and|or|not|is|None|True|False|pass|break|continue|try|except|finally|raise|yield|global)\b")
PY_BUILTINS = (r"\b(cube|sphere|cylinder|polyhedron|square|circle|polygon|text|show|export|"
               r"translate|rotate|scale|resize|mirror|color|offset|hull|minkowski|union|difference|"
               r"intersection|linear_extrude|rotate_extrude|up|down|left|right|front|back|rotx|roty|rotz|"
               r"range|len|print|abs|min|max|round)\b")


FS_KEYWORDS = (r"\b(FeatureScript|import|export|const|function|var|if|else|for|in|while|return|annotation|"
               r"precondition|is|map|Context|Id|true|false|undefined|try|catch|throw|new|enum|type|typecheck)\b")
FS_BUILTINS = (r"\b(defineFeature|fCuboid|fCylinder|fSphere|fCone|fEllipsoid|opBoolean|opExtrude|opRevolve|"
               r"opFillet|opChamfer|opTransform|opPattern|opDeleteBodies|opSweep|opLoft|newSketchOnPlane|skRectangle|"
               r"skCircle|skPolyline|skLineSegment|skArc|skSolve|qCreatedBy|qSketchRegion|qEverything|qUnion|"
               r"vector|plane|transform|rotationAround|line|millimeter|centimeter|meter|inch|degree|radian|"
               r"BooleanOperationType|EntityType|BoundingType|XY_PLANE|XZ_PLANE|YZ_PLANE)\b")


JSON_COMMAND = r'"command"\s*:\s*("[^"]*")'
JSON_KEY = r'"(\\.|[^"\\])*"(?=\s*:)'


class Highlighter(QSyntaxHighlighter):
    def __init__(self, doc):
        super().__init__(doc)
        self.lang = "scad"
        self.set_colors()

    def set_colors(self):
        """Farben aus dem aktuellen Farbschema (hell/dunkel)."""
        c = theme.c
        self.f_kw = _fmt(c("code_kw"), bold=True)
        self.f_bi = _fmt(c("code_bi"))
        self.f_num = _fmt(c("code_num"))
        self.f_str = _fmt(c("code_str"))
        self.f_com = _fmt(c("code_com"), italic=True)
        self.f_var = _fmt(c("code_var"))

    def set_lang(self, lang: str):
        if lang != self.lang:
            self.lang = lang
            self.rehighlight()

    def _highlight_json(self, text: str):
        """SolidCraft-Skripte: Texte grün, Namen blau, Befehlsnamen fett, Zahlen braun."""
        for m in re.finditer(r"-?\b\d+(\.\d+)?([eE][-+]?\d+)?\b", text):
            self.setFormat(m.start(), m.end() - m.start(), self.f_num)
        for m in re.finditer(r"\b(true|false|null)\b", text):
            self.setFormat(m.start(), m.end() - m.start(), self.f_kw)
        for m in re.finditer(r'"(\\.|[^"\\])*"', text):
            self.setFormat(m.start(), m.end() - m.start(), self.f_str)
        for m in re.finditer(JSON_KEY, text):
            self.setFormat(m.start(), m.end() - m.start(), self.f_bi)
        for m in re.finditer(JSON_COMMAND, text):
            self.setFormat(m.start(1), m.end(1) - m.start(1), self.f_kw)
        m = re.search(r"//.*$", text)       # Kommentare duldet NIT-CAD (es entfernt sie vor dem Rechnen)
        if m and not _inside_string(text, m.start()):
            self.setFormat(m.start(), len(text) - m.start(), self.f_com)

    def highlightBlock(self, text: str):
        if self.lang in ("json", "solidcraft"):
            self.setCurrentBlockState(0)
            self._highlight_json(text)
            return
        py = self.lang in ("python", "freecad")
        fs = self.lang in ("fs", "onshape")
        rules = [
            (PY_KEYWORDS if py else (FS_KEYWORDS if fs else SCAD_KEYWORDS), self.f_kw),
            (PY_BUILTINS if py else (FS_BUILTINS if fs else SCAD_BUILTINS), self.f_bi),
            (r"\b\d+(\.\d+)?([eE][-+]?\d+)?\b", self.f_num),
            (r"\$\w+", self.f_var),
            (r"\"(\\.|[^\"\\])*\"" + (r"|'(\\.|[^'\\])*'" if py else ""), self.f_str),
        ]
        for pattern, fmt in rules:
            for m in re.finditer(pattern, text):
                self.setFormat(m.start(), m.end() - m.start(), fmt)
        # Kommentare
        self.setCurrentBlockState(0)
        if py:
            m = re.search(r"#.*$", text)
            if m and not _inside_string(text, m.start()):
                self.setFormat(m.start(), len(text) - m.start(), self.f_com)
            return
        start = 0
        if self.previousBlockState() == 1:
            end = text.find("*/")
            if end < 0:
                self.setFormat(0, len(text), self.f_com)
                self.setCurrentBlockState(1)
                return
            self.setFormat(0, end + 2, self.f_com)
            start = end + 2
        i = start
        while i < len(text):
            sl = text.find("//", i)
            bl = text.find("/*", i)
            cands = [p for p in (sl, bl) if p >= 0 and not _inside_string(text, p)]
            if not cands:
                break
            p = min(cands)
            if p == sl:
                self.setFormat(p, len(text) - p, self.f_com)
                break
            end = text.find("*/", p + 2)
            if end < 0:
                self.setFormat(p, len(text) - p, self.f_com)
                self.setCurrentBlockState(1)
                break
            self.setFormat(p, end + 2 - p, self.f_com)
            i = end + 2


def _inside_string(text: str, pos: int) -> bool:
    return text[:pos].count('"') % 2 == 1


class _LineArea(QWidget):
    def __init__(self, editor: "CodeEditor"):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self):
        return QSize(self.editor.line_area_width(), 0)

    def paintEvent(self, event):
        self.editor.paint_line_area(event)


class CodeEditor(QPlainTextEdit):
    # „Erklär mir das“: Zeilen, erste und letzte Zeilennummer (ab 1), markierter Teil einer Zeile
    explain = Signal(str, int, int, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        families = set(QFontDatabase.families())
        for fam in ("Consolas", "Menlo", "DejaVu Sans Mono", "Liberation Mono"):   # Windows, macOS, Linux
            if fam in families:
                font.setFamily(fam)
                break
        font.setPointSize(11)
        self.setFont(font)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 4)
        self.highlighter = Highlighter(self.document())
        self._highlighters = {id(self.document()): self.highlighter}
        self.error_lines: set[int] = set()
        self.warning_lines: set[int] = set()
        self._area = _LineArea(self)
        self.blockCountChanged.connect(lambda _: self._update_margin())
        self.updateRequest.connect(self._update_area)
        self.cursorPositionChanged.connect(self._update_selections)
        self._update_margin()
        self.setPlaceholderText(t("Hier erscheint der Code aus dem KI-Chat …",
                                  "The code from the AI chat appears here …"))

    # -- eigenes Dokument je Reiter (behält Text und Rückgängig-Verlauf)
    def new_document(self, syntax: str) -> QTextDocument:
        doc = QTextDocument(self)
        doc.setDocumentLayout(QPlainTextDocumentLayout(doc))
        doc.setDefaultFont(self.font())
        hl = Highlighter(doc)
        hl.set_lang(syntax)
        self._highlighters[id(doc)] = hl
        return doc

    def use_document(self, doc: QTextDocument):
        if doc is self.document():
            return
        self.setDocument(doc)
        self.highlighter = self._highlighters[id(doc)]
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 4)
        self.error_lines, self.warning_lines = set(), set()
        self._update_margin()
        self._update_selections()
        self._area.update()

    def apply_theme(self):
        """Hell/Dunkel umgeschaltet: Syntaxfarben und Markierungen neu setzen."""
        for key, hl in list(self._highlighters.items()):
            if not isValid(hl):              # das Startdokument hat Qt beim Wechsel des Dokuments gelöscht
                del self._highlighters[key]
                continue
            hl.set_colors()
            hl.rehighlight()
        self._update_selections()
        self._area.update()

    # -- Zeilennummern
    def line_area_width(self) -> int:
        digits = max(3, len(str(self.blockCount())))
        return 14 + self.fontMetrics().horizontalAdvance("9") * digits

    def _update_margin(self):
        self.setViewportMargins(self.line_area_width(), 0, 0, 0)

    def _update_area(self, rect, dy):
        if dy:
            self._area.scroll(0, dy)
        else:
            self._area.update(0, rect.y(), self._area.width(), rect.height())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        cr = self.contentsRect()
        self._area.setGeometry(QRect(cr.left(), cr.top(), self.line_area_width(), cr.height()))

    def paint_line_area(self, event):
        p = QPainter(self._area)
        p.fillRect(event.rect(), theme.qc("gutter_bg"))
        block = self.firstVisibleBlock()
        num = block.blockNumber()
        top = round(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + round(self.blockBoundingRect(block).height())
        h = self.fontMetrics().height()
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                line = num + 1
                if line in self.error_lines:
                    p.fillRect(0, top, self._area.width(), h, theme.qc("gutter_err_bg"))
                    p.setPen(theme.qc("gutter_err_text"))
                elif line in self.warning_lines:
                    p.fillRect(0, top, self._area.width(), h, theme.qc("gutter_warn_bg"))
                    p.setPen(theme.qc("gutter_warn_text"))
                else:
                    p.setPen(theme.qc("gutter_text"))
                p.drawText(0, top, self._area.width() - 6, h, Qt.AlignmentFlag.AlignRight, str(line))
            block = block.next()
            top = bottom
            bottom = top + round(self.blockBoundingRect(block).height())
            num += 1

    # -- Markierungen
    def set_markers(self, errors: list, warnings: list):
        self.error_lines = {ln for ln, _ in errors if ln}
        self.warning_lines = {ln for ln, _ in warnings if ln} - self.error_lines
        self._update_selections()
        self._area.update()

    def _update_selections(self):
        sels = []
        cur = QTextEdit.ExtraSelection()
        cur.format.setBackground(theme.qc("cur_line"))
        cur.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
        cur.cursor = self.textCursor()
        cur.cursor.clearSelection()
        sels.append(cur)
        for lines, color in ((self.warning_lines, theme.c("line_warn")), (self.error_lines, theme.c("line_err"))):
            for ln in lines:
                block = self.document().findBlockByNumber(ln - 1)
                if not block.isValid():
                    continue
                s = QTextEdit.ExtraSelection()
                s.format.setBackground(QColor(color))
                s.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
                s.cursor = QTextCursor(block)
                sels.append(s)
        self.setExtraSelections(sels)

    def goto_line(self, line: int):
        block = self.document().findBlockByNumber(max(0, line - 1))
        if block.isValid():
            c = QTextCursor(block)
            self.setTextCursor(c)
            self.centerCursor()
            self.setFocus()

    def set_code(self, code: str):
        """Ersetzt den Text, ohne den Rückgängig-Verlauf zu verlieren."""
        c = QTextCursor(self.document())
        c.beginEditBlock()
        c.select(QTextCursor.SelectionType.Document)
        c.insertText(code)
        c.endEditBlock()
        self.moveCursor(QTextCursor.MoveOperation.Start)

    # -- „Erklär mir das“
    def lines_for(self, cursor: QTextCursor | None = None) -> tuple[str, int, int, str]:
        """Ganze Zeilen der Markierung (sonst die Zeile des Cursors). → (Text, erste, letzte, markierter Teil)"""
        c = cursor or self.textCursor()
        doc = self.document()
        if not c.hasSelection():
            b = c.block()
            return b.text(), b.blockNumber() + 1, b.blockNumber() + 1, ""
        start, end = c.selectionStart(), c.selectionEnd()
        first, last = doc.findBlock(start), doc.findBlock(end)
        if last.position() == end and last.blockNumber() > first.blockNumber():
            last = last.previous()          # Markierung endet am Anfang der nächsten Zeile
        lines, b = [], first
        while b.isValid() and b.blockNumber() <= last.blockNumber():
            lines.append(b.text())
            b = b.next()
        text = "\n".join(lines)
        part = c.selectedText().replace("\u2029", "\n").strip()
        focus = part if first == last and part and part != text.strip() else ""
        return text, first.blockNumber() + 1, last.blockNumber() + 1, focus

    def request_explain(self, cursor: QTextCursor | None = None):
        text, first, last, focus = self.lines_for(cursor)
        if text.strip():
            self.explain.emit(text, first, last, focus)

    def contextMenuEvent(self, e):
        menu = self.createStandardContextMenu(e.pos())
        c = self.textCursor()
        if not c.hasSelection():
            c = self.cursorForPosition(e.pos())    # Rechtsklick ohne Markierung: die angeklickte Zeile
        text, first, last, _focus = self.lines_for(c)
        if text.strip():
            where = t(f"Zeile {first}",
                      f"line {first}") if first == last else t(f"Zeilen {first}–{last}", f"lines {first}–{last}")
            act = QAction(t(f"💬 Erklär mir das ({where}) – an den KI-Chat",
                            f"💬 Explain this ({where}) – to the AI chat"), menu)
            act.triggered.connect(lambda: self.request_explain(c))
            top = menu.actions()[0] if menu.actions() else None
            menu.insertAction(top, act)
            menu.insertSeparator(top)
        menu.exec(e.globalPos())
        menu.deleteLater()

    # -- Eingabe: Tab = 4 Leerzeichen, Einrückung beibehalten
    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Tab and not e.modifiers():
            self.insertPlainText("    ")
            return
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not e.modifiers():
            line = self.textCursor().block().text()
            indent = re.match(r"\s*", line).group(0)
            if line.rstrip().endswith(("{", ":")):
                indent += "    "
            super().keyPressEvent(e)
            self.insertPlainText(indent)
            return
        super().keyPressEvent(e)
