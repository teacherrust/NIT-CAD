"""Installer für Windows bauen:  python installer/build.py

Vorher einmal:  python -m pip install -r requirements-build.txt   und Inno Setup 6 (https://jrsoftware.org)

Schritte:
  1. Tests (python -m pytest)
  2. PyInstaller: dist/NIT-CAD/NIT-CAD.exe mit Python und allen Paketen
  3. Selbsttest der fertigen NIT-CAD.exe (--selbsttest)
  4. Inno Setup: dist/NIT-CAD-Setup-<version>.exe und die Prüfsumme dazu (.sha256)

Optionen: --ohne-tests  --ohne-installer (nur Schritt 2 und 3)
Die Version kommt aus app/version.py. Auf GitHub baut .github/workflows/installer.yml dasselbe für jede
veröffentlichte Version und hängt den Installer an.
"""
from __future__ import annotations

import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"


def version() -> str:
    text = (ROOT / "app" / "version.py").read_text(encoding="utf-8")
    return re.search(r'^VERSION\s*=\s*"([^"]+)"', text, re.M).group(1)


def step(text: str):
    print(f"\n=== {text}", flush=True)


def run(cmd: list[str], **kw):
    print("  " + " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT, **kw)


def version_info(v: str) -> Path:
    """Versionsangaben für NIT-CAD.exe (Eigenschaften → Details)."""
    nums = tuple(int(x) for x in re.findall(r"\d+", v)[:4])
    nums = nums + (0,) * (4 - len(nums))
    BUILD.mkdir(exist_ok=True)
    path = BUILD / "version_info.txt"
    strings = {"CompanyName": "Volker Rust", "FileDescription": "NIT-CAD – Konstruieren mit KI",
               "FileVersion": v, "InternalName": "NIT-CAD", "LegalCopyright": "© 2026 Volker Rust · MIT-Lizenz",
               "OriginalFilename": "NIT-CAD.exe", "ProductName": "NIT-CAD", "ProductVersion": v}
    table = ", ".join(f"StringStruct({k!r}, {s!r})" for k, s in strings.items())
    path.write_text(
        "VSVersionInfo(\n"
        f"  ffi=FixedFileInfo(filevers={nums}, prodvers={nums}, mask=0x3f, flags=0x0, OS=0x40004,\n"
        "                    fileType=0x1, subtype=0x0, date=(0, 0)),\n"
        f"  kids=[StringFileInfo([StringTable('040704B0', [{table}])]),\n"
        "        VarFileInfo([VarStruct('Translation', [1031, 1200])])]\n"
        ")\n", encoding="utf-8")
    return path


def find_iscc() -> str:
    if os.environ.get("ISCC"):
        return os.environ["ISCC"]
    pats = [os.path.join(os.environ.get(v, ""), "Inno Setup *", "ISCC.exe")
            for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    pats.append(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Inno Setup *", "ISCC.exe"))
    found = sorted(f for p in pats if p.strip("\\/") for f in glob.glob(p))
    if found:
        return found[-1]
    if shutil.which("iscc"):
        return shutil.which("iscc")
    sys.exit("Inno Setup (ISCC.exe) wurde nicht gefunden: https://jrsoftware.org/isdl.php – "
             "oder den Pfad in der Umgebungsvariablen ISCC angeben.")


def main():
    if sys.platform != "win32":
        sys.exit("Der Installer wird unter Windows gebaut.")
    args = set(sys.argv[1:])
    v = version()
    print(f"NIT-CAD {v}")

    if "--ohne-tests" not in args:
        step("Tests")
        run([sys.executable, "-m", "pytest", "-q"])

    step("PyInstaller")
    version_info(v)
    shutil.rmtree(DIST / "NIT-CAD", ignore_errors=True)
    run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--distpath", str(DIST),
         "--workpath", str(BUILD / "pyinstaller"), str(ROOT / "installer" / "nitcad.spec")])
    exe = DIST / "NIT-CAD" / "NIT-CAD.exe"
    size = sum(f.stat().st_size for f in exe.parent.rglob("*") if f.is_file()) / 2**20
    print(f"  {exe} ({size:.0f} MB)")

    step("Selbsttest der fertigen NIT-CAD.exe")
    log = BUILD / "selbsttest.txt"
    log.unlink(missing_ok=True)
    r = subprocess.run([str(exe), "--selbsttest"], timeout=300, env={**os.environ, "NITCAD_SELBSTTEST_LOG": str(log)})
    report = log.read_text(encoding="utf-8").strip() if log.exists() else "(kein Bericht)"
    print("  " + report.replace("\n", "\n  "))
    if r.returncode != 0:
        sys.exit(f"Selbsttest fehlgeschlagen (Rückgabewert {r.returncode}).")

    if "--ohne-installer" in args:
        return
    step("Inno Setup")
    run([find_iscc(), f"/DVersion={v}", f"/DSourceDir={DIST / 'NIT-CAD'}", f"/DOutputDir={DIST}",
         str(ROOT / "installer" / "nitcad.iss")])
    setup = DIST / f"NIT-CAD-Setup-{v}.exe"
    sha = hashlib.sha256(setup.read_bytes()).hexdigest()
    (DIST / (setup.name + ".sha256")).write_text(f"{sha}  {setup.name}\n", encoding="ascii")
    print(f"\nFertig: {setup} ({setup.stat().st_size / 2**20:.0f} MB)\nSHA-256: {sha}")


if __name__ == "__main__":
    main()
