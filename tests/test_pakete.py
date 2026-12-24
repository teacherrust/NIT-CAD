"""Pakete für die Schul-IT: Aufbau des opsi-Pakets und Angaben im MSI (gebaut und installiert wird beides auf GitHub)."""
import re
import sys
import tarfile
import xml.etree.ElementTree as ET

import pytest

from conftest import ROOT

sys.path.insert(0, str(ROOT / "installer"))
import build  # noqa: E402
import opsi_paket  # noqa: E402

WIX = "{http://wixtoolset.org/schemas/v4/wxs}"


@pytest.fixture
def paket(tmp_path):
    setup = tmp_path / "NIT-CAD-Setup-1.6.0.exe"
    setup.write_bytes(bytes(range(256)) * 500)
    return setup, opsi_paket.baue(setup, "1.6.0", tmp_path / "dist")


def inhalt(paket, name):
    with tarfile.open(paket) as aussen, tarfile.open(fileobj=aussen.extractfile(name)) as innen:
        return {m.name: innen.extractfile(m).read() for m in innen}


def test_opsi_aufbau(paket):
    setup, datei = paket
    assert datei.name == "nit-cad_1.6.0-1.opsi"
    assert [f.name for f in datei.parent.iterdir()] == [datei.name]                # nichts Halbes bleibt liegen
    with tarfile.open(datei) as t:
        assert t.getnames() == ["OPSI.tar.gz", "CLIENT_DATA.tar.gz"]
    control = inhalt(datei, "OPSI.tar.gz")["control"].decode("utf-8")
    assert "\nid: nit-cad\n" in control and "\nversion: 1.6.0\n" in control and "{" not in control
    client = inhalt(datei, "CLIENT_DATA.tar.gz")
    assert client[setup.name] == setup.read_bytes()
    for skript in re.findall(r"^\w+Script: (\S+)$", control, re.M):
        assert skript in client


def test_opsi_skripte(paket):
    client = inhalt(paket[1], "CLIENT_DATA.tar.gz")
    setup = client["setup.opsiscript"].decode("utf-8")
    assert r'"%ScriptPath%\NIT-CAD-Setup-1.6.0.exe"' in setup and "/ALLUSERS /VERTEILT=1" in setup
    for name in ("setup.opsiscript", "uninstall.opsiscript"):
        text = client[name].decode("utf-8")
        assert not re.search(r"\{\w+\}", text)
        assert len(re.findall(r"^\s*if ", text, re.M)) == len(re.findall(r"^\s*endif", text, re.M))
        aufgerufen = set(re.findall(r"^\s*((?:Winbatch|Files)_\w+)\s*$", text, re.M))
        assert aufgerufen == set(re.findall(r"^\[((?:Winbatch|Files)_\w+)\]$", text, re.M))
        definiert = set(re.findall(r"^DefVar (\$\w+\$)", text, re.M))
        assert set(re.findall(r"\$\w+\$", text)) == definiert


def test_opsi_version(tmp_path):
    with pytest.raises(ValueError):
        opsi_paket.baue(tmp_path / "x.exe", "1.6 beta", tmp_path)


def test_msi_angaben():
    paket = ET.parse(ROOT / "installer" / "nitcad.wxs").getroot().find(WIX + "Package")
    # Nie ändern: Sonst erkennt Windows die ältere Version nicht und installiert NIT-CAD doppelt
    assert paket.get("UpgradeCode") == "{C2763CB8-0A43-4DCA-83B1-BD4CDBE4A75D}"
    assert paket.get("Scope") == "perMachine" and paket.get("Version") == "$(Version)"
    # Das MSI erkennt die Setup-Version an deren Eintrag in der Registry
    app_id = re.search(r"^AppId=\{(\{[^}]+\})", (ROOT / "installer" / "nitcad.iss").read_text("utf-8-sig"), re.M).group(1)
    suche = next(paket.iter(WIX + "RegistrySearch"))
    assert suche.get("Key").endswith(app_id + "_is1")
    assert re.fullmatch(r"\d+\.\d+\.\d+", build.version())                         # mehr vergleicht Windows Installer nicht


def test_setup_und_msi_legen_verteilung_txt_ab():
    assert (ROOT / "installer" / "verteilung.txt").is_file()
    iss = (ROOT / "installer" / "nitcad.iss").read_text("utf-8-sig")
    assert 'Source: "verteilung.txt"; DestDir: "{app}"; Flags: ignoreversion; Check: IstVerteilt' in iss
    assert r"$(Installer)\verteilung.txt" in (ROOT / "installer" / "nitcad.wxs").read_text("utf-8")
