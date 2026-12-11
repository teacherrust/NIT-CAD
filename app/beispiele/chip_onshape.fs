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
