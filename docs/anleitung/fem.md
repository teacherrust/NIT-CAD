**Anleitung:** [Übersicht](README.md) · [Einrichtung](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · FEM · [Aufgaben](aufgaben.md) ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md) · [English](en/fem.md)

# FEM in NIT-CAD – hält mein Bauteil?

*Finite-Elemente-Methode für die Oberstufe · in den Reitern FreeCAD und SolidCraft*

Bevor ein Teil gedruckt oder gefertigt wird, will man wissen: Wo wird es am stärksten belastet? Wie stark
verbiegt es sich? Hält es? Die **Finite-Elemente-Methode (FEM)** rechnet das für beliebige Formen aus.
NIT-CAD rechnet dafür lokal mit **FreeCAD**: **Gmsh** zerlegt das Teil in ein Netz, **CalculiX** löst die
Gleichungen. Eine Cloud oder ein Konto ist nicht nötig.

FEM gibt es nur in den Reitern **FreeCAD** und **SolidCraft**. Nur sie liefern echte Flächen (STEP), auf die man
Kräfte setzen kann. OpenSCAD und PythonSCAD liefern nur Dreiecksnetze.

In NIT-CAD steht dieselbe Anleitung unter 📖 **Anleitung → FEM**, mit Knöpfen zum Laden der Beispiele.

## 1 · Die Idee

Für einen geraden Balken gibt es fertige Formeln, für einen Schlüsselanhänger mit Öse, Mulde und Buchstaben
nicht. Die FEM zerlegt das Teil deshalb in viele tausend kleine Tetraeder, die **finiten Elemente**. Für jedes
Element ist leicht auszurechnen, wie es sich bei Kräften an seinen Ecken (den **Knoten**) verformt, wie bei
einem Gitter aus Federn. Alle Elemente zusammen ergeben ein großes lineares Gleichungssystem:

$$K \cdot u = F$$

- $K$: Steifigkeitsmatrix (wie steif das Federgitter ist)
- $F$: Kräfte an den Knoten
- $u$: die gesuchten Verschiebungen aller Knoten

Bei 10.000 Knoten sind das 30.000 Unbekannte. Ein Computer löst das in Sekunden. Aus den Verschiebungen folgen
die Dehnungen $\varepsilon$ und mit dem **Hookeschen Gesetz** die Spannungen:

$$\sigma = E \cdot \varepsilon$$

NIT-CAD verwendet quadratische Tetraeder (10 Knoten je Element). Sie bilden Biegung deutlich besser ab als
einfache Tetraeder mit 4 Knoten.

## 2 · So rechnest du in NIT-CAD

1. **Modell berechnen** (Reiter FreeCAD oder SolidCraft), dann unten den Reiter **FEM** öffnen.
2. **📌 Einspannung wählen**, dann die festen Flächen im 3D-Bild anklicken. Sie werden blau.
   **➜ Kraftfläche wählen**, dann die belasteten Flächen anklicken. Sie werden rot und bekommen einen Pfeil.
3. **Kraft** in Newton (10 N ≈ Gewichtskraft von 1 kg) und **Richtung** (entlang einer Achse oder „senkrecht
   auf die Fläche drücken“), **Werkstoff** und **Netz** (grob, mittel, fein) wählen.
4. **▶ FEM berechnen**. Nach einigen Sekunden ist das Teil eingefärbt: blau heißt kaum belastet, rot heißt
   stark belastet. Eine Kugel markiert die höchste Spannung.

![Einspannung (blau) und Kraftfläche (rot)](../../app/anleitung/img/fem_flaechen.png?v=1.4.0)

*Einkaufswagenchip: Das Loch ist eingespannt (der Schlüsselring), am Rand des Chips wird mit 50 N nach links
gezogen.*

![Spannungsverteilung](../../app/anleitung/img/fem_ergebnis.png?v=1.4.0)

*Ergebnis (PLA, Netz mittel, 12.485 Knoten, etwa 10 s): Die größte Vergleichsspannung von 9,9 N/mm² liegt am
Übergang vom Chip zum Griff. Sicherheit S = 50 / 9,9 ≈ 5 → ausreichend.*

