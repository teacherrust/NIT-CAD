"""Rechter Bereich: Browser mit dem KI-Chat.

- eigenes, dauerhaftes Browser-Profil (Anmeldung bleibt erhalten)
- an jeden Codeblock im Chat wird ein Knopf „▶ In CAD übernehmen“ (englisch „▶ Send to CAD“) angehängt
- Texte (Fehlermeldungen, Bilder) können direkt in das Chat-Eingabefeld eingefügt werden
- eingefügter Code landet immer in einem Codeblock mit Sprachangabe (sonst stürzt die Anzeige von AIS.chat ab)
- 🧹 setzt den Chat zurück (Anmeldung und Speicher der Chat-Seite löschen); zeigt ein Chat nur noch den Absturz,
  erscheint ein Hinweis mit diesem Knopf
"""
from __future__ import annotations

import json
import re
import secrets
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtNetwork import QNetworkCookie
from PySide6.QtWebEngineCore import (QWebEngineDownloadRequest, QWebEnginePage, QWebEngineProfile,
                                     QWebEngineScript, QWebEngineSettings)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton, QToolButton,
                               QVBoxLayout, QWidget)

import theme
from sprache import englisch, t

# erkennt CAD-Code (für den Knopf „▶ In CAD übernehmen“ und den Einfüge-Schutz)
CAD_JS = (r'/\b(cube|cylinder|sphere|polyhedron|linear_extrude|rotate_extrude|difference|union|intersection|'
          r'translate|square|circle|polygon|hull|minkowski)\s*\(|from\s+(open|python)scad\s+import|'
          r'^\s*module\s+\w+\s*\(|^\s*import\s+(FreeCAD|Part)\b|\bPart\.(make\w+|show)\s*\(|'
          r'^\s*FeatureScript\s+\d+\s*;|\bdefineFeature\s*\(|"command"\s*:\s*"(parameters|sketch|solid)\./m')

