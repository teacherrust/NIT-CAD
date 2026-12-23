"""Onshape-Anbindung über die REST-API mit dem API-Schlüssel des angemeldeten Windows-Benutzers.

Ablauf „Berechnen“ im Reiter Onshape (≈ 5 API-Aufrufe):
  1. FeatureScript in das Feature Studio „KI-Feature“ schreiben
  2. Feature-Spezifikation holen (zeigt, ob der Code übersetzt werden konnte, und liefert den Namespace)
  3. Feature „KI-Bauteil“ im Part Studio anlegen bzw. aktualisieren → Status OK / ERROR
  4. Ergebnis als STL holen und in der 3D-Ansicht zeigen

„Nach Onshape senden“ (andere Reiter): STEP/STL hochladen und importieren (≈ 3–6 Aufrufe).
Education-Konten haben 2.500 Aufrufe pro Jahr; nur erfolgreiche Aufrufe zählen.
"""
from __future__ import annotations

import base64
import datetime
import json
import re
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from PySide6.QtCore import QObject, Signal

from renderer import RenderResult
from sprache import t

BASE = "https://cad.onshape.com/api/v10"
TRUSTED_HOST = "onshape.com"     # Schlüssel nur bei Weiterleitungen innerhalb von Onshape mitsenden
ACCEPT_JSON = "application/json;charset=UTF-8; qs=0.09"
DOC_NAME = "NIT-CAD"

FEHLER = {
    401: t("Der API-Schlüssel ist ungültig (Access Key / Secret Key prüfen).",
           "The API key is not valid (check Access Key / Secret Key)."),
    402: t("Das jährliche Onshape-API-Kontingent ist aufgebraucht.", "The yearly Onshape API quota has been used up."),
    403: t("Dem API-Schlüssel fehlen Rechte – beim Anlegen Lesen, Schreiben und Löschen erlauben.",
           "The API key does not have enough rights – allow read, write and delete when you create it."),
    404: t("Nicht gefunden – wurde das Onshape-Dokument gelöscht?",
           "Not found – has the Onshape document been deleted?"),
    429: t("Zu viele Anfragen in kurzer Zeit – bitte kurz warten.",
           "Too many requests in a short time – please wait a moment."),
}


class OnshapeError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


# ------------------------------------------------------------------ Schlüssel verschlüsselt ablegen

def _dpapi(data: bytes, protect: bool) -> bytes:
    """Windows-DPAPI: nur derselbe Windows-Benutzer kann wieder entschlüsseln."""
    if sys.platform != "win32":
        return data
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(data, len(data))
    blob_in = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    blob_out = BLOB()
    fn = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(blob_in), None, None, None, None, 0x1, ctypes.byref(blob_out)):
        raise OSError(t("DPAPI-Fehler", "DPAPI error"))
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(blob_out.pbData, ctypes.c_void_p))


KEYRING_SERVICE = "CAD-Werkbank Onshape"   # alter Name bleibt: sonst wären gespeicherte Schlüssel weg


def _keyring():
    """Schlüsselbund unter macOS/Linux (Paket keyring), falls vorhanden und benutzbar."""
    if sys.platform == "win32":
        return None
    try:
        import keyring
        from keyring.backends import fail
        return None if isinstance(keyring.get_keyring(), fail.Keyring) else keyring
    except Exception:
        return None


