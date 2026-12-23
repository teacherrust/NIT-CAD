"""Startet OpenSCAD / PythonSCAD / FreeCAD / SolidCraft im Hintergrund und wertet die Ausgabe aus."""
from __future__ import annotations

import json
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, Signal

import solidcraft
from config import IS_WIN, NO_WINDOW, ToolInfo
from sprache import kuerzel, t


@dataclass
class RenderResult:
    ok: bool
    lang: str
    code: str = ""
    source: str = ""                  # Herkunft: Chat, Editor, Parameter, Verlauf ...
    stl_path: Path | None = None
    step_path: Path | None = None        # FreeCAD: STEP für Onshape / andere CAD-Programme
    fcstd_path: Path | None = None       # FreeCAD: Dokument zum Weiterarbeiten
    onshape_url: str = ""
    log: str = ""
    errors: list = field(default_factory=list)     # [(zeile|None, text)]
    warnings: list = field(default_factory=list)   # [(zeile|None, text)]
    echos: list = field(default_factory=list)
    seconds: float = 0.0
    tool_label: str = ""
    cancelled: bool = False

    def summary(self) -> str:
        if self.ok:
            return t(f"Berechnet in {self.seconds:.1f} s", f"Built in {self.seconds:.1f} s")
        if self.errors:
            line, msg = self.errors[0]
            return (t(f"Zeile {line}: {msg}", f"Line {line}: {msg}") if line else msg)
        return t("Unbekannter Fehler", "Unknown error")


# ------------------------------------------------------------ Auswertung

_SCAD_LOC = re.compile(r"\s+in file [^,]*?, line (\d+)\s*$")
_PY_LOC = re.compile(r'File "(?:<string>|[^"]*modell\.py)", line (\d+)')

HINTS = [
    ("top level object is empty",
     t("Es wurde kein Körper erzeugt. (OpenSCAD: wird das Modul auch aufgerufen? "
       "PythonSCAD: fehlt show(...)?)",
       "No body was created. (OpenSCAD: is the module actually called? PythonSCAD: is show(...) missing?)")),
    ("not a 3D object",
     t("Das Ergebnis ist nur 2D. Für einen Körper z. B. linear_extrude(height=...) verwenden.",
       "The result is only 2D. To get a body, use e.g. linear_extrude(height=...).")),
    ("syntax error", t("Syntaxfehler – oft fehlt ein ; oder eine Klammer.",
                       "Syntax error – often a ; or a bracket is missing.")),
    ("does not support child modules", t("Vermutlich fehlt ein ; am Ende der Zeile.",
                                         "There is probably a ; missing at the end of the line.")),
    ("FreeCADGui", t("In NIT-CAD läuft FreeCAD ohne Oberfläche – FreeCADGui nicht verwenden.",
                     "FreeCAD runs without its window in NIT-CAD – do not use FreeCADGui.")),
    ("BRep_API: command not done", t("Die Boolesche Operation ist fehlgeschlagen (Körper berühren sich nur oder sind ungültig).",
                                     "The Boolean operation failed (the bodies only touch or are invalid).")),
    ("No module named 'openscad'", t("Das ist PythonSCAD-Code – bitte den Reiter PythonSCAD verwenden.",
                                     "This is PythonSCAD code – please use the PythonSCAD tab.")),
]


def _hint_for(text: str) -> str:
    low = text.lower()
    for key, hint in HINTS:
        if key.lower() in low:
            return hint
    return ""


_FC_NOISE = re.compile(r"^(\(C\) 2001|FreeCAD is free|FreeCAD \d|Recompute\.*|saving\.*|\*{3,}|\*+ |"
                       r"\*\* WorkSession|Step File Name)")


def clean_freecad_log(log: str) -> str:
    """Fortschrittsbalken und Banner von freecadcmd entfernen."""
    log = re.sub(r"\(\s*\d+\s*%\)", "", log)
    keep = []
    for line in log.splitlines():
        s = line.strip()
        if s and not _FC_NOISE.match(s):
            keep.append(line.rstrip())
    return "\n".join(keep)


