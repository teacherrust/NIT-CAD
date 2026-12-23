"""Fenster „Abgabe-Paket erstellen“: Name, Klasse, Aufgabe und was ins Paket soll."""
from __future__ import annotations

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QMessageBox,
                               QPlainTextEdit, QVBoxLayout)

import theme
from sprache import t


class AbgabeDialog(QDialog):
    def __init__(self, parent, reiter: str, has_model: bool, has_step: bool, n_versions: int, hinweise: list[str]):
        super().__init__(parent)
        self.setWindowTitle(t("Abgabe-Paket erstellen", "Create submission package"))
        self.setMinimumWidth(520)
        s = QSettings()
        lay = QVBoxLayout(self)
        intro = QLabel(t(f"Packt deine Konstruktion aus dem Reiter <b>{reiter}</b> in eine ZIP-Datei, die du abgeben "
                         "kannst, zum Beispiel in Moodle. Darin steckt auch eine Übersichtsseite, die man im Browser "
                         "öffnet.",
                         f"Packs your design from the <b>{reiter}</b> tab into a ZIP file that you can hand in, "
                         "for example in Moodle. It also contains an overview page that opens in a browser."))
        intro.setWordWrap(True)
        lay.addWidget(intro)

        form = QFormLayout()
        self.name = QLineEdit(s.value("abgabe/name", "", type=str))
        self.name.setPlaceholderText(t("Vor- und Nachname", "First name and surname"))
        self.klasse = QLineEdit(s.value("abgabe/klasse", "", type=str))
        self.klasse.setPlaceholderText(t("z. B. 9b", "e.g. 9b"))
        self.aufgabe = QLineEdit(s.value("abgabe/aufgabe", "", type=str))
        self.aufgabe.setPlaceholderText(t("z. B. Handyhalter mit Kabelschlitz",
                                          "e.g. phone stand with a slot for the cable"))
        self.kommentar = QPlainTextEdit()
        self.kommentar.setPlaceholderText(t("Optional: Was hast du dir überlegt? Was hat nicht geklappt?",
                                            "Optional: What were your ideas? What did not work?"))
        self.kommentar.setFixedHeight(80)
        form.addRow("Name:", self.name)
        form.addRow(t("Klasse:", "Class:"), self.klasse)
        form.addRow(t("Aufgabe:", "Task:"), self.aufgabe)
        form.addRow(t("Kommentar:", "Comment:"), self.kommentar)
        lay.addLayout(form)

        self.stl = QCheckBox(t("3D-Modell als STL (für den 3D-Drucker)", "3D model as STL (for the 3D printer)"))
        self.step = QCheckBox(t("3D-Modell als STEP (für andere CAD-Programme)",
                                "3D model as STEP (for other CAD programs)"))
        self.bild = QCheckBox(t("Bild der 3D-Ansicht", "Picture of the 3D view"))
        self.verlauf = QCheckBox(t(f"Verlauf: alle {n_versions} Fassungen dieses Reiters mit Vorschaubildern",
                                   (f"History: all {n_versions} versions" if n_versions > 1 else "History: the 1 version")
                                   + " of this tab with preview pictures")
                                 if n_versions else t("Verlauf (noch keine Fassungen)", "History (no versions yet)"))
        for cb, ok in ((self.stl, has_model), (self.step, has_step), (self.bild, has_model),
                       (self.verlauf, n_versions > 0)):
            cb.setEnabled(ok)
            cb.setChecked(ok)
            lay.addWidget(cb)
        self.verlauf.setToolTip(t("Zeigt der Lehrkraft, wie die Konstruktion Schritt für Schritt entstanden ist.",
                                  "Shows the teacher how the design came about step by step."))
        if not has_step:
            self.step.setToolTip(t("STEP gibt es nur in den Reitern FreeCAD und SolidCraft.",
                                   "STEP is only available in the FreeCAD and SolidCraft tabs."))
        self.protokoll = QCheckBox(t("Lernprotokoll als PDF (zum Ausdrucken: Angaben, Gedanken, Bild, Verlauf, Code)",
                                     "Learning log as PDF (for printing: details, thoughts, picture, history, code)"))
        self.protokoll.setChecked(s.value("abgabe/protokoll", True, type=bool))
        self.protokoll.setToolTip(t("Eine Druckfassung der Übersicht. Der Verlauf erscheint darin, wenn er oben "
                                    "gewählt ist.",
                                    "A print version of the overview. It includes the history if you have ticked "
                                    "it above."))
        self.zeichnung = QCheckBox(t("Technische Zeichnung als PDF (drei Ansichten mit Maßen)",
                                     "Technical drawing as PDF (three views with dimensions)"))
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
        bb.addButton(t("Speichern …", "Save …"), QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton(t("Abbrechen", "Cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def accept(self):
        if not self.name.text().strip():
            QMessageBox.information(self, t("Abgabe-Paket", "Submission package"),
                                    t("Bitte deinen Namen eintragen.", "Please enter your name."))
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
