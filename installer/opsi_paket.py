"""opsi-Paket für die Schul-IT:  python installer/opsi_paket.py dist/NIT-CAD-Setup-<version>.exe

opsi (https://opsi.org) ist eine Open-Source-Softwareverteilung. Auf dem opsi-Server spielt man das Paket ein mit
    opsi-cli package install nit-cad_<version>-1.opsi       (älter: opsi-package-manager -i …)
Danach lässt sich NIT-CAD auf den Clients installieren, aktualisieren und entfernen.

Im Paket steckt die Setup-Datei; die Skripte rufen sie still auf. Für Vorgaben der Schule kommt eine config.json auf dem
Server in den Ordner des Produkts (/var/lib/opsi/depot/nit-cad/): Sie wird bei jeder Installation mitkopiert.

Gebraucht wird nur Python, kein opsi. Aufbau des Pakets: ein tar mit OPSI.tar.gz (Beschreibung) und CLIENT_DATA.tar.gz.
"""
from __future__ import annotations

import io
import re
import sys
import tarfile
import time
from pathlib import Path

PRODUKT = "nit-cad"
PAKET = 1                       # Nummer des Pakets zur selben Version von NIT-CAD
APP_ID = "{8E0B7C52-4F6A-4C1E-9A57-2D1F3B6C9E41}_is1"        # wie AppId in nitcad.iss

CONTROL = """[Package]
version: {paket}
depends:

[Product]
type: localboot
id: {produkt}
name: NIT-CAD
description: Konstruieren mit KI: NIT-CAD verbindet einen KI-Chat mit FreeCAD, PythonSCAD, SolidCraft und Onshape. Für den Unterricht, MIT-Lizenz, https://github.com/teacherrust/NIT-CAD
advice: Vorgaben der Schule: config.json in den Ordner dieses Produkts auf dem Server legen. Updates meldet NIT-CAD dann nicht selbst.
version: {version}
priority: 0
licenseRequired: False
productClasses:
setupScript: setup.opsiscript
uninstallScript: uninstall.opsiscript
updateScript:
alwaysScript:
onceScript:
customScript:
userLoginScript:

[ProductProperty]
type: unicode
name: desktopicon
multivalue: False
editable: False
description: Symbol auf dem Desktop anlegen?
values: ["ja", "nein"]
default: ["nein"]
"""

SETUP = r"""encoding=utf8

[Actions]
requiredOpsiscriptVersion >= "4.12.3.6"

DefVar $Setup$
DefVar $Ziel$
DefVar $Aufgaben$
DefVar $ExitCode$

Set $Setup$ = "%ScriptPath%\{setup}"
Set $Ziel$ = "%ProgramFiles64Dir%\NIT-CAD"
Set $Aufgaben$ = ""

if GetProductProperty("desktopicon", "nein") = "ja"
	Set $Aufgaben$ = '/TASKS="desktopicon"'
endif

if not(HasMinimumSpace("%SystemDrive%", "1000 MB"))
	LogError "Zu wenig Platz auf %SystemDrive%: NIT-CAD braucht etwa 1 GB."
	isFatalError "Zu wenig Platz"
endif

Message "NIT-CAD {version} wird installiert ..."
Winbatch_install
Set $ExitCode$ = getLastExitCode
if not($ExitCode$ = "0")
	LogError "Die Installation von NIT-CAD ist fehlgeschlagen (Rückgabewert " + $ExitCode$ + ")."
	isFatalError "Installation fehlgeschlagen: " + $ExitCode$
endif

if FileExists("%ScriptPath%\config.json")
	comment "Vorgaben der Schule"
	Files_vorgaben
endif

[Winbatch_install]
"$Setup$" /SP- /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /ALLUSERS /VERTEILT=1 $Aufgaben$

[Files_vorgaben]
copy "%ScriptPath%\config.json" "$Ziel$"
"""

UNINSTALL = r"""encoding=utf8

[Actions]
requiredOpsiscriptVersion >= "4.12.3.6"

DefVar $Ziel$
DefVar $Entfernen$
DefVar $ExitCode$

Set $Ziel$ = "%ProgramFiles64Dir%\NIT-CAD"
Set $Entfernen$ = $Ziel$ + "\unins000.exe"

Message "NIT-CAD wird entfernt ..."
if FileExists($Entfernen$)
	Winbatch_uninstall
	Set $ExitCode$ = getLastExitCode
	if not($ExitCode$ = "0")
		LogError "Das Entfernen von NIT-CAD ist fehlgeschlagen (Rückgabewert " + $ExitCode$ + ")."
		isFatalError "Entfernen fehlgeschlagen: " + $ExitCode$
	endif
else
	comment "NIT-CAD ist nicht installiert."
endif

if FileExists($Ziel$ + "\config.json")
	Files_vorgaben_entfernen
endif

[Winbatch_uninstall]
"$Entfernen$" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART

[Files_vorgaben_entfernen]
del -f "$Ziel$\config.json"
"""


def _tar(ziel, dateien: list[tuple[str, bytes | Path]], modus: str) -> None:
    """Dateien (Name, Inhalt oder Quelldatei) in ein tar schreiben, mit neutralen Besitzern und Rechten."""
    with tarfile.open(fileobj=ziel, mode=modus, format=tarfile.GNU_FORMAT) as tar:
        for name, inhalt in dateien:
            info = tarfile.TarInfo(name)
            info.mode, info.mtime = 0o644, int(time.time())
            info.uname = info.gname = "root"
            if isinstance(inhalt, Path):
                info.size = inhalt.stat().st_size
                with inhalt.open("rb") as f:
                    tar.addfile(info, f)
            else:
                info.size = len(inhalt)
                tar.addfile(info, io.BytesIO(inhalt))


def baue(setup: Path, version: str, ordner: Path) -> Path:
    """Das Paket nit-cad_<version>-1.opsi aus der Setup-Datei bauen."""
    if not re.fullmatch(r"[A-Za-z0-9.]{1,32}", version):
        raise ValueError(f"opsi erlaubt in Versionen nur Buchstaben, Ziffern und Punkte: {version}")
    werte = {"{version}": version, "{paket}": str(PAKET), "{produkt}": PRODUKT, "{setup}": setup.name}

    def text(vorlage: str) -> bytes:
        for marke, wert in werte.items():
            vorlage = vorlage.replace(marke, wert)
        return vorlage.encode("utf-8")

    ordner.mkdir(parents=True, exist_ok=True)
    ziel = ordner / f"{PRODUKT}_{version}-{PAKET}.opsi"
    client = ordner / (ziel.name + ".teil")          # die Setup-Datei ist groß: nicht im Speicher packen
    try:
        beschreibung = io.BytesIO()
        _tar(beschreibung, [("control", text(CONTROL))], "w:gz")
        with client.open("wb") as f:
            _tar(f, [("setup.opsiscript", text(SETUP)), ("uninstall.opsiscript", text(UNINSTALL)), (setup.name, setup)],
                 "w:gz")
        with ziel.open("wb") as f:
            _tar(f, [("OPSI.tar.gz", beschreibung.getvalue()), ("CLIENT_DATA.tar.gz", client)], "w")
    finally:
        client.unlink(missing_ok=True)
    return ziel


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    setup = Path(sys.argv[1])
    m = re.fullmatch(r"NIT-CAD-Setup-(.+)\.exe", setup.name)
    if not m or not setup.is_file():
        sys.exit(f"Das ist keine Setup-Datei von NIT-CAD: {setup}")
    print(baue(setup, m.group(1), setup.parent))


if __name__ == "__main__":
    main()
