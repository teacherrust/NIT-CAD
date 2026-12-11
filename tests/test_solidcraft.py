"""SolidCraft-Skripte: großzügiges JSON und gesperrte Datei-Befehle."""
from conftest import beispiel
from solidcraft import lenient, looks_like_script, prepare


def test_beispiel_ist_gueltig():
    script, lines, problem = prepare(beispiel("chip_solidcraft.json"))
    assert problem is None
    assert script["commands"]
    assert len(lines) == len(script["commands"])


def test_kommentare_und_kommas_am_ende():
    text = '{"commands": [ // Kommentar\n {"command": "solid.box", "params": {"length": 10,},},\n]}'
    script, _lines, problem = prepare(text)
    assert problem is None
    assert script["commands"][0]["params"] == {"length": 10}
    assert lenient(text).count("\n") == text.count("\n")     # Zeilennummern bleiben gleich


def test_datei_befehle_sind_gesperrt():
    text = '{"commands": [{"command": "file.export", "params": {"path": "C:/x.stl"}}]}'
    script, _lines, problem = prepare(text)
    assert script is None and "gesperrt" in problem[1]
    script, _lines, problem = prepare(text, allow_files=True)
    assert problem is None


def test_fehlerhaftes_json_meldet_zeile():
    script, _lines, problem = prepare('{"commands": [\n {"command": "solid.box" "params": {}}\n]}')
    assert script is None and problem[0] == 2


def test_erkennung():
    assert looks_like_script(beispiel("chip_solidcraft.json"))
    assert not looks_like_script('{"name": "kein Skript"}')
