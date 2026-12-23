"""FEM (Finite-Elemente-Methode) für die Oberstufe: Werkstoffe, Kräfte, Wärme und der Start von FreeCAD.

Gerechnet wird mit FreeCAD (Gmsh vernetzt, CalculiX löst) auf der STEP-Datei des letzten Modells –
deshalb geht FEM in den Reitern, die echte Flächen liefern: FreeCAD und SolidCraft.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, Signal

from config import ToolInfo
from sprache import kuerzel, t

FEM_MODES = ("freecad", "solidcraft")
RUNNER = Path(__file__).with_name("fem_runner.py")


@dataclass(frozen=True)
class Werkstoff:
    name: str
    E: float        # Elastizitätsmodul in N/mm²
    nu: float       # Querkontraktionszahl
    rho: float      # Dichte in kg/m³
    R: float        # Streckgrenze (Metalle) bzw. Zugfestigkeit (Kunststoffe, Holz) in N/mm²
    R_name: str
    k: float        # Wärmeleitfähigkeit in W/(m·K)
    alpha: float    # Längenausdehnung in 1/K
    c: float        # spezifische Wärmekapazität in J/(kg·K)
    t_weich: float = 0      # ab hier wird das Teil weich, in °C (0: im Unterricht kein Thema)
    hinweis: str = ""
    sicher: float = 1.5     # empfohlene Sicherheit (3D-Druck und Holz streuen stärker: 2)


_DRUCK = t("gedruckte Teile sind quer zu den Schichten deutlich schwächer",
           "printed parts are clearly weaker across the layers")
_ZUG, _STRECK = t("Zugfestigkeit", "tensile strength"), t("Streckgrenze", "yield strength")

# Richtwerte für den Unterricht (Datenblätter schwanken; 3D-Druck-Teile sind schwächer als das Material)
WERKSTOFFE = [
    Werkstoff(t("PLA (3D-Druck)", "PLA (3D print)"), 3500, 0.36, 1240, 50, _ZUG, 0.13, 68e-6, 1800, 55, _DRUCK, 2.0),
    Werkstoff(t("PETG (3D-Druck)", "PETG (3D print)"), 2100, 0.38, 1270, 45, _ZUG, 0.2, 60e-6, 1200, 70, _DRUCK, 2.0),
    Werkstoff(t("ABS (3D-Druck)", "ABS (3D print)"), 2200, 0.35, 1040, 40, _ZUG, 0.17, 90e-6, 1400, 95, _DRUCK, 2.0),
    Werkstoff(t("Baustahl S235", "Structural steel S235"), 210000, 0.30, 7850, 235, _STRECK, 50, 12e-6, 480),
    Werkstoff("Aluminium EN AW-6060", 70000, 0.33, 2700, 150, _STRECK, 200, 23e-6, 900),
    Werkstoff(t("Messing CuZn39Pb3", "Brass CuZn39Pb3"), 97000, 0.35, 8470, 250, _STRECK, 120, 21e-6, 380),
    Werkstoff(t("Holz, Fichte (längs zur Faser)",
                "Wood, spruce (along the grain)"), 11000, 0.30, 470, 40, t("Festigkeit", "strength"), 0.22, 4e-6, 1600, 0,
              t("stark vereinfacht: Holz verhält sich quer zur Faser ganz anders",
                "greatly simplified: wood behaves very differently across the grain"), 2.0),
]

# Was berechnet wird: Anzeige-Text, Kennung im Auftrag
ANALYSEN = [
    (t("Festigkeit (Kräfte)", "Strength (forces)"), "static"),
    (t("Eigenfrequenzen (Schwingung)", "Natural frequencies (vibration)"), "modal"),
    (t("Wärme (Temperatur)", "Heat (temperature)"), "thermal"),
]

# Anzeige-Text, Richtung (None = senkrecht in die Fläche drücken)
RICHTUNGEN = [
    (t("↓ nach unten (−Z)", "↓ downwards (−Z)"), [0, 0, -1]),
    (t("↑ nach oben (+Z)", "↑ upwards (+Z)"), [0, 0, 1]),
    (t("→ nach rechts (+X)", "→ to the right (+X)"), [1, 0, 0]),
    (t("← nach links (−X)", "← to the left (−X)"), [-1, 0, 0]),
    (t("↗ nach hinten (+Y)", "↗ to the back (+Y)"), [0, 1, 0]),
    (t("↙ nach vorne (−Y)", "↙ to the front (−Y)"), [0, -1, 0]),
    (t("⊥ senkrecht auf die Fläche drücken", "⊥ press at right angles onto the face"), None),
]

# Wärmequelle: Anzeige-Text, Kennung im Auftrag, Einheit
WAERMEARTEN = [
    (t("feste Temperatur", "fixed temperature"), "temp", " °C"),
    (t("Heizleistung", "heating power"), "power", " W"),
]

# Kühlung aller nicht gewählten Flächen: Anzeige-Text, Wärmeübergang in W/(m²·K)
KUEHLUNGEN = [
    (t("ruhende Luft (10 W/m²K)", "still air (10 W/m²K)"), 10),
    (t("Lüfter (50 W/m²K)", "fan (50 W/m²K)"), 50),
    (t("fließendes Wasser (1000 W/m²K)", "flowing water (1000 W/m²K)"), 1000),
    (t("keine Kühlung", "no cooling"), 0),
]

LASTEN_MAX = 6          # mehr Kräfte bzw. Wärmequellen werden unübersichtlich
EIGENFORMEN = 6


@dataclass
class Last:
    """Eine Kraft (wert in N, art = Zeile in RICHTUNGEN) oder Wärmequelle (wert in °C oder W, art = Zeile in WAERMEARTEN)."""
    wert: float = 50.0
    art: int = 0
    flaechen: set = field(default_factory=set)


@dataclass
class Aufgabe:
    """Alles, was zu einer FEM-Rechnung eingestellt ist."""
    analyse: str = "static"
    fixed: set = field(default_factory=set)
    kraefte: list = field(default_factory=list)
    waerme: list = field(default_factory=list)
    umgebung: float = 20.0
    kuehlung: float = 10.0
    werkstoff: Werkstoff = WERKSTOFFE[0]
    netz: str = "mittel"

    @property
    def lasten(self) -> list:
        return {"static": self.kraefte, "thermal": self.waerme}.get(self.analyse, [])

    def fehlt(self) -> str:
        """Was für die Rechnung noch fehlt, als Satz ("" = vollständig)."""
        gewaehlt = [x for x in self.lasten if x.flaechen]
        if self.analyse == "static":
            if not self.fixed and not gewaehlt:
                return t("Bitte zuerst die Einspannung (📌) und die Kraftfläche (➜) im 3D-Bild anklicken.",
                         "Please click the fixed faces (📌) and the load faces (➜) in the 3D view first.")
            if not self.fixed:
                return t("Es fehlt noch die Einspannung (📌).", "Still missing: the fixed faces (📌).")
            if not gewaehlt:
                return t("Es fehlt noch die Kraftfläche (➜).", "Still missing: the load faces (➜).")
        if self.analyse == "thermal":
            if not gewaehlt:
                return t("Bitte zuerst die warme Fläche (🔥) im 3D-Bild anklicken.",
                         "Please click the warm face (🔥) in the 3D view first.")
            if not self.kuehlung and all(WAERMEARTEN[x.art][1] == "power" for x in gewaehlt):
                return t("Die Wärme kann nirgends abfließen. Bitte eine Kühlung wählen oder eine zweite Fläche mit "
                         "fester Temperatur hinzufügen (＋).",
                         "The heat has nowhere to go. Please choose a type of cooling or add a second face with a "
                         "fixed temperature (＋).")
        return ""

    def auftrag(self) -> dict:
        """Der Teil des Auftrags für fem_runner.py, der von den Einstellungen abhängt."""
        w = self.werkstoff
        d = {"analysis": self.analyse, "fixed": sorted(self.fixed), "mesh": self.netz,
             "material": {"name": w.name, "E": w.E, "nu": w.nu, "rho": w.rho, "k": w.k, "alpha": w.alpha, "c": w.c}}
        if self.analyse == "static":
            d["loads"] = [{"faces": sorted(x.flaechen), "force": x.wert, "direction": RICHTUNGEN[x.art][1]}
                          for x in self.kraefte if x.flaechen]
        elif self.analyse == "thermal":
            d["heat"] = [{"faces": sorted(x.flaechen), "kind": WAERMEARTEN[x.art][1], "value": x.wert}
                         for x in self.waerme if x.flaechen]
            d.update(ambient=self.umgebung, film=self.kuehlung)
        else:
            d["modes"] = EIGENFORMEN
        return d


NETZE = [(t("grob (schnell)", "coarse (fast)"), "grob"), (t("mittel", "medium"), "mittel"),
         (t("fein (genauer, langsamer)", "fine (more precise, slower)"), "fein")]


def kill_tree(proc: QProcess):
    """FreeCAD samt Gmsh/CalculiX beenden – die Kinder überleben sonst ein einfaches kill()."""
    pid = proc.processId()
    if pid:
        try:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, timeout=10,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            else:
                subprocess.run(["pkill", "-KILL", "-P", str(pid)], capture_output=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass
    proc.kill()


class FemRunner(QObject):
    """Startet fem_runner.py in freecadcmd – für die Flächenwahl (faces) oder die Rechnung (solve)."""
    started = Signal(str)                 # mode
    finished = Signal(str, bool, str, object)   # mode, ok, Meldung, Ergebnis (Pfad bzw. dict)

    def __init__(self, render_dir: Path, parent=None):
        super().__init__(parent)
        self.render_dir = render_dir
        self.work = render_dir / "fem"
        self.timeout_s = 600
        self._proc: QProcess | None = None
        self._job: dict = {}
        self._n = 0
        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(lambda: self.cancel(timeout=True))

    @property
    def busy(self) -> bool:
        return self._proc is not None

    def faces(self, tool: ToolInfo, step: Path, key: str):
        self._n += 1
        out = self.render_dir / f"fem_flaechen_{key}_{self._n}.json"
        self._start(tool, {"mode": "faces", "step": str(step), "faces_out": str(out)}, out)

    def solve(self, tool: ToolInfo, step: Path, key: str, aufgabe: Aufgabe, fcstd: Path | None):
        self._n += 1
        out = self.render_dir / f"fem_ergebnis_{key}_{self._n}.json"
        ccx = self.work / "ccx"
        ccx.mkdir(parents=True, exist_ok=True)
        for old in ccx.glob("*"):
            try:
                old.unlink()
            except OSError:
                pass
        job = {"mode": "solve", "step": str(step), "work_dir": str(ccx), "result_out": str(out),
               "fcstd_out": str(fcstd) if fcstd else "", **aufgabe.auftrag()}
        self._start(tool, job, out)

    def _start(self, tool: ToolInfo, job: dict, out: Path):
        self.cancel(silent=True)
        self.work.mkdir(parents=True, exist_ok=True)
        mode = job["mode"]
        for old in self.render_dir.glob(f"fem_{'flaechen' if mode == 'faces' else 'ergebnis'}_*.json"):
            try:
                old.unlink()
            except OSError:
                pass
        jf = self.work / f"auftrag_{mode}.json"
        jf.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
        env = QProcessEnvironment.systemEnvironment()
        for var in ("PYTHONHOME", "PYTHONPATH", "__PYVENV_LAUNCHER__", "VIRTUAL_ENV"):
            env.remove(var)
        env.insert("NITCAD_FEM_JOB", str(jf))
        env.insert("NITCAD_LANG", kuerzel())
        proc = QProcess(self)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        proc.setWorkingDirectory(str(self.work))
        proc.setProcessEnvironment(env)
        proc.finished.connect(lambda *_: self._done())
        proc.errorOccurred.connect(lambda err: self._failed(err))
        self._proc = proc
        self._job = {"mode": mode, "out": out, "t0": time.perf_counter()}
        self.started.emit(mode)
        proc.start(tool.path, list(tool.prefix) + [str(RUNNER)])
        self._timer.start(self.timeout_s * 1000)

    def cancel(self, silent: bool = False, timeout: bool = False):
        proc, self._proc = self._proc, None
        self._timer.stop()
        if proc is None:
            return
        try:
            proc.finished.disconnect()
            proc.errorOccurred.disconnect()
        except (RuntimeError, TypeError):
            pass
        kill_tree(proc)
        proc.waitForFinished(2000)
        proc.deleteLater()
        if not silent:
            self.finished.emit(self._job.get("mode", ""), False,
                               t("Abgebrochen nach ",
                                 "Cancelled after ") + f"{self.timeout_s} s." if timeout else t("Abgebrochen.",
                                                                                              "Cancelled."), None)

    def _failed(self, err):
        if err == QProcess.ProcessError.FailedToStart and self._proc is not None:
            self.cancel(silent=True)
            self.finished.emit(self._job.get("mode", ""), False,
                               t("FreeCAD konnte nicht gestartet werden.", "FreeCAD could not be started."), None)

    def _done(self):
        proc, self._proc = self._proc, None
        self._timer.stop()
        if proc is None:
            return
        log = bytes(proc.readAll().data()).decode("utf-8", "replace")
        proc.deleteLater()
        mode, out = self._job["mode"], self._job["out"]
        errors = [ln[6:].strip() for ln in log.splitlines() if ln.startswith("ERROR:")]
        if not out.exists():
            if not errors:
                tail = [ln for ln in log.splitlines() if ln.strip()][-4:]
                errors = [" / ".join(tail) or t("Kein Ergebnis.", "No result.")]
            msg = errors[0]
            if "ccx" in msg.lower() and "not found" in msg.lower() or "binary" in msg.lower():
                msg += t(" – In dieser FreeCAD-Installation fehlt CalculiX (ccx).",
                         " – CalculiX (ccx) is missing in this FreeCAD installation.")
            self.finished.emit(mode, False, msg, None)
            return
        if mode == "faces":
            self.finished.emit(mode, True, "", out)
            return
        try:
            data = json.loads(out.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            self.finished.emit(mode, False, t(f"Ergebnis nicht lesbar: {exc}", f"Result not readable: {exc}"), None)
            return
        data["path"] = str(out)
        data["seconds_total"] = time.perf_counter() - self._job["t0"]
        self.finished.emit(mode, True, "", data)
