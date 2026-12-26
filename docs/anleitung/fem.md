**Anleitung:** [Übersicht](README.md) · [Einrichtung](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [Onshape](onshape.md) · FEM · [Aufgaben](aufgaben.md) ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md) · [English](en/fem.md)

# FEM in NIT-CAD – hält mein Bauteil?

*Finite-Elemente-Methode für die Oberstufe · in den Reitern FreeCAD und SolidCraft*

Bevor ein Teil gedruckt oder gefertigt wird, will man wissen: Wo wird es am stärksten belastet? Wie stark
verbiegt es sich? Hält es? Die **Finite-Elemente-Methode (FEM)** rechnet das für beliebige Formen aus. Mit
derselben Methode findet NIT-CAD auch heraus, [wie ein Teil schwingt](#4--eigenfrequenzen) und
[wie warm es wird](#5--wärme). Gerechnet wird lokal mit **FreeCAD**: **Gmsh** zerlegt das Teil in ein Netz,
**CalculiX** löst die Gleichungen. Eine Cloud oder ein Konto ist nicht nötig.

FEM gibt es nur in den Reitern **FreeCAD** und **SolidCraft**. Nur sie liefern echte Flächen (STEP), auf die man
Kräfte setzen kann. PythonSCAD liefert nur Dreiecksnetze.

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

1. **Modell berechnen** (Reiter FreeCAD oder SolidCraft), dann unten den Reiter **FEM** öffnen. Bei
   **Berechnung** steht „Festigkeit (Kräfte)“.
2. **📌 Einspannung wählen**, dann die festen Flächen im 3D-Bild anklicken. Sie werden blau.
   **➜ Kraftfläche wählen**, dann die belasteten Flächen anklicken. Sie werden rot und bekommen einen Pfeil.
3. **Kraft** in Newton (10 N ≈ Gewichtskraft von 1 kg) und **Richtung** (entlang einer Achse oder „senkrecht
   auf die Fläche drücken“), **Werkstoff** und **Netz** (grob, mittel, fein) wählen.
4. **▶ FEM berechnen**. Nach einigen Sekunden ist das Teil eingefärbt: blau heißt kaum belastet, rot heißt
   stark belastet. Eine Kugel markiert die höchste Spannung.

![Einspannung (blau) und Kraftfläche (rot)](../../app/anleitung/img/fem_flaechen.png?v=1.6.0)

*Einkaufswagenchip: Das Loch ist eingespannt (der Schlüsselring), am Rand des Chips wird mit 50 N nach links
gezogen.*

![Spannungsverteilung](../../app/anleitung/img/fem_ergebnis.png?v=1.6.0)

*Ergebnis (PLA, Netz mittel, 12.485 Knoten, etwa 10 s): Die größte Vergleichsspannung von 9,9 N/mm² liegt am
Übergang vom Chip zum Griff. Sicherheit S = 50 / 9,9 ≈ 5 → ausreichend.*

Weitere Anzeigen:

- **Verschiebung**: Die Verformung wird überhöht dargestellt (Regler „Überhöhung“).
- **rot = Festigkeit erreicht**: Die Farbskala endet bei der Festigkeit R. Rote Stellen würden versagen.
- **Andere Farben**: Rot und Grün sind für manche schwer zu unterscheiden. Unter **⚙ Optionen → FEM-Farben** gibt es die
  Skala **Viridis**: violett heißt kaum belastet, gelb stark belastet.
- **💬 Ergebnis an den Chat**: Die KI bekommt alle Zahlen und kann erklären oder Verbesserungen vorschlagen.
- **🧩 FEM in FreeCAD öffnen**: Öffnet die vollständige Analyse im FEM-Arbeitsbereich von FreeCAD.

Sobald du eine Einstellung änderst, verschwindet das alte Ergebnis. So gehören Zahlen und Bild immer zu dem, was
gerade eingestellt ist. Klicke dann noch einmal auf **▶ FEM berechnen**.

### Mehrere Kräfte gleichzeitig

**＋** fügt eine weitere Kraft hinzu (bis zu sechs), **－** nimmt die angezeigte wieder weg. Im Auswahlfeld daneben
stellst du ein, welche Kraft du gerade bearbeitest. Im 3D-Bild heißen die Pfeile F1, F2 und so weiter; die
ausgewählte Kraft ist kräftig rot.

![Biegebalken mit zwei Kräften](../../app/anleitung/img/fem_kraefte.png?v=1.6.0)

*Zwei Kräfte auf derselben Fläche: F1 = 60 N nach unten und F2 = 80 N nach vorne.*

**Schräge Kraft:** Zwei Kräfte auf derselben Fläche wirken zusammen wie eine einzige, schräge Kraft:

$$F = \sqrt{F_1^2 + F_2^2} = \sqrt{60^2 + 80^2}\ \text{N} = 100\ \text{N}$$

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

## 4 · Eigenfrequenzen

*Wie schwingt mein Teil?*

Stößt man ein Teil an, schwingt es von selbst weiter, und zwar immer in denselben Frequenzen: seinen
**Eigenfrequenzen**. Zu jeder gehört eine **Eigenform**, also die Art, wie sich das Teil dabei verbiegt. Eine
Stimmgabel nutzt das aus. Bei Maschinen, Brücken und Drohnen ist es gefährlich: Werden sie genau im Takt einer
Eigenfrequenz angeregt, schaukelt sich die Schwingung auf (**Resonanz**).

1. Beispiel „Stimmgabel“ laden (📖 Anleitung → FEM), Reiter **FEM** öffnen und bei **Berechnung** „Eigenfrequenzen
   (Schwingung)“ wählen.
2. **📌 Einspannung wählen** und die Fläche anklicken, an der das Teil gehalten wird. Bei der Stimmgabel ist das die
   kleine runde Fläche unten am Stiel. Kräfte braucht man nicht. Ohne Einspannung schwingt das Teil frei schwebend.
3. **Werkstoff** „Baustahl S235“ wählen und **▶ FEM berechnen**.
4. Bei **Anzeige** die Eigenformen der Reihe nach ansehen. Das 3D-Bild bewegt sich dabei.

![Stimmgabel, Eigenform 3 bei 440 Hz](../../app/anleitung/img/fem_schwingung.png?v=1.6.0)

*Dritte Eigenform der Stimmgabel: Die Zinken schwingen gegeneinander, mit 440 Hz. Das ist der Kammerton a′.*

Die Stimmgabel hat mehrere Eigenfrequenzen: 170, 174, **440**, 502, 1 185 und 1 381 Hz. Bei den ersten beiden schwankt
die ganze Gabel auf ihrem Stiel. Hält man den Stiel in der Hand, klingen sie sofort ab. Nur bei der dritten bleibt
der Stiel fast in Ruhe, und deshalb hört man diesen Ton.

Für eine einzelne Zinke gibt es eine Formel. Sie gilt für jeden Stab mit rechteckigem Querschnitt, der an einem Ende
eingespannt ist ($l$: Länge, $h$: Dicke in Schwingrichtung):

$$f_1 = 0{,}1615 \cdot \frac{h}{l^2} \cdot \sqrt{\frac{E}{\rho}}$$

Mit $l = 84{,}4\ \text{mm}$ und $h = 4\ \text{mm}$ liefert sie 469 Hz. Die FEM kommt auf 440 Hz, weil sich auch der
Bogen unter den Zinken mitbewegt. Wichtig: Hier muss man in Metern, Pascal und kg/m³ rechnen
($E = 210 \cdot 10^9\ \text{Pa}$, $\rho = 7850\ \text{kg/m}^3$).

Die Farben zeigen nur, welche Stellen stark und welche kaum schwingen. Wie weit das Teil wirklich ausschlägt, hängt
vom Anstoß und von der Dämpfung ab. Das sagt diese Rechnung nicht.

## 5 · Wärme

*Wie warm wird mein Teil?*

Ein Chip, ein LED-Streifen oder ein Motor gibt Wärme ab. Sie fließt durch das Bauteil und von seiner Oberfläche an die
Luft. NIT-CAD berechnet, welche Temperatur sich an jeder Stelle einstellt, wenn man lange genug wartet.

1. Beispiel „Kühlkörper“ laden, Reiter **FEM** öffnen und bei **Berechnung** „Wärme (Temperatur)“ wählen.
2. **🔥 Wärmefläche wählen** und die Unterseite anklicken. Dort sitzt der Chip.
3. „Heizleistung“ und 5 W einstellen. Die andere Möglichkeit ist eine „feste Temperatur“, zum Beispiel für eine
   Heizplatte mit 60 °C. Mit **＋** kommen weitere warme oder kalte Flächen dazu.
4. **Umgebung** und **Kühlung** einstellen: Alle Flächen, die weder warm noch eingespannt sind, geben Wärme an die
   Umgebung ab.
5. **Werkstoff** „Aluminium“ wählen und **▶ FEM berechnen**.

![Temperaturverteilung im Kühlkörper](../../app/anleitung/img/fem_waerme.png?v=1.6.0)

*Kühlkörper aus Aluminium mit 5 W in ruhender Luft: Die Unterseite wird 56,5 °C warm, die Rippenspitzen sind kaum
kühler.*

**Von Hand:** Im Gleichgewicht gibt die Oberfläche $A$ genau so viel Wärme ab, wie hineinfließt. Wie gut das geht, sagt
der **Wärmeübergang** $h$: etwa 10 W/(m²·K) in ruhender Luft, 50 mit Lüfter, 1 000 in fließendem Wasser.

$$P = h \cdot A \cdot \Delta T \quad\Rightarrow\quad \Delta T = \frac{P}{h \cdot A}$$

Der Kühlkörper hat ohne die Unterseite $A = 0{,}01386\ \text{m}^2$ Oberfläche. $\Delta T = 36\ \text{K}$, also 56 °C bei
20 °C Umgebung. Die Rechnung mit FEM ergibt:

| Kühlkörper, 5 W | von Hand | FEM (höchste Temperatur) |
|---|---:|---:|
| 7 Rippen, ruhende Luft | 56,1 °C | 56,5 °C |
| 12 Rippen, ruhende Luft | 42,6 °C | 42,9 °C |
| 7 Rippen, Lüfter | 27,2 °C | 27,6 °C |
| 7 Rippen, ruhende Luft, aus PLA | 56,1 °C | 290 °C |

Bei PLA stimmt die einfache Formel überhaupt nicht: PLA leitet Wärme rund 1 500-mal schlechter als Aluminium. Die
Wärme staut sich an der Unterseite, bevor sie die Rippen erreicht. Ein gedruckter Kühlkörper würde schmelzen. NIT-CAD
warnt, wenn ein Kunststoff zu warm wird.

### Wärmespannung

Warme Teile dehnen sich aus. Ein Stab der Länge $l$ wird um $\Delta l = \alpha \cdot l \cdot \Delta T$ länger. Hält man
ihn an beiden Enden fest, kann er das nicht, und es entsteht eine Spannung:

$$\sigma = E \cdot \alpha \cdot \Delta T$$

Bei Baustahl und 100 K Erwärmung sind das rund 250 N/mm², mehr als die Streckgrenze. Deshalb haben Brücken Dehnfugen.
Wähle zusätzlich zur Wärme eine **📌 Einspannung**, dann zeigt NIT-CAD auch Spannung, Verschiebung und Sicherheit an.

## 6 · Werkstoffe (Richtwerte für den Unterricht)

| Werkstoff | E-Modul in N/mm² | ν | Dichte in kg/m³ | Festigkeit R in N/mm² |
|---|---:|---:|---:|---|
| PLA (3D-Druck) | 3 500 | 0,36 | 1 240 | 50 (Zugfestigkeit) |
| PETG (3D-Druck) | 2 100 | 0,38 | 1 270 | 45 (Zugfestigkeit) |
| ABS (3D-Druck) | 2 200 | 0,35 | 1 040 | 40 (Zugfestigkeit) |
| Baustahl S235 | 210 000 | 0,30 | 7 850 | 235 (Streckgrenze) |
| Aluminium EN AW-6060 | 70 000 | 0,33 | 2 700 | 150 (Streckgrenze) |
| Messing CuZn39Pb3 | 97 000 | 0,35 | 8 470 | 250 (Streckgrenze) |
| Holz, Fichte (längs zur Faser) | 11 000 | 0,30 | 470 | 40 |

Für Wärme und Wärmespannung kommen diese Werte dazu:

| Werkstoff | Wärmeleitfähigkeit λ in W/(m·K) | Längenausdehnung α in 10⁻⁶/K | wird weich ab etwa |
|---|---:|---:|---:|
| PLA (3D-Druck) | 0,13 | 68 | 55 °C |
| PETG (3D-Druck) | 0,20 | 60 | 70 °C |
| ABS (3D-Druck) | 0,17 | 90 | 95 °C |
| Baustahl S235 | 50 | 12 | – |
| Aluminium EN AW-6060 | 200 | 23 | – |
| Messing CuZn39Pb3 | 120 | 21 | – |
| Holz, Fichte | 0,22 | 4 | – |

Datenblätter schwanken stark. Gedruckte Teile sind quer zu den Schichten deutlich schwächer als das Material
selbst.

## 7 · Grenzen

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
- **Wärme:** NIT-CAD berechnet nur den Endzustand, nicht, wie lange das Aufwärmen dauert. Der Wärmeübergang ist ein
  grober Schätzwert, und Wärmestrahlung fehlt. Die Werkstoffwerte bleiben bei jeder Temperatur gleich, obwohl
  Kunststoff schon weit vor dem Schmelzen weicher wird.

## 8 · Prüfen: Rechnet die FEM richtig?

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

![Biegebalken](../../app/anleitung/img/fem_balken.png?v=1.6.0)

*Oben Zug, unten Druck, in der Mitte (neutrale Faser) fast keine Spannung. Verformung 20-fach überhöht.*

Dass „fein“ etwas über 60 N/mm² liegt, ist richtig so: Direkt an der starren Einspannung wird die
Querkontraktion behindert. Dort entsteht eine kleine Spannungsspitze, die die einfache Balkenformel nicht kennt.

Derselbe Balken eignet sich auch für die anderen Berechnungen:

| Biegebalken aus Baustahl | von Hand | FEM (Netz mittel) |
|---|---:|---:|
| erste Eigenfrequenz, links eingespannt | 835 Hz | 834 Hz |
| Ausdehnung von 20 auf 120 °C, links eingespannt | 0,120 mm | 0,122 mm |

## 9 · Aufgaben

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
7. **Schräge Kraft:** Setze am Balken F1 = 60 N nach unten und F2 = 80 N nach vorne auf die rechte Stirnfläche.
   Vergleiche die Verschiebung mit der von 100 N nach unten. Warum ist sie gleich, die größte Spannung aber höher?
8. **Eine Oktave höher:** Eine Stimmgabel soll 880 Hz haben. Wie lang müssen die Zinken nach der Formel sein? Prüfe
   mit FEM. Warum musst du sie noch etwas kürzer machen?
9. **Welches Material klingt wie?** Rechne die Stimmgabel mit Stahl, Aluminium, Messing und PLA. Vergleiche mit
   $\sqrt{E/\rho}$. Warum klingen Stahl und Aluminium fast gleich hoch?
10. **Kühlkörper:** Der Chip mit 5 W darf höchstens 50 °C warm werden, ohne Lüfter. Finde Maße mit möglichst wenig
    Material. Was bringt mehr: höhere Rippen, mehr Rippen oder dickere Rippen?

## Technik

- `app/fem_runner.py` läuft in `freecadcmd`. Es liest die STEP-Datei des Modells und gibt die Flächen für die
  Auswahl aus. Dann baut es die Analyse auf (`ObjectsFem`: Werkstoff, Einspannung, Kräfte bzw. Druck, Temperaturen,
  Heizleistung und Kühlung), vernetzt mit Gmsh (2. Ordnung) und löst mit CalculiX: statisch, Eigenfrequenzen
  (`frequency`) oder stationäre Wärmeleitung (`thermomech`). Das Ergebnis (Oberfläche, Verschiebungen,
  Vergleichsspannung, Temperaturen, Eigenformen) geht als JSON an die 3D-Ansicht.
- Eigenfrequenzen ohne Einspannung: Die sechs Bewegungen, bei denen sich das Teil gar nicht verformt (verschieben und
  drehen), haben die Frequenz 0 und werden weggelassen.
- `tests/test_fem_rechnet.py` vergleicht alle Berechnungen mit den Formeln (nur wenn FreeCAD installiert ist).
- Netzgröße: aus der Diagonale des Teils und seiner dünnsten Stelle. Für Rundungen und Schrift ist eine
  Mindestgröße gesetzt, damit Gmsh nicht endlos verfeinert. Zeitlimit 120 s für das Netz, sonst ein Hinweis
  („grob“ wählen oder Details weglassen).
- Verzerrte Elemente (grobes Netz an Bohrungen und Rundungen): NIT-CAD vernetzt von selbst noch einmal mit geraden
  statt gekrümmten Elementkanten.
- FreeCAD 26.3 für Windows liefert Gmsh ohne die nötige Datei `libomp140.x86_64.dll` aus
  ([FreeCAD-Meldung 34747](https://github.com/FreeCAD/FreeCAD/issues/34747)). NIT-CAD legt dafür eine Kopie von FreeCADs
  `libomp.dll` in seinen Arbeitsordner. An der FreeCAD-Installation ändert sich nichts.
- Unterbestimmte Lagerung (das Teil könnte wegfliegen) erkennt NIT-CAD und meldet „nicht ausreichend eingespannt“.
