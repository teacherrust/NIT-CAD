// 3D-Ansicht für die CAD-Werkbank (three.js, Z-Achse nach oben wie in OpenSCAD)
import * as THREE from 'three';
import { OrbitControls } from './vendor/OrbitControls.js';

// Sprache: NIT-CAD ruft index.html?lang=de oder ?lang=en auf
const EN = document.documentElement.lang === 'en';
const txt = (de, en) => (EN ? en : de);
const LOCALE = txt('de-DE', 'en-GB');

const post = (type, data = {}) => console.log('@@viewer:' + JSON.stringify({ type, ...data }));

THREE.Object3D.DEFAULT_UP.set(0, 0, 1);
const host = document.getElementById('c');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
} catch (e) {
  document.getElementById('msg').innerHTML =
    txt('3D-Ansicht nicht verfügbar (WebGL fehlt).<br>In config.json "software_webgl": true setzen.',
        '3D view not available (WebGL is missing).<br>Set "software_webgl": true in config.json.');
  post('error', { message: String(e) });
  throw e;
}
renderer.setPixelRatio(window.devicePixelRatio);
host.appendChild(renderer.domElement);

const scene = new THREE.Scene();
let dark = document.documentElement.dataset.theme === 'dark';   // Dunkelmodus (setTheme)
scene.background = new THREE.Color(dark ? 0x1a2232 : 0xeef1f5);
const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 1e6);
camera.up.set(0, 0, 1);
camera.position.set(120, -160, 110);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.15;

scene.add(new THREE.HemisphereLight(0xffffff, 0x8a94a6, 1.6));
const headlight = new THREE.DirectionalLight(0xffffff, 1.6);
headlight.position.set(0.4, -0.6, 1);
camera.add(headlight);
scene.add(camera);

// Diagnose: index.html?mat=basic|lambert|phong|normal&edges=0&side=front&offset=0
const DBG = new URLSearchParams(location.search);
const matOpts = { color: 0xf2c94c, side: DBG.get('side') === 'front' ? THREE.FrontSide : THREE.DoubleSide };
if (DBG.get('offset') !== '0') Object.assign(matOpts, { polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
const FLAT = DBG.get('flat') === '1';   // flatShading im Shader (dFdx) – auf manchen Intel-Treibern Absturz
const MATS = {
  basic: () => new THREE.MeshBasicMaterial(matOpts),
  lambert: () => new THREE.MeshLambertMaterial({ ...matOpts, flatShading: FLAT }),
  normal: () => new THREE.MeshNormalMaterial({ side: matOpts.side, flatShading: FLAT }),
  phong: () => new THREE.MeshPhongMaterial({ ...matOpts, specular: 0x222222, shininess: 25, flatShading: FLAT }),
};
const material = (MATS[DBG.get('mat')] || MATS.phong)();
const edgeMaterial = new THREE.LineBasicMaterial({ color: 0x2b2b2b, transparent: true, opacity: 0.8 });
const EDGES = DBG.get('edges') !== '0';

let modelGroup = null;
let gridGroup = null;
let showEdges = true, showGrid = true, hasModel = false, lastFitDiag = 0;
let bbox = new THREE.Box3(new THREE.Vector3(-50, -50, 0), new THREE.Vector3(50, 50, 50));

// ------------------------------------------------------------------ STL
function parseSTL(buffer) {
  const dv = new DataView(buffer);
  if (buffer.byteLength >= 84) {
    const n = dv.getUint32(80, true);
    if (84 + n * 50 === buffer.byteLength) {
      const pos = new Float32Array(n * 9);
      for (let i = 0; i < n; i++) {
        const o = 84 + i * 50 + 12;
        for (let k = 0; k < 9; k++) pos[i * 9 + k] = dv.getFloat32(o + k * 4, true);
      }
      return pos;
    }
  }
  const text = new TextDecoder().decode(buffer);
  const re = /vertex\s+([-+\d.eE]+)\s+([-+\d.eE]+)\s+([-+\d.eE]+)/g;
  const out = [];
  let m;
  while ((m = re.exec(text))) out.push(+m[1], +m[2], +m[3]);
  return new Float32Array(out);
}

function meshStats(pos) {
  let vol = 0, area = 0;
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const ab = new THREE.Vector3(), ac = new THREE.Vector3();
  for (let i = 0; i < pos.length; i += 9) {
    a.set(pos[i], pos[i + 1], pos[i + 2]);
    b.set(pos[i + 3], pos[i + 4], pos[i + 5]);
    c.set(pos[i + 6], pos[i + 7], pos[i + 8]);
    vol += a.dot(b.clone().cross(c)) / 6;
    area += ab.subVectors(b, a).cross(ac.subVectors(c, a)).length() / 2;
  }
  return { volume: Math.abs(vol), area };
}

// ------------------------------------------------------------------ Raster
function niceStep(size) {
  const raw = size / 10;
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  for (const f of [1, 2, 5, 10]) if (raw <= f * p) return f * p;
  return 10 * p;
}

function buildGrid() {
  if (gridGroup) scene.remove(gridGroup);
  const size = bbox.getSize(new THREE.Vector3());
  const ext = Math.max(size.x, size.y, 20) * 1.6;
  const step = Math.max(niceStep(ext), 1);
  const half = Math.ceil(ext / 2 / step) * step;
  const cx = Math.round(((bbox.min.x + bbox.max.x) / 2) / step) * step;
  const cy = Math.round(((bbox.min.y + bbox.max.y) / 2) / step) * step;
  const minor = [], major = [];
  for (let v = -half; v <= half + 1e-9; v += step) {
    const isMajor = Math.abs(Math.round((v + cx) / step) % 5) === 0;
    const arr = isMajor ? major : minor;
    arr.push(cx + v, cy - half, 0, cx + v, cy + half, 0);
    arr.push(cx - half, cy + v, 0, cx + half, cy + v, 0);
  }
  gridGroup = new THREE.Group();
  const mk = (arr, color, opacity) => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(arr, 3));
    return new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color, transparent: true, opacity }));
  };
  if (dark) gridGroup.add(mk(minor, 0x64748b, 0.45), mk(major, 0x94a3b8, 0.5));
  else gridGroup.add(mk(minor, 0x94a3b8, 0.35), mk(major, 0x64748b, 0.6));
  const axLen = half * 0.5;
  const axes = dark ? [[0xf87171, [axLen, 0, 0]], [0x4ade80, [0, axLen, 0]], [0x60a5fa, [0, 0, axLen]]]
    : [[0xdc2626, [axLen, 0, 0]], [0x16a34a, [0, axLen, 0]], [0x2563eb, [0, 0, axLen]]];
  for (const [color, end] of axes) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, ...end], 3));
    gridGroup.add(new THREE.Line(g, new THREE.LineBasicMaterial({ color })));
  }
  gridGroup.visible = showGrid;
  scene.add(gridGroup);
  document.querySelector('#bGrid').title =
    txt(`Raster anzeigen (Kästchen = ${step} mm)`, `Show grid (squares = ${step} mm)`);
}

