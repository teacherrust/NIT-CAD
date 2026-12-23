"""Sicherheitsprüfung für Python-Code aus dem Chat."""
import pytest

from conftest import beispiel
from sicherheit import scan_python


@pytest.mark.parametrize("datei", ["chip_pythonscad.py", "chip_freecad.py", "balken_freecad.py"])
def test_beispiele_sind_unauffaellig(datei):
    assert scan_python(beispiel(datei)) == []


@pytest.mark.parametrize("zeile", [
    "import os",
    "import subprocess",
    "from shutil import rmtree",
    "os.system('del *')",
    "open('C:/datei.txt', 'w')",
    "eval(text)",
    "__import__('os')",
    "import requests",
    "urlopen('http://example.com')",
    "from socket import socket",
    "s = socket.create_connection(('example.com', 80))",
    "s.connect(('example.com', 80))",
])
def test_auffaellige_befehle(zeile):
    funde = scan_python("import Part\n" + zeile + "\n")
    assert funde and funde[0][0] == 2


@pytest.mark.parametrize("zeile", ["def socket(d, h):", "teil = socket(12, 20)", "result = connect(arm, base)"])
def test_englische_cad_woerter_sind_erlaubt(zeile):
    assert scan_python("import Part\n" + zeile + "\n") == []


def test_kommentare_zaehlen_nicht():
    assert scan_python("# import os\nimport Part  # open( egal\n") == []
