"""Slicer finden (ohne echte Registry und ohne echte Programme) und richtig starten."""
import os

import pytest

import slicer
from slicer import Slicer


def programm(pfad):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_bytes(b"")
    pfad.chmod(0o755)
    return str(pfad)


@pytest.fixture
def windows(tmp_path, monkeypatch):
    """Ein nachgebautes „C:\\Program Files“ im Testordner, Registry zum Ausfüllen."""
    pf = tmp_path / "Program Files"
    pf.mkdir()
    eintraege = []
    monkeypatch.setattr(slicer, "IS_WIN", True)
    monkeypatch.setattr(slicer, "IS_MAC", False)
    monkeypatch.setattr(slicer, "_windows_basen", lambda: [str(pf)])
    monkeypatch.setattr(slicer, "_registry_eintraege", lambda: eintraege)
    return pf, eintraege


@pytest.mark.parametrize("name, key", [
    ("UltiMaker Cura 5.14.0", "cura"), ("Ultimaker Cura 4.13.1", "cura"),
    ("Creality Print 7.3", "crealityprint"), ("Creality Print 6.0", "crealityprint"),
    ("CrealityPrint", "crealityprint"), ("Creality Slicer 4.8.2", "crealityslicer"),
    ("FlashPrint 5", "flashprint"), ("Orca-Flashforge", "orcaflashforge"), ("OrcaSlicer 2.3.0", "orcaslicer"),
    ("Snapmaker Orca", "snapmakerorca"), ("Bambu Studio", "bambustudio"), ("BambuStudio", "bambustudio"),
    ("PrusaSlicer 2.9.2", "prusaslicer"), ("PrusaSlicer-2.8.1+linux-x64-GTK3.AppImage", "prusaslicer"),
    ("AnycubicSlicerNext", "anycubic"), ("QIDI Studio 2.0", "qidistudio"), ("ideaMaker 5.1", "ideamaker"),
    ("Microsoft Edge", None), ("Securata Backup", None), ("Accurate Viewer", None),
    ("Windows-Treiberpaket - Zhejiang Flashforge 3D Technology Co., Ltd (WinUSB) 3D Printer", None),
])
def test_namen_erkennen(name, key):
    b = slicer._bekannt_fuer(name)
    assert (b.key if b else None) == key


def test_pfad_aus_registry_wert():
    assert slicer._pfad_aus('"C:\\A B\\x.exe",0') == "C:\\A B\\x.exe"
    assert slicer._pfad_aus("C:\\A B\\x.exe,0") == "C:\\A B\\x.exe"
    assert slicer._pfad_aus("C:\\A B\\x.exe") == "C:\\A B\\x.exe"
    assert slicer._pfad_aus("") == ""


def test_windows_registry(windows):
    """So sieht es auf einem echten Schulrechner aus: drei Cura-Versionen, Creality Print, FlashPrint."""
    pf, reg = windows
    for v in ("5.12.0", "5.14.0", "5.13.0"):
        exe = programm(pf / f"UltiMaker Cura {v}" / "UltiMaker-Cura.exe")
        reg.append({"DisplayName": f"UltiMaker Cura {v}", "DisplayVersion": v, "DisplayIcon": exe})
    creality = programm(pf / "Creality" / "Creality Print 7.0" / "CrealityPrint.exe")
    programm(pf / "Creality" / "Creality Print 7.0" / "Uninstall.exe")
    reg.append({"DisplayName": "Creality Print 7.3", "DisplayVersion": "7.3.0", "DisplayIcon": creality})
    flash = programm(pf / "FlashForge" / "FlashPrint 5" / "FlashPrint.exe")
    reg.append({"DisplayName": "FlashPrint 5", "DisplayVersion": "5.8.7",
                "InstallLocation": str(pf / "FlashForge" / "FlashPrint 5") + os.sep})
    reg.append({"DisplayName": "Windows-Treiberpaket - Zhejiang Flashforge 3D Technology Co., Ltd (WinUSB)",
                "DisplayIcon": "C:\\PROGRA~1\\DIFX\\dpinst_amd64.exe,0"})
    reg.append({"DisplayName": "Microsoft Edge", "DisplayIcon": "C:\\x\\msedge.exe,0"})

    gefunden = slicer.finde()
    assert [s.key for s in gefunden] == ["cura", "crealityprint", "flashprint"]
    cura, cp, fp = gefunden
    assert cura.version == "5.14.0" and "5.14.0" in cura.pfad
    assert cp.pfad == creality and cp.name == "Creality Print"
    assert fp.pfad == flash


