"""Rechter Bereich: Browser mit dem KI-Chat.

- eigenes, dauerhaftes Browser-Profil (Anmeldung bleibt erhalten)
- an jeden Codeblock im Chat wird ein Knopf „▶ In CAD übernehmen“ angehängt
- Texte (Fehlermeldungen, Bilder) können direkt in das Chat-Eingabefeld eingefügt werden
"""
from __future__ import annotations

import json
import re
import secrets
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtWebEngineCore import (QWebEngineDownloadRequest, QWebEnginePage, QWebEngineProfile,
                                     QWebEngineScript, QWebEngineSettings)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QMessageBox, QToolButton,
                               QVBoxLayout, QWidget)

import theme

BUTTON_JS = r"""
(() => {
  if (window.__nitcad) return;
  window.__nitcad = true;
  const TOKEN = "__TOKEN__";
  const LABEL = "▶ In CAD übernehmen";
  const style = document.createElement('style');
  style.textContent = `
    .cadwb-btn { position:absolute; top:6px; right:6px; z-index:2147483000; cursor:pointer;
      font:600 12px/1.2 "Segoe UI",system-ui,sans-serif; padding:5px 10px; border-radius:6px;
      border:1px solid #047857; background:#059669; color:#fff; opacity:.92; user-select:none; }
    .cadwb-btn:hover { opacity:1; background:#047857; }
    .cadwb-btn.done { background:#1d4ed8; border-color:#1e40af; }`;
  (document.head || document.documentElement).appendChild(style);

  const CAD = /\b(cube|cylinder|sphere|polyhedron|linear_extrude|rotate_extrude|difference|union|intersection|translate|square|circle|polygon|hull|minkowski)\s*\(|from\s+(open|python)scad\s+import|^\s*module\s+\w+\s*\(|^\s*import\s+(FreeCAD|Part)\b|\bPart\.(make\w+|show)\s*\(|^\s*FeatureScript\s+\d+\s*;|\bdefineFeature\s*\(|"command"\s*:\s*"(parameters|sketch|solid)\./m;

  function codeOf(pre) {
    const code = pre.querySelector('code');
    if (code) return code.innerText;
    const clone = pre.cloneNode(true);
    clone.querySelectorAll('.cadwb-btn').forEach(b => b.remove());
    return clone.innerText;
  }

  function enhance(pre) {
    if (pre.querySelector(':scope > .cadwb-btn')) return;
    if (!CAD.test(codeOf(pre))) return;
    if (getComputedStyle(pre).position === 'static') pre.style.position = 'relative';
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'cadwb-btn';
    b.textContent = LABEL;
    b.title = 'Code in NIT-CAD (links) übernehmen und berechnen';
    b.addEventListener('click', ev => {
      ev.preventDefault();
      ev.stopPropagation();
      console.log(TOKEN + JSON.stringify(codeOf(pre)));
      b.textContent = '✓ übernommen';
      b.classList.add('done');
      setTimeout(() => { b.textContent = LABEL; b.classList.remove('done'); }, 1800);
    });
    pre.appendChild(b);
  }

  let timer = null;
  const scan = () => { timer = null; document.querySelectorAll('pre').forEach(enhance); };
  const schedule = () => { if (!timer) timer = setTimeout(scan, 400); };
  new MutationObserver(schedule).observe(document.documentElement, { childList: true, subtree: true, characterData: true });
  schedule();
})();
"""

FOCUS_INPUT_JS = r"""
(() => {
  const vis = e => { const r = e.getBoundingClientRect();
    const s = getComputedStyle(e);
    return r.width > 60 && r.height > 14 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const els = [...document.querySelectorAll('textarea, [contenteditable="true"], [contenteditable=""], [role="textbox"]')]
    .filter(e => vis(e) && !e.disabled && !e.readOnly && !e.closest('.cadwb-btn'));
  if (!els.length) return false;
  els.sort((a, b) => b.getBoundingClientRect().bottom - a.getBoundingClientRect().bottom);
  const el = els[0];
  el.focus();
  try {
    if (el.setSelectionRange) { const n = el.value.length; el.setSelectionRange(n, n); }
    else { const r = document.createRange(); r.selectNodeContents(el); r.collapse(false);
           const s = getSelection(); s.removeAllRanges(); s.addRange(r); }
  } catch (e) {}
  return true;
})();
"""

NO_URL_HTML = """<!DOCTYPE html><html><body style="font-family:Segoe UI,sans-serif;color:$label;background:$web_bg;
padding:40px;line-height:1.6"><h2>KI-Chat</h2>
<p>Es ist noch keine Adresse für den KI-Chat eingetragen.</p>
<p>Links unten auf <b>⚙ Optionen</b> klicken und die Adresse (URL) des Chats eintragen – die Knöpfe
<b>AIS.chat</b> und <b>fobizz</b> tun das mit einem Klick –, oder in der Datei <code>config.json</code> den
Eintrag <code>"chat_url"</code> setzen.</p>
</body></html>"""