def parse_log(log: str, lang: str) -> tuple[list, list, list]:
    errors, warnings, echos = [], [], []
    lines = log.splitlines()
    py_line = None
    for i, raw in enumerate(lines):
        line = raw.strip()
        if not line:
            continue
        if line.startswith(("ECHO:", "INFO:")):
            echos.append(line[5:].strip())
            continue
        m = _PY_LOC.search(line)
        if m:
            py_line = int(m.group(1))
            continue
        if line.startswith(("ERROR:", "WARNING:")) or (
                lang in ("python", "freecad") and re.match(r"^[A-Za-z_][\w.]*(Error|Exception)\b.*:", line)):
            loc = _SCAD_LOC.search(line)
            ln = int(loc.group(1)) if loc else None
            text = _SCAD_LOC.sub("", line)
            if text.startswith("ERROR:"):
                errors.append((ln, text[6:].strip()))
            elif text.startswith("WARNING:"):
                warnings.append((ln, text[8:].strip()))
            else:  # Python-Exception
                errors.append((py_line, text))
            continue
        if "top level object is empty" in line.lower() or "not a 3d object" in line.lower():
            if not errors:
                errors.append((None, line))
    # verständliche Hinweise ergänzen
    out = []
    for ln, msg in errors:
        hint = _hint_for(msg)
        out.append((ln, f"{msg}  →  {hint}" if hint else msg))
    return out, warnings, echos


# ------------------------------------------------------------ Renderer