def test_windows_ohne_registry(windows, monkeypatch):
    """Portable oder ohne Eintrag in der Programmliste: die üblichen Ordner werden durchsucht."""
    pf, _reg = windows

    def kaputt():
        raise OSError("kein Zugriff")
    monkeypatch.setattr(slicer, "_registry_eintraege", kaputt)
    programm(pf / "Prusa3D" / "PrusaSlicer" / "prusa-slicer.exe")
    programm(pf / "Bambu Studio" / "bambu-studio.exe")
    programm(pf / "FlashForge" / "FlashPrint 5" / "FlashPrint.exe")
    programm(pf / "Creality" / "Creality Print 6.0" / "CrealityPrint.exe")
    assert [s.key for s in slicer.finde()] == ["prusaslicer", "bambustudio", "crealityprint", "flashprint"]


def test_linux(tmp_path, monkeypatch):
    monkeypatch.setattr(slicer, "IS_WIN", False)
    monkeypatch.setattr(slicer, "IS_MAC", False)
    befehle = {"cura": "/usr/bin/cura", "flatpak": "/usr/bin/flatpak"}
    monkeypatch.setattr(slicer.shutil, "which", lambda cmd: befehle.get(cmd))
    monkeypatch.setattr(slicer, "_flatpak_installiert", lambda k: k == "com.bambulab.BambuStudio")
    monkeypatch.setattr(slicer, "APPIMAGE_ORTE", (str(tmp_path),))
    programm(tmp_path / "PrusaSlicer-2.9.2+linux-x64-GTK3.AppImage")
    programm(tmp_path / "Rechner.AppImage")
    gefunden = {s.key: s for s in slicer.finde()}
    assert set(gefunden) == {"prusaslicer", "cura", "bambustudio"}
    assert gefunden["bambustudio"].befehl("/x/m.stl") == ["flatpak", "run", "--file-forwarding",
                                                          "com.bambulab.BambuStudio", "@@", "/x/m.stl", "@@"]
    assert gefunden["prusaslicer"].befehl("/x/m.stl")[1] == "/x/m.stl"


def test_mac(tmp_path, monkeypatch):
    monkeypatch.setattr(slicer, "IS_WIN", False)
    monkeypatch.setattr(slicer, "IS_MAC", True)
    apps = [tmp_path / n for n in ("UltiMaker Cura.app", "FlashPrint 5.app", "CrealityPrint.app", "Safari.app")]
    for a in apps:
        a.mkdir()
    monkeypatch.setattr(slicer.glob, "glob",
                        lambda muster: [str(a) for a in apps] if muster.endswith(os.path.join("Applications", "*.app"))
                        and muster.startswith("/Applications") else [])
    gefunden = slicer.finde()
    assert [s.key for s in gefunden] == ["cura", "crealityprint", "flashprint"]
    assert gefunden[0].befehl("/x/m.stl") == ["open", "-a", str(apps[0]), "/x/m.stl"]


def test_standard_und_eigenes(tmp_path):
    cura = Slicer("cura", "UltiMaker Cura", "/c.exe")
    flash = Slicer("flashprint", "FlashPrint", "/f.exe")
    assert slicer.standard([cura, flash], "") is cura                  # nichts gewählt: der erste
    assert slicer.standard([cura, flash], "flashprint") is flash
    assert slicer.standard([cura, flash], "bambustudio") is cura       # gewählter fehlt hier
    assert slicer.standard([cura, flash], slicer.SYSTEM) is None       # Standardprogramm des Systems
    assert slicer.standard([], "") is None
    exe = programm(tmp_path / "FlashPrint.exe")
    s = slicer.standard([cura], slicer.EIGENES, exe)
    assert s.key == slicer.EIGENES and s.name == "FlashPrint" and s.pfad == exe
    assert slicer.standard([cura], slicer.EIGENES, str(tmp_path / "fehlt.exe")) is cura


def test_oeffne(monkeypatch, tmp_path):
    aufrufe = []

    class Popen:
        def __init__(self, cmd, **kw):
            aufrufe.append((cmd, kw))
    monkeypatch.setattr(slicer.subprocess, "Popen", Popen)
    exe = programm(tmp_path / "Cura" / "UltiMaker-Cura.exe")
    slicer.oeffne(Slicer("cura", "UltiMaker Cura", exe), tmp_path / "teil.stl")
    cmd, kw = aufrufe[0]
    assert cmd == [exe, str(tmp_path / "teil.stl")]
    assert kw["cwd"] == str(tmp_path / "Cura")
    assert kw["stdin"] is slicer.subprocess.DEVNULL
