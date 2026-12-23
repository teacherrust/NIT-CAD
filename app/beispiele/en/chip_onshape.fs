FeatureScript 2600;
import(path : "onshape/std/geometry.fs", version : "2600.0");

// Shopping trolley token with a loop for the key ring – Onshape (FeatureScript)
// Idea: German teaching unit “CAD 1 – Einfache Körper erstellen” (F. Trittler, K. Meyer), cad1-os.nwt-online.de
// In Onshape, the easiest way to add the initials is the text tool of a sketch.

const diameter = 23.25;    // [20:0.05:30] Diameter of the token in mm (€1 coin: 23.25)
const thickness = 2.33;    // [1.5:0.01:4] Thickness in mm (€1 coin: 2.33)
const rim = 2.5;           // [1:0.5:5] Width of the rim around the recess in mm
const recess = 0.5;        // [0.2:0.1:1] Depth of the recess in mm
const distance = 20;       // [15:1:40] Distance from token centre to loop centre in mm
const loop = 10;           // [6:0.5:16] Outer diameter of the loop in mm
const hole_diameter = 5;   // [2:0.5:8] Hole for the key ring in mm
const handle = 8;          // [4:0.5:12] Width of the handle in mm

annotation { "Feature Type Name" : "Trolley token" }
export const trolleyToken = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
    }
    {
        // 1. token, 2. handle made of a rectangle and a circle
        fCylinder(context, id + "token", {
                "bottomCenter" : vector(0, 0, 0) * millimeter,
                "topCenter" : vector(0, 0, thickness) * millimeter,
                "radius" : diameter / 2 * millimeter
        });
        fCuboid(context, id + "handle", {
                "corner1" : vector(diameter / 2 - rim, -handle / 2, 0) * millimeter,
                "corner2" : vector(distance, handle / 2, thickness) * millimeter
        });
        fCylinder(context, id + "loop", {
                "bottomCenter" : vector(distance, 0, 0) * millimeter,
                "topCenter" : vector(distance, 0, thickness) * millimeter,
                "radius" : loop / 2 * millimeter
        });
        const bodies = qUnion([qCreatedBy(id + "token", EntityType.BODY), qCreatedBy(id + "handle", EntityType.BODY),
                               qCreatedBy(id + "loop", EntityType.BODY)]);
        opBoolean(context, id + "join", {
                "tools" : bodies,
                "operationType" : BooleanOperationType.UNION
        });

        // 3. recess, 4. hole for the ring
        fCylinder(context, id + "recess", {
                "bottomCenter" : vector(0, 0, thickness - recess) * millimeter,
                "topCenter" : vector(0, 0, thickness + 1) * millimeter,
                "radius" : (diameter / 2 - rim) * millimeter
        });
        fCylinder(context, id + "hole", {
                "bottomCenter" : vector(distance, 0, -1) * millimeter,
                "topCenter" : vector(distance, 0, thickness + 1) * millimeter,
                "radius" : hole_diameter / 2 * millimeter
        });
        opBoolean(context, id + "cut", {
                "tools" : qUnion([qCreatedBy(id + "recess", EntityType.BODY), qCreatedBy(id + "hole", EntityType.BODY)]),
                "targets" : bodies,
                "operationType" : BooleanOperationType.SUBTRACTION
        });
    });
