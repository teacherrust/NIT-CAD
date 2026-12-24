"""Problem melden: ein Bericht mit Version, System und letzter Meldung (ohne Oberfläche; Fenster: problem_dialog.py).

Der Bericht ist zum Kopieren gedacht oder für ein GitHub-Issue, und Issues sind öffentlich. Deshalb verschwindet alles,
was zu einer Person führt: Benutzername, Rechnername, Ordner, Schlüssel und Onshape-Dokumente. NIT-CAD verschickt nichts
selbst; vor dem Kopieren steht der ganze Text zum Lesen und Ändern im Fenster.
"""
from __future__ import annotations

import getpass
import os
import platform
import re
import socket
import sys
from pathlib import Path
from urllib.parse import quote

from sprache import kuerzel, t
from version import REPO, VERSION

MAX_LOG = 40                  # so viele Zeilen der Meldungen kommen in den Bericht
MAX_URL = 7000                # längere Adressen lehnt GitHub ab
abstuerze: list[str] = []     # Programmfehler von NIT-CAD seit dem Start (die letzten drei)


def fehler_merken() -> None:
    """Programmfehler für den Bericht aufheben; angezeigt werden sie wie bisher."""
    vorher = sys.excepthook

    def merke(art, exc, tb):
        import traceback
        abstuerze.append("".join(traceback.format_exception(art, exc, tb)).strip())
        del abstuerze[:-3]
        vorher(art, exc, tb)
    sys.excepthook = merke


def _kennungen() -> list[str]:
    """Benutzer- und Rechnername dieses Computers."""
    namen = [os.environ.get("USERNAME", ""), os.environ.get("USER", ""), Path.home().name]
    for frage in (getpass.getuser, socket.gethostname):
        try:
            namen.append(frage())
        except Exception:                       # in Containern gibt es manchmal keinen Benutzernamen
            pass
    return sorted({n for n in namen if len(n) >= 3}, key=len, reverse=True)


def anonym(text: str, ordner: dict[str, str] | None = None, geheim: tuple[str, ...] = ()) -> str:
    """Persönliches aus einem Text entfernen. ordner: Pfad → Ersatz (z. B. der Arbeitsordner), geheim: Schlüssel."""
    for wert in geheim:
        if wert:
            text = text.replace(wert, "<…>")
    pfade = {**(ordner or {}), str(Path.home()): "~"}
    for pfad in sorted((p for p in pfade if len(p) > 3), key=len, reverse=True):
        teile = [re.escape(x) for x in re.split(r"[\\/]+", pfad)]
        text = re.sub(r"[\\/]+".join(teile) + r"(?![\w-])", lambda _m, z=pfade[pfad]: z, text, flags=re.I)
    # Benutzerordner anderer Konten und Netzlaufwerke (\\server\schueler\name\…). Leerzeichen gehören zu einem
    # Ordnernamen, wenn danach noch ein Trenner kommt („Max Muster\teil.stl“).
    ordnername = r"(?:[^\\/\"'<>|:\r\n]+(?=[\\/])|[^\\/\s\"'<>|:]+)"
    text = re.sub(rf"(?i)\b[a-z]:[\\/]+(?:users|benutzer)[\\/]+{ordnername}", "~", text)
    text = re.sub(rf"(?<![\w.])/(?:home|Users)/{ordnername}", "~", text)
    text = re.sub(rf"(?<![\\\w:])\\{{2,4}}[\w.$-]+(?:\\+{ordnername})+", lambda _m: t("<Netzlaufwerk>", "<network drive>"),
                  text)
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", t("<E-Mail>", "<email>"), text)
    text = re.sub(r"\b[0-9a-f]{24}\b", "<id>", text)                       # Onshape: Dokument, Arbeitsbereich, Element
    for name in _kennungen():
        text = re.sub(rf"(?<![\w-]){re.escape(name)}(?![\w-])", t("<Name>", "<name>"), text, flags=re.I)
    return text


