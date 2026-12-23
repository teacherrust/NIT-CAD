"""Parameter-Erkennung (wie der OpenSCAD-Customizer) und Regler-Panel.

Erkannt werden Zuweisungen auf oberster Ebene, z. B.
    breite = 40;        // [10:1:200] Breite in mm      (OpenSCAD)
    hoehe  = 12.5       # [5:0.5:50]                    (PythonSCAD)
    typ = "rund";       // [rund, eckig]
    loch = true;
    groesse = [40, 20, 10];
Gruppen: /* [Abmessungen] */   ·   /* [Hidden] */ blendet die folgenden aus.

SolidCraft (JSON): Parameter-Befehle mit reiner Zahl (optional mit Einheit) werden zu Reglern,
der Bereich steht im Kommentar:
    {"command": "parameters.add", "params": {"name": "breite", "expression": "40 mm", "comment": "[10:1:200] Breite"}}
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout,
                               QLabel, QLineEdit, QScrollArea, QSlider, QVBoxLayout, QWidget)

import theme
from sprache import t

NUM = r"-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
VEC = rf"\[\s*{NUM}(?:\s*,\s*{NUM}){{0,3}}\s*\]"
SCAD_RE = re.compile(
    rf'^(?P<name>\$?[A-Za-z_]\w*)\s*=\s*(?P<val>{VEC}|{NUM}|true|false|"(?:[^"\\]|\\.)*")\s*;'
    rf'\s*(?://\s*(?P<comment>.*))?$')
PY_RE = re.compile(
    rf'^(?P<name>[A-Za-z_]\w*)\s*=\s*(?P<val>{VEC}|{NUM}|True|False|"[^"]*"|\'[^\']*\')\s*'
    rf'(?:#\s*(?P<comment>.*))?$')
FS_RE = re.compile(
    rf'^const\s+(?P<name>[A-Za-z_]\w*)\s*=\s*(?P<val>{VEC}|{NUM}|true|false|"(?:[^"\\]|\\.)*")\s*;'
    rf'\s*(?://\s*(?P<comment>.*))?$')
PYISH = ("python", "freecad")
SC_CMD = re.compile(r'"command"\s*:\s*"parameters\.(?:add|change)"')
SC_NAME = re.compile(r'"name"\s*:\s*"(?P<v>[A-Za-z_]\w*)"')
SC_EXPR = re.compile(rf'"expression"\s*:\s*(?:"\s*(?P<s>{NUM})\s*(?P<unit>[A-Za-z°µ]*)\s*"|(?P<n>{NUM}))(?=\s*[,}}])')
SC_COMMENT = re.compile(r'"comment"\s*:\s*"(?P<v>(?:[^"\\]|\\.)*)"')
GROUP_RE = re.compile(r"^\s*/\*\s*\[(?P<name>[^\]]+)\]\s*\*/\s*$|^\s*#\s*\[(?P<pyname>[^\]:]+)\]\s*$")


@dataclass
class Param:
    name: str
    kind: str                 # num, bool, str, vec, choice
    value: object
    line: int                 # 0-basiert
    start: int                # Position des Werts in der Zeile
    end: int
    group: str = ""
    desc: str = ""
    lo: float | None = None
    hi: float | None = None
    step: float | None = None
    choices: list = field(default_factory=list)   # [(wert, anzeige)]
    is_int: bool = False

    def signature(self):
        return (self.name, self.kind, self.line, self.lo, self.hi, self.step, tuple(self.choices))


def _num(s: str) -> float:
    return float(s)


def _parse_comment(p: Param, comment: str):
    comment = (comment or "").strip()
    m = re.match(r"^\[(.*?)\]\s*(.*)$", comment)
    if not m:
        if comment:
            p.desc = comment
        return
    inner, rest = m.group(1).strip(), m.group(2).strip()
    if rest:
        p.desc = rest
    rng = re.fullmatch(rf"\s*({NUM})\s*:\s*({NUM})\s*(?::\s*({NUM})\s*)?", inner)
    if rng and p.kind in ("num", "vec"):
        a, b, c = rng.group(1), rng.group(2), rng.group(3)
        if c is None:
            p.lo, p.hi = _num(a), _num(b)
        else:
            p.lo, p.step, p.hi = _num(a), _num(b), _num(c)
        return
    if p.kind in ("num", "str") and inner:
        items = [x.strip() for x in inner.split(",") if x.strip()]
        choices = []
        for it in items:
            if ":" in it:
                v, label = it.split(":", 1)
            else:
                v, label = it, it
            v = v.strip().strip('"\'')
            choices.append((v, label.strip()))
        if choices:
            p.choices = choices
            p.kind = "choice" if p.kind == "str" else "numchoice"


def _parse_solidcraft(code: str) -> list[Param]:
    """Parameter-Befehle eines SolidCraft-Skripts. Geändert wird nur die Zahl (die Einheit bleibt)."""
    params: list[Param] = []
    seen = set()
    starts = [m.start() for m in SC_CMD.finditer(code)]
    for k, pos in enumerate(starts):
        # Bereich dieses Befehls: vom Objektanfang bis zum nächsten "command"
        begin = code.rfind("{", 0, pos)
        nxt = code.find('"command"', pos + 9)
        end = len(code) if nxt < 0 else nxt
        chunk = code[begin if begin >= 0 else pos:end]
        off = begin if begin >= 0 else pos
        name, expr = SC_NAME.search(chunk), SC_EXPR.search(chunk)
        if not name or not expr or name.group("v") in seen:
            continue
        seen.add(name.group("v"))
        g = "s" if expr.group("s") is not None else "n"
        a = off + expr.start(g)
        raw = expr.group(g)
        line = code.count("\n", 0, a)
        col = a - (code.rfind("\n", 0, a) + 1)
        p = Param(name.group("v"), "num", _num(raw), line, col, col + len(raw))
        p.is_int = "." not in raw and "e" not in raw.lower()
        c = SC_COMMENT.search(chunk)
        _parse_comment(p, c.group("v") if c else "")
        unit = expr.group("unit") if g == "s" else ""
        if unit and p.desc and unit not in p.desc:
            p.desc += f" ({unit})"
        elif unit and not p.desc:
            p.desc = unit
        if p.kind == "numchoice":
            p.kind = "num"       # Auswahllisten gibt es bei SolidCraft-Parametern nicht
            p.choices = []
        params.append(p)
    return params


def parse_params(code: str, lang: str) -> list[Param]:
    if lang == "solidcraft":
        return _parse_solidcraft(code)
    params: list[Param] = []
    pyish = lang in PYISH
    rx = PY_RE if pyish else (FS_RE if lang in ("fs", "onshape") else SCAD_RE)
    depth = 0
    in_block_comment = False
    group, hidden = "", False
    prev_comment = ""
    for i, line in enumerate(code.splitlines()):
        stripped = line.strip()
        g = GROUP_RE.match(line)
        if g and depth == 0:
            group = (g.group("name") or g.group("pyname") or "").strip()
            hidden = group.lower() == "hidden"
            prev_comment = ""
            continue
        if not pyish:
            if in_block_comment:
                if "*/" in line:
                    in_block_comment = False
                continue
            if stripped.startswith("/*") and "*/" not in stripped:
                in_block_comment = True
                continue
        if depth == 0 and not (pyish and line[:1].isspace()):
            m = rx.match(line if pyish else stripped)
            if m and not hidden:
                raw = m.group("val")
                off = line.find(stripped) if not pyish else 0
                start, end = off + m.start("val"), off + m.end("val")
                p = _make_param(m.group("name"), raw, i, start, end, group)
                if p:
                    _parse_comment(p, m.group("comment"))
                    if not p.desc and prev_comment:
                        p.desc = prev_comment
                    params.append(p)
        # Klammertiefe (Zeichenketten und Kommentare grob ignorieren)
        code_part = re.sub(r'"(?:[^"\\]|\\.)*"', "", line)
        code_part = code_part.split("#")[0] if pyish else code_part.split("//")[0]
        if pyish:
            depth = 0
        else:
            depth = max(0, depth + code_part.count("{") - code_part.count("}"))
        cm = re.match(r"^\s*(?://|#)\s*(.+)$", line)
        prev_comment = cm.group(1).strip() if cm and not cm.group(1).strip().startswith("[") else ""
    return params


def _make_param(name, raw, line, start, end, group) -> Param | None:
    if raw in ("true", "false", "True", "False"):
        return Param(name, "bool", raw.lower() == "true", line, start, end, group)
    if raw[0] in "\"'":
        return Param(name, "str", raw[1:-1], line, start, end, group)
    if raw.startswith("["):
        vals = [_num(x) for x in re.findall(NUM, raw)]
        p = Param(name, "vec", vals, line, start, end, group)
        p.is_int = all("." not in x for x in re.findall(NUM, raw))
        return p
    p = Param(name, "num", _num(raw), line, start, end, group)
    p.is_int = "." not in raw and "e" not in raw.lower()
    return p


def fmt_num(v: float, decimals: int = 4) -> str:
    s = f"{v:.{decimals}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def fmt_value(p: Param, value, lang: str) -> str:
    if p.kind == "bool":
        return ("True" if value else "False") if lang in PYISH else ("true" if value else "false")
    if p.kind in ("str", "choice"):
        return '"' + str(value).replace('"', '\\"') + '"'
    if p.kind == "vec":
        return "[" + ", ".join(fmt_num(v) for v in value) + "]"
    if p.kind == "numchoice":
        return fmt_num(float(value))
    return fmt_num(float(value))


# ---------------------------------------------------------------- Panel

class ParamPanel(QScrollArea):
    """Zeigt Regler für die erkannten Parameter. Signal: changed(Param, neuer_text)."""
    changed = Signal(object, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.lang = "scad"
        self.params: list[Param] = []
        self._sig = None
        self._editors: dict[str, object] = {}
        self._updating = False
        self._show_empty()

    def _show_empty(self):
        example = (t('{"command": "parameters.add", "params": {"name": "breite",\n'
                     '   "expression": "40 mm", "comment": "[10:1:200] Breite"}}',
                     '{"command": "parameters.add", "params": {"name": "width",\n   "expression": "40 mm", '
                     '"comment": "[10:1:200] Width"}}') if self.lang == "solidcraft"
                   else t("breite = 40; // [10:1:200]", "width = 40; // [10:1:200]"))
        w = QLabel(t("Keine Parameter erkannt.\n\nTipp: Die KI soll Maße als Variablen an den Anfang "
                     f"schreiben, z. B.\n    {example}\n(Start-Anweisung im Menü „An Chat“).",
                     "No parameters found.\n\nTip: ask the AI to put the dimensions at the top as variables, "
                     f"e.g.\n    {example}\n(start prompt in the “To chat” menu)."))
        w.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        w.setWordWrap(True)
        w.setContentsMargins(12, 12, 12, 12)
        theme.style(w, "color:$muted2")
        self.setWidget(w)

    def update_from_code(self, code: str, lang: str):
        changed_lang = lang != self.lang
        self.lang = lang
        params = parse_params(code, lang)
        sig = tuple(p.signature() for p in params)
        self.params = params
        if sig == self._sig and not (changed_lang and not params):
            self._set_values(params)
            return
        self._sig = sig
        self._build(params)

    def _set_values(self, params):
        self._updating = True
        try:
            for p in params:
                ed = self._editors.get(p.name)
                if ed:
                    ed["set"](p.value)
        finally:
            self._updating = False

    def _build(self, params):
        self._editors.clear()
        if not params:
            self._show_empty()
            return
        host = QWidget()
        outer = QVBoxLayout(host)
        outer.setContentsMargins(10, 8, 10, 8)
        form = None
        current_group = None
        for p in params:
            if form is None or p.group != current_group:
                current_group = p.group
                if p.group:
                    h = QLabel(p.group)
                    theme.style(h, "font-weight:600; color:$label; margin-top:6px;")
                    outer.addWidget(h)
                form = QFormLayout()
                form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
                outer.addLayout(form)
            label = QLabel(p.name)
            if p.desc:
                label.setToolTip(p.desc)
                label.setText(f"{p.name}")
            editor = self._make_editor(p)
            row = QWidget()
            rl = QVBoxLayout(row)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(0)
            rl.addWidget(editor)
            if p.desc:
                d = QLabel(p.desc)
                theme.style(d, "color:$muted2; font-size:11px;")
                d.setWordWrap(True)
                rl.addWidget(d)
            form.addRow(label, row)
        outer.addStretch(1)
        self.setWidget(host)

    def _emit(self, p: Param, value):
        if self._updating:
            return
        p.value = value
        self.changed.emit(p, fmt_value(p, value, self.lang))

    def _spin(self, p: Param, value: float):
        sb = QDoubleSpinBox()
        step = p.step or (1.0 if p.is_int else _auto_step(value))
        decimals = 0 if (p.is_int and float(step).is_integer()) else max(1, _decimals(step))
        sb.setDecimals(min(decimals, 4))
        sb.setSingleStep(step)
        lo = p.lo if p.lo is not None else -1e6
        hi = p.hi if p.hi is not None else 1e6
        sb.setRange(min(lo, value), max(hi, value))
        sb.setValue(value)
        sb.setKeyboardTracking(False)
        sb.setMinimumWidth(80)
        return sb

    def _make_editor(self, p: Param):
        if p.kind == "bool":
            cb = QCheckBox()
            cb.setChecked(bool(p.value))
            cb.toggled.connect(lambda v, p=p: self._emit(p, v))
            self._editors[p.name] = {"set": lambda v, cb=cb: cb.setChecked(bool(v))}
            return cb
        if p.kind in ("choice", "numchoice"):
            combo = QComboBox()
            for v, label in p.choices:
                combo.addItem(label, v)
            self._select_choice(combo, p.value)
            combo.currentIndexChanged.connect(
                lambda i, p=p, c=combo: self._emit(p, c.itemData(i)))
            self._editors[p.name] = {"set": lambda v, c=combo: self._select_choice(c, v)}
            return combo
        if p.kind == "str":
            le = QLineEdit(str(p.value))
            le.editingFinished.connect(lambda p=p, le=le: self._emit(p, le.text()))
            self._editors[p.name] = {"set": lambda v, le=le: le.setText(str(v))}
            return le
        if p.kind == "vec":
            w = QWidget()
            hl = QHBoxLayout(w)
            hl.setContentsMargins(0, 0, 0, 0)
            spins = []
            for k, v in enumerate(p.value):
                sb = self._spin(p, v)
                sb.setMinimumWidth(60)
                spins.append(sb)
                hl.addWidget(sb)
            for sb in spins:
                sb.valueChanged.connect(lambda _v, p=p, spins=spins: self._emit(p, [s.value() for s in spins]))

            def setter(vals, spins=spins):
                for s, v in zip(spins, vals):
                    s.setValue(v)
            self._editors[p.name] = {"set": setter}
            return w
        # Zahl: Drehfeld, mit Schieberegler wenn ein Bereich angegeben ist
        sb = self._spin(p, float(p.value))
        if p.lo is None or p.hi is None or p.hi <= p.lo:
            sb.valueChanged.connect(lambda v, p=p: self._emit(p, v))
            self._editors[p.name] = {"set": lambda v, sb=sb: sb.setValue(float(v))}
            return sb
        w = QWidget()
        hl = QHBoxLayout(w)
        hl.setContentsMargins(0, 0, 0, 0)
        step = sb.singleStep()
        n = max(1, round((p.hi - p.lo) / step))
        sl = QSlider(Qt.Orientation.Horizontal)
        sl.setRange(0, n)
        sl.setValue(round((float(p.value) - p.lo) / step))
        hl.addWidget(sl, 1)
        hl.addWidget(sb)
        pending = QTimer(w)
        pending.setSingleShot(True)
        pending.setInterval(120)

        def from_slider(i, sb=sb, p=p, step=step):
            sb.blockSignals(True)
            sb.setValue(p.lo + i * step)
            sb.blockSignals(False)
            pending.start()
        pending.timeout.connect(lambda sb=sb, p=p: self._emit(p, sb.value()))
        sl.valueChanged.connect(from_slider)

        def from_spin(v, sl=sl, p=p, step=step):
            sl.blockSignals(True)
            sl.setValue(round((v - p.lo) / step))
            sl.blockSignals(False)
            self._emit(p, v)
        sb.valueChanged.connect(from_spin)

        def setter(v, sb=sb, sl=sl, p=p, step=step):
            sb.setValue(float(v))
            sl.blockSignals(True)
            sl.setValue(round((float(v) - p.lo) / step))
            sl.blockSignals(False)
        self._editors[p.name] = {"set": setter}
        return w

    @staticmethod
    def _select_choice(combo: QComboBox, value):
        for i in range(combo.count()):
            d = combo.itemData(i)
            try:
                same = float(d) == float(value)
            except (TypeError, ValueError):
                same = str(d) == str(value)
            if same:
                combo.blockSignals(True)
                combo.setCurrentIndex(i)
                combo.blockSignals(False)
                return


def _decimals(x: float) -> int:
    s = fmt_num(x, 6)
    return len(s.split(".")[1]) if "." in s else 0


def _auto_step(v: float) -> float:
    v = abs(v)
    if v == 0 or v >= 10:
        return 1.0
    if v >= 1:
        return 0.5
    return 0.1
