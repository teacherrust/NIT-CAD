"""Onshape-Client ohne Internet: ein nachgebautes Onshape, das sich wie das echte verhält (an Fehlern vom
12.12.2026 nachgeprüft)."""
from __future__ import annotations

import pytest

from conftest import beispiel
from onshape_client import FEATURE_RE, OnshapeClient, OnshapeError, OnshapeStore


def feature(name: str) -> str:
    return (f'FeatureScript 3132;\nimport(path : "onshape/std/geometry.fs", version : "3132.0");\n\n'
            f'annotation {{ "Feature Type Name" : "KI-Bauteil" }}\n'
            f"export const {name} = defineFeature(function(context is Context, id is Id, definition is map)\n"
            f"    precondition\n    {{\n    }}\n    {{\n    }});\n")


class Antwort:
    def __init__(self, data=None, content=b""):
        self.data, self.content = data or {}, content

    def json(self):
        return self.data


class NachgebautesOnshape(OnshapeClient):
    """Feature Studio mit Fassungen (Microversions) und Part Studio mit Features.

    Wie das echte Onshape: Ein neuer Code wird als Änderung gegenüber der mitgeschickten Fassung übernommen.
    Ist der neue Code gleich dieser alten Fassung, ändert sich nichts – auch wenn inzwischen etwas anderes darin
    steht. Ein Feature lässt sich nicht auf einen anderen Feature-Namen umstellen (HTTP 400)."""

    def __init__(self, store, inhalt: str, features: dict):
        super().__init__(store)
        self.fassungen = {"m1": inhalt}
        self.aktuell = "m1"
        self.features = dict(features)
        self.aufrufe: list[str] = []

    def call(self, method, path, *, json_body=None, params=None, files=None, data=None, raw=False):
        self.aufrufe.append(f"{method} {path.split('/e/')[-1]}")
        if "/featurestudios/" in path and method == "POST":
            alt = self.fassungen.get(json_body["sourceMicroversion"], "")
            neu = json_body["contents"]
            if neu != alt:
                self.aktuell = f"m{len(self.fassungen) + 1}"
                self.fassungen[self.aktuell] = neu
            return Antwort({"contents": self.fassungen[self.aktuell], "sourceMicroversion": self.aktuell,
                            "serializationVersion": "1.2.26"})
        if path.endswith("/featurespecs"):
            namen = FEATURE_RE.findall(self.fassungen[self.aktuell])
            return Antwort({"featureSpecs": [{"featureType": n, "namespace": "ns"} for n in namen]})
        if "/features/featureid/" in path:
            fid = path.rsplit("/", 1)[-1]
            if fid not in self.features:
                raise OnshapeError(404, "nicht gefunden")
            if method == "DELETE":
                del self.features[fid]
                return Antwort()
            if self.features[fid] != json_body["feature"]["featureType"]:
                raise OnshapeError(400, "anderer Feature-Typ")
            return Antwort({"featureState": {"featureStatus": "OK"}})
        if path.endswith("/features"):
            fid = f"F{len(self.features) + 1}"
            self.features[fid] = json_body["feature"]["featureType"]
            return Antwort({"feature": {"featureId": fid}, "featureState": {"featureStatus": "OK"}})
        if path.endswith("/stl"):
            return Antwort(content=b"solid")
        raise AssertionError(f"unerwarteter Aufruf {method} {path}")


@pytest.fixture
def store(tmp_path):
    st = OnshapeStore(tmp_path / "onshape.json")
    st.data = {"did": "d", "wid": "w", "ps_eid": "ps", "fs_eid": "fs", "std_version": "3132", "fs_ser": "1.2.26",
               "fs_mv": "m1", "feature_id": "F1"}
    return st


def test_normaler_weg_kostet_vier_aufrufe(store, tmp_path):
    onshape = NachgebautesOnshape(store, feature("kiBauteil"), {"F1": "kiBauteil"})
    r = onshape.render(feature("kiBauteil").replace("{\n    });", "{ }\n    });"), tmp_path / "a.stl")
    assert r["status"] == "OK"
    assert len(onshape.aufrufe) == 4
    assert onshape.features == {"F1": "kiBauteil"}


def test_veraenderter_stand_wird_nachgesendet(store, tmp_path):
    """Im Feature Studio steht inzwischen anderer Code (z. B. im Browser geändert); unsere letzte bekannte Fassung
    ist genau der Code, den wir jetzt wieder senden. Onshape sieht darin keine Änderung."""
    chip = beispiel("chip_onshape.fs").replace("FeatureScript 2600;", "FeatureScript 3132;").replace(
        '"2600.0"', '"3132.0"')
    name = FEATURE_RE.search(chip).group(1)
    onshape = NachgebautesOnshape(store, chip, {"F1": name})
    onshape.fassungen["m2"] = feature("kiBauteil")          # fremde Änderung
    onshape.aktuell = "m2"
    r = onshape.render(chip, tmp_path / "a.stl")
    assert r["status"] == "OK"
    assert onshape.fassungen[onshape.aktuell] == chip
    assert onshape.features == {"F1": name}
    assert store.get("fs_mv") == onshape.aktuell


def test_nie_ein_fremdes_feature(store, tmp_path):
    """Steht der gewünschte Feature-Name nicht im Feature Studio, kein anderes Feature nehmen."""
    onshape = NachgebautesOnshape(store, feature("kiBauteil"), {"F1": "kiBauteil"})
    onshape.call = lambda method, path, **kw: (Antwort({"featureSpecs": [{"featureType": "kiBauteil"}]})
                                               if path.endswith("/featurespecs") else Antwort({}))
    r = onshape.render(feature("einkaufswagenchip"), tmp_path / "a.stl")
    assert r["status"] == "COMPILE"


def test_neuer_feature_name_ersetzt_das_alte_feature(store, tmp_path):
    onshape = NachgebautesOnshape(store, feature("kiBauteil"), {"F1": "kiBauteil"})
    r = onshape.render(feature("stifthalter"), tmp_path / "a.stl")
    assert r["status"] == "OK"
    assert list(onshape.features.values()) == ["stifthalter"]          # nur noch ein Bauteil
    assert store.get("feature_id") in onshape.features
    assert any(a.startswith("DELETE") for a in onshape.aufrufe)