def system() -> str:
    if sys.platform == "win32":
        bau = platform.version()
        name = "Windows 11" if int((re.findall(r"\d+", bau) or ["0"])[-1]) >= 22000 else f"Windows {platform.release()}"
        return f"{name} ({bau})"
    if sys.platform == "darwin":
        return f"macOS {platform.mac_ver()[0]} ({platform.machine()})"
    try:
        name = platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
    except OSError:
        name = "Linux"
    art = os.environ.get("XDG_SESSION_TYPE", "")
    return f"{name} ({platform.machine()}{', ' + art if art else ''})"


def bericht(beschreibung: str, technik: str) -> str:
    """Der fertige Bericht (Markdown): was jemand dazu geschrieben hat und darunter die Technik."""
    return "\n".join([
        f"**{t('Was ist passiert?', 'What happened?')}**", "",
        beschreibung.strip() or t("(bitte kurz beschreiben: Was hast du gemacht, was sollte passieren?)",
                                  "(please describe briefly: what did you do, what should have happened?)"),
        "", technik.strip(), ""])


def technik(angaben: list[tuple[str, str]], meldung: str = "", log: str = "", code: str = "", fence: str = "",
            ordner: dict[str, str] | None = None, geheim: tuple[str, ...] = ()) -> str:
    """Version, System, Meldungen und auf Wunsch der Code. angaben: (Name, Wert) zusätzlich zu Version und System."""
    def block(titel: str, inhalt: str, sprache: str = "text") -> list[str]:
        zaun = "`" * max(3, 1 + max((len(x) for x in re.findall(r"`+", inhalt)), default=0))
        return ["", f"**{titel}**", "", f"{zaun}{sprache}", inhalt, zaun]

    def putz(text: str) -> str:
        return anonym(text.strip(), ordner, geheim)

    zeilen = [f"**{t('Angaben', 'Details')}**", "", f"- NIT-CAD: {VERSION}",
              f"- {t('System', 'System')}: {system()}", f"- Python {platform.python_version()}, Qt {_qt()}",
              f"- {t('Sprache', 'Language')}: {kuerzel()}"]
    zeilen += [f"- {name}: {putz(str(wert))}" for name, wert in angaben if wert]
    if meldung.strip():
        zeilen += block(t("Letzte Meldung", "Last message"), putz(meldung))
    if log.strip() and log.strip() != meldung.strip():
        alle = putz(log).splitlines()
        rest = t(f"… {len(alle) - MAX_LOG} Zeilen davor weggelassen", f"… {len(alle) - MAX_LOG} earlier lines left out")
        zeilen += block(t("Meldungen", "Messages"), "\n".join(([rest] if len(alle) > MAX_LOG else []) + alle[-MAX_LOG:]))
    for fehler in abstuerze:
        zeilen += block(t("Programmfehler in NIT-CAD", "Program error in NIT-CAD"), putz(fehler))
    if code.strip():
        zeilen += block("Code", putz(code), fence)
    return "\n".join(zeilen) + "\n"


def _qt() -> str:
    try:
        from PySide6.QtCore import qVersion
        return qVersion()
    except ImportError:
        return "?"


def titel(beschreibung: str, meldung: str = "") -> str:
    """Überschrift für das Issue: die erste Zeile der Beschreibung, sonst die Meldung."""
    for text in (beschreibung, meldung):
        for zeile in text.strip().splitlines():
            if zeile.strip():
                z = zeile.strip()
                return z if len(z) <= 80 else z[:79].rstrip() + "…"
    return t("Problem mit NIT-CAD", "Problem with NIT-CAD")


def issue_url(ueberschrift: str, text: str) -> tuple[str, bool]:
    """Adresse eines vorausgefüllten GitHub-Issues → (Adresse, passt der ganze Bericht hinein?)."""
    kopf = f"{REPO}/issues/new?title={quote(ueberschrift)}&body="
    url = kopf + quote(text)
    if len(url) <= MAX_URL:
        return url, True
    kurz = t("(Der Bericht ist zu lang für die Adresse. Er liegt in der Zwischenablage: hier mit Strg+V einfügen.)",
             "(The report is too long for the address. It is on the clipboard: paste it here with Ctrl+V.)")
    return kopf + quote(kurz), False