Weitere Anzeigen:

- **Verschiebung**: Die Verformung wird überhöht dargestellt (Regler „Überhöhung“).
- **rot = Festigkeit erreicht**: Die Farbskala endet bei der Festigkeit R. Rote Stellen würden versagen.
- **💬 Ergebnis an den Chat**: Die KI bekommt alle Zahlen und kann erklären oder Verbesserungen vorschlagen.
- **🧩 FEM in FreeCAD öffnen**: Öffnet die vollständige Analyse im FEM-Arbeitsbereich von FreeCAD.

## 3 · Vergleichsspannung und Sicherheit

In einem Bauteil wirken an jeder Stelle Zug, Druck und Schub gleichzeitig, in verschiedene Richtungen. Um das
mit einem **Zugversuch** zu vergleichen, fasst man alles zu einer Zahl zusammen, der **Vergleichsspannung nach
von Mises**:

$$\sigma_v = \sqrt{\tfrac{1}{2}\left[(\sigma_1-\sigma_2)^2 + (\sigma_2-\sigma_3)^2 + (\sigma_3-\sigma_1)^2\right]}$$

Dabei sind $\sigma_1, \sigma_2, \sigma_3$ die Hauptspannungen. Bei reinem Zug ist $\sigma_v$ einfach die
Zugspannung. Die **Sicherheit** vergleicht die Festigkeit $R$ mit der größten Spannung:

$$S = \frac{R}{\sigma_{v,\max}}$$

Bei $S = 1$ ist die Festigkeit gerade erreicht. Werkstoffe streuen, Lasten sind unsicher, und das Modell
vereinfacht. Deshalb verlangt man mehr: NIT-CAD bewertet mit **S ≥ 1,5** bei Metallen und **S ≥ 2** bei
3D-Druck und Holz.

## 4 · Werkstoffe (Richtwerte für den Unterricht)

| Werkstoff | E-Modul in N/mm² | ν | Dichte in kg/m³ | Festigkeit R in N/mm² |
|---|---:|---:|---:|---|
| PLA (3D-Druck) | 3 500 | 0,36 | 1 240 | 50 (Zugfestigkeit) |
| PETG (3D-Druck) | 2 100 | 0,38 | 1 270 | 45 (Zugfestigkeit) |
| ABS (3D-Druck) | 2 200 | 0,35 | 1 040 | 40 (Zugfestigkeit) |
| Baustahl S235 | 210 000 | 0,30 | 7 850 | 235 (Streckgrenze) |
| Aluminium EN AW-6060 | 70 000 | 0,33 | 2 700 | 150 (Streckgrenze) |
| Messing CuZn39Pb3 | 97 000 | 0,35 | 8 470 | 250 (Streckgrenze) |
| Holz, Fichte (längs zur Faser) | 11 000 | 0,30 | 470 | 40 |

Datenblätter schwanken stark. Gedruckte Teile sind quer zu den Schichten deutlich schwächer als das Material
selbst.

## 5 · Grenzen

- **Linear-elastisch:** Gerechnet wird mit kleinen Verformungen, als gelte das Hookesche Gesetz unbegrenzt. Was
  *nach* dem Überschreiten der Festigkeit passiert (Fließen, Reißen, Brechen), sagt die Rechnung nicht. Sie sagt
  nur, *dass* es passiert.
- **Singularitäten:** An scharfen Innenecken und direkt an der Einspannung wächst die berechnete Spannung, je
  feiner das Netz ist. Theoretisch wird sie dort unendlich. NIT-CAD weist darauf hin, wenn die Spitze weit über
  dem Rest des Teils liegt (Vergleich mit dem 99-%-Wert). Abhilfe: Ecken abrunden, auch am echten Teil.
- **Netz:** Ein zu grobes Netz rechnet zu steif. Vergleiche grob, mittel und fein. Ändert sich das Ergebnis kaum,
  ist das Netz fein genug (Konvergenz).
- **3D-Druck und Holz** sind anisotrop: Ihre Festigkeit hängt von der Richtung ab. Die Rechnung nimmt an, dass
  das Material in alle Richtungen gleich ist.