class Renderer(QObject):
    started = Signal(str)            # Beschreibung
    finished = Signal(object)        # RenderResult

    def __init__(self, render_dir: Path, parent=None):
        super().__init__(parent)
        self.render_dir = render_dir
        self.render_dir.mkdir(parents=True, exist_ok=True)
        self.openscad = ToolInfo("openscad")
        self.pythonscad = ToolInfo("pythonscad")
        self.freecad = ToolInfo("freecad")
        self.solidcraft = ToolInfo("solidcraft")
        self.extra_args = {"openscad": [], "pythonscad": []}
        self.solidcraft_allow_files = False
        self.timeout_s = 120
        self.include_dir: str = ""
        self._proc: QProcess | None = None
        self._job = 0
        self._job_info: dict = {}
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._on_timeout)

    # -- Werkzeuge
    def set_tools(self, openscad: ToolInfo, pythonscad: ToolInfo, freecad: ToolInfo | None = None,
                  solidcraft_tool: ToolInfo | None = None):
        self.openscad, self.pythonscad = openscad, pythonscad
        if freecad is not None:
            self.freecad = freecad
        if solidcraft_tool is not None:
            self.solidcraft = solidcraft_tool

    def tool_for(self, lang: str) -> ToolInfo | None:
        if lang == "python":
            return self.pythonscad if self.pythonscad.ok else None
        if lang == "freecad":
            return self.freecad if self.freecad.ok else None
        if lang == "solidcraft":
            return self.solidcraft if self.solidcraft.ok else None
        # .scad: das schnellere Programm (Manifold) bevorzugen; PythonSCAD rechnet .scad ebenso
        cands = [t for t in (self.openscad, self.pythonscad) if t.ok]
        cands.sort(key=lambda t: (not t.manifold, t.kind != "openscad"))
        return cands[0] if cands else None

    @property
    def busy(self) -> bool:
        return self._proc is not None

    # -- Ablauf
    def render(self, code: str, lang: str, source: str = "Editor"):
        self.cancel(silent=True)
        self._job += 1
        job = self._job
        tool = self.tool_for(lang)
        if tool is None:
            need = {"python": "PythonSCAD", "freecad": "FreeCAD", "solidcraft": "SolidCraft"}.get(
                lang, t("OpenSCAD oder PythonSCAD", "OpenSCAD or PythonSCAD"))
            self.finished.emit(RenderResult(False, lang, code, source, errors=[
                (None, t(f"{need} wurde nicht gefunden. Pfad in den Einstellungen (⚙) eintragen.",
                         f"{need} was not found. Enter its path in the settings (⚙)."))]))
            return

        lines: list[int] = []
        if lang == "solidcraft":
            # vorab prüfen: JSON-Fehler und gesperrte Befehle melden, ohne SolidCraft zu starten
            script, lines, problem = solidcraft.prepare(code, self.solidcraft_allow_files)
            if problem:
                self.finished.emit(RenderResult(False, lang, code, source, errors=[problem]))
                return
            run_code = json.dumps(script, ensure_ascii=False, indent=1)
        else:
            run_code = code
        src = self.render_dir / {"python": "modell.py", "freecad": "modell_freecad.py",
                                 "solidcraft": "modell_solidcraft.json"}.get(lang, "modell.scad")
        src.write_text(run_code, encoding="utf-8")
        resfile = self.render_dir / "ergebnis_solidcraft.json"
        if lang == "solidcraft":
            resfile.unlink(missing_ok=True)
        # eigene Dateinamen je Reiter, damit beim Umschalten das letzte Modell erhalten bleibt
        out = self.render_dir / f"modell_{lang}_{job}.stl"
        step = self.render_dir / f"modell_{lang}_{job}.step"
        fcstd = self.render_dir / f"modell_{lang}_{job}.FCStd"
        for pattern in (f"modell_{lang}_*.stl", f"modell_{lang}_*.step", f"modell_{lang}_*.FCStd",
                        f"modell_{lang}_*.FCBak"):
            for old in self.render_dir.glob(pattern):
                try:
                    if old not in (out, step, fcstd):
                        old.unlink()
                except OSError:
                    pass  # evtl. gerade noch in der Ansicht geladen

        env = QProcessEnvironment.systemEnvironment()
        if lang == "freecad":
            for var in ("PYTHONHOME", "PYTHONPATH", "__PYVENV_LAUNCHER__", "VIRTUAL_ENV"):
                env.remove(var)
            env.insert("NITCAD_LANG", kuerzel())
            env.insert("CADWB_SRC", str(src))
            env.insert("CADWB_STL", str(out))
            env.insert("CADWB_STEP", str(step))
            env.insert("CADWB_FCSTD", str(fcstd))
            args = list(self.extra_args.get("freecad", [])) + [str(Path(__file__).with_name("freecad_runner.py"))]
        elif lang == "solidcraft":
            # solidcraft-cli run skript.json --out a.stl --out a.step; Fehler mit Schrittnummer in --json-out
            # --quiet: keine Hinweise zur Dreiecksqualität beim Export; Parameter-Warnungen bleiben
            args = ["run", str(src), "--results", "--json-out", str(resfile), "--param-check", "warn", "--quiet",
                    "--chord", solidcraft.CHORD_MM, "--out", str(out), "--out", str(step)] + list(self.extra_args.get("solidcraft", []))
        else:
            args = ["-o", str(out)]
            if tool.has_export_format:
                args += ["--export-format", "binstl"]
            args += list(tool.args) + list(self.extra_args.get(tool.kind, [])) + [str(src)]
        if self.include_dir:
            env.insert("OPENSCADPATH", self.include_dir)

        proc = QProcess(self)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        proc.setWorkingDirectory(str(self.render_dir))
        proc.setProcessEnvironment(env)
        proc.finished.connect(lambda code_, status, j=job: self._on_finished(j))
        proc.errorOccurred.connect(lambda err, j=job: self._on_error(j, err))
        self._proc = proc
        self._job_info = {"job": job, "lang": lang, "code": code, "source": source,
                          "out": out, "step": step, "fcstd": fcstd, "t0": time.perf_counter(),
                          "tool": tool.label, "cancelled": False, "lines": lines, "resfile": resfile,
                          "commands": script["commands"] if lang == "solidcraft" else []}
        self.started.emit(tool.label)
        proc.start(tool.path, list(tool.prefix) + args)
        self._timer.start(int(self.timeout_s * 1000))

    def cancel(self, silent: bool = False):
        proc = self._proc
        if proc is None:
            return
        self._timer.stop()
        self._job_info["cancelled"] = True
        self._proc = None
        pid = proc.processId()
        if IS_WIN and pid and self._job_info.get("lang") == "solidcraft":
            # solidcraft-cli.exe startet solidcraft.exe --cli: ganzen Prozessbaum beenden
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True, creationflags=NO_WINDOW)
        try:
            proc.finished.disconnect()
            proc.errorOccurred.disconnect()
        except (RuntimeError, TypeError):
            pass
        proc.kill()
        proc.waitForFinished(2000)
        proc.deleteLater()
        if not silent:
            info = self._job_info
            self.finished.emit(RenderResult(False, info["lang"], info["code"], info["source"],
                                            errors=[(None, t("Berechnung abgebrochen.", "Build cancelled."))],
                                            cancelled=True))

    def _on_timeout(self):
        info = dict(self._job_info)
        self.cancel(silent=True)
        self.finished.emit(RenderResult(False, info.get("lang", "scad"), info.get("code", ""),
                                        info.get("source", ""), errors=[
            (None, t(f"Abgebrochen nach {self.timeout_s} s – das Modell ist zu aufwendig",
                     f"Cancelled after {self.timeout_s} s – the model is too complex") +
             (t(" (z. B. $fn verkleinern, minkowski() vermeiden).", " (e.g. reduce $fn, avoid minkowski()).") if info.get("lang") in ("scad", "python") else "."))]))

    def _on_error(self, job: int, err):
        if job != self._job or self._proc is None:
            return
        if err == QProcess.ProcessError.FailedToStart:
            info = self._job_info
            self._timer.stop()
            self._proc.deleteLater()
            self._proc = None
            self.finished.emit(RenderResult(False, info["lang"], info["code"], info["source"],
                                            errors=[(None, t(f"Programm konnte nicht gestartet werden: {info['tool']}",
                                                             f"The program could not be started: {info['tool']}"))]))

    def _on_finished(self, job: int):
        if job != self._job or self._proc is None:
            return
        self._timer.stop()
        proc, self._proc = self._proc, None
        info = self._job_info
        log = bytes(proc.readAll().data()).decode("utf-8", "replace")
        proc.deleteLater()
        if info["lang"] == "freecad":
            log = clean_freecad_log(log)
        out: Path = info["out"]
        if info["lang"] == "solidcraft":
            try:
                result_text = info["resfile"].read_text(encoding="utf-8")
            except OSError:
                result_text = ""
            errors, warnings, echos = solidcraft.parse_run(log, result_text, info["lines"], info["commands"])
        else:
            errors, warnings, echos = parse_log(log, info["lang"])
        # Fehler „hinter dem Dateiende“ (z. B. fehlende Klammer) der letzten Codezeile zuordnen
        last = max(1, len(info["code"].rstrip().splitlines()))
        errors = [(min(ln, last) if ln else ln, msg) for ln, msg in errors]
        warnings = [(min(ln, last) if ln else ln, msg) for ln, msg in warnings]
        ok = out.exists() and out.stat().st_size > 84
        if ok and errors:
            # Fehler, aber trotzdem Geometrie → als Warnungen behandeln
            warnings = errors + warnings
            errors = []
        if not ok and not errors:
            tail = [l for l in log.strip().splitlines() if l.strip()][-3:]
            text = " / ".join(tail) or t("Keine Geometrie erzeugt.", "No geometry was created.")
            errors = [(None, solidcraft._hint(text) if info["lang"] == "solidcraft" else text)]
        self.finished.emit(RenderResult(
            ok=ok, lang=info["lang"], code=info["code"], source=info["source"],
            stl_path=out if ok else None, log=log, errors=errors, warnings=warnings,
            step_path=info["step"] if ok and info["step"].exists() else None,
            fcstd_path=info["fcstd"] if ok and info["fcstd"].exists() else None,
            echos=echos, seconds=time.perf_counter() - info["t0"], tool_label=info["tool"]))
