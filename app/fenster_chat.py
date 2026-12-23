"""Alles, was an den KI-Chat geht: das Menü „💬 An Chat“, Fehler, Code, Bild und „Erklär mir das“ in das
Eingabefeld des Chats, Downloads aus dem Chat, Vorlagen und Dialogpartner für Lehrkräfte."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import QMessageBox

import lehrer_vorlagen
import prompts
import solidcraft
from lehrer_dialog import VorlageDialog
from fenster_basis import APP
from modes import MODES
from sprache import t


class ChatMixin:
    """Teil von MainWindow (main.py); nutzt dessen Attribute."""

    def _fill_chat_menu(self):
        m = self.chat_menu
        m.clear()
        m.addAction(t("Fehlermeldung senden", "Send error message"), self.send_error)
        m.addAction(t("Aktuellen Code senden (nach Parameter-Änderung)",
                      "Send current code (after changing parameters)"), self.send_code)
        m.addAction(t("Bild der 3D-Ansicht senden", "Send picture of the 3D view"), self.send_image)
        m.addAction(t("Erklär mir das: markierte Zeilen erklären lassen",
                      "Explain this: have the selected lines explained"), lambda: self.editor.request_explain())
        m.addSeparator()
        m.addAction(t(f"Start-Anweisung für {self.mode.title}",
                      f"Start prompt for {self.mode.title}"), lambda: self.send_text(prompts.START[self.mode_key]))
        other = m.addMenu(t("Start-Anweisung für …", "Start prompt for …"))
        for md in MODES:
            other.addAction(md.title, lambda k=md.key: self.send_text(prompts.START[k]))

    def open_template(self, index: int):
        dlg = VorlageDialog(lehrer_vorlagen.VORLAGEN[index], self._to_clipboard, self.work_dir, self,
                            open_fn=self.open_dialogpartner)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        dlg.show()   # nicht-modal: daneben im Chat das Formular ausfüllen

    def open_dialogpartner(self, url: str):
        """Fertigen AIS.chat-Dialogpartner im Standard-Browser öffnen."""
        QDesktopServices.openUrl(QUrl(url))
        self._status(t("Im Browser geöffnet. Erscheint nur die Anmeldung für Schülerinnen und Schüler: dort zuerst als "
                       "Lehrkraft bei AIS.chat anmelden und den Link dann noch einmal öffnen.",
                       "Opened in the browser. If only the login for pupils appears: log in to AIS.chat as a "
                       "teacher there first, then open the link again."), 12000)

    def _to_clipboard(self, text: str):
        self._ignore_clip = text
        QGuiApplication.clipboard().setText(text)

    def _paste_into_chat(self):
        def done(ok):
            self._status(t("In das Chat-Eingabefeld eingefügt – prüfen und absenden.",
                           "Inserted into the chat input box – check it and send it.") if ok else
                         t("In die Zwischenablage kopiert – im Chat mit Strg+V einfügen.",
                           "Copied to the clipboard – paste it into the chat with Ctrl+V."), 6000)
        self.chat.paste_into_input(done)

    def send_text(self, text: str):
        self._to_clipboard(text)
        self._paste_into_chat()

    def send_error(self):
        res = self.st.last_result
        if not res or res.ok:
            self._status(t("Es gibt gerade keinen Fehler.", "There is no error at the moment."), 3000)
            return
        self.send_text(prompts.error_report(res, res.lang))

    def send_code(self):
        code = self.editor.toPlainText()
        if code.strip():
            self.send_text(prompts.code_report(code, self.mode_key, self.st.stats.get("size")))

    def send_explain(self, snippet: str, first: int, last: int, focus: str = ""):
        """„Erklär mir das“: markierte Zeilen mit der Bitte um eine einfache Erklärung in den Chat."""
        self.set_side("chat")
        self.send_text(prompts.explain_report(snippet, self.mode_key, first, last, focus))

    # ------------------------------------------------------------------ OpenSCAD
    def offer_openscad(self, code: str):
        """OpenSCAD-Code (.scad) hat keinen Reiter mehr: anbieten, dass die KI ihn nach PythonSCAD übersetzt."""
        box = QMessageBox(self)
        box.setWindowTitle(APP)
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(t("<b>Das ist OpenSCAD-Code.</b><br><br>NIT-CAD arbeitet mit PythonSCAD, das dieselben Körper mit "
                      "Python baut. Die KI im Chat kann den Code übersetzen: NIT-CAD schreibt die Bitte mit dem Code in "
                      "das Eingabefeld, du schickst sie ab und übernimmst die Antwort.",
                      "<b>This is OpenSCAD code.</b><br><br>NIT-CAD works with PythonSCAD, which builds the same bodies "
                      "with Python. The AI in the chat can translate the code: NIT-CAD writes the request with the code "
                      "into the input box, you send it and take over the answer."))
        ja = box.addButton(t("💬 Von der KI übersetzen lassen", "💬 Have the AI translate it"),
                           QMessageBox.ButtonRole.AcceptRole)
        box.addButton(t("Abbrechen", "Cancel"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is ja:
            self.set_side("chat")
            self.send_text(prompts.translate_openscad(code))

    def _keep_openscad(self, code: str, datei: str):
        """Aus einer Sitzung vor 1.5.0: Der Code im Reiter OpenSCAD geht nicht verloren, sondern liegt als Datei da."""
        try:
            if datei and Path(datei).is_file() and Path(datei).read_text(encoding="utf-8-sig").strip() == code.strip():
                return
            for nr in range(1, 100):
                ziel = self.work_dir / (f"openscad_{nr}.scad" if nr > 1 else "openscad.scad")
                if not ziel.exists():
                    ziel.write_text(code, encoding="utf-8")
                    QTimer.singleShot(2500, lambda: self._status(
                        t(f"Der Reiter OpenSCAD ist entfallen. Dein Code liegt hier: {ziel}",
                          f"The OpenSCAD tab has been removed. Your code is here: {ziel}"), 20000))
                    return
                if ziel.read_text(encoding="utf-8").strip() == code.strip():
                    return
        except (OSError, UnicodeDecodeError):
            pass

    def send_image(self):
        def got(img):
            if img.isNull():
                self._status(t("Kein Bild verfügbar.", "No picture available."), 3000)
                return
            self._ignore_clip = ""
            QGuiApplication.clipboard().setImage(img)
            self._paste_into_chat()
        self.viewer.snapshot(got)

    def _on_download(self, path: str):
        p = Path(path)
        if p.suffix.lower() in (".scad", ".py", ".fs", ".fcmacro"):
            self.open_file(p)
        elif p.suffix.lower() == ".json" and solidcraft.looks_like_script(p.read_text(encoding="utf-8-sig",
                                                                                     errors="replace")):
            self.open_file(p)
        else:
            self._status(t(f"Heruntergeladen: {p}", f"Downloaded: {p}"), 6000)
