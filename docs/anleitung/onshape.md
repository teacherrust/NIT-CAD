**Anleitung:** [Übersicht](README.md) · [Einrichtung](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · Onshape · [FEM](fem.md) · [Aufgaben](aufgaben.md) ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md) · [English](en/onshape.md)

# Reiter Onshape

*Beispiel: Einkaufswagenchip als FeatureScript*

[Onshape](https://www.onshape.com) ist ein CAD-Programm im Browser, das viele Schulen nutzen. Die KI schreibt
dafür **FeatureScript**, die Programmiersprache, in der Onshape selbst seine Werkzeuge baut. NIT-CAD schickt das
Skript über die Onshape-Schnittstelle (API) in ein Onshape-Dokument und zeigt das Ergebnis hier in 3D.

> **Vorher nötig:** Eine Lehrkraft muss unter **⚙ Optionen → Onshape** einen API-Schlüssel hinterlegen (siehe
> [Einrichtung](einrichtung.md#onshape-api-schlüssel)). Jede Berechnung kostet etwa 5 API-Aufrufe.
> Education-Konten haben 2.500 Aufrufe pro Jahr. Deshalb rechnet NIT-CAD in diesem Reiter **nie
> automatisch**, nur nach einem Klick auf **▶ Berechnen**.

| Übernommen, noch nicht gesendet | Nach ▶ Berechnen, von Onshape gerechnet |
|---|---|
| ![Reiter Onshape vor dem Senden](../../app/anleitung/img/onshape_reiter.png?v=1.4.0) | ![Von Onshape berechnet](../../app/anleitung/img/onshape_ergebnis.png?v=1.4.0) |

## Zwei Wege nach Onshape

| | Weg A: FeatureScript im Reiter Onshape | Weg B: in FreeCAD oder SolidCraft bauen, dann senden |
|---|---|---|
| So geht’s | KI schreibt FeatureScript → ▶ Berechnen | Teil fertig bauen → **☁ Onshape → Aktuelles Modell nach Onshape senden** |
| Kosten | ≈ 5 Aufrufe je Berechnung | ≈ 3–6 Aufrufe, nur einmal am Ende |
| Ergebnis in Onshape | ein Feature, dessen Code man in Onshape weiter ändern kann | importiertes Bauteil (STEP) mit echten Flächen |
| Empfehlung | für Kurse, die FeatureScript lernen | **für alle anderen**: Ausprobieren kostet hier nichts |

## Schritt für Schritt (Weg A)

### 1. KI vorbereiten und beschreiben

Reiter **Onshape** → **💬 An Chat → Start-Anweisung für Onshape**. Dann:

> Konstruiere einen Einkaufswagenchip (Durchmesser 23,25 mm, Dicke 2,33 mm) mit 0,5 mm tiefer Mulde und 2,5 mm
> Rand. Seitlich ein 8 mm breiter Griff mit Öse (10 mm) und 5-mm-Loch, 20 mm von der Mitte. Alle Maße als
> Konstanten oben im Code.

Text ist in FeatureScript umständlich. Die Initialen setzt man in Onshape besser mit dem Text-Werkzeug einer
Skizze und schneidet sie dann 0,5 mm tief aus. So steht es auch im Lernbaustein.

### 2. Prüfen und senden

Nach **▶ In CAD übernehmen** steht der Code im Reiter. Der Knopf zeigt **▶ Berechnen ●**, das heißt: noch nicht
gesendet. Offensichtliche Fehler wie fehlende Klammern oder versehentlichen Python-Code erkennt NIT-CAD selbst,
ohne API-Aufruf. Erst **▶ Berechnen** schickt den Code an Onshape.

### 3. Ergebnis ansehen

NIT-CAD zeigt das Teil in 3D und meldet Fehler von Onshape. Mit **☁ Onshape → Onshape-Dokument im Browser
öffnen** siehst du das Teil in Onshape selbst. Es liegt im Dokument **„NIT-CAD“** des Kontos, dem der Schlüssel
gehört. Das Dokument legt NIT-CAD beim ersten Mal an.

## Gut zu wissen

- Die erste Zeile `FeatureScript 2600;` setzt NIT-CAD automatisch auf die aktuelle Onshape-Version.
- Längen tragen in FeatureScript immer eine Einheit: `dicke * millimeter`.
- Der Schlüssel bleibt geschützt auf dem Rechner: unter Windows verschlüsselt, unter macOS und Linux im
  Schlüsselbund des Systems. Für die Klasse nimmt man am besten ein eigenes Schul-Konto.
- Den Aufrufzähler zeigt die Statusleiste unten rechts.

<details>
<summary><b>Der komplette Beispiel-Code</b> (<a href="../../app/beispiele/chip_onshape.fs">app/beispiele/chip_onshape.fs</a>)</summary>

<!--BEISPIEL:chip_onshape.fs-->
```
FeatureScript 2600;
import(path : "onshape/std/geometry.fs", version : "2600.0");

// Einkaufswagenchip mit Öse für den Schlüsselring – Onshape (FeatureScript)
// Idee: Lernbaustein „CAD 1 – Einfache Körper erstellen“ (F. Trittler, K. Meyer), cad1-os.nwt-online.de
// Die Initialen setzt man in Onshape am einfachsten mit dem Text-Werkzeug einer Skizze.

const durchmesser = 23.25; // [20:0.05:30] Durchmesser des Chips in mm (1-€-Münze: 23,25)
const dicke = 2.33;        // [1.5:0.01:4] Dicke in mm (1-€-Münze: 2,33)
const rand = 2.5;          // [1:0.5:5] Breite des Rands um die Vertiefung in mm
const vertiefung = 0.5;    // [0.2:0.1:1] Tiefe der Vertiefung in mm
const abstand = 20;        // [15:1:40] Abstand Chip-Mitte bis Öse-Mitte in mm
const oese = 10;           // [6:0.5:16] Außendurchmesser der Öse in mm
const loch = 5;            // [2:0.5:8] Loch für den Schlüsselring in mm
const steg = 8;            // [4:0.5:12] Breite des Griffs in mm

annotation { "Feature Type Name" : "Einkaufswagenchip" }
export const einkaufswagenchip = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
    }
    {
        // 1. Chip, 2. Griff aus Rechteck und Kreis
        fCylinder(context, id + "chip", {
                "bottomCenter" : vector(0, 0, 0) * millimeter,
                "topCenter" : vector(0, 0, dicke) * millimeter,
                "radius" : durchmesser / 2 * millimeter
        });
        fCuboid(context, id + "griff", {
                "corner1" : vector(durchmesser / 2 - rand, -steg / 2, 0) * millimeter,
                "corner2" : vector(abstand, steg / 2, dicke) * millimeter
        });
        fCylinder(context, id + "oese", {
                "bottomCenter" : vector(abstand, 0, 0) * millimeter,
                "topCenter" : vector(abstand, 0, dicke) * millimeter,
                "radius" : oese / 2 * millimeter
        });
        const teile = qUnion([qCreatedBy(id + "chip", EntityType.BODY), qCreatedBy(id + "griff", EntityType.BODY),
                              qCreatedBy(id + "oese", EntityType.BODY)]);
        opBoolean(context, id + "vereinigen", {
                "tools" : teile,
                "operationType" : BooleanOperationType.UNION
        });

        // 3. Vertiefung, 4. Loch für den Ring
        fCylinder(context, id + "mulde", {
                "bottomCenter" : vector(0, 0, dicke - vertiefung) * millimeter,
                "topCenter" : vector(0, 0, dicke + 1) * millimeter,
                "radius" : (durchmesser / 2 - rand) * millimeter
        });
        fCylinder(context, id + "loch", {
                "bottomCenter" : vector(abstand, 0, -1) * millimeter,
                "topCenter" : vector(abstand, 0, dicke + 1) * millimeter,
                "radius" : loch / 2 * millimeter
        });
        opBoolean(context, id + "ausschneiden", {
                "tools" : qUnion([qCreatedBy(id + "mulde", EntityType.BODY), qCreatedBy(id + "loch", EntityType.BODY)]),
                "targets" : teile,
                "operationType" : BooleanOperationType.SUBTRACTION
        });
    });
```
<!--/BEISPIEL-->

</details>
