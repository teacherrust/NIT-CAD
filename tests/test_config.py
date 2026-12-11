"""Einstellungen: Voreinstellungen ← Vorgaben der Schule ← eigene Einstellungen."""
import json

import config


def test_ohne_datei_gelten_die_voreinstellungen(tmp_path):
    cfg = config.load_config()
    assert cfg["updates"] == "fragen"
    assert cfg["chat_url"] == config.DEFAULTS["chat_url"]


def test_gespeichert_wird_nur_was_abweicht(tmp_path):
    cfg = config.load_config()
    cfg["theme"] = "dark"
    cfg["_intern"] = "nie speichern"
    config.save_config(cfg)
    data = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert data == {"theme": "dark"}
    assert config.load_config()["theme"] == "dark"


def test_vorgaben_der_schule(tmp_path, monkeypatch):
    schule, eigene = tmp_path / "schule.json", tmp_path / "eigene.json"
    schule.write_text(json.dumps({"updates": "aus", "chat_url": "https://chat.example"}), encoding="utf-8")
    eigene.write_text(json.dumps({"chat_url": "https://mein.example"}), encoding="utf-8")
    monkeypatch.setattr(config, "config_paths", lambda: (schule, eigene))
    cfg = config.load_config()
    assert cfg["updates"] == "aus"                    # Vorgabe der Schule
    assert cfg["chat_url"] == "https://mein.example"  # eigene Einstellung geht vor
    config.save_config(cfg)
    assert json.loads(eigene.read_text(encoding="utf-8")) == {"chat_url": "https://mein.example"}


def test_fehlerhafte_datei_wird_gemeldet(tmp_path):
    (tmp_path / "config.json").write_text("{ kaputt", encoding="utf-8")
    cfg = config.load_config()
    assert "_config_error" in cfg
    assert cfg["updates"] == "fragen"


def test_portable_ordner(tmp_path, monkeypatch):
    assert config.portable_dirs(tmp_path) == [config.ROOT / "tools", tmp_path / "tools"]
    monkeypatch.setattr(config, "FROZEN", True)       # installiert: zuerst der Benutzerordner
    assert config.portable_dirs(tmp_path)[0] == tmp_path / "tools"


def test_fertige_chat_adressen():
    namen = {name: url for name, url, _tip in config.CHAT_PRESETS}
    assert namen["AIS.chat"] == config.DEFAULTS["chat_url"]
    assert namen["fobizz"] == "https://app.fobizz.com/go"   # Schüler-Login von fobizz
    assert all(url.startswith("https://") for url in namen.values())
