**Guide:** [Overview](README.md) · [Setup](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [Onshape](onshape.md) · FEM · [Projects](aufgaben.md) ·
[Security](sicherheit.md) · [Teachers](lehrkraefte.md) · [Deutsch](../fem.md)

# FEM in NIT-CAD – will my part hold?

*Finite element method for upper secondary school · in the FreeCAD and SolidCraft tabs*

Before a part is printed or manufactured, you want to know: Where is it stressed most? How much does it bend?
Will it hold? The **finite element method (FEM)** calculates this for any shape. NIT-CAD uses **FreeCAD** on your own
computer for the calculation: **Gmsh** divides the part into a mesh, **CalculiX** solves the equations. You do not need
a cloud or an account. With the same method NIT-CAD also finds out [how a part vibrates](#4--natural-frequencies) and
[how warm it gets](#5--heat).

FEM is only available in the **FreeCAD** and **SolidCraft** tabs. Only they produce real faces (STEP) that you can put
forces on. PythonSCAD only produces triangle meshes.

In NIT-CAD you find the same guide under 📖 **Guide → FEM**, with buttons that load the examples.

## 1 · The idea

For a straight beam there are ready-made formulas, but not for a trolley token with a loop, a recess and letters. This
is why FEM divides the part into many thousands of small tetrahedra, the **finite elements**. For each element it is
easy to calculate how it deforms when forces act on its corners (the **nodes**), like in a grid of springs. All the
elements together give one large system of linear equations:

$$K \cdot u = F$$

- $K$: stiffness matrix (how stiff the grid of springs is)
- $F$: forces at the nodes
- $u$: the displacements of all the nodes, which we want to find

With 10,000 nodes, that makes 30,000 unknowns. A computer solves this in seconds. The displacements give the strains
$\varepsilon$, and with **Hooke’s law** we get the stresses:

$$\sigma = E \cdot \varepsilon$$

NIT-CAD uses quadratic tetrahedra (10 nodes per element). They represent bending much better than simple tetrahedra with
4 nodes.

## 2 · How to calculate in NIT-CAD

1. **Build the model** (FreeCAD or SolidCraft tab), then open the **FEM** tab at the bottom. **Calculate** is set to
   “Strength (forces)”.
2. **📌 Choose fixed faces**, then click the faces in the 3D view that are held in place. They turn blue.
   **➜ Choose load faces**, then click the faces on which the force acts. They turn red and get an arrow.
3. Choose the **force** in newtons (10 N ≈ the weight of 1 kg) and its **direction** (along an axis or “press at right
   angles onto the face”), the **material** and the **mesh** (coarse, medium, fine).
4. **▶ Calculate FEM**. After a few seconds the part is coloured: blue means hardly any stress, red means high stress. A
   ball marks the highest stress.

![Fixed face (blue) and load face (red)](../../../app/anleitung/en/img/fem_flaechen.png?v=1.5.0)

*Trolley token: The hole is fixed (the key ring), and a force of 50 N pulls the edge of the token to the left.*

![Stress distribution](../../../app/anleitung/en/img/fem_ergebnis.png?v=1.5.0)

*Result (PLA, medium mesh, 12,485 nodes, about 10 s): The largest equivalent stress of 9.9 N/mm² is where the token meets
the handle. Safety factor S = 50 / 9.9 ≈ 5 → sufficient.*

More ways to look at the result:

- **Displacement**: The deformation is shown exaggerated (slider “Exaggeration”).
- **red = strength reached**: The colour scale ends at the strength R. Red areas would fail.
- **Other colours**: Some people find it hard to tell red from green. Under **⚙ Options → FEM colours** there is the
  **Viridis** scale: purple means hardly any stress, yellow means high stress.
- **💬 Result to chat**: The AI gets all the numbers and can explain them or suggest improvements.
- **🧩 Open FEM in FreeCAD**: Opens the complete analysis in the FEM workbench of FreeCAD.

As soon as you change a setting, the old result disappears. This way the numbers and the picture always belong to the
current settings. Then click **▶ Calculate FEM** again.

### Several forces at once

**＋** adds another force (up to six), **－** removes the one that is shown. The list next to these buttons sets which force
you are working on. In the 3D view the arrows are called F1, F2 and so on; the selected force is bright red.

![Cantilever beam with two forces](../../../app/anleitung/en/img/fem_kraefte.png?v=1.5.0)

*Two forces on the same face: F1 = 60 N downwards and F2 = 80 N to the front.*

**Force at an angle:** Two forces on the same face act together like one single force at an angle:

$$F = \sqrt{F_1^2 + F_2^2} = \sqrt{60^2 + 80^2}\ \text{N} = 100\ \text{N}$$

## 3 · Equivalent stress and safety factor

At every point of a part, tension, compression and shear act at the same time, in different directions. To compare this
with a **tensile test**, we combine everything into one number, the **equivalent stress (von Mises)**:

$$\sigma_v = \sqrt{\tfrac{1}{2}\left[(\sigma_1-\sigma_2)^2 + (\sigma_2-\sigma_3)^2 + (\sigma_3-\sigma_1)^2\right]}$$

Here $\sigma_1, \sigma_2, \sigma_3$ are the principal stresses. In pure tension, $\sigma_v$ is simply the tensile
stress. The **safety factor** compares the strength $R$ with the largest stress:

$$S = \frac{R}{\sigma_{v,\max}}$$

At $S = 1$ the strength is just reached. Materials vary, loads are uncertain, and the model is simplified. So we ask for
more: NIT-CAD uses **S ≥ 1.5** for metals and **S ≥ 2** for 3D printing and wood.

## 4 · Natural frequencies

*How does my part vibrate?*

When you knock a part, it carries on vibrating by itself, always at the same frequencies: its **natural frequencies**. Each
one has its own **mode shape**, which is the way the part bends while it vibrates. A tuning fork makes use of this. In
machines, bridges and drones it is dangerous: If something drives them exactly at a natural frequency, the vibration builds
up (**resonance**).

1. Load the example “tuning fork” (📖 Guide → FEM), open the **FEM** tab and set **Calculate** to “Natural frequencies
   (vibration)”.
2. **📌 Choose fixed faces** and click the face where the part is held. For the tuning fork this is the small round face at
   the bottom of the handle. You do not need any forces. Without a fixed face the part vibrates floating freely.
3. Choose the **material** “Structural steel S235” and click **▶ Calculate FEM**.
4. Next to **Show**, look at the mode shapes one after the other. The 3D view moves.

![Tuning fork, mode shape 3 at 440 Hz](../../../app/anleitung/en/img/fem_schwingung.png?v=1.5.0)

*Third mode shape of the tuning fork: The prongs swing towards and away from each other, at 440 Hz. This is concert pitch,
A4.*

The tuning fork has several natural frequencies: 170, 174, **440**, 502, 1,185 and 1,381 Hz. In the first two, the whole
fork sways on its handle. When you hold the handle in your hand, they die away at once. Only in the third one does the
handle stay almost still, and this is why you hear that note.

For a single prong there is a formula. It is valid for any bar with a rectangular cross-section that is fixed at one end
($l$: length, $h$: thickness in the direction of vibration):

$$f_1 = 0.1615 \cdot \frac{h}{l^2} \cdot \sqrt{\frac{E}{\rho}}$$

With $l = 84.4\ \text{mm}$ and $h = 4\ \text{mm}$ it gives 469 Hz. FEM gives 440 Hz, because the bend below the prongs
moves too. Important: Here you have to calculate in metres, pascals and kg/m³ ($E = 210 \cdot 10^9\ \text{Pa}$,
$\rho = 7850\ \text{kg/m}^3$).

The colours only show which places vibrate a lot and which hardly at all. How far the part really moves depends on the
knock and on the damping. This calculation does not tell you that.

## 5 · Heat

*How warm does my part get?*

A chip, an LED strip or a motor gives off heat. The heat flows through the part and from its surface into the air. NIT-CAD
calculates the temperature at every point once you have waited long enough.

1. Load the example “heat sink”, open the **FEM** tab and set **Calculate** to “Heat (temperature)”.
2. **🔥 Choose heat faces** and click the underside. This is where the chip sits.
3. Set “heating power” and 5 W. The other option is a “fixed temperature”, for example for a hot plate at 60 °C. Use **＋**
   to add more warm or cold faces.
4. Set the **surroundings** and the **cooling**: All faces that are neither warm nor fixed give off heat to the
   surroundings.
5. Choose the **material** “Aluminium” and click **▶ Calculate FEM**.

![Temperature distribution in the heat sink](../../../app/anleitung/en/img/fem_waerme.png?v=1.5.0)

*Aluminium heat sink with 5 W in still air: The underside reaches 56.5 °C, and the tips of the fins are hardly any cooler.*

**By hand:** In equilibrium, the surface $A$ gives off exactly as much heat as flows in. How well this works is described by
the **heat transfer coefficient** $h$: about 10 W/(m²·K) in still air, 50 with a fan, 1,000 in flowing water.

$$P = h \cdot A \cdot \Delta T \quad\Rightarrow\quad \Delta T = \frac{P}{h \cdot A}$$

Without its underside, the heat sink has a surface of $A = 0.01386\ \text{m}^2$. $\Delta T = 36\ \text{K}$, which makes
56 °C in surroundings of 20 °C. FEM gives:

| Heat sink, 5 W | by hand | FEM (highest temperature) |
|---|---:|---:|
| 7 fins, still air | 56.1 °C | 56.5 °C |
| 12 fins, still air | 42.6 °C | 42.9 °C |
| 7 fins, fan | 27.2 °C | 27.6 °C |
| 7 fins, still air, made of PLA | 56.1 °C | 290 °C |

For PLA the simple formula is completely wrong: PLA conducts heat about 1,500 times worse than aluminium. The heat builds up
at the underside before it reaches the fins. A printed heat sink would melt. NIT-CAD warns you when a plastic gets too warm.

### Thermal stress

Warm parts expand. A bar of length $l$ becomes longer by $\Delta l = \alpha \cdot l \cdot \Delta T$. If you hold it at both
ends, it cannot do this, and a stress builds up:

$$\sigma = E \cdot \alpha \cdot \Delta T$$

For structural steel that is heated by 100 K, this is about 250 N/mm², more than the yield strength. This is why bridges have
expansion joints. If you choose **📌 fixed faces** in addition to the heat, NIT-CAD also shows the stress, the displacement
and the safety factor.

## 6 · Materials (approximate values for lessons)

| Material | Young’s modulus E in N/mm² | ν | Density in kg/m³ | Strength R in N/mm² |
|---|---:|---:|---:|---|
| PLA (3D print) | 3,500 | 0.36 | 1,240 | 50 (tensile strength) |
| PETG (3D print) | 2,100 | 0.38 | 1,270 | 45 (tensile strength) |
| ABS (3D print) | 2,200 | 0.35 | 1,040 | 40 (tensile strength) |
| Structural steel S235 | 210,000 | 0.30 | 7,850 | 235 (yield strength) |
| Aluminium EN AW-6060 | 70,000 | 0.33 | 2,700 | 150 (yield strength) |
| Brass CuZn39Pb3 | 97,000 | 0.35 | 8,470 | 250 (yield strength) |
| Wood, spruce (along the grain) | 11,000 | 0.30 | 470 | 40 |

For heat and thermal stress you also need these values:

| Material | Thermal conductivity λ in W/(m·K) | Thermal expansion α in 10⁻⁶/K | softens at about |
|---|---:|---:|---:|
| PLA (3D print) | 0.13 | 68 | 55 °C |
| PETG (3D print) | 0.20 | 60 | 70 °C |
| ABS (3D print) | 0.17 | 90 | 95 °C |
| Structural steel S235 | 50 | 12 | – |
| Aluminium EN AW-6060 | 200 | 23 | – |
| Brass CuZn39Pb3 | 120 | 21 | – |
| Wood, spruce | 0.22 | 4 | – |

Data sheets vary a lot. Printed parts are clearly weaker across the layers than the material itself.

## 7 · Limits

- **Linear elastic:** The calculation uses small deformations and assumes that Hooke’s law applies without any limit. It
  does not tell you what happens *after* the strength is exceeded (yielding, tearing, breaking). It only tells you
  *that* it happens.
- **Singularities:** At sharp inside corners and right at the fixed faces, the calculated stress grows as the mesh gets
  finer. In theory it becomes infinite there. NIT-CAD tells you when the peak is far above the rest of the part
  (compared with the 99 % value). The remedy: round the corners, on the real part too.
- **Mesh:** A mesh that is too coarse makes the part too stiff. Compare coarse, medium and fine. If the result hardly
  changes, the mesh is fine enough (convergence).
- **3D prints and wood** are anisotropic: Their strength depends on the direction. The calculation assumes that the
  material is the same in all directions.
- **Boundary conditions** are assumptions. Is the face really rigid? Does the force act evenly? This often changes the
  result more than a finer mesh does.
- **Heat:** NIT-CAD only calculates the final state, not how long the warming up takes. The heat transfer coefficient is a
  rough estimate, and heat radiation is left out. The material values stay the same at every temperature, although plastic
  becomes softer long before it melts.

## 8 · Checking: Does FEM calculate correctly?

A cantilever beam, fixed at one end, 100 × 10 × 10 mm, structural steel. The left end face is fixed, and 100 N act
downwards on the right one (example “cantilever beam” in the guide).

$$\sigma_{\max} = \frac{F \cdot l}{W_b}, \quad W_b = \frac{b \cdot h^2}{6} \qquad\qquad f = \frac{F \cdot l^3}{3 \cdot E \cdot I}, \quad I = \frac{b \cdot h^3}{12}$$

By hand: $W_b = 166.7\ \text{mm}^3$, so $\sigma_{\max} = 60\ \text{N/mm}^2$. $I = 833.3\ \text{mm}^4$, so
$f = 0.1905\ \text{mm}$.

| Mesh | σ<sub>v,max</sub> (FEM) | Displacement (FEM) | Calculation time |
|---|---:|---:|---:|
| coarse | 58.6 N/mm² | 0.1896 mm | ≈ 2 s |
| medium | 59.6 N/mm² | 0.1908 mm | ≈ 2 s |
| fine | 60.6 N/mm² | 0.1910 mm | ≈ 3 s |
| *by hand* | *60.0 N/mm²* | *0.1905 mm* | |

![Cantilever beam](../../../app/anleitung/en/img/fem_balken.png?v=1.5.0)

*Tension at the top, compression at the bottom, almost no stress in the middle (neutral axis). Deformation exaggerated
20 ×.*

It is correct that “fine” is slightly above 60 N/mm²: Right at the rigid fixed end, the beam cannot contract sideways.
This causes a small stress peak there that the simple beam formula does not know about.

You can use the same beam for the other calculations too:

| Cantilever beam, structural steel | by hand | FEM (medium mesh) |
|---|---:|---:|
| first natural frequency, fixed on the left | 835 Hz | 834 Hz |
| expansion from 20 to 120 °C, fixed on the left | 0.120 mm | 0.122 mm |

## 9 · Exercises

1. **Linear?** Double the force. What happens to the stress and the displacement? Explain why with $K \cdot u = F$.
2. **Material:** Calculate the token with PLA and with aluminium. Compare the stress, the displacement and the safety
   factor. Why does the stress hardly change, but the displacement a lot?
3. **Thickness:** For the beam, estimate how $\sigma_{\max}$ changes when the height $h$ goes up from 10 to 15 mm. Check
   with the slider and FEM.
4. **Mesh study:** Calculate the token with coarse, medium and fine. Plot $\sigma_{v,\max}$ against the number of nodes.
   Does the result converge?
5. **Notch effect:** For the FreeCAD token, set the edge fillet to 0 and to 1 mm. How does the stress change where the
   token meets the handle?
6. **Optimising:** Make the token as light as possible (the mass is shown in the result), but with S ≥ 2 at a pull of
   50 N.
7. **Force at an angle:** On the right end face of the beam, put F1 = 60 N downwards and F2 = 80 N to the front. Compare the
   displacement with the one for 100 N downwards. Why is it the same, although the largest stress is higher?
8. **One octave higher:** A tuning fork is supposed to have 880 Hz. How long do the prongs have to be according to the
   formula? Check with FEM. Why do you have to make them a little shorter still?
9. **Which material sounds like what?** Calculate the tuning fork with steel, aluminium, brass and PLA. Compare with
   $\sqrt{E/\rho}$. Why do steel and aluminium have almost the same pitch?
10. **Heat sink:** The chip with 5 W may get no warmer than 50 °C, without a fan. Find dimensions that use as little material
    as possible. What helps more: taller fins, more fins or thicker fins?

## Technical background

- `app/fem_runner.py` runs in `freecadcmd`. It reads the STEP file of the model and outputs the faces for you to choose
  from. Then it sets up the analysis (`ObjectsFem`: material, fixed faces, forces or pressure, temperatures, heating power
  and cooling), creates the mesh with Gmsh (2nd order) and solves it with CalculiX: static, natural frequencies
  (`frequency`) or steady-state heat conduction (`thermomech`). The result (surface, displacements, equivalent stress,
  temperatures, mode shapes) goes to the 3D view as JSON.
- Natural frequencies without fixed faces: The six movements in which the part does not deform at all (shifting and turning)
  have the frequency 0 and are left out.
- `tests/test_fem_rechnet.py` compares all the calculations with the formulas (only if FreeCAD is installed).
- Mesh size: based on the diagonal of the part and its thinnest point. There is a minimum size for fillets and
  lettering, so that Gmsh does not keep refining forever. The time limit for the mesh is 120 s; after that you get a
  message (choose “coarse” or leave out details).
- Distorted elements (coarse mesh at holes and curves): NIT-CAD automatically creates the mesh again with straight
  instead of curved element edges.
- FreeCAD 26.3 for Windows ships Gmsh without the file `libomp140.x86_64.dll` that it needs
  ([FreeCAD issue 34747](https://github.com/FreeCAD/FreeCAD/issues/34747)). NIT-CAD therefore puts a copy of FreeCAD's own
  `libomp.dll` into its working folder. The FreeCAD installation is not changed.
- If the part is not held firmly enough (it could fly away), NIT-CAD notices this and reports “not held firmly enough”.