class OnshapeStore:
    """onshape.json im Benutzerordner: Schlüssel (verschlüsselt), Dokument-IDs, Aufrufzähler."""

    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()
        self.data: dict = {}
        if path.exists():
            try:
                self.data = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                self.data = {}

    def save(self):
        with self.lock:
            self.path.write_text(json.dumps(self.data, indent=1), encoding="utf-8")
            if sys.platform != "win32":
                try:
                    self.path.chmod(0o600)      # nur der eigene Benutzer darf lesen
                except OSError:
                    pass

    def get(self, key, default=""):
        return self.data.get(key, default)

    def set(self, **kw):
        self.data.update(kw)
        self.save()

    # Schlüssel: Windows → DPAPI; macOS/Linux → Schlüsselbund des Systems (keyring), sonst Datei mit Rechten 600
    def keys(self) -> tuple[str, str] | None:
        try:
            if self.data.get("store") == "keyring":
                kr = _keyring()
                if kr is None:
                    return None
                a, s = kr.get_password(KEYRING_SERVICE, "access"), kr.get_password(KEYRING_SERVICE, "secret")
            else:
                a = _dpapi(base64.b64decode(self.data["access"]), False).decode()
                s = _dpapi(base64.b64decode(self.data["secret"]), False).decode()
            return (a, s) if a and s else None
        except Exception:
            return None

    def set_keys(self, access: str, secret: str):
        access, secret = access.strip(), secret.strip()
        kr = _keyring()
        if kr is not None:
            try:
                kr.set_password(KEYRING_SERVICE, "access", access)
                kr.set_password(KEYRING_SERVICE, "secret", secret)
                for k in ("access", "secret"):
                    self.data.pop(k, None)
                self.set(store="keyring")
                return
            except Exception:
                pass
        enc = lambda t: base64.b64encode(_dpapi(t.encode(), True)).decode()
        self.set(access=enc(access), secret=enc(secret), store="dpapi" if sys.platform == "win32" else "datei")

    def clear_keys(self):
        if self.data.get("store") == "keyring" and (kr := _keyring()) is not None:
            for k in ("access", "secret"):
                try:
                    kr.delete_password(KEYRING_SERVICE, k)
                except Exception:
                    pass
        for k in ("access", "secret", "store"):
            self.data.pop(k, None)
        self.save()

    def storage_note(self) -> str:
        return {"keyring": t("im Schlüsselbund des Systems gespeichert", "saved in the system’s keychain"),
                "dpapi": t("verschlüsselt nur für diesen Windows-Benutzer gespeichert",
                           "saved encrypted for this Windows user only"),
                "datei": t("in einer nur für dich lesbaren Datei gespeichert (kein Schlüsselbund verfügbar)",
                           "saved in a file that only you can read (no keychain available)")
                }.get(self.data.get("store") or ("dpapi" if sys.platform == "win32" else "datei"), "")

    def reset_workspace(self):
        for k in ("did", "wid", "ps_eid", "fs_eid", "feature_id", "std_version", "fs_ser", "fs_mv"):
            self.data.pop(k, None)
        self.save()

    # Zähler
    def add_call(self) -> tuple[int, int]:
        today = datetime.date.today().isoformat()
        day = self.data.get("calls_day") or {}
        if day.get("date") != today:
            day = {"date": today, "n": 0}
        day["n"] += 1
        self.data["calls_day"] = day
        self.data["calls_total"] = int(self.data.get("calls_total", 0)) + 1
        self.save()
        return day["n"], self.data["calls_total"]

    def counts(self) -> tuple[int, int]:
        day = self.data.get("calls_day") or {}
        today = day.get("n", 0) if day.get("date") == datetime.date.today().isoformat() else 0
        return today, int(self.data.get("calls_total", 0))


# ------------------------------------------------------------------ FeatureScript-Hilfen

HDR_RE = re.compile(r"^\s*FeatureScript\s+\d+\s*;", re.M)
IMP_RE = re.compile(r'(import\s*\(\s*path\s*:\s*"onshape/std/[\w/.]+"\s*,\s*version\s*:\s*")(\d+)(\.0")')
FEATURE_RE = re.compile(r"export\s+const\s+(\w+)\s*=\s*defineFeature\s*\(")


def fix_header(code: str, version: str) -> str:
    """Setzt die aktuelle Onshape-Standardbibliothek ein (KI kennt oft nur alte Versionsnummern)."""
    if not version:
        return code
    if HDR_RE.search(code):
        code = HDR_RE.sub(f"FeatureScript {version};", code, count=1)
    else:
        code = f"FeatureScript {version};\n" + code
    if 'onshape/std/' not in code:
        code = HDR_RE.sub(f'FeatureScript {version};\nimport(path : "onshape/std/geometry.fs", version : "{version}.0");',
                          code, count=1)
    return IMP_RE.sub(lambda m: m.group(1) + version + m.group(3), code)