BUTTON_JS = r"""
(() => {
  if (window.__nitcad) return;
  window.__nitcad = true;
  const TOKEN = "__TOKEN__";
  const txt = (de, en) => __EN__ ? en : de;
  const LABEL = txt("▶ In CAD übernehmen", "▶ Send to CAD");
  const style = document.createElement('style');
  style.textContent = `
    .cadwb-btn { position:absolute; top:6px; right:6px; z-index:2147483000; cursor:pointer;
      font:600 12px/1.2 "Segoe UI",system-ui,sans-serif; padding:5px 10px; border-radius:6px;
      border:1px solid #047857; background:#059669; color:#fff; opacity:.92; user-select:none; }
    .cadwb-btn:hover { opacity:1; background:#047857; }
    .cadwb-btn.done { background:#1d4ed8; border-color:#1e40af; }`;
  (document.head || document.documentElement).appendChild(style);

  const CAD = __CAD__;

  function codeOf(pre) {
    const code = pre.querySelector('code');
    if (code) return code.innerText;
    const clone = pre.cloneNode(true);
    clone.querySelectorAll('.cadwb-btn').forEach(b => b.remove());
    return clone.innerText;
  }

  function enhance(pre) {
    if (pre.querySelector(':scope > .cadwb-btn')) return;
    if (pre.querySelector('pre')) return;   // AIS.chat verschachtelt pre: Knopf nur an den inneren Block
    if (!CAD.test(codeOf(pre))) return;
    if (getComputedStyle(pre).position === 'static') pre.style.position = 'relative';
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'cadwb-btn';
    b.textContent = LABEL;
    b.title = txt('Code in NIT-CAD (links) übernehmen und berechnen',
                  'Take the code into NIT-CAD (on the left) and build it');
    b.addEventListener('click', ev => {
      ev.preventDefault();
      ev.stopPropagation();
      console.log(TOKEN + JSON.stringify(codeOf(pre)));
      b.textContent = txt('✓ übernommen', '✓ sent');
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

# Schutz für den Chat: Ein Codeblock ohne Sprachangabe (auch Text, der in Markdown durch Einrückung zum Codeblock
# wird) lässt die Anzeige von AIS.chat abstürzen: „Expected `string` for `aliasOrLanguage`, got `undefined`“.
# Weil der Chat gespeichert ist, kommt der Fehler nach jedem Neuladen wieder. Deshalb:
# - Code oder Meldungen, die in ein Eingabefeld eingefügt werden, kommen in einen Codeblock MIT Sprachangabe,
#   bei leerem Eingabefeld mit einem einleitenden Satz; Codeblöcke ohne Sprache bekommen „text“.
# - Zeigt die Seite nur noch die Fehlermeldung, meldet das Skript es an NIT-CAD (Hinweis mit 🧹 Zurücksetzen).
GUARD_JS = r"""
(() => {
  if (window.__nitcadGuard) return;
  window.__nitcadGuard = true;
  const TOKEN = "__TOKEN__";
  const txt = (de, en) => __EN__ ? en : de;
  const CAD = __CAD__;
  const FENCE = /^ {0,3}(`{3,}|~{3,})(.*)$/;

  function labelFences(text) {
    const lines = text.split('\n');
    let open = null, changed = false;
    for (let i = 0; i < lines.length; i++) {
      const m = FENCE.exec(lines[i]);
      if (!m) continue;
      if (open === null) {
        open = m[1];
        if (!m[2].trim()) { lines[i] = lines[i].replace(/\s+$/, '') + 'text'; changed = true; }
      } else if (m[1][0] === open[0] && m[1].length >= open.length && !m[2].trim()) {
        open = null;
      }
    }
    return changed ? lines.join('\n') : text;
  }

  function language(code) {
    if (/^\s*FeatureScript\s+\d+\s*;|\bdefineFeature\s*\(/m.test(code)) return 'featurescript';
    if (/"command"\s*:\s*"/.test(code)) return 'json';
    if (/^\s*(from\s+\S+\s+import\b|import\s+\w+)|^\s*def\s+\w+\s*\(/m.test(code)) return 'python';
    if (CAD.test(code)) return 'openscad';
    return 'text';
  }

  function looksLikeCode(text) {
    const lines = text.split('\n');
    if (lines.filter(l => l.trim()).length < 2) return false;
    if (CAD.test(text)) return true;
    // eingerückte Zeile nach einer Leerzeile (oder ganz oben): wird in Markdown ein Codeblock ohne Sprache
    for (let i = 0; i < lines.length; i++)
      if (/^( {4}|\t)/.test(lines[i]) && lines[i].trim() && (i === 0 || !lines[i - 1].trim())) return true;
    return lines.filter(l => /[;{}]\s*$/.test(l)).length >= 3;
  }

  // Liefert den Text, der statt des eingefügten eingesetzt werden soll, oder null (unverändert einfügen).
  function fix(text, before) {
    text = text.replace(/\r\n?/g, '\n');
    if (/^ {0,3}(```|~~~)/m.test(text)) {
      const t = labelFences(text);
      return t === text ? null : t;
    }
    if (((before.match(/```/g) || []).length % 2) === 1) return null;   // steht schon in einem Codeblock
    if (!looksLikeCode(text)) return null;
    const lang = language(text);
    let lead;
    if (!before.trim()) {
      lead = (lang === 'text' ? txt('Hier kommt der aktuelle Code oder die Fehlermeldung:',
                                    'Here is the current code or the error message:')
                              : txt('Hier kommt mein aktueller Code:', 'Here is my current code:')) + '\n\n';
    } else {
      lead = before.endsWith('\n\n') ? '' : before.endsWith('\n') ? '\n' : '\n\n';
    }
    return lead + '```' + lang + '\n' + text.replace(/\s+$/, '') + '\n```\n';
  }
  window.__nitcadFix = fix;   // nur in der eigenen Skriptwelt sichtbar (für Tests)

  function field(t) {
    const el = t && t.closest ? t.closest('textarea, [contenteditable]') : null;
    if (!el) return null;
    if (el.tagName === 'TEXTAREA') return el.disabled || el.readOnly ? null : el;
    return el.isContentEditable ? el : null;
  }

  function textBefore(el) {
    if (el.tagName === 'TEXTAREA') return el.value.slice(0, el.selectionStart);
    try {
      const s = getSelection();
      if (s.rangeCount && el.contains(s.getRangeAt(0).startContainer)) {
        const r = document.createRange();
        r.selectNodeContents(el);
        r.setEnd(s.getRangeAt(0).startContainer, s.getRangeAt(0).startOffset);
        return r.toString();
      }
    } catch (e) {}
    return el.innerText || '';
  }

  let own = false;
  window.addEventListener('paste', ev => {
    if (own) return;
    const el = field(ev.target);
    const dt = ev.clipboardData;
    if (!el || !dt || (dt.files && dt.files.length)) return;
    const text = dt.getData('text/plain');
    if (!text) return;
    const fixed = fix(text, textBefore(el));
    if (fixed === null) return;
    ev.preventDefault();
    ev.stopImmediatePropagation();
    if (el.tagName === 'TEXTAREA') {
      if (document.execCommand('insertText', false, fixed) && el.value.includes(fixed)) return;
      const a = el.selectionStart, b = el.selectionEnd;
      const set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
      set.call(el, el.value.slice(0, a) + fixed + el.value.slice(b));
      el.selectionStart = el.selectionEnd = a + fixed.length;
      el.dispatchEvent(new Event('input', { bubbles: true }));
    } else {
      // Editoren wie ProseMirror werten das Einfügen selbst aus: den neuen Text noch einmal einfügen lassen
      const d = new DataTransfer();
      d.setData('text/plain', fixed);
      own = true;
      let handled = false;
      try {
        handled = !el.dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true }));
      } finally { own = false; }
      if (!handled) document.execCommand('insertText', false, fixed);
    }
  }, true);

  // Zeigt die Seite nur noch den Absturz, Bescheid geben
  let broken = false, timer = null;
  const hasInput = () => [...document.querySelectorAll('textarea, [contenteditable="true"], [contenteditable=""]')]
    .some(e => e.getBoundingClientRect().width > 60);
  const check = () => {
    timer = null;
    if (!document.body || document.getElementsByTagName('*').length > 3000) return;
    const t = document.body.innerText || '';
    const now = t.includes('aliasOrLanguage') ||
                (t.includes('Es ist leider ein Fehler aufgetreten') && !hasInput());
    if (now !== broken) { broken = now; console.log(TOKEN + (now ? '!defekt' : '!ok')); }
  };
  new MutationObserver(() => { if (!timer) timer = setTimeout(check, 700); })
    .observe(document.documentElement, { childList: true, subtree: true, characterData: true });
  check();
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

# „Zurücksetzen und neu anmelden“: alles, was die Chat-Seite im Browser gespeichert hat, löschen. Bei einer
# Anmeldung mit Klassen-Code ist man danach ein neuer Schüler mit einem neuen, leeren Chat.
CLEAR_STORAGE_JS = r"""
(async () => {
  try { localStorage.clear(); } catch (e) {}
  try { sessionStorage.clear(); } catch (e) {}
  try { if (indexedDB.databases) for (const d of await indexedDB.databases()) if (d.name) indexedDB.deleteDatabase(d.name); } catch (e) {}
  try { if (self.caches) for (const k of await caches.keys()) await caches.delete(k); } catch (e) {}
  try { if (navigator.serviceWorker) for (const r of await navigator.serviceWorker.getRegistrations()) await r.unregister(); } catch (e) {}
  console.log("__TOKEN__!geleert");
})();
true;
"""

RESET_QUESTION = (t("Der Chat vergisst deine Anmeldung und alles, was er auf diesem Rechner gespeichert hat. "
                    "Danach meldest du dich neu an, zum Beispiel mit dem Code deiner Klasse, und beginnst einen "
                    "neuen Chat.\n\nDein Code links bleibt erhalten.\n\nChat jetzt zurücksetzen?",
                    "The chat will forget your login and everything it has saved on this computer. After that you "
                    "log in again, for example with your class code, and start a new chat.\n\nYour code on the "
                    "left is kept.\n\nReset the chat now?"))


def site_of(host: str) -> str:
    """Die Website zu einem Rechnernamen: app.ais-chat.schule → ais-chat.schule."""
    host = host.lower().strip(".")
    teile = host.split(".")
    if len(teile) <= 2 or teile[-1].isdigit():
        return host
    return ".".join(teile[-2:])


NO_URL_HTML = """<!DOCTYPE html><html><body style="font-family:Segoe UI,sans-serif;color:$label;background:$web_bg;
padding:40px;line-height:1.6">""" + t("""<h2>KI-Chat</h2>
<p>Es ist noch keine Adresse für den KI-Chat eingetragen.</p>
<p>Links unten auf <b>⚙ Optionen</b> klicken und die Adresse (URL) des Chats eintragen – die Knöpfe
<b>AIS.chat</b> und <b>fobizz</b> tun das mit einem Klick –, oder in der Datei <code>config.json</code> den
Eintrag <code>"chat_url"</code> setzen.</p>""", """<h2>AI chat</h2>
<p>No address has been entered for the AI chat yet.</p>
<p>Click <b>⚙ Options</b> at the bottom left and enter the address (URL) of the chat – the buttons
<b>AIS.chat</b> and <b>fobizz</b> do this with one click – or set the entry <code>"chat_url"</code> in the file
<code>config.json</code>.</p>""") + "\n</body></html>"


def page_scripts(token: str) -> list[QWebEngineScript]:
    """Die Skripte, die NIT-CAD in jede Seite des Chats einfügt (eigene Skriptwelt, unsichtbar für die Seite)."""
    out = []
    for name, src in (("cadwerkbank-buttons", BUTTON_JS), ("nitcad-chat-schutz", GUARD_JS)):
        s = QWebEngineScript()
        s.setName(name)
        s.setSourceCode(src.replace("__TOKEN__", token).replace("__CAD__", CAD_JS)
                        .replace("__EN__", "true" if englisch() else "false"))
        s.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        s.setWorldId(QWebEngineScript.ScriptWorldId.ApplicationWorld)
        s.setRunsOnSubFrames(True)
        out.append(s)
    return out


class ChatPage(QWebEnginePage):
    code_received = Signal(str)
    broken_changed = Signal(bool)   # die Seite zeigt nur noch die Absturz-Meldung des Chats
    storage_cleared = Signal()      # CLEAR_STORAGE_JS ist fertig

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
            rest = text[len(self._token):]
            if rest in ("!defekt", "!ok"):
                self.broken_changed.emit(rest == "!defekt")
                return
            if rest == "!geleert":
                self.storage_cleared.emit()
                return
            try:
                code = json.loads(rest)
            except ValueError:
                return
            if isinstance(code, str) and code.strip():
                self.code_received.emit(code)

    def _on_permission(self, permission):
        from PySide6.QtWebEngineCore import QWebEnginePermission as P
        art = permission.permissionType()
        if art == P.PermissionType.ClipboardReadWrite:
            permission.grant()
        elif art in (P.PermissionType.MediaAudioCapture,):
            ans = QMessageBox.question(None, t("Mikrofon", "Microphone"),
                                       t(f"Darf {permission.origin().host()} das Mikrofon verwenden?",
                                         f"May {permission.origin().host()} use the microphone?"))
            permission.grant() if ans == QMessageBox.StandardButton.Yes else permission.deny()
        else:
            permission.deny()


class PopupWindow(QDialog):
    """Für Anmeldefenster (z. B. Schul-Login), die als Popup geöffnet werden."""

    def __init__(self, profile, token, parent=None):
        super().__init__(parent)
        self.setWindowTitle(t("Anmeldung", "Log in"))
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
        for script in page_scripts(token):
            profile.scripts().insert(script)
        profile.downloadRequested.connect(self._on_download)
        self.profile = profile
        # Cookies mitzählen, damit „Zurücksetzen“ nur die der Chat-Seite löscht (der Browser nutzt dasselbe Profil)
        self._cookies: dict[tuple, QNetworkCookie] = {}
        store = profile.cookieStore()
        store.cookieAdded.connect(lambda c: self._cookies.__setitem__(self._cookie_key(c), QNetworkCookie(c)))
        store.cookieRemoved.connect(lambda c: self._cookies.pop(self._cookie_key(c), None))
        store.loadAllCookies()
        self._resetting = False

        self.view = ChatView(profile, token, self)
        self.view.page().code_received.connect(self.code_received)
        self.view.page().broken_changed.connect(self._on_broken)
        self.view.page().storage_cleared.connect(self._reset_done)
        self.view.loadStarted.connect(lambda: self._on_broken(False))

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
        tb("◀", t("Zurück", "Back"), self.view.back)
        tb("▶", t("Vorwärts", "Forward"), self.view.forward)
        tb("⟳", t("Neu laden", "Reload"), self.view.reload)
        tb("⌂", t("Startseite des Chats", "Start page of the chat"), self.go_home)
        tb("🧹", t("Chat zurücksetzen und neu anmelden: löscht die Anmeldung und alles, was die Chat-Seite auf diesem "
                   "Rechner gespeichert hat.\nMit einem Klassen-Code bist du danach ein neuer Schüler mit einem neuen "
                   "Chat. Hilft, wenn ein Chat nur noch einen Fehler zeigt.",
                  "Reset the chat and log in again: deletes the login and everything the chat page has saved on "
                  "this computer.\nWith a class code you are then a new pupil with a new chat. Helps if a chat "
                  "only shows an error."), self.ask_reset)
        self.title = QLabel(t("KI-Chat", "AI chat"))
        theme.style(self.title, "color:$muted; padding-left:6px;")
        bar.addWidget(self.title, 1)
        self.view.titleChanged.connect(lambda titel: self.title.setText(titel[:80]))

        # Hinweis, wenn der Chat nur noch seine Absturz-Meldung zeigt (Neuladen hilft dann nicht)
        self.broken_bar = QFrame()
        self.broken_bar.setObjectName("chatDefekt")
        theme.style(self.broken_bar, "#chatDefekt { background:$warn_bg; border-bottom:1px solid $warn_line; }"
                                     "QLabel { color:$warn_text; }")
        hb = QHBoxLayout(self.broken_bar)
        hb.setContentsMargins(8, 6, 8, 6)
        msg = QLabel(t("⚠ Dieser Chat ist defekt, Neuladen hilft nicht. Setze ihn zurück und melde dich neu an. "
                       "Dein Code links bleibt erhalten.",
                       "⚠ This chat is broken, reloading does not help. Reset it and log in again. Your code on "
                       "the left is kept."))
        msg.setWordWrap(True)
        hb.addWidget(msg, 1)
        neu = QPushButton(t("🧹 Zurücksetzen und neu anmelden", "🧹 Reset and log in again"))
        neu.setToolTip(t("Anmeldung und gespeicherte Daten der Chat-Seite löschen, dann neu anmelden",
                         "Delete the login and saved data of the chat page, then log in again"))
        neu.clicked.connect(self.ask_reset)
        hb.addWidget(neu)
        self.broken_bar.hide()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addLayout(bar)
        lay.addWidget(self.broken_bar)
        lay.addWidget(self.view, 1)

    def _on_broken(self, broken: bool):
        self.broken_bar.setVisible(broken)

    @staticmethod
    def _cookie_key(c) -> tuple:
        return c.domain(), bytes(c.name()), c.path()

    def _home(self) -> str:
        if not self.home_url or "://" in self.home_url:
            return self.home_url
        return "https://" + self.home_url

    def ask_reset(self):
        ans = QMessageBox.question(self, t("Chat zurücksetzen", "Reset chat"), RESET_QUESTION)
        if ans == QMessageBox.StandardButton.Yes:
            self.reset_session()

    def reset_session(self):
        """Wie ein neuer Browser für die Chat-Seite: deren Cookies (Anmeldung) und Speicher löschen, dann die
        Startseite laden. Andere Seiten im eingebauten Browser bleiben angemeldet.
        AIS.chat merkt sich bei der Anmeldung mit Klassen-Code die Sitzung im sessionStorage
        („shared-chat:v3:<Code>“ → sharedSessionId); ohne sie gibt es nach der Anmeldung einen neuen Chat.
        Den HTTP-Cache nicht leeren: Während clearHttpCache() läuft, bleibt das nächste Laden hängen."""
        sites = {site_of(h) for h in (QUrl(self._home()).host(), self.view.url().host()) if h}
        store = self.profile.cookieStore()
        for c in list(self._cookies.values()):
            d = c.domain().lower().lstrip(".")
            if any(d == s or d.endswith("." + s) for s in sites):
                store.deleteCookie(c)
        self._resetting = True
        if site_of(self.view.url().host() or "-") in sites:
            # Speicher der Seite (localStorage, IndexedDB …) kann nur die Seite selbst leeren
            self.view.page().runJavaScript(CLEAR_STORAGE_JS.replace("__TOKEN__", self.token),
                                           int(QWebEngineScript.ScriptWorldId.ApplicationWorld.value))
            QTimer.singleShot(3000, self._reset_done)    # falls die Seite nicht antwortet
        else:
            self._reset_done()

    def _reset_done(self):
        if self._resetting:
            self._resetting = False
            self.go_home()

    def set_home(self, url: str):
        self.home_url = url.strip()
        self.go_home()

    def go_home(self):
        if self.home_url:
            self.view.load(QUrl(self._home()))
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
