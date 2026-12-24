"""Updates: Versionen vergleichen, neueste Version finden, laden und einspielen – ohne Internet."""
import hashlib
import zipfile

import pytest

import updater
from updater import Update, UpdateError


class Antwort:
    def __init__(self, status=200, headers=None, body=b"", json_data=None):
        self.status_code, self.headers, self.body, self._json = status, headers or {}, body, json_data
        self.ok = status < 400
        self.text = body.decode()

    def json(self):
        return self._json

    def raise_for_status(self):
        if not self.ok:
            raise updater.requests.HTTPError(f"HTTP {self.status_code}")

    def iter_content(self, n):
        for i in range(0, len(self.body), n):
            yield self.body[i:i + n]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.mark.parametrize("neu, alt, erwartet", [
    ("v1.2.0", "1.1.3", True), ("1.1.3", "1.1.3", False), ("v1.1.3", "1.1.3", False),
    ("1.2", "1.2.0", False), ("1.10.0", "1.9.9", True), ("1.0.9", "1.1.0", False),
    ("v2.0.0-beta", "1.9", True), ("kaputt", "1.0", False),
])
def test_versionen_vergleichen(neu, alt, erwartet):
    assert updater.is_newer(neu, alt) is erwartet


def test_art_der_installation(tmp_path):
    assert updater.install_kind(tmp_path) == "quelltext"
    (tmp_path / ".git").mkdir()
    assert updater.install_kind(tmp_path) == "git"


def test_von_der_schul_it_verteilt(tmp_path, monkeypatch):
    """verteilung.txt neben NIT-CAD.exe (MSI, opsi): keine eigene Suche nach Updates."""
    monkeypatch.setattr(updater, "FROZEN", True)
    assert updater.install_kind(tmp_path) == "installer"
    (tmp_path / "verteilung.txt").write_text("x")
    assert updater.install_kind(tmp_path) == "verteilt"

    from fenster_updates import UpdateMixin

    class Fenster(UpdateMixin):
        cfg = {"updates": "fragen"}
        updater = None                    # ein Zugriff darauf wäre ein Fehler
    monkeypatch.setattr(updater, "install_kind", lambda *_a: "verteilt")
    Fenster()._auto_update_check()


def test_adressen():
    u = Update("v1.2.0", "installer")
    assert u.version == "1.2.0"
    assert u.url.endswith("/releases/download/v1.2.0/NIT-CAD-Setup-1.2.0.exe")
    assert u.sha_url == u.url + ".sha256"
    q = Update("v1.2.0", "quelltext")
    assert q.url.endswith("/archive/refs/tags/v1.2.0.zip") and q.sha_url == ""


def test_neueste_version_ueber_die_weiterleitung(monkeypatch):
    loc = f"https://github.com/{updater.SLUG}/releases/tag/v9.0.0"
    monkeypatch.setattr(updater.requests, "head", lambda *a, **k: Antwort(302, {"Location": loc}))
    assert updater.latest_tag() == "v9.0.0"
    upd = updater.find_update("1.0.0", kind="quelltext")
    assert upd and upd.tag == "v9.0.0"
    assert updater.find_update("9.0.0", kind="quelltext") is None


def test_ohne_internet(monkeypatch):
    def offline(*a, **k):
        raise updater.requests.ConnectionError("offline")
    monkeypatch.setattr(updater.requests, "head", offline)
    monkeypatch.setattr(updater.requests, "get", offline)
    with pytest.raises(UpdateError):
        updater.find_update("1.0.0", kind="quelltext")


def test_installer_noch_nicht_gebaut(monkeypatch):
    loc = f"https://github.com/{updater.SLUG}/releases/tag/v9.0.0"
    monkeypatch.setattr(updater.requests, "head", lambda url, **k: Antwort(302, {"Location": loc})
                        if url.endswith("/latest") else Antwort(404))
    assert updater.find_update("1.0.0", kind="installer") is None


def test_laden_mit_pruefsumme(tmp_path, monkeypatch):
    daten = b"x" * 3_000_000
    sha = hashlib.sha256(daten).hexdigest()
    upd = Update("v9.0.0", "installer")
    antworten = {upd.url: Antwort(body=daten, headers={"Content-Length": str(len(daten))}),
                 upd.sha_url: Antwort(body=f"{sha}  NIT-CAD-Setup-9.0.0.exe\n".encode())}
    monkeypatch.setattr(updater.requests, "get", lambda url, **k: antworten[url])
    schritte = []
    pfad = updater.download(upd, tmp_path, lambda p, t: schritte.append(p))
    assert pfad.read_bytes() == daten and schritte[-1] == 100

    antworten[upd.sha_url] = Antwort(body=b"0" * 64)
    with pytest.raises(UpdateError, match="Prüfsumme"):
        updater.download(upd, tmp_path / "zwei")
    assert not list((tmp_path / "zwei").iterdir())        # keine halbe Datei


def _projekt(root):
    (root / "app").mkdir(parents=True)
    (root / "app" / "main.py").write_text("alt")
    (root / "app" / "version.py").write_text('VERSION = "1.0.0"')
    (root / "config.json").write_text('{"theme": "dark"}')
    (root / "tools").mkdir()
    (root / "tools" / "freecad.txt").write_text("bleibt")
    (root / "README.md").write_text("alt")


def test_dateien_ersetzen(tmp_path):
    root = tmp_path / "NIT-CAD"
    _projekt(root)
    archiv = tmp_path / "neu.zip"
    with zipfile.ZipFile(archiv, "w") as z:
        z.writestr("NIT-CAD-9.0.0/app/main.py", "neu")
        z.writestr("NIT-CAD-9.0.0/app/version.py", 'VERSION = "9.0.0"')
        z.writestr("NIT-CAD-9.0.0/app/neu.py", "neu")
        z.writestr("NIT-CAD-9.0.0/README.md", "neu")
        z.writestr("NIT-CAD-9.0.0/config.json", "{}")             # darf die eigene nie überschreiben
        z.writestr("NIT-CAD-9.0.0/tools/freecad.txt", "weg")
    n = updater.apply_source(archiv, root, tmp_path / "sicherung")
    assert n == 4
    assert (root / "app" / "main.py").read_text() == "neu"
    assert (root / "app" / "neu.py").exists()
    assert (root / "config.json").read_text() == '{"theme": "dark"}'
    assert (root / "tools" / "freecad.txt").read_text() == "bleibt"
    assert (tmp_path / "sicherung" / "app" / "main.py").read_text() == "alt"
    assert (tmp_path / "sicherung" / "README.md").read_text() == "alt"


@pytest.mark.parametrize("name", ["../boese.py", "NIT-CAD/../../boese.py"])
def test_unsichere_pfade(tmp_path, name):
    root = tmp_path / "NIT-CAD"
    _projekt(root)
    archiv = tmp_path / "boese.zip"
    with zipfile.ZipFile(archiv, "w") as z:
        z.writestr("NIT-CAD/app/main.py", "x")
        z.writestr("NIT-CAD/app/version.py", "x")
        z.writestr(name, "x")
    with pytest.raises(UpdateError):
        updater.apply_source(archiv, root)
    assert (root / "app" / "main.py").read_text() == "alt"


def test_archiv_ohne_nitcad(tmp_path):
    root = tmp_path / "NIT-CAD"
    _projekt(root)
    archiv = tmp_path / "fremd.zip"
    with zipfile.ZipFile(archiv, "w") as z:
        z.writestr("irgendwas/readme.txt", "x")
    with pytest.raises(UpdateError):
        updater.apply_source(archiv, root)