// ------------------------------------------------------------------ Kamera
const VIEWS = {
  iso: new THREE.Vector3(0.9, -1.25, 0.95),
  front: new THREE.Vector3(0, -1, 0.0001),
  right: new THREE.Vector3(1, 0, 0.0001),
  top: new THREE.Vector3(0, -0.0001, 1),
};

function setView(name) {
  const center = bbox.getCenter(new THREE.Vector3());
  let dir;
  if (name === 'fit' || !VIEWS[name]) {
    dir = camera.position.clone().sub(controls.target).normalize();
  } else {
    dir = VIEWS[name].clone().normalize();
  }
  // Abstand so wählen, dass der Quader um das Teil in Breite oder Höhe ins Bild passt
  // (statt der umhüllenden Kugel: lange, flache Teile wirken sonst winzig)
  const tmp = camera.clone();
  tmp.position.copy(center).add(dir);
  tmp.lookAt(center);
  tmp.updateMatrixWorld();
  const inv = tmp.matrixWorld.clone().invert();
  const tanV = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), tanH = tanV * camera.aspect;
  let dist = 0;
  const p = new THREE.Vector3();
  for (let k = 0; k < 8; k++) {
    p.set(k & 1 ? bbox.max.x : bbox.min.x, k & 2 ? bbox.max.y : bbox.min.y, k & 4 ? bbox.max.z : bbox.min.z);
    p.applyMatrix4(inv);                    // Kamerasystem: Mitte bei z = −1
    const depth = p.z + 1;
    dist = Math.max(dist, depth + Math.abs(p.x) / tanH, depth + Math.abs(p.y) / tanV);
  }
  dist = Math.max(dist * 1.15, 10);
  controls.target.copy(center);
  camera.position.copy(center).addScaledVector(dir, dist);
  camera.near = dist / 1000;
  camera.far = dist * 100;
  camera.updateProjectionMatrix();
  controls.update();
}

