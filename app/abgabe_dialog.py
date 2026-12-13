"""Fenster „Abgabe-Paket erstellen“: Name, Klasse, Aufgabe und was ins Paket soll."""
from __future__ import annotations

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QMessageBox,
                               QPlainTextEdit, QVBoxLayout)

import theme


class AbgabeDialog(QDialog):
    def __init__(self, parent, reiter: str, has_model: bool, has_step: bool, n_versions: int, hinweise: list[str]):
        super().__init__(parent)
        self.setWindowTitle("Abgabe-Paket erstellen")
        self.setMinimumWidth(520)
        s = QSettings()
        lay = QVBoxLayout(self)
        intro = QLabel(f"Packt deine Konstruktion aus dem Reiter <b>{reiter}</b> in eine ZIP-Datei, die du abgeben "
                       "kannst, zum Beispiel in Moodle. Darin steckt auch eine Übersichtsseite, die man im Browser "
                       "öffnet.")
        intro.setWordWrap(True)
        lay.addWidget(intro)

        form = QFormLayout()
        self.name = QLineEdit(s.value("abgabe/name", "", type=str))
        self.name.setPlaceholderText("Vor- und Nachname")
        self.klasse = QLineEdit(s.value("abgabe/klasse", "", type=str))
        self.klasse.setPlaceholderText("z. B. 9b")
        self.aufgabe = QLineEdit(s.value("abgabe/aufgabe", "", type=str))
        self.aufgabe.setPlaceholderText("z. B. Handyhalter mit Kabelschlitz")
        self.kommentar = QPlainTextEdit()
        self.kommentar.setPlaceholderText("Optional: Was hast du dir überlegt? Was hat nicht geklappt?")
        self.kommentar.setFixedHeight(80)
        form.addRow("Name:", self.name)
        form.addRow("Klasse:", self.klasse)
        form.addRow("Aufgabe:", self.aufgabe)
        form.addRow("Kommentar:", self.kommentar)
        lay.addLayout(form)

        self.stl = QCheckBox("3D-Modell als STL (für den 3D-Drucker)")
        self.step = QCheckBox("3D-Modell als STEP (für andere CAD-Programme)")
        self.bild = QCheckBox("Bild der 3D-Ansicht")
        self.verlauf = QCheckBox(f"Verlauf: alle {n_versions} Fassungen dieses Reiters mit Vorschaubildern"
                                 if n_versions else "Verlauf (noch keine Fassungen)")
        for cb, ok in ((self.stl, has_model), (self.step, has_step), (self.bild, has_model),
                       (self.verlauf, n_versions > 0)):
            cb.setEnabled(ok)
            cb.setChecked(ok)
            lay.addWidget(cb)
        self.verlauf.setToolTip("Zeigt der Lehrkraft, wie die Konstruktion Schritt für Schritt entstanden ist.")
        if not has_step:
            self.step.setToolTip("STEP gibt es nur in den Reitern FreeCAD und SolidCraft.")
        self.protokoll = QCheckBox("Lernprotokoll als PDF (zum Ausdrucken: Angaben, Gedanken, Bild, Verlauf, Code)")
        self.protokoll.setChecked(s.value("abgabe/protokoll", True, type=bool))
        self.protokoll.setToolTip("Eine Druckfassung der Übersicht. Der Verlauf erscheint darin, wenn er oben "
                                  "gewählt ist.")
        self.zeichnung = QCheckBox("Technische Zeichnung als PDF (drei Ansichten mit Maßen)")
        self.zeichnung.setEnabled(has_model)
        self.zeichnung.setChecked(has_model and s.value("abgabe/zeichnung", False, type=bool))
        for cb in (self.protokoll, self.zeichnung):
            lay.addWidget(cb)

        for h in hinweise:
            lab = QLabel("⚠ " + h)
            lab.setWordWrap(True)
            theme.style(lab, "color:$warn_text; background:$warn_bg; border:1px solid $warn_line;"
                             " border-radius:4px; padding:4px 6px;")
            lay.addWidget(lab)

        bb = QDialogButtonBox()
        bb.addButton("Speichern …", QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton("Abbrechen", QDialogButtonBox.ButtonRole.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def accept(self):
        if not self.name.text().strip():
            QMessageBox.information(self, "Abgabe-Paket", "Bitte deinen Namen eintragen.")
            self.name.setFocus()
            return
        s = QSettings()
        s.setValue("abgabe/name", self.name.text().strip())
        s.setValue("abgabe/klasse", self.klasse.text().strip())
        s.setValue("abgabe/aufgabe", self.aufgabe.text().strip())
        s.setValue("abgabe/protokoll", self.protokoll.isChecked())
        if self.zeichnung.isEnabled():
            s.setValue("abgabe/zeichnung", self.zeichnung.isChecked())
        super().accept()

    def values(self) -> dict:
        return {"name": self.name.text().strip(), "klasse": self.klasse.text().strip(),
                "aufgabe": self.aufgabe.text().strip(), "kommentar": self.kommentar.toPlainText().strip(),
                "stl": self.stl.isChecked(), "step": self.step.isChecked(), "bild": self.bild.isChecked(),
                "verlauf": self.verlauf.isChecked(), "protokoll": self.protokoll.isChecked(),
                "zeichnung": self.zeichnung.isChecked()}
