"""Was hat sich am Code geändert? Vergleich zweier Fassungen, Zeile für Zeile (ohne Oberfläche).

Damit markiert der Editor nach „In CAD übernehmen“ die Zeilen, die die KI geändert hat (editor.set_changes), und das
Fenster „Unterschied“ zeigt vorher und nachher (unterschied_dialog.py). Leerzeichen am Zeilenende zählen nicht.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field

BLEIBT = 0.3           # bleibt weniger als dieser Anteil des alten Codes stehen, ist es ein neues Bauteil
_WORT = re.compile(r"\d+\.\d+|\w+|\s+|.")


@dataclass
class Zeile:
    nr: int                                       # Zeile im neuen Code, ab 0
    alt: str | None = None                        # so stand sie vorher da; None = ganz neu
    teile: list[tuple[int, int]] = field(default_factory=list)      # geänderte Stellen in der Zeile (von, bis)


@dataclass
class Vergleich:
    zeilen: list[Zeile] = field(default_factory=list)
    geloescht: list[tuple[int, list[str]]] = field(default_factory=list)   # (vor dieser neuen Zeile, alte Zeilen)

    @property
    def geaendert(self) -> int:
        return sum(z.alt is not None for z in self.zeilen)

    @property
    def neu(self) -> int:
        return sum(z.alt is None for z in self.zeilen)

    @property
    def weg(self) -> int:
        return sum(len(x) for _nr, x in self.geloescht)


def _zeilen(code: str) -> list[str]:
    return [z.rstrip() for z in code.replace("\r\n", "\n").rstrip().split("\n")]


def _teile(alt: str, neu: str) -> list[tuple[int, int]]:
    """Welche Stellen der neuen Zeile sind anders?"""
    a, b = _WORT.findall(alt), _WORT.findall(neu)
    stellen, pos = [0], 0
    for w in b:
        pos += len(w)
        stellen.append(pos)
    return [(stellen[j1], stellen[j2]) for op, _i1, _i2, j1, j2 in
            difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != "equal" and j2 > j1]


def _paare(alt: list[str], neu: list[str]) -> dict[int, int]:
    """Ersetzter Block: Welche neue Zeile gehört zu welcher alten? Gleich viele Zeilen: der Reihe nach, sonst die
    ähnlichste (in der Reihenfolge des Codes)."""
    if len(alt) == len(neu):
        return {j: j for j in range(len(neu)) if alt[j].strip() and neu[j].strip()}
    paare, ab = {}, 0
    for j, z in enumerate(neu):
        if not z.strip() or len(alt) > 80:
            continue
        beste = max(((difflib.SequenceMatcher(None, alt[i].strip(), z.strip(), autojunk=False).ratio(), -i)
                     for i in range(ab, len(alt)) if alt[i].strip()), default=(0.0, 0))
        if beste[0] >= 0.6:
            paare[j] = -beste[1]
            ab = paare[j] + 1
    return paare


def vergleiche(alt: str, neu: str) -> Vergleich | None:
    """None: nichts zu zeigen – vorher war kein Code da, alles ist gleich, oder es ist ein ganz neues Bauteil."""
    a, b = _zeilen(alt), _zeilen(neu)
    inhalt = sum(bool(z.strip()) for z in a)
    if not inhalt or a == b:
        return None
    bloecke = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    gleich = sum(bool(z.strip()) for op, i1, i2, _j1, _j2 in bloecke if op == "equal" for z in a[i1:i2])
    if gleich < BLEIBT * inhalt:
        return None
    v = Vergleich()
    for op, i1, i2, j1, j2 in bloecke:
        if op == "equal":
            continue
        paare = _paare(a[i1:i2], b[j1:j2])
        for j in range(j1, j2):
            i = paare.get(j - j1)
            if i is not None:
                v.zeilen.append(Zeile(j, a[i1 + i], _teile(a[i1 + i], b[j])))
            elif b[j].strip():
                v.zeilen.append(Zeile(j))
        benutzt = set(paare.values())
        weg = [a[i1 + i] for i in range(i2 - i1) if i not in benutzt and a[i1 + i].strip()]
        if weg:
            v.geloescht.append((j2, weg))
    return v if v.zeilen or v.geloescht else None        # nur Leerzeilen verschoben: nichts zu zeigen


def gegenueber(alt: str, neu: str, rand: int = 3) -> list[tuple[str, int, str]]:
    """Beide Fassungen als eine Liste → (Art, Zeilennummer ab 1, Text). Art: " " gleich, "-" vorher, "+" nachher,
    "…" ausgelassene gleiche Zeilen (Zeilennummer = wie viele)."""
    a, b = _zeilen(alt), _zeilen(neu)
    aus: list[tuple[str, int, str]] = []
    bloecke = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    for n, (op, i1, i2, j1, j2) in enumerate(bloecke):
        if op != "equal":
            aus += [("-", i + 1, a[i]) for i in range(i1, i2)] + [("+", j + 1, b[j]) for j in range(j1, j2)]
            continue
        vorn = 0 if n == 0 else rand
        hinten = 0 if n == len(bloecke) - 1 else rand
        lang = j2 - j1
        if lang <= vorn + hinten + 1:
            aus += [(" ", j + 1, b[j]) for j in range(j1, j2)]
        else:
            aus += [(" ", j + 1, b[j]) for j in range(j1, j1 + vorn)]
            aus.append(("…", lang - vorn - hinten, ""))
            aus += [(" ", j + 1, b[j]) for j in range(j2 - hinten, j2)]
    return aus