// ------------------------------------------------------------------ Modell laden
async function loadModel(url, opts = {}) {
  try {
    const res = await fetch(url, { cache: 'no-store' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const pos = parseSTL(await res.arrayBuffer());
    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    // Dreiecke sind nicht verbunden → berechnete Normalen = Flächennormalen (kantiger CAD-Look)
    if (!FLAT) geom.computeVertexNormals();
    geom.computeBoundingBox();
    const group = new THREE.Group();
    group.add(new THREE.Mesh(geom, material));
    const tris = pos.length / 9;
    if (EDGES) {
      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geom, 25), edgeMaterial);
      edges.visible = showEdges;
      edges.name = 'edges';
      group.add(edges);
    }
    if (modelGroup) {
      scene.remove(modelGroup);
      modelGroup.traverse(o => o.geometry && o.geometry.dispose());
    }
    modelGroup = group;
    scene.add(group);
    setDisplay('model');
    measurePts = [];                          // alte Messpunkte passen nicht mehr zum neuen Modell
    setMeasureHover(null);
    const first = !hasModel;
    hasModel = true;
    bbox = geom.boundingBox.clone();
    buildGrid();
    // Einpassen: beim ersten Modell, bei neuem Code (opts.fit) oder wenn sich die Größe stark ändert
    const diag = bbox.getSize(new THREE.Vector3()).length();
    const ratio = lastFitDiag ? diag / lastFitDiag : 1;
    if (first || opts.fit || ratio > 1.6 || ratio < 0.4) {
      setView(first ? 'iso' : 'fit');
      lastFitDiag = diag;
    }
    document.getElementById('msg').style.display = 'none';
    const size = bbox.getSize(new THREE.Vector3());
    const st = meshStats(pos);
    const f = v => (Math.round(v * 10) / 10).toLocaleString(LOCALE);
    const info = document.getElementById('info');
    info.style.display = 'block';
    info.textContent = `${f(size.x)} × ${f(size.y)} × ${f(size.z)} mm   ·   ${txt('Volumen', 'Volume')} ${f(st.volume / 1000)} cm³`;
    setBanner('', '');
    drawMeasure();
    post('loaded', {
      url, triangles: tris, size: [size.x, size.y, size.z],
      min: bbox.min.toArray(), max: bbox.max.toArray(), volume: st.volume, area: st.area,
    });
  } catch (e) {
    post('error', { url, message: String(e) });
  }
}

// ------------------------------------------------------------------ Anzeige umschalten (Modell · Flächenwahl · FEM)
let display = 'model';
function setDisplay(name) {
  display = name;
  if (modelGroup) modelGroup.visible = name === 'model';
  if (faceGroup) faceGroup.visible = name === 'faces';
  if (femGroup) femGroup.visible = name === 'fem';
  document.getElementById('legend').style.display = name === 'fem' && femGroup ? 'block' : 'none';
  if (name !== 'model' && measureOn) setMeasure(false);
  renderer.domElement.style.cursor = (name === 'faces' && pickMode) || (name === 'model' && measureOn) ? 'crosshair' : '';
  if (name !== 'faces') setHover(-1);
}

function useBox(box, fit) {
  bbox = box.clone();
  buildGrid();
  if (fit) setView('fit');
}

// ------------------------------------------------------------------ FEM: Flächen wählen
let faceGroup = null, faceData = null, faceMesh = null, vertFace = null, pickMode = null, hoverFace = -1;
let faceState = { fixed: new Set(), load: new Set(), dir: null };
const FACE_COL = { none: [0.95, 0.79, 0.30], fixed: [0.15, 0.39, 0.92], load: [0.86, 0.15, 0.15] };

let faceLoadSeq = 0, faceInfo = [];

// Je Fläche: ihre Punkte und die mittlere Normale (flächengewichtet; bei einem vollen Zylinder ≈ 0)
function buildFaceInfo(d) {
  const info = d.faces.map(() => ({ verts: new Set(), n: new THREE.Vector3(), area: 0 }));
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let t = 0; t < d.tri_face.length; t++) {
    const f = info[d.tri_face[t]];
    if (!f) continue;
    const i0 = d.tri[3 * t], i1 = d.tri[3 * t + 1], i2 = d.tri[3 * t + 2];
    a.fromArray(d.pos, 3 * i0); b.fromArray(d.pos, 3 * i1); c.fromArray(d.pos, 3 * i2);
    const cr = b.sub(a).cross(c.sub(a));       // Länge = doppelte Dreiecksfläche
    f.n.add(cr);
    f.area += cr.length();
    f.verts.add(i0); f.verts.add(i1); f.verts.add(i2);
  }
  for (const f of info) {
    if (f.area > 0) f.n.divideScalar(f.area);
    f.verts = [...f.verts];
  }
  return info;
}

