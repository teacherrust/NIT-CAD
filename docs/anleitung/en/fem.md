**Guide:** [Overview](README.md) · [Setup](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · FEM · [Projects](aufgaben.md) ·
[Security](sicherheit.md) · [Teachers](lehrkraefte.md) · [Deutsch](../fem.md)

# FEM in NIT-CAD – will my part hold?

*Finite element method for upper secondary school · in the FreeCAD and SolidCraft tabs*

Before a part is printed or manufactured, you want to know: Where is it stressed most? How much does it bend?
Will it hold? The **finite element method (FEM)** calculates this for any shape. NIT-CAD uses **FreeCAD** on your own
computer for the calculation: **Gmsh** divides the part into a mesh, **CalculiX** solves the equations. You do not need
a cloud or an account.

FEM is only available in the **FreeCAD** and **SolidCraft** tabs. Only they produce real faces (STEP) that you can put
forces on. OpenSCAD and PythonSCAD only produce triangle meshes.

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

1. **Build the model** (FreeCAD or SolidCraft tab), then open the **FEM** tab at the bottom.
2. **📌 Choose fixed faces**, then click the faces in the 3D view that are held in place. They turn blue.
   **➜ Choose load faces**, then click the faces on which the force acts. They turn red and get an arrow.
3. Choose the **force** in newtons (10 N ≈ the weight of 1 kg) and its **direction** (along an axis or “press at right
   angles onto the face”), the **material** and the **mesh** (coarse, medium, fine).
4. **▶ Calculate FEM**. After a few seconds the part is coloured: blue means hardly any stress, red means high stress. A
   ball marks the highest stress.

![Fixed face (blue) and load face (red)](../../../app/anleitung/en/img/fem_flaechen.png?v=1.4.0)

*Trolley token: The hole is fixed (the key ring), and a force of 50 N pulls the edge of the token to the left.*

![Stress distribution](../../../app/anleitung/en/img/fem_ergebnis.png?v=1.4.0)

*Result (PLA, medium mesh, 12,485 nodes, about 10 s): The largest equivalent stress of 9.9 N/mm² is where the token meets
the handle. Safety factor S = 50 / 9.9 ≈ 5 → sufficient.*

More ways to look at the result:

- **Displacement**: The deformation is shown exaggerated (slider “Exaggeration”).
- **red = strength reached**: The colour scale ends at the strength R. Red areas would fail.
- **💬 Result to chat**: The AI gets all the numbers and can explain them or suggest improvements.
- **🧩 Open FEM in FreeCAD**: Opens the complete analysis in the FEM workbench of FreeCAD.

## 3 · Equivalent stress and safety factor

At every point of a part, tension, compression and shear act at the same time, in different directions. To compare this
with a **tensile test**, we combine everything into one number, the **equivalent stress (von Mises)**:

$$\sigma_v = \sqrt{\tfrac{1}{2}\left[(\sigma_1-\sigma_2)^2 + (\sigma_2-\sigma_3)^2 + (\sigma_3-\sigma_1)^2\right]}$$

Here $\sigma_1, \sigma_2, \sigma_3$ are the principal stresses. In pure tension, $\sigma_v$ is simply the tensile
stress. The **safety factor** compares the strength $R$ with the largest stress:

$$S = \frac{R}{\sigma_{v,\max}}$$

At $S = 1$ the strength is just reached. Materials vary, loads are uncertain, and the model is simplified. So we ask for
more: NIT-CAD uses **S ≥ 1.5** for metals and **S ≥ 2** for 3D printing and wood.

## 4 · Materials (approximate values for lessons)

| Material | Young’s modulus E in N/mm² | ν | Density in kg/m³ | Strength R in N/mm² |
|---|---:|---:|---:|---|
| PLA (3D print) | 3,500 | 0.36 | 1,240 | 50 (tensile strength) |
| PETG (3D print) | 2,100 | 0.38 | 1,270 | 45 (tensile strength) |
| ABS (3D print) | 2,200 | 0.35 | 1,040 | 40 (tensile strength) |
| Structural steel S235 | 210,000 | 0.30 | 7,850 | 235 (yield strength) |
| Aluminium EN AW-6060 | 70,000 | 0.33 | 2,700 | 150 (yield strength) |
| Brass CuZn39Pb3 | 97,000 | 0.35 | 8,470 | 250 (yield strength) |
| Wood, spruce (along the grain) | 11,000 | 0.30 | 470 | 40 |

Data sheets vary a lot. Printed parts are clearly weaker across the layers than the material itself.

## 5 · Limits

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

## 6 · Checking: Does FEM calculate correctly?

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

![Cantilever beam](../../../app/anleitung/en/img/fem_balken.png?v=1.4.0)

*Tension at the top, compression at the bottom, almost no stress in the middle (neutral axis). Deformation exaggerated
20 ×.*

It is correct that “fine” is slightly above 60 N/mm²: Right at the rigid fixed end, the beam cannot contract sideways.
This causes a small stress peak there that the simple beam formula does not know about.

## 7 · Exercises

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

## Technical background

- `app/fem_runner.py` runs in `freecadcmd`. It reads the STEP file of the model and outputs the faces for you to choose
  from. Then it sets up the analysis (`ObjectsFem`: material, fixed faces, force or pressure), creates the mesh with
  Gmsh (2nd order) and solves it with CalculiX. The result (surface, displacements, equivalent stress) goes to the 3D
  view as JSON.
- Mesh size: based on the diagonal of the part and its thinnest point. There is a minimum size for fillets and
  lettering, so that Gmsh does not keep refining forever. The time limit for the mesh is 120 s; after that you get a
  message (choose “coarse” or leave out details).
- If the part is not held firmly enough (it could fly away), NIT-CAD notices this and reports “not held firmly enough”.
