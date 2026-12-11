"""FEM (Finite-Elemente-Methode) für die Oberstufe: Werkstoffe, Kraftrichtungen und der Start von FreeCAD.

Gerechnet wird mit FreeCAD (Gmsh vernetzt, CalculiX löst) auf der STEP-Datei des letzten Modells –
deshalb geht FEM in den Reitern, die echte Flächen liefern: FreeCAD und SolidCraft.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, Signal

from config import ToolInfo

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
    hinweis: str = ""


# Richtwerte für den Unterricht (Datenblätter schwanken; 3D-Druck-Teile sind schwächer als das Material)
WERKSTOFFE = [
    Werkstoff("PLA (3D-Druck)", 3500, 0.36, 1240, 50, "Zugfestigkeit",
              "gedruckte Teile sind quer zu den Schichten deutlich schwächer"),
    Werkstoff("PETG (3D-Druck)", 2100, 0.38, 1270, 45, "Zugfestigkeit",
              "gedruckte Teile sind quer zu den Schichten deutlich schwächer"),
    Werkstoff("ABS (3D-Druck)", 2200, 0.35, 1040, 40, "Zugfestigkeit",
              "gedruckte Teile sind quer zu den Schichten deutlich schwächer"),
    Werkstoff("Baustahl S235", 210000, 0.30, 7850, 235, "Streckgrenze"),
    Werkstoff("Aluminium EN AW-6060", 70000, 0.33, 2700, 150, "Streckgrenze"),
    Werkstoff("Messing CuZn39Pb3", 97000, 0.35, 8470, 250, "Streckgrenze"),
    Werkstoff("Holz, Fichte (längs zur Faser)", 11000, 0.30, 470, 40, "Festigkeit",
              "stark vereinfacht: Holz verhält sich quer zur Faser ganz anders"),
]

# Anzeige-Text, Richtung (None = senkrecht in die Fläche drücken)
RICHTUNGEN = [
    ("↓ nach unten (−Z)", [0, 0, -1]),
    ("↑ nach oben (+Z)", [0, 0, 1]),
    ("→ nach rechts (+X)", [1, 0, 0]),
    ("← nach links (−X)", [-1, 0, 0]),
    ("↗ nach hinten (+Y)", [0, 1, 0]),
    ("↙ nach vorne (−Y)", [0, -1, 0]),
    ("⊥ senkrecht auf die Fläche drücken", None),
]

NETZE = [("grob (schnell)", "grob"), ("mittel", "mittel"), ("fein (genauer, langsamer)", "fein")]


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

    def solve(self, tool: ToolInfo, step: Path, key: str, fixed, load, force: float, direction,
              werkstoff: Werkstoff, netz: str, fcstd: Path | None):
        self._n += 1
        out = self.render_dir / f"fem_ergebnis_{key}_{self._n}.json"
        ccx = self.work / "ccx"
        ccx.mkdir(parents=True, exist_ok=True)
        for old in ccx.glob("*"):
            try:
                old.unlink()
            except OSError:
                pass
        job = {"mode": "solve", "step": str(step), "fixed": sorted(fixed), "load": sorted(load),
               "force": force, "direction": direction, "mesh": netz, "work_dir": str(ccx),
               "material": {"name": werkstoff.name, "E": werkstoff.E, "nu": werkstoff.nu, "rho": werkstoff.rho},
               "result_out": str(out), "fcstd_out": str(fcstd) if fcstd else ""}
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
                               "Abgebrochen nach " + f"{self.timeout_s} s." if timeout else "Abgebrochen.", None)

    def _failed(self, err):
        if err == QProcess.ProcessError.FailedToStart and self._proc is not None:
            self.cancel(silent=True)
            self.finished.emit(self._job.get("mode", ""), False, "FreeCAD konnte nicht gestartet werden.", None)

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
                errors = [" / ".join(tail) or "Kein Ergebnis."]
            msg = errors[0]
            if "ccx" in msg.lower() and "not found" in msg.lower() or "binary" in msg.lower():
                msg += " – In dieser FreeCAD-Installation fehlt CalculiX (ccx)."
            self.finished.emit(mode, False, msg, None)
            return
        if mode == "faces":
            self.finished.emit(mode, True, "", out)
            return
        try:
            data = json.loads(out.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            self.finished.emit(mode, False, f"Ergebnis nicht lesbar: {exc}", None)
            return
        data["path"] = str(out)
        data["seconds_total"] = time.perf_counter() - self._job["t0"]
        self.finished.emit(mode, True, "", data)