async function loadFaces(url, state) {
  // Zustand sofort merken: setFaceStates() während des Ladens überschreibt ihn, und nach dem
  // Laden gilt immer der neueste Zustand (nicht der beim Start übergebene).
  setFaceStates(state || {});
  const seq = ++faceLoadSeq;
  try {
    const res = await fetch(url, { cache: 'no-store' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const d = await res.json();
    if (seq !== faceLoadSeq) return;          // inzwischen wurde etwas Neueres geladen
    faceData = d;
    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.Float32BufferAttribute(d.pos, 3));
    geom.setIndex(d.tri);
    geom.computeVertexNormals();
    vertFace = new Int32Array(d.pos.length / 3);
    for (let t = 0; t < d.tri_face.length; t++)
      for (let k = 0; k < 3; k++) vertFace[d.tri[3 * t + k]] = d.tri_face[t];
    faceInfo = buildFaceInfo(d);
    geom.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(d.pos.length), 3));
    const mat = new THREE.MeshPhongMaterial({ vertexColors: true, side: THREE.DoubleSide, specular: 0x222222,
      shininess: 25, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
    if (faceGroup) { scene.remove(faceGroup); faceGroup.traverse(o => o.geometry && o.geometry.dispose()); }
    faceGroup = new THREE.Group();
    faceMesh = new THREE.Mesh(geom, mat);
    faceGroup.add(faceMesh);
    const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geom, 25), edgeMaterial);
    faceGroup.add(edges);
    faceGroup.add(new THREE.Group());   // Pfeile (Index 2)
    scene.add(faceGroup);
    geom.computeBoundingBox();
    useBox(geom.boundingBox, !hasModel);
    setFaceStates({ fixed: [...faceState.fixed], load: [...faceState.load], dir: faceState.dir });
    setDisplay('faces');
    post('faces_loaded', { url, faces: d.faces.length });
  } catch (e) {
    post('error', { url, message: String(e) });
  }
}

function setFaceStates(s) {
  faceState = { fixed: new Set(s.fixed || []), load: new Set(s.load || []), dir: s.dir || null };
  if (!faceMesh) return;
  colorFaces();
  // Kraftpfeile: einer je Kraftfläche (Zug: beginnt an der Fläche, Druck: zeigt auf die Fläche)
  const arrows = faceGroup.children[2];
  arrows.clear();
  const diag = bbox.getSize(new THREE.Vector3()).length();
  for (const i of faceState.load) {
    const f = faceData.faces[i];
    if (!f || !faceInfo[i]) continue;
    const info = faceInfo[i];
    const dir = faceState.dir ? new THREE.Vector3(...faceState.dir) : info.n.clone().multiplyScalar(-1);
    if (dir.lengthSq() < 1e-9) continue;
    dir.normalize();
    const len = Math.max(diag * 0.18, 4);
    const nd = info.n.dot(dir);              // > 0: Kraft zieht von der Fläche weg
    let origin;
    if (nd < -0.15 && f.t === 'Plane') {
      // Druck auf eine ebene Fläche: Pfeilspitze in der Flächenmitte
      origin = new THREE.Vector3(...f.c).addScaledVector(dir, -len);
    } else {
      // Zug: Pfeil beginnt an der Fläche (an ihrem äußersten Rand in Kraftrichtung).
      // Sonst: Pfeilspitze an dem Rand, auf den die Kraft trifft.
      const p = extremePoint(info.verts, nd > 0.05 ? dir : dir.clone().negate(), diag * 0.02);
      origin = nd > 0.05 ? p : p.addScaledVector(dir, -len);
    }
    arrows.add(new THREE.ArrowHelper(dir, origin, len, 0xdc2626, len * 0.3, len * 0.16));
  }
}

// Mittelpunkt der Flächenpunkte, die in Richtung d am weitesten außen liegen
function extremePoint(verts, d, tol) {
  const P = faceData.pos, v = new THREE.Vector3();
  let best = -Infinity;
  for (const k of verts) best = Math.max(best, P[3 * k] * d.x + P[3 * k + 1] * d.y + P[3 * k + 2] * d.z);
  const sum = new THREE.Vector3();
  let n = 0;
  for (const k of verts) {
    v.set(P[3 * k], P[3 * k + 1], P[3 * k + 2]);
    if (v.dot(d) >= best - tol) { sum.add(v); n++; }
  }
  return n ? sum.divideScalar(n) : sum;
}

