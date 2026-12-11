"""Machbarkeitstest Onshape: STL hochladen → in Part Studio importieren → Ansicht zurückholen.

Aufruf (im Ordner CAD_API):
    .venv\\Scripts\\python onshape_test.py               # nimmt das zuletzt berechnete Modell
    .venv\\Scripts\\python onshape_test.py teil.stl      # bestimmte Datei
    .venv\\Scripts\\python onshape_test.py --loeschen    # Testdokument danach wieder löschen

Schlüssel: Umgebungsvariablen ONSHAPE_ACCESS_KEY / ONSHAPE_SECRET_KEY, sonst wird gefragt.
Der Schlüssel wird nirgends gespeichert.

Verbrauch: ca. 6–8 API-Aufrufe (Education-Konten haben 2.500 pro Jahr; nur erfolgreiche
Aufrufe zählen). Jeder erfolgreiche Aufruf wird unten mitgezählt.
"""
from __future__ import annotations

import base64
import getpass
import glob
import os
import sys
import time
from pathlib import Path

import requests

BASE = "https://cad.onshape.com/api/v10"
ISO = "0.612,0.612,0,0,-0.354,0.354,0.707,0,0.707,-0.707,0.707,0"   # isometrische Ansicht
calls = 0

FEHLER = {
    401: "Schlüssel ungültig (Access Key / Secret Key prüfen).",
    402: "Das jährliche API-Kontingent ist aufgebraucht.",
    403: "Dem Schlüssel fehlen Rechte. Beim Anlegen Lesen, Schreiben und Löschen erlauben.",
    429: "Zu viele Anfragen in kurzer Zeit – bitte etwas warten.",
}


def api(session, method, path, **kw):
    global calls
    r = session.request(method, BASE + path, timeout=60, **kw)
    if r.status_code < 400:
        calls += 1
        return r
    hint = FEHLER.get(r.status_code, "")
    raise SystemExit(f"\n✗ {method} {path} → HTTP {r.status_code}  {hint}\n  {r.text[:400]}")


def default_stl() -> Path:
    home = Path.home()
    bases = [base / name / name
             for name in ("NIT-CAD", "CAD-Werkbank")                         # neuer und früherer Name
             for base in (Path(os.environ.get("LOCALAPPDATA", "")),           # Windows
                          home / "Library" / "Application Support",            # macOS
                          home / ".local" / "share")]                          # Linux
    files = sorted((f for b in bases for f in glob.glob(str(b / "render" / "modell_*.stl"))), key=os.path.getmtime)
    if files:
        return Path(files[-1])
    # Ersatz: Würfel 20 mm als ASCII-STL
    p = Path("test_wuerfel.stl")
    v = [(0, 0, 0), (20, 0, 0), (20, 20, 0), (0, 20, 0), (0, 0, 20), (20, 0, 20), (20, 20, 20), (0, 20, 20)]
    f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
         (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    lines = ["solid wuerfel"]
    for a, b, c in f:
        lines += ["facet normal 0 0 0", "outer loop"] + [f"vertex {x} {y} {z}" for x, y, z in (v[a], v[b], v[c])]
        lines += ["endloop", "endfacet"]
    p.write_text("\n".join(lines + ["endsolid wuerfel"]), encoding="ascii")
    return p


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    delete_after = "--loeschen" in sys.argv
    stl = Path(args[0]) if args else default_stl()
    if not stl.exists():
        raise SystemExit(f"Datei nicht gefunden: {stl}")

    access = os.environ.get("ONSHAPE_ACCESS_KEY") or input("Onshape Access Key: ").strip()
    secret = os.environ.get("ONSHAPE_SECRET_KEY") or getpass.getpass("Onshape Secret Key (unsichtbar): ").strip()
    s = requests.Session()
    s.auth = (access, secret)
    s.headers["Accept"] = "application/json;charset=UTF-8; qs=0.09"

    print("\n1) Schlüssel prüfen …")
    info = api(s, "GET", "/users/sessioninfo").json()
    print(f"   ✓ angemeldet als: {info.get('name') or info.get('email') or info.get('id')}")

    print("2) Testdokument anlegen …")
    doc = api(s, "POST", "/documents", json={"name": f"NIT-CAD Test {time.strftime('%d.%m.%Y %H:%M')}",
                                            "isPublic": False}).json()
    did, wid = doc["id"], doc["defaultWorkspace"]["id"]
    print(f"   ✓ Dokument {did}")

    print(f"3) Hochladen und importieren: {stl.name} ({stl.stat().st_size // 1024} KB) …")
    with stl.open("rb") as fh:
        up = api(s, "POST", f"/blobelements/d/{did}/w/{wid}",
                 files={"file": (stl.name, fh, "application/octet-stream")},
                 data={"translate": "true", "storeInDocument": "false", "flattenAssemblies": "false",
                       "yAxisIsUp": "false", "unit": "millimeter", "encodedFilename": stl.name}).json()
    tid = up.get("translationId")
    if not tid:
        raise SystemExit(f"   ✗ Keine Übersetzung gestartet. Antwort: {up}")

    print("4) Warten auf Onshape …")
    state = {}
    for wait in (2, 3, 4, 6, 8, 10, 15, 20):
        time.sleep(wait)
        state = api(s, "GET", f"/translations/{tid}").json()
        print(f"   … {state.get('requestState')}")
        if state.get("requestState") != "ACTIVE":
            break
    if state.get("requestState") != "DONE":
        raise SystemExit(f"   ✗ Import fehlgeschlagen: {state.get('failureReason') or state}")
    eids = state.get("resultElementIds") or []
    if not eids:
        els = api(s, "GET", f"/documents/d/{did}/w/{wid}/elements", params={"elementType": "PARTSTUDIO"}).json()
        eids = [e["id"] for e in els if Path(stl.name).stem.lower() in e.get("name", "").lower()] or [els[-1]["id"]]
    eid = eids[0]
    print(f"   ✓ Part Studio {eid}")

    print("5) Ansicht aus Onshape holen …")
    img = api(s, "GET", f"/partstudios/d/{did}/w/{wid}/e/{eid}/shadedviews",
              params={"viewMatrix": ISO, "outputWidth": 800, "outputHeight": 600, "pixelSize": 0,
                      "edges": "show"}).json()
    out = Path("onshape_ansicht.png")
    if img.get("images"):
        out.write_bytes(base64.b64decode(img["images"][0]))
        print(f"   ✓ Bild gespeichert: {out.resolve()}")

    print("6) Masseeigenschaften (Volumen) …")
    try:
        mp = api(s, "GET", f"/partstudios/d/{did}/w/{wid}/e/{eid}/massproperties").json()
        for pid, b in (mp.get("bodies") or {}).items():
            vol = (b.get("volume") or [0])[0] * 1e9   # m³ → mm³
            print(f"   Körper {pid}: Volumen ≈ {vol / 1000:.2f} cm³")
    except SystemExit as exc:   # bei Netz-Körpern evtl. nicht verfügbar – kein Abbruch
        print(f"   (keine Masseeigenschaften: {str(exc).strip()[:200]})")

    url = f"https://cad.onshape.com/documents/{did}/w/{wid}/e/{eid}"
    print(f"\n✓ Fertig. Im Browser ansehen:\n  {url}")
    if delete_after:
        api(s, "DELETE", f"/documents/{did}")
        print("  (Testdokument wurde in den Papierkorb verschoben)")
    print(f"\nVerbrauchte API-Aufrufe: {calls}")


if __name__ == "__main__":
    main()