class ChatPage(QWebEnginePage):
    code_received = Signal(str)

    def __init__(self, profile, token: str, parent=None):
        super().__init__(profile, parent)
        self._token = token
        s = self.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanPaste, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        if hasattr(self, "permissionRequested"):
            self.permissionRequested.connect(self._on_permission)
        theme.apply_to_page(self, force_dark_web=True)       # Dunkelmodus: Chromium dunkelt die Seite ab
        theme.T.changed.connect(self._on_theme)

    def _on_theme(self, _dark: bool):
        theme.apply_to_page(self, force_dark_web=True)

    def javaScriptConsoleMessage(self, level, text, line, source):
        if text.startswith(self._token):
            try:
                code = json.loads(text[len(self._token):])
            except ValueError:
                return
            if isinstance(code, str) and code.strip():
                self.code_received.emit(code)

    def _on_permission(self, permission):
        from PySide6.QtWebEngineCore import QWebEnginePermission as P
        t = permission.permissionType()
        if t == P.PermissionType.ClipboardReadWrite:
            permission.grant()
        elif t in (P.PermissionType.MediaAudioCapture,):
            ans = QMessageBox.question(None, "Mikrofon",
                                       f"Darf {permission.origin().host()} das Mikrofon verwenden?")
            permission.grant() if ans == QMessageBox.StandardButton.Yes else permission.deny()
        else:
            permission.deny()


class PopupWindow(QDialog):
    """Für Anmeldefenster (z. B. Schul-Login), die als Popup geöffnet werden."""

    def __init__(self, profile, token, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Anmeldung")
        self.resize(560, 720)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.view = ChatView(profile, token, self)
        lay.addWidget(self.view)
        self.view.page().windowCloseRequested.connect(self.close)
        self.view.titleChanged.connect(self.setWindowTitle)


class ChatView(QWebEngineView):
    def __init__(self, profile, token, parent=None):
        super().__init__(parent)
        self._profile = profile
        self._token = token
        self.setPage(ChatPage(profile, token, self))

    def createWindow(self, wintype):
        popup = PopupWindow(self._profile, self._token, self.window())
        popup.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        popup.show()
        return popup.view


class ChatPanel(QWidget):
    code_received = Signal(str)
    file_downloaded = Signal(str)

    def __init__(self, data_dir: Path, download_dir: Path, parent=None):
        super().__init__(parent)
        self.home_url = ""
        self.download_dir = download_dir
        token = "@@cadwb-" + secrets.token_hex(12) + ":"
        self.token = token

        profile = QWebEngineProfile("cadwerkbank", self)
        profile.setPersistentStoragePath(str(data_dir / "browser"))
        profile.setCachePath(str(data_dir / "browser-cache"))
        profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
        # manche Anmeldeseiten lehnen „QtWebEngine“ im User-Agent ab
        profile.setHttpUserAgent(re.sub(r"\s*QtWebEngine/\S+", "", profile.httpUserAgent()))
        script = QWebEngineScript()
        script.setName("cadwerkbank-buttons")
        script.setSourceCode(BUTTON_JS.replace("__TOKEN__", token))
        script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        script.setWorldId(QWebEngineScript.ScriptWorldId.ApplicationWorld)
        script.setRunsOnSubFrames(True)
        profile.scripts().insert(script)
        profile.downloadRequested.connect(self._on_download)
        self.profile = profile

        self.view = ChatView(profile, token, self)
        self.view.page().code_received.connect(self.code_received)

        bar = QHBoxLayout()
        bar.setContentsMargins(4, 4, 4, 2)
        bar.setSpacing(2)

        def tb(text, tip, slot):
            b = QToolButton()
            b.setText(text)
            b.setToolTip(tip)
            b.setAutoRaise(True)
            b.clicked.connect(slot)
            bar.addWidget(b)
            return b
        tb("◀", "Zurück", self.view.back)
        tb("▶", "Vorwärts", self.view.forward)
        tb("⟳", "Neu laden", self.view.reload)
        tb("⌂", "Startseite des Chats", self.go_home)
        self.title = QLabel("KI-Chat")
        theme.style(self.title, "color:$muted; padding-left:6px;")
        bar.addWidget(self.title, 1)
        self.view.titleChanged.connect(lambda t: self.title.setText(t[:80]))

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addLayout(bar)
        lay.addWidget(self.view, 1)

    def set_home(self, url: str):
        self.home_url = url.strip()
        self.go_home()

    def go_home(self):
        if self.home_url:
            url = self.home_url if "://" in self.home_url else "https://" + self.home_url
            self.view.load(QUrl(url))
        else:
            self.view.setHtml(NO_URL_HTML.replace("$web_bg", theme.WEB_BG_DARK if theme.is_dark() else "#ffffff")
                              .replace("$label", theme.c("label")))

    def paste_into_input(self, callback=None):
        """Setzt den Cursor ins Chat-Eingabefeld und fügt die Zwischenablage ein."""
        page = self.view.page()

        def done(found):
            if found:
                self.view.setFocus()
                page.triggerAction(QWebEnginePage.WebAction.Paste)
            if callback:
                callback(bool(found))
        page.runJavaScript(FOCUS_INPUT_JS, int(QWebEngineScript.ScriptWorldId.ApplicationWorld.value), done)

    def _on_download(self, req: QWebEngineDownloadRequest):
        self.download_dir.mkdir(parents=True, exist_ok=True)
        req.setDownloadDirectory(str(self.download_dir))
        req.accept()

        def finished():
            if req.state() == QWebEngineDownloadRequest.DownloadState.DownloadCompleted:
                self.file_downloaded.emit(str(Path(req.downloadDirectory()) / req.downloadFileName()))
        req.isFinishedChanged.connect(finished)