def _norm(text) -> str:
    """Code zum Vergleichen: Zeilenenden und Leerraum am Ende sind egal."""
    return "\n".join(line.rstrip() for line in str(text or "").replace("\r\n", "\n").split("\n")).strip()


def lint(code: str) -> list:
    """Schnelle Prüfung ohne API-Aufruf. Liefert [(zeile|None, meldung)]."""
    errs = []
    if re.search(r"^\s*(from\s+\w+\s+import|import\s+\w+\s*$|def\s+\w+\s*\()", code, re.M):
        errs.append((None, t("Das sieht nach Python aus – Onshape braucht FeatureScript.",
                             "This looks like Python – Onshape needs FeatureScript.")))
    if not FEATURE_RE.search(code):
        errs.append((None, t("Kein Feature gefunden. Erwartet: export const meinFeature = defineFeature(function("
                             "context is Context, id is Id, definition is map) precondition {} { … });",
                             "No feature found. Expected: export const myFeature = defineFeature(function(context "
                             "is Context, id is Id, definition is map) precondition {} { … });")))
    stack, pairs = [], {")": "(", "]": "[", "}": "{"}
    in_str = in_block = False
    for ln, line in enumerate(code.splitlines(), 1):
        i = 0
        while i < len(line):
            c, nxt = line[i], line[i:i + 2]
            if in_block:
                if nxt == "*/":
                    in_block, i = False, i + 1
            elif in_str:
                if c == "\\":
                    i += 1
                elif c == '"':
                    in_str = False
            elif nxt == "//":
                break
            elif nxt == "/*":
                in_block, i = True, i + 1
            elif c == '"':
                in_str = True
            elif c in "([{":
                stack.append((c, ln))
            elif c in ")]}":
                if not stack or stack[-1][0] != pairs[c]:
                    errs.append((ln, t(f"Klammer „{c}“ passt nicht (öffnende Klammer fehlt oder falsche Art).",
                                       f"Bracket “{c}” does not match (opening bracket missing or of the wrong "
                                       "kind).")))
                    return errs
                stack.pop()
            i += 1
        in_str = False
    if stack:
        c, ln = stack[-1]
        errs.append((ln, t(f"Klammer „{c}“ wird nicht geschlossen.", f"Bracket “{c}” is not closed.")))
    return errs


# ------------------------------------------------------------------ REST-Client