function colorFaces() {
  const col = faceMesh.geometry.getAttribute('color');
  for (let v = 0; v < vertFace.length; v++) {
    const f = vertFace[v];
    let c = faceState.fixed.has(f) ? FACE_COL.fixed : faceState.load.has(f) ? FACE_COL.load : FACE_COL.none;
    if (f === hoverFace) c = c.map(x => Math.min(1, x * 0.75 + 0.35));
    col.setXYZ(v, c[0], c[1], c[2]);
  }
  col.needsUpdate = true;
}

function setHover(f) {
  if (f === hoverFace) return;
  hoverFace = f;
  if (faceMesh) colorFaces();
}

function setPick(mode) {
  pickMode = mode || null;
  setDisplay(display);
}

const raycaster = new THREE.Raycaster();
function faceAt(ev) {
  if (!faceMesh || display !== 'faces') return -1;
  const r = renderer.domElement.getBoundingClientRect();
  const p = new THREE.Vector2(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  raycaster.setFromCamera(p, camera);
  const hit = raycaster.intersectObject(faceMesh, false)[0];
  return hit ? faceData.tri_face[hit.faceIndex] : -1;
}
let downAt = null;
renderer.domElement.addEventListener('pointerdown', ev => { downAt = [ev.clientX, ev.clientY]; });
renderer.domElement.addEventListener('pointerup', ev => {
  if (!downAt || !pickMode) return;
  const moved = Math.hypot(ev.clientX - downAt[0], ev.clientY - downAt[1]);
  downAt = null;
  if (moved > 5 || ev.button !== 0) return;
  const f = faceAt(ev);
  if (f >= 0) post('face', { face: f, mode: pickMode });
});
let hoverTimer = 0;
renderer.domElement.addEventListener('pointermove', ev => {
  if (!pickMode || display !== 'faces' || ev.buttons) return;
  const now = performance.now();
  if (now - hoverTimer < 40) return;
  hoverTimer = now;
  setHover(faceAt(ev));
});
renderer.domElement.addEventListener('pointerleave', () => setHover(-1));

// ------------------------------------------------------------------ Messen: zwei Punkte anklicken
// Ecken rasten ein (Eckpunkte der Dreiecke in der Nähe des Mauszeigers), sonst zählt der Punkt auf der Fläche.
let measureOn = false, measurePts = [], measureGroup = null, measureHover = null;
const MEASURE_COL = 0xe11d48, SNAP_PX = 12;
const fmtMM = v => v.toLocaleString(LOCALE, { maximumFractionDigits: 2, minimumFractionDigits: 0 });

function modelMesh() {
  return modelGroup && modelGroup.children.find(o => o.isMesh);
}

function screenPos(v) {
  const r = renderer.domElement.getBoundingClientRect();
  const p = v.clone().project(camera);
  return [(p.x + 1) / 2 * r.width, (1 - p.y) / 2 * r.height, p.z];
}

// Punkt unter dem Mauszeiger: {p, snapped} oder null
function measurePointAt(ev) {
  const mesh = modelMesh();
  if (!mesh || display !== 'model') return null;
  const r = renderer.domElement.getBoundingClientRect();
  const mouse = [ev.clientX - r.left, ev.clientY - r.top];
  raycaster.setFromCamera(new THREE.Vector2(mouse[0] / r.width * 2 - 1, -(mouse[1] / r.height) * 2 + 1), camera);
  const hit = raycaster.intersectObject(mesh, false)[0];
  if (!hit) return null;
  // Ecken in der Nähe: erst grob im Raum (Kugel um den Trefferpunkt, ein paar Pixel groß), dann genau am Bildschirm
  const arr = mesh.geometry.getAttribute('position').array, h = hit.point;
  const perPx = 2 * camera.position.distanceTo(h) * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / r.height;
  const rad2 = (SNAP_PX * perPx * 1.5) ** 2;
  const v = new THREE.Vector3();
  let best = null, bestD = SNAP_PX;
  for (let i = 0; i < arr.length; i += 3) {
    const dx = arr[i] - h.x, dy = arr[i + 1] - h.y, dz = arr[i + 2] - h.z;
    if (dx * dx + dy * dy + dz * dz > rad2) continue;
    v.set(arr[i], arr[i + 1], arr[i + 2]);
    const s = screenPos(v);
    const d = Math.hypot(s[0] - mouse[0], s[1] - mouse[1]);
    if (d < bestD) { bestD = d; best = v.clone(); }
  }
  return best ? { p: best, snapped: true } : { p: h.clone(), snapped: false };
}

function markerSize() {
  return Math.max(bbox.getSize(new THREE.Vector3()).length() * 0.008, 0.12);
}

function marker(p, color, opacity = 1) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(markerSize(), 16, 12),
    new THREE.MeshBasicMaterial({ color, depthTest: false, transparent: true, opacity }));
  m.position.copy(p);
  m.renderOrder = 10;
  return m;
}

