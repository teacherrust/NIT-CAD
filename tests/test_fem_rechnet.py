"""FEM mit dem echten FreeCAD, verglichen mit der Rechnung von Hand. Ohne FreeCAD (z. B. auf GitHub) übersprungen.

Geprüft wird ein Stahlstab 100 × 10 × 10 mm. Alle Aufträge laufen nebeneinander, je drei auf einmal."""
from __future__ import annotations

import json
import math
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from config import find_tool

FREECAD = find_tool("freecad", os.environ.get("NITCAD_TEST_FREECAD", ""))
pytestmark = pytest.mark.skipif(not FREECAD.ok, reason="FreeCAD fehlt")

RUNNER = Path(__file__).resolve().parent.parent / "app" / "fem_runner.py"
E, NU, RHO, K, ALPHA = 210000.0, 0.3, 7850.0, 50.0, 12e-6
STAHL = {"name": "Stahl", "E": E, "nu": NU, "rho": RHO, "k": K, "alpha": ALPHA, "c": 480}
L, B = 100.0, 10.0
UNTEN, HINTEN = [0, 0, -1], [0, 1, 0]


def auftraege(links, rechts):
    def kraft(n, richtung):
        return {"faces": [rechts], "force": n, "direction": richtung}

    def waerme(flaeche, art, wert):
        return {"faces": [flaeche], "kind": art, "value": wert}
    return {
        "eine Kraft": {"analysis": "static", "fixed": [links], "loads": [kraft(100, UNTEN)]},
        "zwei Kräfte": {"analysis": "static", "fixed": [links], "loads": [kraft(60, UNTEN), kraft(40, UNTEN)]},
        "schräg": {"analysis": "static", "fixed": [links], "loads": [kraft(60, UNTEN), kraft(80, HINTEN)]},
        "eingespannt": {"analysis": "modal", "fixed": [links], "modes": 4},
        "frei": {"analysis": "modal", "fixed": [], "modes": 4},
        "Leitung": {"analysis": "thermal", "heat": [waerme(links, "temp", 100), waerme(rechts, "temp", 20)]},
        "Heizleistung": {"analysis": "thermal", "heat": [waerme(links, "power", 10), waerme(rechts, "temp", 20)]},
        "Kühlrippe": {"analysis": "thermal", "heat": [waerme(links, "power", 5)], "film": 50, "ambient": 20},
        "Wärmespannung": {"analysis": "thermal", "fixed": [links, rechts], "ambient": 20,
                          "heat": [waerme(links, "temp", 120), waerme(rechts, "temp", 120)]},
        "kein Abfluss": {"analysis": "thermal", "heat": [waerme(links, "power", 5)], "film": 0},
    }