class OnshapeClient:
    def __init__(self, store: OnshapeStore, on_call=None):
        self.store = store
        self.on_call = on_call

    def _auth(self):
        keys = self.store.keys()
        if not keys:
            raise OnshapeError(0, t("Kein Onshape-API-Schlüssel eingetragen (⚙ Optionen → Onshape).",
                                    "No Onshape API key entered (⚙ Options → Onshape)."))
        return keys

    def _count(self):
        today, total = self.store.add_call()
        if self.on_call:
            self.on_call(today, total)

    def call(self, method: str, path: str, *, json_body=None, params=None, files=None, data=None,
             raw: bool = False) -> requests.Response:
        auth = self._auth()
        url = BASE + path
        headers = {"Accept": "*/*" if raw else ACCEPT_JSON}
        r = requests.request(method, url, auth=auth, json=json_body, params=params, files=files, data=data,
                             headers=headers, allow_redirects=False, timeout=120)
        hops = 0
        while r.status_code in (301, 302, 303, 307, 308) and hops < 4:
            self._count()
            loc = urljoin(url, r.headers.get("Location", ""))
            host = urlparse(loc).hostname or ""
            trusted = host == TRUSTED_HOST or host.endswith("." + TRUSTED_HOST)
            r = requests.get(loc, auth=auth if trusted else None, headers=headers,
                             allow_redirects=False, timeout=180)
            url, hops = loc, hops + 1
        if r.status_code >= 400:
            try:
                detail = r.json().get("message", "")
            except ValueError:
                detail = r.text[:300]
            raise OnshapeError(r.status_code, f"{FEHLER.get(r.status_code, f'HTTP {r.status_code}')} {detail}".strip())
        self._count()
        return r

    # -- Hilfen
    def session_info(self) -> dict:
        return self.call("GET", "/users/sessioninfo").json()

    def doc_url(self, eid: str = "") -> str:
        st = self.store
        if not st.get("did"):
            return ""
        url = f"https://cad.onshape.com/documents/{st.get('did')}/w/{st.get('wid')}"
        return url + (f"/e/{eid}" if eid else "")

    def ensure_workspace(self):
        st = self.store
        if st.get("did") and st.get("fs_eid") and st.get("ps_eid"):
            return
        did, wid = st.get("did"), st.get("wid")
        if not did:
            doc = self.call("POST", "/documents", json_body={"name": DOC_NAME, "isPublic": False}).json()
            did, wid = doc["id"], doc["defaultWorkspace"]["id"]
            st.set(did=did, wid=wid)
        if not st.get("ps_eid"):
            els = self.call("GET", f"/documents/d/{did}/w/{wid}/elements",
                            params={"elementType": "PARTSTUDIO"}).json()
            if els:
                st.set(ps_eid=els[0]["id"])
            else:
                ps = self.call("POST", f"/partstudios/d/{did}/w/{wid}",
                               json_body={"name": t("KI-Bauteil", "AI part")}).json()
                st.set(ps_eid=ps["id"])
        if not st.get("fs_eid"):
            fs = self.call("POST", f"/featurestudios/d/{did}/w/{wid}",
                           json_body={"name": t("KI-Feature", "AI feature")}).json()
            st.set(fs_eid=fs["id"])
            c = self.call("GET", f"/featurestudios/d/{did}/w/{wid}/e/{fs['id']}").json()
            m = HDR_RE.search(c.get("contents", "") or "")
            version = re.search(r"\d+", m.group(0)).group(0) if m else ""
            st.set(std_version=version, fs_ser=c.get("serializationVersion", ""),
                   fs_mv=c.get("sourceMicroversion", ""))

    def _send_code(self, code: str) -> dict:
        st = self.store
        body = {"btType": "BTFeatureStudioContents-2239", "contents": code,
                "serializationVersion": st.get("fs_ser"), "sourceMicroversion": st.get("fs_mv"),
                "rejectMicroversionSkew": False}
        j = self.call("POST", f"/featurestudios/d/{st.get('did')}/w/{st.get('wid')}/e/{st.get('fs_eid')}",
                      json_body=body).json()
        st.set(fs_ser=j.get("serializationVersion", st.get("fs_ser")), fs_mv=j.get("sourceMicroversion", st.get("fs_mv")))
        return j

    def render(self, code: str, out_stl: Path) -> dict:
        """Gibt {'code', 'status', 'url'} zurück oder wirft OnshapeError."""
        st = self.store
        self.ensure_workspace()
        did, wid, fs, ps = st.get("did"), st.get("wid"), st.get("fs_eid"), st.get("ps_eid")
        code = fix_header(code, st.get("std_version"))
        # 1) Quelltext ins Feature Studio. Onshape überträgt nur die Änderungen gegenüber der Fassung, die wir
        #    zuletzt kannten (sourceMicroversion). Wurde das Feature Studio inzwischen anders geändert (im Browser,
        #    von einem anderen Rechner), steht danach nicht unser Code darin – dann einmal mit der aktuellen
        #    Fassung nachsenden.
        j = self._send_code(code)
        if _norm(j.get("contents")) not in ("", _norm(code)):
            j = self._send_code(code)
        # 2) Spezifikation → übersetzt? Namespace?
        specs = self.call("GET", f"/featurestudios/d/{did}/w/{wid}/e/{fs}/featurespecs").json().get("featureSpecs") or []
        want = FEATURE_RE.search(code)
        spec = next((s for s in specs if want and s.get("featureType") == want.group(1)), None)
        if not spec:            # nie ein anderes Feature nehmen: das wäre ein altes Bauteil
            return {"code": code, "status": "COMPILE", "url": self.doc_url(fs)}
        feat = {"btType": "BTMFeature-134", "featureType": spec.get("featureType"),
                "name": t("KI-Bauteil", "AI part"),
                "namespace": spec.get("namespace"), "parameters": []}
        # 3) Feature im Part Studio anlegen / ersetzen
        resp = None
        fid = st.get("feature_id")
        if fid:
            try:
                resp = self.call("POST", f"/partstudios/d/{did}/w/{wid}/e/{ps}/features/featureid/{fid}",
                                 json_body={"btType": "BTFeatureDefinitionCall-1406",
                                            "feature": {**feat, "featureId": fid}}).json()
            except OnshapeError as exc:
                if exc.status not in (400, 404):
                    raise
                # anderer Feature-Name als beim letzten Mal: altes Feature löschen, damit kein zweites Bauteil
                # im Part Studio bleibt (es käme sonst mit ins Ergebnis)
                if exc.status == 400:
                    try:
                        self.call("DELETE", f"/partstudios/d/{did}/w/{wid}/e/{ps}/features/featureid/{fid}")
                    except OnshapeError as gone:
                        if gone.status not in (400, 404):
                            raise
                st.set(feature_id="")
        if resp is None:
            resp = self.call("POST", f"/partstudios/d/{did}/w/{wid}/e/{ps}/features",
                             json_body={"btType": "BTFeatureDefinitionCall-1406", "feature": feat}).json()
            st.set(feature_id=(resp.get("feature") or {}).get("featureId", ""))
        status = (resp.get("featureState") or {}).get("featureStatus", "UNKNOWN")
        if status == "ERROR":
            return {"code": code, "status": status, "url": self.doc_url(ps)}
        # 4) Ergebnis als STL
        r = self.call("GET", f"/partstudios/d/{did}/w/{wid}/e/{ps}/stl", raw=True,
                      params={"mode": "binary", "units": "millimeter", "grouping": "true"})
        out_stl.write_bytes(r.content)
        return {"code": code, "status": status, "url": self.doc_url(ps)}

    def push_file(self, path: Path) -> str:
        """Datei (STEP/STL/3MF) als neues Part Studio importieren. Gibt den Link zurück."""
        st = self.store
        self.ensure_workspace()
        did, wid = st.get("did"), st.get("wid")
        data = {"translate": "true", "storeInDocument": "false", "flattenAssemblies": "false",
                "yAxisIsUp": "false", "encodedFilename": path.name, "allowFaultyParts": "true"}
        if path.suffix.lower() in (".stl", ".3mf", ".obj"):
            data["unit"] = "millimeter"
        with path.open("rb") as fh:
            up = self.call("POST", f"/blobelements/d/{did}/w/{wid}",
                           files={"file": (path.name, fh, "application/octet-stream")}, data=data).json()
        tid = up.get("translationId")
        if not tid:
            raise OnshapeError(0, t("Onshape hat den Import nicht gestartet.", "Onshape did not start the import."))
        state = {}
        for wait in (2, 3, 4, 6, 8, 10, 15):
            time.sleep(wait)
            state = self.call("GET", f"/translations/{tid}").json()
            if state.get("requestState") != "ACTIVE":
                break
        if state.get("requestState") != "DONE":
            raise OnshapeError(0, t(f"Import fehlgeschlagen: {state.get('failureReason') or state.get('requestState')}",
                                    f"Import failed: {state.get('failureReason') or state.get('requestState')}"))
        eids = state.get("resultElementIds") or []
        return self.doc_url(eids[0] if eids else "")


