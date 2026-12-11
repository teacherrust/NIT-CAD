"""Fenster mit kopierbaren Dialogpartner-Vorlagen für Lehrkräfte."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QDialog, QFileDialog, QHBoxLayout, QLabel, QPlainTextEdit,
                               QPushButton, QScrollArea, QVBoxLayout, QWidget)

import lehrer_vorlagen as L
import theme


class VorlageDialog(QDialog):
    def __init__(self, vorlage: dict, copy_fn, save_dir: Path, parent=None, open_fn=None):
        super().__init__(parent)
        self.vorlage = vorlage
        self.copy_fn = copy_fn
        self.open_fn = open_fn          # öffnet eine Adresse im Standard-Browser
        self.save_dir = save_dir
        self.setWindowTitle(f"AIS.chat-Dialogpartner – {vorlage['titel']}")
        self.setWindowFlag(Qt.WindowType.Tool, True)     # bleibt über dem Hauptfenster
        self.resize(760, 860)

        outer = QVBoxLayout(self)
        title = QLabel(vorlage["titel"])
        title.setStyleSheet("font-size:16px; font-weight:600;")
        outer.addWidget(title)
        info = QLabel(L.ANLEITUNG)
        info.setWordWrap(True)
        theme.style(info, "background:$info_bg; border:1px solid $info_border; border-radius:6px; "
                          "padding:8px; color:$info_text;")
        outer.addWidget(info)
        if vorlage.get("link"):
            outer.addWidget(self._link_box(vorlage["link"]))

        host = QWidget()
        lay = QVBoxLayout(host)
        lay.setContentsMargins(0, 4, 8, 4)
        for label, text in vorlage["felder"]:
            lay.addWidget(self._field(label, text))
        lay.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(host)
        outer.addWidget(scroll, 1)

        bottom = QHBoxLayout()
        b_all = QPushButton("Alles kopieren")
        b_all.setToolTip("Alle Felder mit Überschriften in die Zwischenablage (zum Ablegen/Weitergeben)")
        b_all.clicked.connect(lambda: self._copy(L.as_text(vorlage), b_all))
        b_save = QPushButton("Als Textdatei speichern …")
        b_save.clicked.connect(self._save)
        b_close = QPushButton("Schließen")
        b_close.clicked.connect(self.close)
        bottom.addWidget(b_all)
        bottom.addWidget(b_save)
        bottom.addStretch(1)
        bottom.addWidget(b_close)
        outer.addLayout(bottom)

    def _link_box(self, url: str) -> QWidget:
        """Fertiger Dialogpartner in AIS.chat: öffnen oder Link kopieren."""
        box = QWidget()
        box.setObjectName("linkbox")
        theme.style(box, "#linkbox { background:$ok_bg; border:1px solid $ok_border; border-radius:6px; }")
        v = QVBoxLayout(box)
        v.setContentsMargins(8, 6, 8, 6)
        head = QHBoxLayout()
        lab = QLabel(f"<b>Fertiger Dialogpartner in AIS.chat:</b><br><span style='color:{theme.c("ok_text")}'>{url}</span>")
        lab.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lab.setWordWrap(True)
        head.addWidget(lab, 1)
        if self.open_fn:
            b_open = QPushButton("In AIS.chat öffnen")
            b_open.setToolTip("Öffnet den Dialogpartner im Standard-Browser")
            b_open.clicked.connect(lambda: self.open_fn(url))
            head.addWidget(b_open)
        b_copy = QPushButton("Link kopieren")
        b_copy.clicked.connect(lambda: self._copy(url, b_copy))
        head.addWidget(b_copy)
        v.addLayout(head)
        hint = QLabel(L.LINK_HINWEIS)
        hint.setWordWrap(True)
        theme.style(hint, "color:$ok_text; font-size:11px;")
        v.addWidget(hint)
        return box

    def _field(self, label: str, text: str) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 6, 0, 6)
        head = QHBoxLayout()
        lab = QLabel(f"<b>{label}</b>")
        lab.setWordWrap(True)
        limit = L.GRENZEN.get(label)
        count = QLabel(f"{len(text)} / {limit} Zeichen" if limit else f"{len(text)} Zeichen")
        over = bool(limit) and len(text) > limit
        theme.style(count, f"color:{'$red' if over else '$dim'}; font-size:11px;")
        btn = QPushButton("Kopieren")
        btn.setFixedWidth(110)
        btn.clicked.connect(lambda: self._copy(text, btn))
        head.addWidget(lab, 1)
        head.addWidget(count)
        head.addWidget(btn)
        v.addLayout(head)
        box = QPlainTextEdit(text)
        box.setReadOnly(True)
        lines = sum(max(1, -(-len(line) // 105)) for line in text.split("\n"))   # umbrochene Zeilen
        box.setFixedHeight(min(340, 16 + 19 * lines))
        theme.style(box, "background:$panel_bg;")
        v.addWidget(box)
        return w

    def _copy(self, text: str, btn: QPushButton):
        self.copy_fn(text)
        old = btn.text()
        btn.setText("✓ kopiert")
        btn.setEnabled(False)
        QTimer.singleShot(1200, lambda: (btn.setText(old), btn.setEnabled(True)))

    def _save(self):
        name = self.vorlage["titel"].split("–")[0].strip().replace(" ", "_")
        path, _ = QFileDialog.getSaveFileName(self, "Vorlage speichern",
                                              str(self.save_dir / f"AIS-Dialogpartner_{name}.txt"),
                                              "Textdatei (*.txt)")
        if path:
            Path(path).write_text(L.as_text(self.vorlage), encoding="utf-8")
