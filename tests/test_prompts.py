"""Textbausteine für den KI-Chat."""
import prompts
from codeutil import extract_code


def test_erklaer_mir_das():
    text = prompts.explain_report("w = cube([10, 20, 5])", "python", 7, 7)
    assert "Zeile 7" in text and "PythonSCAD" in text
    assert "```python\nw = cube([10, 20, 5])\n```" in text
    assert "keinen neuen Code" in text


def test_mehrere_zeilen_mit_schwerpunkt():
    text = prompts.explain_report("a = 1\nb = 2\n", "python", 3, 4, focus="b")
    assert "Zeilen 3 bis 4" in text and "besonders dieser Teil: b" in text


def test_fehlermeldung_ohne_eingerueckte_zeilen():
    """Eingerückte Folgezeilen würden im Chat ein Codeblock ohne Sprache – daran stürzt AIS.chat ab."""
    from types import SimpleNamespace
    res = SimpleNamespace(errors=[(9, "Cannot resolve\n\n    fCuboidd\n\tat line 9")], warnings=[(0, "a\n    b")])
    text = prompts.error_report(res, "onshape")
    assert "- Zeile 9: Cannot resolve fCuboidd at line 9" in text
    assert "- Warnung: a b" in text
    assert not any(z.startswith(("    ", "\t")) for z in text.splitlines())


def test_codebloecke_immer_mit_sprache():
    for lang, text in prompts.START.items():
        assert "MIT Sprachangabe" in text, lang
    assert "```python\nshow(cube(5))\n```" in prompts.code_report("show(cube(5))", "python")
    assert "```featurescript\nx\n```" in prompts.explain_report("x", "onshape", 1, 1)


def test_dialogpartner_kennen_die_regel():
    import lehrer_vorlagen
    for name in ("freecad", "onshape", "pythonscad", "solidcraft"):
        text = lehrer_vorlagen.instruktionen(name)
        assert "nie Code, der nur durch Einrücken abgesetzt ist" in text, name
        assert "„Hier kommt mein aktueller Code:“" in text, name
        assert len(text) <= lehrer_vorlagen.GRENZEN["Instruktionen"], name


def test_openscad_uebersetzen():
    text = prompts.translate_openscad("cube([10, 20, 5]);\n")
    assert text.endswith("```openscad\ncube([10, 20, 5]);\n```\n")
    assert "from openscad import *" in text and "PythonSCAD" in text and "Bereit" not in text


def test_start_anweisungen_fuer_alle_reiter():
    assert set(prompts.START) == {"python", "freecad", "onshape", "solidcraft"}
    # Das Beispiel in der Onshape-Anweisung muss als Code erkannt werden
    assert extract_code(prompts.START["onshape"])