function drawMeasure() {
  if (measureGroup) { scene.remove(measureGroup); measureGroup.traverse(o => o.geometry && o.geometry.dispose()); }
  measureGroup = new THREE.Group();
  for (const p of measurePts) measureGroup.add(marker(p, MEASURE_COL));
  if (measurePts.length === 2) {
    const g = new THREE.BufferGeometry().setFromPoints(measurePts);
    const line = new THREE.Line(g, new THREE.LineBasicMaterial({ color: MEASURE_COL, depthTest: false }));
    line.renderOrder = 10;
    measureGroup.add(line);
  }
  scene.add(measureGroup);
  updateMeasureLabel();
}

function measureText() {
  if (!measureOn) return '';
  if (measurePts.length === 0) return txt('📏 Ersten Punkt anklicken – Ecken rasten ein.', '📏 Click the first point – corners snap.');
  if (measurePts.length === 1) return txt('📏 Zweiten Punkt anklicken.', '📏 Click the second point.');
  const d = measurePts[1].clone().sub(measurePts[0]);
  return `📏 ${txt('Abstand', 'Distance')} <b>${fmtMM(d.length())} mm</b>   ·   X ${fmtMM(Math.abs(d.x))} · Y ${fmtMM(Math.abs(d.y))} · ` +
    `Z ${fmtMM(Math.abs(d.z))} mm   ·   ${txt('neuer Klick: neu messen', 'click again: measure again')}`;
}

function updateMeasureLabel() {
  const el = document.getElementById('measure');
  el.innerHTML = measureText();
  el.style.display = measureOn ? 'block' : 'none';
  const tag = document.getElementById('mtag');
  if (measurePts.length === 2 && measureOn) {
    tag.textContent = fmtMM(measurePts[0].distanceTo(measurePts[1])) + ' mm';
    tag.style.display = 'block';
  } else tag.style.display = 'none';
}

function placeMeasureTag() {        // Beschriftung in der Mitte der Messlinie (jedes Bild neu)
  if (measurePts.length !== 2 || !measureOn) return;
  const s = screenPos(measurePts[0].clone().add(measurePts[1]).multiplyScalar(0.5));
  const tag = document.getElementById('mtag');
  tag.style.left = s[0] + 'px';
  tag.style.top = s[1] + 'px';
  tag.style.visibility = s[2] < 1 ? 'visible' : 'hidden';
}

function addMeasurePoint(p) {
  if (measurePts.length >= 2) measurePts = [];
  measurePts.push(new THREE.Vector3(...(Array.isArray(p) ? p : [p.x, p.y, p.z])));
  drawMeasure();
  if (measurePts.length === 2) {
    const d = measurePts[1].clone().sub(measurePts[0]);
    post('measure', { distance: d.length(), delta: [d.x, d.y, d.z], a: measurePts[0].toArray(), b: measurePts[1].toArray() });
  }
}

function setMeasure(on) {
  measureOn = !!on && !!modelMesh() && display === 'model';
  measurePts = [];
  setMeasureHover(null);
  drawMeasure();
  document.getElementById('bMeasure').classList.toggle('on', measureOn);
  renderer.domElement.style.cursor = measureOn ? 'crosshair' : '';
  post('measure_mode', { on: measureOn });
}

function setMeasureHover(pt) {
  if (measureHover) { scene.remove(measureHover); measureHover.geometry.dispose(); measureHover = null; }
  if (!pt) return;
  measureHover = marker(pt.p, pt.snapped ? 0x16a34a : MEASURE_COL, pt.snapped ? 0.9 : 0.45);
  scene.add(measureHover);
}