# ------------------------------------------------------------------ Qt-Anbindung (Hintergrund-Thread)

class OnshapeRenderer(QObject):
    """Gleiche Signale wie renderer.Renderer, damit das Hauptfenster beide gleich behandeln kann."""
    started = Signal(str)
    finished = Signal(object)
    pushed = Signal(object)        # {"ok": bool, "url": str, "error": str}
    calls_changed = Signal(int, int)
    checked = Signal(object)       # Ergebnis „Verbindung testen“

    def __init__(self, store: OnshapeStore, render_dir: Path, parent=None):
        super().__init__(parent)
        self.store = store
        self.render_dir = render_dir
        self.client = OnshapeClient(store, on_call=lambda d, t: self.calls_changed.emit(d, t))
        self._job = 0
        self._busy = False

    @property
    def configured(self) -> bool:
        return self.store.keys() is not None

    @property
    def busy(self) -> bool:
        return self._busy

    def cancel(self, silent: bool = False):
        self._job += 1          # laufendes Ergebnis verwerfen (HTTP lässt sich nicht abbrechen)
        self._busy = False

    def render(self, code: str, lang: str = "onshape", source: str = "Editor"):
        errs = lint(code)
        if errs:
            self.finished.emit(RenderResult(False, "onshape", code, source, errors=errs,
                                            log=t("Lokale Prüfung (ohne API-Aufruf):\n",
                                                  "Local check (without an API call):\n") +
                                                "\n".join(m for _, m in errs)))
            return
        self._job += 1
        job = self._job
        self._busy = True
        self.started.emit(t("Onshape (≈ 5 API-Aufrufe)", "Onshape (≈ 5 API calls)"))
        t0 = time.perf_counter()

        def work():
            out = self.render_dir / f"modell_onshape_{job}.stl"
            for old in self.render_dir.glob("modell_onshape_*.stl"):
                try:
                    old.unlink()
                except OSError:
                    pass
            try:
                r = self.client.render(code, out)
                res = RenderResult(r["status"] not in ("ERROR", "COMPILE"), "onshape", code, source,
                                   stl_path=out if out.exists() else None, onshape_url=r["url"],
                                   seconds=time.perf_counter() - t0, tool_label="Onshape")
                if r["status"] == "COMPILE":
                    res.errors = [(None, t("Onshape kann den FeatureScript-Code nicht übersetzen (Syntax- oder "
                                           "Namensfehler). Die genaue Stelle zeigt das Feature Studio „KI-Feature“ "
                                           "in Onshape.",
                                           "Onshape cannot translate the FeatureScript code (syntax or name "
                                           "error). The Feature Studio “AI feature” in Onshape shows the exact "
                                           "place."))]
                elif r["status"] == "ERROR":
                    res.errors = [(None, t("Onshape meldet einen Fehler beim Ausführen des Features. Häufige Ursachen: "
                                           "fehlende Einheit (* millimeter), falsche Schlüssel in fCuboid/fCylinder/"
                                           "opBoolean, eine leere Auswahl (qCreatedBy mit falscher ID).",
                                           "Onshape reports an error when running the feature. Common causes: "
                                           "missing unit (* millimeter), wrong keys in "
                                           "fCuboid/fCylinder/opBoolean, an empty selection (qCreatedBy with a "
                                           "wrong ID)."))]
                elif r["status"] in ("WARNING", "INFO"):
                    res.warnings = [(None, t(f"Onshape-Status {r['status']}", f"Onshape status {r['status']}"))]
                res.log = t(f"Onshape-Status: {r['status']}\nDokument: {r['url']}",
                            f"Onshape status: {r['status']}\nDocument: {r['url']}")
                if res.ok and res.stl_path is None:
                    res.ok, res.errors = False, [(None, t("Onshape hat kein Ergebnis geliefert (leeres Part Studio?).",
                                                          "Onshape did not return a result (empty Part Studio?)."))]
            except OnshapeError as exc:
                if exc.status == 404:
                    self.store.reset_workspace()
                res = RenderResult(False, "onshape", code, source, errors=[(None, str(exc))], log=str(exc))
            except requests.RequestException as exc:
                res = RenderResult(False, "onshape", code, source,
                                   errors=[(None, t(f"Keine Verbindung zu Onshape: {exc}",
                                                    f"No connection to Onshape: {exc}"))], log=str(exc))
            if job == self._job:
                self._busy = False
                self.finished.emit(res)

        threading.Thread(target=work, daemon=True).start()

    def push(self, path: Path):
        def work():
            try:
                url = self.client.push_file(path)
                self.pushed.emit({"ok": True, "url": url, "error": ""})
            except (OnshapeError, requests.RequestException) as exc:
                self.pushed.emit({"ok": False, "url": "", "error": str(exc)})
        threading.Thread(target=work, daemon=True).start()

    def check(self):
        def work():
            try:
                info = self.client.session_info()
                self.checked.emit({"ok": True, "name": info.get("name") or info.get("email") or "?"})
            except (OnshapeError, requests.RequestException) as exc:
                self.checked.emit({"ok": False, "error": str(exc)})
        threading.Thread(target=work, daemon=True).start()