def _freecad(skript: Path, **env):
    return subprocess.run([FREECAD.path, *FREECAD.prefix, str(skript)], capture_output=True, timeout=180,
                          env={**os.environ, "NITCAD_LANG": "de", **env},
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.decode("utf-8", "replace")


@pytest.fixture(scope="module")
def ergebnis(tmp_path_factory):
    ordner = tmp_path_factory.mktemp("fem")
    step = ordner / "stab.step"
    (ordner / "stab.py").write_text(f"import Part, os\nPart.makeBox({L}, {B}, {B}).exportStep({str(step)!r})\nos._exit(0)\n",
                                    encoding="utf-8")
    _freecad(ordner / "stab.py")

    def rechne(name, auftrag):
        d = ordner / name.replace(" ", "_")
        (d / "ccx").mkdir(parents=True)
        auftrag = {"mode": "solve", "step": str(step), "material": STAHL, "mesh": "mittel", "work_dir": str(d / "ccx"),
                   "faces_out": str(d / "e.json"), "result_out": str(d / "e.json"), **auftrag}
        (d / "auftrag.json").write_text(json.dumps(auftrag), encoding="utf-8")
        log = _freecad(RUNNER, NITCAD_FEM_JOB=str(d / "auftrag.json"))
        return json.loads((d / "e.json").read_text(encoding="utf-8")) if (d / "e.json").exists() else log

    flaechen = rechne("Flächen", {"mode": "faces"})["faces"]
    x = [f["c"][0] for f in flaechen]
    jobs = auftraege(x.index(min(x)), x.index(max(x)))
    with ThreadPoolExecutor(3) as pool:
        return dict(zip(jobs, pool.map(rechne, jobs, jobs.values())))


def _summe(ergebnis, name):
    assert isinstance(ergebnis[name], dict), ergebnis[name][-1500:]
    return ergebnis[name]["summary"]


def _durchbiegung(n):
    return n * L ** 3 / (3 * E * B ** 4 / 12)


def test_eine_kraft(ergebnis):
    s = _summe(ergebnis, "eine Kraft")
    assert s["u_max"] == pytest.approx(_durchbiegung(100), rel=0.02)
    assert s["vm_max"] == pytest.approx(100 * L / (B ** 3 / 6), rel=0.05)


def test_mehrere_kraefte_addieren_sich(ergebnis):
    assert _summe(ergebnis, "zwei Kräfte")["u_max"] == pytest.approx(_summe(ergebnis, "eine Kraft")["u_max"], rel=0.01)
    # 60 N nach unten und 80 N nach hinten auf derselben Fläche wirken wie 100 N schräg
    assert _summe(ergebnis, "schräg")["u_max"] == pytest.approx(_durchbiegung(100), rel=0.02)


def _biegefrequenz(beiwert):
    steif = math.sqrt(E * 1e6 * (B / 1000) ** 4 / 12 / (RHO * (B / 1000) ** 2))
    return beiwert ** 2 / (2 * math.pi) * steif / (L / 1000) ** 2


def test_eigenfrequenz_eingespannt(ergebnis):
    f = _summe(ergebnis, "eingespannt")["freqs"]
    assert len(f) == 4 and f == sorted(f)
    assert f[0] == pytest.approx(_biegefrequenz(1.8751), rel=0.03)
    assert f[1] == pytest.approx(f[0], rel=0.01), "Quadratischer Querschnitt: zwei gleiche Richtungen"
    U = ergebnis["eingespannt"]["modes"][0]["U"]
    gross = max(math.hypot(*U[i:i + 3]) for i in range(0, len(U), 3))
    assert gross == pytest.approx(1, abs=0.01)


def test_eigenfrequenz_frei_schwebend(ergebnis):
    f = _summe(ergebnis, "frei")["freqs"]
    assert len(f) == 4, "die sechs Bewegungen des ganzen Teils zählen nicht"
    assert f[0] == pytest.approx(_biegefrequenz(4.7300), rel=0.06)


def test_waermeleitung(ergebnis):
    _summe(ergebnis, "Leitung")
    e = ergebnis["Leitung"]
    for x, temp in zip(e["P"][::3], e["temp"]):
        assert temp == pytest.approx(100 - 80 * x / L, abs=0.2)
    assert "S" not in e, "ohne Einspannung gibt es keine Wärmespannung"


def test_heizleistung(ergebnis):
    # ΔT = P·l / (k·A)
    assert _summe(ergebnis, "Heizleistung")["t_max"] == pytest.approx(20 + 10 * 0.1 / (K * 1e-4), rel=0.01)


def test_kuehlrippe(ergebnis):
    h, umfang, flaeche = 50, 4 * B / 1000, (B / 1000) ** 2
    m = math.sqrt(h * umfang / (K * flaeche))
    laenge = L / 1000 + flaeche / umfang      # die Stirnfläche kühlt mit
    warm = 5 / (math.sqrt(h * umfang * K * flaeche) * math.tanh(m * laenge))
    assert _summe(ergebnis, "Kühlrippe")["t_max"] == pytest.approx(20 + warm, rel=0.02)


def test_waermespannung(ergebnis):
    _summe(ergebnis, "Wärmespannung")
    e = ergebnis["Wärmespannung"]
    mitte = [s for x, s in zip(e["P"][::3], e["S"]) if abs(x - L / 2) < 6]
    # Die Einspannung verhindert an den Enden auch das Breiterwerden: beim kurzen Stab knapp 3 % mehr als E·α·ΔT
    assert mitte and sum(mitte) / len(mitte) == pytest.approx(1.03 * E * ALPHA * 100, rel=0.02)


def test_waerme_ohne_abfluss_wird_gemeldet(ergebnis):
    assert "nirgends abfließen" in ergebnis["kein Abfluss"]
