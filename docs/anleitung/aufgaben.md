**Anleitung:** [Übersicht](README.md) · [Einrichtung](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · Aufgaben ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md) · [English](en/aufgaben.md)

# Aufgaben

*Neun Bauteile in drei Stufen · mit Kontrollmaßen, Hilfen und Musterlösung*

Du konstruierst echte Gebrauchsgegenstände, vom Namensschild bis zum Regalwinkel. Jede Aufgabe nennt die Maße, ein
Lernziel und Werte zur Kontrolle. Hilfen klappst du nur auf, wenn du nicht weiterkommst.

> In NIT-CAD steht diese Seite unter **📖 Anleitung → Aufgaben**. Dort lädt der Knopf **▶ Musterlösung laden** die
> Lösung direkt in den richtigen Reiter. Hier auf GitHub führt der Link zur Datei.

| Stufe | Aufgabe | Reiter | Das lernst du |
|---|---|---|---|
| 🟢 Stufe 1 · Einstieg | [1 · Namensschild](#aufgabe-1--namensschild) | PythonSCAD | Körper abziehen, Schrift, Parameter |
| 🟢 Stufe 1 · Einstieg | [2 · Untersetzer](#aufgabe-2--untersetzer) | PythonSCAD | Zylinder, Mulde, wie rund ein Kreis ist |
| 🟢 Stufe 1 · Einstieg | [3 · Stiftehalter](#aufgabe-3--stiftehalter) | FreeCAD | Quader und Zylinder in Python, Positionen rechnen |
| 🟡 Stufe 2 · Fortgeschritten | [4 · Handyständer](#aufgabe-4--handyständer) | PythonSCAD | Drehen, vereinigen, Bedingung mit `if` |
| 🟡 Stufe 2 · Fortgeschritten | [5 · Bohrerständer](#aufgabe-5--bohrerständer) | PythonSCAD | `for`-Schleife, Text aus Zahlen |
| 🟡 Stufe 2 · Fortgeschritten | [6 · Winkel mit Fase](#aufgabe-6--winkel-mit-fase-und-bohrungen) | FreeCAD | Kanten auswählen, Fase, Bohrungen in zwei Richtungen |
| 🔴 Stufe 3 · Oberstufe | [7 · Regalwinkel](#aufgabe-7--regalwinkel) | FreeCAD | Rundung, Rippe, mit FEM vergleichen |
| 🔴 Stufe 3 · Oberstufe | [8 · Box mit Deckel](#aufgabe-8--box-mit-deckel) | PythonSCAD | Funktionen, Passung mit Spiel |
| 🔴 Stufe 3 · Oberstufe | [9 · Wabenuntersetzer](#aufgabe-9--untersetzer-mit-wabenmuster) | PythonSCAD | verschachtelte Schleifen, Bedingung, Geometrie |

## So arbeitest du mit den Aufgaben

1. **Skizze machen.** Zeichne das Teil auf Papier und schreibe die Maße dazu. Wo liegt der Nullpunkt?
2. **Konstruieren.** Schreib den Code selbst oder beschreibe das Teil der KI im Chat. Die Idee für den Chat steht
   bei jeder Aufgabe. Verstehst du eine Zeile nicht, markiere sie und klicke auf **💬 Erklär mir das**.
3. **Kontrollieren.** Unten links in der 3D-Ansicht stehen Größe und Volumen. Mit **📏 Messen** (oben in der
   3D-Ansicht) klickst du zwei Punkte an und liest den Abstand ab, zum Beispiel von Loch zu Loch.
4. **Vergleichen.** Erst wenn dein Teil fertig ist: **▶ Musterlösung laden**. Sie ersetzt den Code im Reiter.
   **↶ Zurück** über dem Code holt deinen eigenen wieder, und im **Verlauf** steht jede Fassung.

> **Tipp – kleine Schritte:** Bau das Teil Stück für Stück und rechne nach jedem Schritt. Zuerst nur die Platte,
> dann das erste Loch, dann das zweite. So findest du Fehler sofort.

## Stufe 1 · Einstieg

### Aufgabe 1 · Namensschild

🟢 **Stufe 1** · PythonSCAD

**Lernziel:** Körper mit `-` abziehen und mit `|` vereinigen, Schrift mit `text()`, Maße als Parameter.

**Auftrag:** Ein Schild für die Zimmertür oder den Spind.

- Platte 80 × 25 × 3 mm
- zwei Löcher Ø 4 mm zum Anschrauben, die Lochmitten 6 mm vom linken und rechten Rand, mittig in der Breite
- dein Name in der Mitte, 10 mm hoch, 1 mm erhaben (er steht oben vor)

**Kontrolle:** Größe 80 × 25 × 4 mm. Mit 📏 Messen vom linken Rand des einen Lochs zum linken Rand des anderen:
68 mm.

<details><summary>Hilfe 1: Das Gerüst</summary>

```python
from openscad import *                                # steht immer ganz oben

platte = cube([laenge, breite, dicke])
bohrer = cylinder(d=loch, h=dicke + 2)
links = bohrer.translate([rand, breite / 2, -1])      # an seinen Platz schieben

show(platte - links)                                  # Platte minus Loch
```

Jeder Körper bekommt einen Namen, und erst `show(…)` zeigt das Ergebnis an. Der Zylinder ragt unten und oben
1 mm heraus. So bleibt keine hauchdünne Haut im Loch stehen.
</details>

<details><summary>Hilfe 2: Die Schrift</summary>

```python
flach = text("Kim", size=10, halign="center", valign="center")
buchstaben = linear_extrude(flach, height=1)
buchstaben = buchstaben.translate([laenge / 2, breite / 2, dicke])

show((platte - links - rechts) | buchstaben)          # | vereinigt
```

`text()` ist flach. Erst `linear_extrude` macht daraus einen Körper.
</details>

**Idee für den Chat:**

> Ich möchte in PythonSCAD ein Namensschild konstruieren: Platte 80 × 25 × 3 mm, zwei Löcher Ø 4 mm, die Lochmitten
> 6 mm vom Rand, mein Name 10 mm hoch und 1 mm erhaben in der Mitte. Bitte alle Maße als Parameter und erkläre mir
> kurz, was jede Zeile macht.

**Weiterdenken:** **✂ Für den Lasercutter** mit Gravur: Die Platte wird rot geschnitten, der Name blau graviert.
Ändere den Namen: Passt er noch auf die Platte?

**Musterlösung** (erst selbst probieren!): [`aufgabe1_namensschild_pythonscad.py`](../../app/beispiele/aufgabe1_namensschild_pythonscad.py)

### Aufgabe 2 · Untersetzer

🟢 **Stufe 1** · PythonSCAD

**Lernziel:** Zylinder, eine Mulde durch Abziehen, die Variable `fn` (wie rund ein Kreis wird).

**Auftrag:** Ein runder Untersetzer für Gläser. Ein Rand hält Tropfen auf.

- Scheibe Ø 90 mm, 5 mm dick
- oben eine Mulde, 2 mm tief, mit 5 mm breitem Rand (die Mulde hat also Ø 80 mm)

**Kontrolle:** Größe 90 × 90 × 5 mm, Volumen etwa 21,7 cm³.

<details><summary>Hilfe 1: Wo beginnt die Mulde?</summary>

Die Mulde ist ein flacher Zylinder, der von oben abgezogen wird. Er beginnt bei `dicke - tiefe` und ragt oben
1 mm heraus:

```python
mulde = cylinder(d=durchmesser - 2 * rand, h=tiefe + 1)
mulde = mulde.translate([0, 0, dicke - tiefe])
```
</details>

<details><summary>Hilfe 2: Eckig statt rund?</summary>

PythonSCAD baut Kreise aus Vielecken. `fn = 128` am Anfang macht 128 Ecken. Probiere `fn = 6`: Dann wird der
Untersetzer sechseckig.
</details>

**Idee für den Chat:**

> Ich brauche in PythonSCAD einen Untersetzer: Ø 90 mm, 5 mm dick, oben eine 2 mm tiefe Mulde mit 5 mm Rand. Was
> bedeutet fn, und welchen Wert soll ich nehmen?

**Weiterdenken:** **📁 Datei → 📐 Technische Zeichnung**: In der Vorderansicht ist die Mulde gestrichelt, weil man
sie von vorn nicht sieht. Wie viel cm³ Material sparst du durch die Mulde?

**Musterlösung** (erst selbst probieren!): [`aufgabe2_untersetzer_pythonscad.py`](../../app/beispiele/aufgabe2_untersetzer_pythonscad.py)

### Aufgabe 3 · Stiftehalter

🟢 **Stufe 1** · FreeCAD

**Lernziel:** Körper in Python bauen (`Part.makeBox`, `Part.makeCylinder`), Positionen aus Maßen ausrechnen.

**Auftrag:** Ein Klotz für sechs Stifte auf dem Schreibtisch.

- Klotz 60 × 40 × 50 mm (Länge × Breite × Höhe)
- sechs Bohrungen Ø 10 mm von oben, 40 mm tief, in zwei Reihen zu je drei
- Abstand der Bohrungen 18 mm, in beiden Richtungen; die Gruppe sitzt in der Mitte der Oberseite

**Kontrolle:** Größe 60 × 40 × 50 mm, Volumen etwa 101,2 cm³. Mit 📏 Messen von einem Lochrand zum gleichen Rand
des Nachbarlochs: 18 mm.

<details><summary>Hilfe 1: Radius, nicht Durchmesser</summary>

`Part.makeCylinder(radius, höhe, position)` will den **Radius**, also `loch / 2`. Die Position ist die Mitte der
Grundfläche: `App.Vector(x, y, z)`.
</details>

<details><summary>Hilfe 2: Wo liegen die Lochmitten?</summary>

Die Mitte der Oberseite liegt bei x = 30, y = 20. Die drei Löcher einer Reihe liegen bei x = 30 − 18, 30 und
30 + 18. Die zwei Reihen liegen 9 mm vor und hinter der Mitte: y = 20 − 9 und 20 + 9. Die Bohrung beginnt bei
z = 50 − 40 = 10.
</details>

**Idee für den Chat:**

> Schreib mir ein FreeCAD-Python-Skript (Arbeitsbereich Part) für einen Stiftehalter: Klotz 60 × 40 × 50 mm, sechs
> Bohrungen Ø 10 mm und 40 mm tief von oben, 2 Reihen zu 3, Abstand 18 mm, mittig. Rechne die Positionen bitte aus
> den Parametern aus, nicht mit festen Zahlen.

**Weiterdenken:** In der **📐 Technischen Zeichnung** steht „6× Ø10, 40 tief“. Wähle dort bei *Schnitt* die
Vorderansicht: Jetzt siehst du die Bohrungen aufgeschnitten. Wie dick ist der Boden? Ergänze eine dritte Reihe: Wie
groß darf `abstand` höchstens sein, damit vorn und hinten noch 2 mm Wand stehen bleiben?

**Musterlösung** (erst selbst probieren!): [`aufgabe3_stiftehalter_freecad.py`](../../app/beispiele/aufgabe3_stiftehalter_freecad.py)

## Stufe 2 · Fortgeschritten

### Aufgabe 4 · Handyständer

🟡 **Stufe 2** · PythonSCAD

**Lernziel:** Körper drehen (`.rotate`) und vereinigen (`|`), eine Bedingung mit `if`.

**Auftrag:** Ein Ständer, in dem das Handy schräg steht. Das Ladekabel geht unten durch.

- Bodenplatte 80 mm tief, 70 mm breit, 5 mm dick
- vorn eine Lippe, 15 mm hoch, damit das Handy nicht wegrutscht
- 22 mm hinter der Vorderkante eine Lehne: 90 mm lang, 5 mm dick, um 65° gegen den Tisch geneigt
- in der Mitte ein Kabelschlitz, 12 mm breit, durch Lippe und Boden bis zur Lehne. Bei `kabel = 0` gibt es keinen
  Schlitz.

**Kontrolle:** Größe 80 × 70 × 86,6 mm, Volumen etwa 60,7 cm³.

<details><summary>Hilfe 1: Die Lehne kippen</summary>

Baue die Lehne zuerst senkrecht: `cube([dicke, breite, lehne])`. Dann kippt `.rotate([0, 90 - winkel, 0])` sie nach
hinten. Gedreht wird um den Nullpunkt, deshalb kommt `.translate(…)` erst danach.
</details>

<details><summary>Hilfe 2: Schlitz nur, wenn gewünscht</summary>

```python
staender = boden | vorn | hinten
if kabel > 0:
    schlitz = cube([abstand + 1, kabel, lippe + 2])
    staender = staender - schlitz.translate([-1, (breite - kabel) / 2, -1])
```

Die eingerückten Zeilen gelten nur, wenn die Bedingung stimmt.
</details>

**Idee für den Chat:**

> Ich möchte in PythonSCAD einen Handyständer bauen. Erkläre mir zuerst nur, wie ich eine Platte um 65° kippe und
> warum die Reihenfolge von translate und rotate wichtig ist. Den Rest baue ich selbst.

**Weiterdenken:** Miss mit 📏 Messen die Öffnung zwischen Lippe und Lehne: Passt dein Handy mit Hülle? Teste Winkel
von 55° bis 75° mit dem Schieberegler. Wie liegt das Teil am besten im Slicer (🖨)?

**Musterlösung** (erst selbst probieren!): [`aufgabe4_handystaender_pythonscad.py`](../../app/beispiele/aufgabe4_handystaender_pythonscad.py)

### Aufgabe 5 · Bohrerständer

🟡 **Stufe 2** · PythonSCAD

**Lernziel:** Eine `for`-Schleife baut viele ähnliche Teile. Rechnen mit der Laufvariablen, Text aus Zahlen mit
`f"…"`.

**Auftrag:** Ein Block für acht Bohrer von 3 bis 10 mm. Vor jedem Loch steht der Durchmesser.

- acht Bohrungen: Ø 3, 4, 5 … 10 mm, jede 0,3 mm größer (Spiel), 15 mm tief
- Abstand der Lochmitten 15 mm, die erste und letzte Lochmitte 10 mm von der Stirnseite
- Block 25 mm breit und 20 mm hoch; die Länge ergibt sich aus der Anzahl
- vor jedem Loch die Zahl (3, 4, …), 4 mm hoch und 0,6 mm tief eingraviert

**Kontrolle:** Größe 125 × 25 × 20 mm, Volumen etwa 57,6 cm³. Stell `anzahl` auf 5: Der Block wird 80 mm lang.

<details><summary>Hilfe 1: Die Schleife</summary>

```python
for i in range(anzahl):             # i = 0, 1, 2, …
    d = kleinster + i * schritt     # 3, 4, 5, …
    x = rand + i * abstand          # 10, 25, 40, …
    bohrung = cylinder(d=d + spiel, h=tiefe + 1)
    block = block - bohrung.translate([x, …, hoehe - tiefe])
```

Für die Beschriftung macht `f"{d:g}"` aus der Zahl einen Text: aus 3 wird „3“, aus 3.5 wird „3.5“.
</details>

<details><summary>Hilfe 2: Die Länge des Blocks</summary>

Zwischen der ersten und letzten Lochmitte liegen `anzahl - 1` Abstände. Dazu kommt vorn und hinten der Rand:
`laenge = (anzahl - 1) * abstand + 2 * rand`
</details>

**Idee für den Chat:**

> Ich baue in PythonSCAD einen Bohrerständer mit einer for-Schleife. Wie schreibe ich die Zahl d als Text vor jedes
> Loch, und wie wird er 0,6 mm tief in die Oberseite graviert?

**Weiterdenken:** Druck zuerst ein Teststück mit nur drei Löchern (`anzahl = 3`). Passen die Bohrer? Dann `spiel`
anpassen. Die **📐 Technische Zeichnung** listet jeden Durchmesser einzeln und fasst die gleichen Abstände zu
einer Teilung zusammen: „7× 15 (=105)“.

**Musterlösung** (erst selbst probieren!): [`aufgabe5_bohrerstaender_pythonscad.py`](../../app/beispiele/aufgabe5_bohrerstaender_pythonscad.py)

### Aufgabe 6 · Winkel mit Fase und Bohrungen

🟡 **Stufe 2** · FreeCAD

**Lernziel:** Körper vereinigen (`fuse`), eine bestimmte Kante finden und anfasen, Bohrungen in zwei Richtungen.

**Auftrag:** Ein Haltewinkel, wie ihn Maschinenbauer oft zeichnen.

- Grundplatte 60 × 40 × 8 mm; am rechten Ende ein aufrechter Schenkel, 12 mm dick, Gesamthöhe 30 mm
- an der oberen Innenkante des Schenkels eine Fase 3 mm
- in der Mitte der freien Platte eine Bohrung Ø 8 mm, senkrecht
- zwei Befestigungslöcher Ø 5 mm, je 8 mm vom linken und vorderen bzw. hinteren Rand
- eine Querbohrung Ø 6 mm waagerecht durch den Schenkel, mittig in der Breite und auf halber Höhe zwischen Platte
  und Oberkante

**Kontrolle:** Größe 60 × 40 × 30 mm, Volumen etwa 28,5 cm³.

<details><summary>Hilfe 1: Die richtige Kante finden</summary>

Ein Körper hat viele Kanten (`teil.Edges`). Die gesuchte liegt ganz oben (z = 30) und innen (x = 60 − 12 = 48).
Jede Kante kennt ihre `BoundBox`: Liegen `ZMin` und `ZMax` bei 30 und `XMin` und `XMax` bei 48, ist es die
richtige. Dann: `teil = teil.makeChamfer(fase, [kante])`.
</details>

<details><summary>Hilfe 2: Waagerecht bohren</summary>

Der vierte Wert von `Part.makeCylinder` ist die Richtung: `App.Vector(1, 0, 0)` bohrt in x-Richtung statt nach
oben.
</details>

**Idee für den Chat:**

> Wie finde ich in einem FreeCAD-Python-Skript die obere Innenkante meines Winkels, um nur diese eine Kante mit
> makeChamfer anzufasen? Erklär es mir an meinem Code.

**Weiterdenken:** Die **📐 Technische Zeichnung** rechnet hier mit FreeCAD: Fase („3×45°“), Stufe und alle
Bohrungen erscheinen in drei Ansichten, verdeckte Kanten gestrichelt. Vergleiche sie mit einer Zeichnung, die du von
Hand gemacht hast.

**Musterlösung** (erst selbst probieren!): [`aufgabe6_winkel_freecad.py`](../../app/beispiele/aufgabe6_winkel_freecad.py)

## Stufe 3 · Oberstufe

### Aufgabe 7 · Regalwinkel

🔴 **Stufe 3** · FreeCAD + FEM

**Lernziel:** Rundung (`makeFillet`) und Rippe aus einer Dreiecksfläche. Mit FEM nachweisen, was beides bringt.

**Auftrag:** Ein L-Winkel trägt ein Regalbrett. Ein Schenkel kommt an die Wand, einer unter das Brett.

- beide Schenkel 80 mm lang, 30 mm breit, 5 mm dick
- in der Innenecke eine Rundung mit Radius 4 mm
- in der Mitte eine dreieckige Rippe, 4 mm dick, die an beiden Schenkeln 50 mm weit reicht. Bei `rippe = 0` gibt es
  keine Rippe.
- je Schenkel zwei Schraubenlöcher Ø 5 mm bei 3/4 der Schenkellänge, links und rechts neben der Rippe

**Kontrolle:** Größe 80 × 30 × 80 mm, Volumen etwa 27 cm³.

<details><summary>Hilfe 1: Die Rippe</summary>

Zeichne das Dreieck mit vier Punkten (der letzte gleich dem ersten), mach daraus eine Fläche und zieh sie in die
Breite:

```python
ecken = [V(dicke, y0, dicke), V(rippe_laenge, y0, dicke), V(dicke, y0, rippe_laenge), V(dicke, y0, dicke)]
dreieck = Part.Face(Part.makePolygon(ecken))
teil = teil.fuse(dreieck.extrude(V(0, rippe_dicke, 0)))
```
</details>

<details><summary>Hilfe 2: So rechnest du mit FEM</summary>

Öffne unten den Reiter **FEM**. Mit **📌 Einspannung wählen** klickst du die Rückseite des senkrechten Schenkels an
(sie liegt an der Wand). Mit **➜ Kraftfläche wählen** die Oberseite des waagerechten Schenkels (dort liegt das
Brett). Kraft 100 N nach unten (etwa 10 kg Bücher), Werkstoff PLA. Mehr in der [FEM-Anleitung](fem.md).
</details>

**Idee für den Chat:**

> Ich habe einen Regalwinkel in FreeCAD. Warum wird die Spannung in einer scharfen Innenecke so groß
> (Kerbwirkung), und warum hilft eine Rundung? Erkläre es für die Oberstufe.

**Weiterdenken (Forschungsauftrag):** Rechne vier Fälle und trage die größte Spannung und die größte Verschiebung in
eine Tabelle ein: mit und ohne Rippe, mit Rundung 4 mm und mit `rundung = 0`. Was bringt mehr? Wie viel Material
kostet die Rippe (Volumen)?

**Musterlösung** (erst selbst probieren!): [`aufgabe7_regalwinkel_freecad.py`](../../app/beispiele/aufgabe7_regalwinkel_freecad.py)

### Aufgabe 8 · Box mit Deckel

🔴 **Stufe 3** · PythonSCAD

**Lernziel:** Eigene Funktionen mit Parametern schreiben und mehrfach verwenden. Passungen: Wie viel Luft braucht
ein Deckel?

**Auftrag:** Eine Box mit Stülpdeckel. Beide Teile liegen nebeneinander, so wie sie gedruckt werden.

- Innenmaß der Box 60 × 40 × 25 mm, Wand und Boden 2 mm
- schreibe eine Funktion `schale(l, b, h, w)` für eine oben offene Schale mit Innenmaß l × b × h und Wandstärke w
- die Box ist eine Schale; der Deckel ist auch eine Schale, 8 mm hoch, innen so groß wie die Box außen plus 0,3 mm
  Spiel an jeder Seite
- der Deckel liegt 10 mm neben der Box; das Skript gibt die Maße mit `print` aus

**Kontrolle:** Größe 142,6 × 48,6 × 27 mm, Volumen etwa 26,3 cm³. Unter **Meldungen** steht:
„Box außen: 64.0 × 44.0 mm, Deckel innen: 64.6 × 44.6 mm“.

<details><summary>Hilfe 1: Die Schale</summary>

```python
def schale(l, b, h, w):
    aussen = cube([l + 2 * w, b + 2 * w, h + w])
    innen = cube([l, b, h + 1]).translate([w, w, w])
    return aussen - innen
```
</details>

<details><summary>Hilfe 2: Das Innenmaß des Deckels</summary>

Die Box ist außen `l + 2 * w` lang. Der Deckel soll innen noch 2 × Spiel größer sein:
`schale(l + 2 * w + 2 * spiel, b + 2 * w + 2 * spiel, rand_h, w)`. Gedreht wird er nicht; im Slicer liegt er mit
der offenen Seite nach oben.
</details>

**Idee für den Chat:**

> Ich programmiere in PythonSCAD eine Box mit Deckel. Wie viel Spiel braucht ein Stülpdeckel beim 3D-Druck, damit
> er weder klemmt noch wackelt? Erkläre, was eine Passung ist.

**Weiterdenken:** Druck zwei Deckel mit 0,2 und 0,4 mm Spiel. Welcher passt besser? Erweitere die Funktion um einen
Parameter `fach`, der eine Trennwand in die Box setzt.

**Musterlösung** (erst selbst probieren!): [`aufgabe8_box_pythonscad.py`](../../app/beispiele/aufgabe8_box_pythonscad.py)

### Aufgabe 9 · Untersetzer mit Wabenmuster

🔴 **Stufe 3** · PythonSCAD

**Lernziel:** Zwei verschachtelte Schleifen, eine Bedingung, Geometrie des Sechsecks (√3).

**Auftrag:** Ein runder Untersetzer mit sechseckigen Löchern, wie Bienenwaben.

- Scheibe Ø 100 mm, 4 mm dick; am Rand 6 mm volles Material
- Waben mit 10 mm Schlüsselweite (von Seite zu Seite), 2 mm Steg dazwischen
- Reihen im Abstand (10 + 2) · √3 / 2 mm, jede zweite Reihe um eine halbe Wabe versetzt
- nur Waben, die ganz in den Kreis passen; das Skript gibt die Anzahl aus

**Kontrolle:** Größe 100 × 100 × 4 mm, Volumen etwa 18,6 cm³. Unter **Meldungen** steht „37 Waben“.

<details><summary>Hilfe 1: Ein sechseckiges Loch</summary>

Ein Zylinder mit nur 6 Ecken ist ein Sechseck: `cylinder(r=r_ecke, h=dicke + 2, fn=6)`. Der Radius geht bis zur
Ecke: `r_ecke = wabe / math.sqrt(3)`. Mit `.rotate([0, 0, 30])` zeigt eine Spitze nach oben, und links und rechts
stehen senkrechte Seiten. So liegen die Waben einer Reihe Seite an Seite, und die nächste Reihe greift versetzt in
die Lücken.
</details>

<details><summary>Hilfe 2: Passt die Wabe in den Kreis?</summary>

Die Wabenmitte darf höchstens `grenze = durchmesser / 2 - rand - r_ecke` von der Mitte entfernt sein.
`math.hypot(x, y)` rechnet den Abstand aus (Satz des Pythagoras).
</details>

**Idee für den Chat:**

> Ich setze in PythonSCAD Sechsecke in versetzten Reihen. Warum ist der Reihenabstand (Wabe + Steg) · √3 / 2? Zeig
> es mir mit einer Skizze aus Text.

**Weiterdenken:** Eine volle Scheibe hätte π · 50² · 4 mm³ ≈ 31,4 cm³. Wie viel Prozent Material sparen die Waben?
Lasere den Untersetzer (✂ Für den Lasercutter, von oben): Die Datei enthält zuerst alle 37 Waben, dann den
Außenkreis.

**Musterlösung** (erst selbst probieren!): [`aufgabe9_waben_pythonscad.py`](../../app/beispiele/aufgabe9_waben_pythonscad.py)

## Für Lehrkräfte

- Die Musterlösungen liegen im Ordner [`app/beispiele`](../../app/beispiele) (`aufgabe1_…` bis `aufgabe9_…`). Alle
  Maße sind Parameter und erscheinen als Schieberegler.
- Jede Aufgabe lässt sich in einem anderen Reiter lösen, zum Beispiel der Stiftehalter in PythonSCAD oder das
  Namensschild in SolidCraft. Das ist ein guter Vergleich der Programme.
- Abgabe: **📁 Datei → 📦 Abgabe-Paket** mit dem Aufgabentitel. Das **Lernprotokoll (PDF)** zeigt, wie die
  Konstruktion entstanden ist, auf Wunsch auch mit der technischen Zeichnung.
- Eine Bewertungsidee: Stimmen die Kontrollmaße? Sind alle Maße Parameter? Kann die Schülerin oder der Schüler drei
  Zeilen des eigenen Codes erklären?