- **Randbedingungen** sind Annahmen. Ist die Fläche wirklich starr? Wirkt die Kraft gleichmäßig? Das verändert
  das Ergebnis oft mehr als ein feineres Netz.

## 6 · Prüfen: Rechnet die FEM richtig?

Einseitig eingespannter Biegebalken, 100 × 10 × 10 mm, Baustahl. Die linke Stirnfläche ist eingespannt, auf der
rechten wirken 100 N nach unten (Beispiel „Biegebalken“ in der Anleitung).

$$\sigma_{\max} = \frac{F \cdot l}{W_b}, \quad W_b = \frac{b \cdot h^2}{6} \qquad\qquad f = \frac{F \cdot l^3}{3 \cdot E \cdot I}, \quad I = \frac{b \cdot h^3}{12}$$

Von Hand: $W_b = 166{,}7\ \text{mm}^3$, also $\sigma_{\max} = 60\ \text{N/mm}^2$. $I = 833{,}3\ \text{mm}^4$, also
$f = 0{,}1905\ \text{mm}$.

| Netz | σ<sub>v,max</sub> (FEM) | Verschiebung (FEM) | Rechenzeit |
|---|---:|---:|---:|
| grob | 58,6 N/mm² | 0,1896 mm | ≈ 2 s |
| mittel | 59,6 N/mm² | 0,1908 mm | ≈ 2 s |
| fein | 60,6 N/mm² | 0,1910 mm | ≈ 3 s |
| *von Hand* | *60,0 N/mm²* | *0,1905 mm* | |

![Biegebalken](../../app/anleitung/img/fem_balken.png?v=1.4.0)

*Oben Zug, unten Druck, in der Mitte (neutrale Faser) fast keine Spannung. Verformung 20-fach überhöht.*

Dass „fein“ etwas über 60 N/mm² liegt, ist richtig so: Direkt an der starren Einspannung wird die
Querkontraktion behindert. Dort entsteht eine kleine Spannungsspitze, die die einfache Balkenformel nicht kennt.

## 7 · Aufgaben

1. **Linear?** Verdopple die Kraft. Was passiert mit Spannung und Verschiebung? Begründe mit $K \cdot u = F$.
2. **Werkstoff:** Rechne den Chip mit PLA und mit Aluminium. Vergleiche Spannung, Verschiebung und Sicherheit.
   Warum ändert sich die Spannung kaum, die Verschiebung aber sehr?
3. **Dicke:** Schätze am Balken, wie sich $\sigma_{\max}$ ändert, wenn die Höhe $h$ von 10 auf 15 mm steigt.
   Prüfe mit dem Regler und FEM.
4. **Netzstudie:** Rechne den Chip mit grob, mittel und fein. Trage $\sigma_{v,\max}$ über der Knotenzahl auf.
   Konvergiert das Ergebnis?
5. **Kerbwirkung:** Stelle beim FreeCAD-Chip die Kantenrundung auf 0 und auf 1 mm. Wie ändert sich die Spannung
   am Übergang zum Griff?
6. **Optimieren:** Mach den Chip so leicht wie möglich (die Masse steht im Ergebnis), aber mit S ≥ 2 bei 50 N
   Zug.

## Technik

- `app/fem_runner.py` läuft in `freecadcmd`. Es liest die STEP-Datei des Modells und gibt die Flächen für die
  Auswahl aus. Dann baut es die Analyse auf (`ObjectsFem`: Werkstoff, Einspannung, Kraft bzw. Druck), vernetzt
  mit Gmsh (2. Ordnung) und löst mit CalculiX. Das Ergebnis (Oberfläche, Verschiebungen, Vergleichsspannung)
  geht als JSON an die 3D-Ansicht.
- Netzgröße: aus der Diagonale des Teils und seiner dünnsten Stelle. Für Rundungen und Schrift ist eine
  Mindestgröße gesetzt, damit Gmsh nicht endlos verfeinert. Zeitlimit 120 s für das Netz, sonst ein Hinweis
  („grob“ wählen oder Details weglassen).
- Unterbestimmte Lagerung (das Teil könnte wegfliegen) erkennt NIT-CAD und meldet „nicht ausreichend eingespannt“.
