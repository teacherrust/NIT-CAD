"""Einmaliger Umzug vom alten Namen „CAD-Werkbank“ zu „NIT-CAD“.

Übernommen werden: Einstellungen (Fenstergröße …), der Datenordner (Browser-Anmeldung, Onshape-Schlüssel,
letzte Sitzung) und der Arbeitsordner in „Dokumente“ (Verlauf, Exporte). Nichts wird gelöscht: Der alte
Datenordner bleibt als Sicherung liegen; der Arbeitsordner wird nur umbenannt, wenn es den neuen noch nicht gibt.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths
from sprache import t

ALT = "CAD-Werkbank"


def _old_data_dir(new: Path, new_name: str) -> Path:
    # Windows/Linux/macOS: …/<Organisation>/<Programm>; die Organisation heißt wie das Programm
    if new.name == new_name and new.parent.name == new_name:
        return new.parent.parent / ALT / ALT
    return new.parent / ALT


def migrate(new_name: str, cfg: dict) -> list[str]:
    done = []
    # 1. Einstellungen (Registry bzw. ini/plist)
    new_s, old_s = QSettings(), QSettings(ALT, ALT)
    if not new_s.allKeys() and old_s.allKeys():
        for k in old_s.allKeys():
            new_s.setValue(k, old_s.value(k))
        new_s.sync()
        done.append(t("Einstellungen", "Settings"))
    # 2. Datenordner (ohne Zwischenspeicher)
    new = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    old = _old_data_dir(new, new_name)
    if old.is_dir() and not new.exists():
        try:
            shutil.copytree(old, new, ignore=shutil.ignore_patterns("browser-cache", "render", "upload"))
            done.append(t("Daten", "Data"))
        except OSError:
            pass
    # 3. Arbeitsordner in „Dokumente“ (nur wenn kein eigener eingestellt ist)
    if not cfg.get("work_dir"):
        docs = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation))
        if (docs / ALT).is_dir() and not (docs / new_name).exists():
            try:
                (docs / ALT).rename(docs / new_name)
                done.append(t("Arbeitsordner", "Working folder"))
            except OSError:
                pass
    return done