renderer.domElement.addEventListener('pointerup', ev => {
  if (!measureOn || ev.button !== 0 || !measureDown) return;
  const moved = Math.hypot(ev.clientX - measureDown[0], ev.clientY - measureDown[1]);
  measureDown = null;
  if (moved > 5) return;                    // gedreht, nicht geklickt
  const pt = measurePointAt(ev);
  if (pt) addMeasurePoint(pt.p);
});
let measureDown = null, measureHoverTimer = 0;
renderer.domElement.addEventListener('pointerdown', ev => { measureDown = [ev.clientX, ev.clientY]; });
renderer.domElement.addEventListener('pointermove', ev => {
  if (!measureOn || ev.buttons) return;
  const now = performance.now();
  if (now - measureHoverTimer < 40) return;
  measureHoverTimer = now;
  setMeasureHover(measurePointAt(ev));
});
renderer.domElement.addEventListener('pointerleave', () => { if (measureOn) setMeasureHover(null); });

// ------------------------------------------------------------------ FEM: Ergebnis
let femGroup = null, femData = null, femMesh = null, femOpts = { q: 'vm', scale: 1 };

function colormap(t) {   // blau → cyan → grün → gelb → rot (übliche FEM-Farben)
  const stops = [[0.05, 0.19, 0.84], [0.0, 0.75, 0.95], [0.1, 0.8, 0.25], [0.98, 0.86, 0.1], [0.86, 0.1, 0.1]];
  t = Math.min(1, Math.max(0, t)) * (stops.length - 1);
  const i = Math.min(Math.floor(t), stops.length - 2), f = t - i;
  return stops[i].map((a, k) => a + (stops[i + 1][k] - a) * f);
}

async function loadFem(url, opts) {
  try {
    const res = await fetch(url, { cache: 'no-store' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    femData = await res.json();
    const n = femData.S.length;
    femData.ulen = new Float32Array(n);
    for (let i = 0; i < n; i++)
      femData.ulen[i] = Math.hypot(femData.U[3 * i], femData.U[3 * i + 1], femData.U[3 * i + 2]);
    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(n * 3), 3));
    geom.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(n * 3), 3));
    geom.setIndex(femData.T);
    if (femGroup) { scene.remove(femGroup); femGroup.traverse(o => o.geometry && o.geometry.dispose()); }
    femGroup = new THREE.Group();
    femMesh = new THREE.Mesh(geom, new THREE.MeshPhongMaterial({ vertexColors: true, side: THREE.DoubleSide,
      specular: 0x111111, shininess: 15 }));
    femGroup.add(femMesh);
    // unverformte Umrisse als feine Linien
    const base = new THREE.BufferGeometry();
    base.setAttribute('position', new THREE.Float32BufferAttribute(femData.P, 3));
    base.setIndex(femData.T);
    const ghost = new THREE.LineSegments(new THREE.EdgesGeometry(base, 30),
      new THREE.LineBasicMaterial({ color: 0x334155, transparent: true, opacity: 0.35 }));
    ghost.name = 'ghost';
    femGroup.add(ghost);
    const s = femData.summary;
    const mark = new THREE.Mesh(new THREE.SphereGeometry(Math.max(bbox.getSize(new THREE.Vector3()).length() * 0.012, 0.15), 16, 12),
      new THREE.MeshBasicMaterial({ color: 0x111827 }));
    mark.position.set(...s.vm_max_at);
    mark.name = 'maxmark';
    femGroup.add(mark);
    scene.add(femGroup);
    femOpts = { q: 'vm', scale: 1, ...(opts || {}) };
    updateFem();
    setDisplay('fem');
    post('fem_loaded', { url });
  } catch (e) {
    post('error', { url, message: String(e) });
  }
}

function setFem(opts) {
  femOpts = { ...femOpts, ...opts };
  if (femData) updateFem();
}

