"""Das ganze Fenster einmal starten (python app/main.py --selbsttest) – ohne CAD-Programme und Internet."""
import os
import subprocess
import sys

import pytest

from conftest import APP


@pytest.mark.skipif(os.environ.get("NITCAD_OHNE_FENSTER") == "1", reason="NITCAD_OHNE_FENSTER=1")
def test_selbsttest():
    r = subprocess.run([sys.executable, str(APP / "main.py"), "--selbsttest"], capture_output=True, text=True,
                       timeout=180, encoding="utf-8", errors="replace")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Selbsttest OK" in r.stdout