function updateFem() {
  const d = femData, n = d.S.length, sc = femOpts.scale;
  const pos = femMesh.geometry.getAttribute('position'), col = femMesh.geometry.getAttribute('color');
  const vals = femOpts.q === 'u' ? d.ulen : d.S;
  let lo = Infinity, hi = -Infinity;
  for (let i = 0; i < n; i++) { lo = Math.min(lo, vals[i]); hi = Math.max(hi, vals[i]); }
  if (femOpts.q === 'vm' && femOpts.max > 0) hi = femOpts.max;   // Skala begrenzen (z. B. Streckgrenze)
  const span = hi - lo || 1;
  for (let i = 0; i < n; i++) {
    pos.setXYZ(i, d.P[3 * i] + sc * d.U[3 * i], d.P[3 * i + 1] + sc * d.U[3 * i + 1], d.P[3 * i + 2] + sc * d.U[3 * i + 2]);
    const c = colormap((vals[i] - lo) / span);
    col.setXYZ(i, c[0], c[1], c[2]);
  }
  pos.needsUpdate = col.needsUpdate = true;
  femMesh.geometry.computeVertexNormals();
  femMesh.geometry.computeBoundingSphere();
  femGroup.getObjectByName('ghost').visible = sc > 1.0001;
  femGroup.getObjectByName('maxmark').visible = femOpts.q === 'vm';
  const fmt = v => (Math.abs(v) >= 100 ? v.toFixed(0) : Math.abs(v) >= 1 ? v.toFixed(2) : v.toPrecision(3)).replace('.', txt(',', '.'));
  const title = femOpts.q === 'u' ? txt('Verschiebung in mm', 'Displacement in mm')
    : txt('Vergleichsspannung<br>(von Mises) in N/mm²', 'Equivalent stress<br>(von Mises) in N/mm²');
  const ticks = [];
  for (let k = 4; k >= 0; k--) ticks.push(`<div>${fmt(lo + span * k / 4)}${k === 4 && femOpts.q === 'vm' && femOpts.max > 0 ? ' +' : ''}</div>`);
  document.getElementById('legend').innerHTML =
    `<b>${title}</b><div class="lg"><div class="grad"></div><div class="ticks">${ticks.join('')}</div></div>` +
    (sc > 1.0001 ? `<div class="sc">${txt(`Verformung ${sc.toLocaleString(LOCALE)}-fach überhöht`,
      `Deformation exaggerated ${sc.toLocaleString(LOCALE)}×`)}</div>` : '') +
    (femOpts.q === 'vm' ? `<div class="sc">● ${txt('größte Spannung', 'largest stress')}</div>` : '');
}

function setBanner(text, kind) {
  const b = document.getElementById('banner');
  b.className = kind || '';
  b.textContent = text || '';
}

function snapshot() {
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL('image/png');
}

function showModel() {
  if (modelGroup) {
    modelGroup.traverse(o => { if (o.geometry && !o.geometry.boundingBox) o.geometry.computeBoundingBox(); });
    const box = new THREE.Box3().setFromObject(modelGroup);
    if (!box.isEmpty()) useBox(box, false);
  }
  setDisplay('model');
}

function clear() {
  setMeasure(false);
  for (const g of [modelGroup, faceGroup, femGroup]) if (g) scene.remove(g);
  modelGroup = faceGroup = femGroup = faceMesh = femMesh = null;
  faceLoadSeq++;                       // laufendes Laden der Flächen verwerfen
  document.getElementById('legend').style.display = 'none';
  hasModel = false;
  document.getElementById('info').style.display = 'none';
  document.getElementById('msg').style.display = 'block';
}

// ------------------------------------------------------------------ Bedienung
document.querySelectorAll('[data-view]').forEach(b =>
  b.addEventListener('click', () => setView(b.dataset.view)));
document.getElementById('bEdges').addEventListener('click', e => {
  showEdges = !showEdges;
  e.target.classList.toggle('on', showEdges);
  const eo = modelGroup && modelGroup.getObjectByName('edges'); if (eo) eo.visible = showEdges;
});
document.getElementById('bMeasure').addEventListener('click', () => setMeasure(!measureOn));
document.getElementById('bGrid').addEventListener('click', e => {
  showGrid = !showGrid;
  e.target.classList.toggle('on', showGrid);
  if (gridGroup) gridGroup.visible = showGrid;
});

function setTheme(d) {
  dark = !!d;
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  scene.background.set(dark ? 0x1a2232 : 0xeef1f5);
  buildGrid();
}

function resize() {
  const w = host.clientWidth, h = host.clientHeight;
  renderer.setSize(w, h, false);
  renderer.domElement.style.width = w + 'px';
  renderer.domElement.style.height = h + 'px';
  camera.aspect = w / Math.max(h, 1);
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(host);
resize();
buildGrid();
setView('iso');

renderer.setAnimationLoop(() => {
  controls.update();
  renderer.render(scene, camera);
  placeMeasureTag();
});

window.viewer = { loadModel, setView, setBanner, snapshot, clear, showModel, loadFaces, setFaceStates, setPick,
  loadFem, setFem, setTheme, setMeasure, addMeasurePoint, _scene: scene };
post('ready');
