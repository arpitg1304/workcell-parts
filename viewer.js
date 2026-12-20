import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const $ = (id) => document.getElementById(id);
const { parts } = await (await fetch("assets/catalog.json")).json();
const canvas = document.querySelector("canvas");
const renderer = new T.WebGLRenderer({ canvas, alpha: true, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = T.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.92;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFSoftShadowMap;
const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(31, 1, 0.1, 1200);
const controls = new OrbitControls(camera, canvas);
controls.enablePan = false;
controls.minDistance = 18;
controls.maxDistance = 350;
const pmrem = new T.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.025).texture;
scene.environmentIntensity = 0.48;
const key = new T.DirectionalLight(0xffeee2, 1.9);
key.position.set(-64, 105, 35);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, {
  left: -110,
  right: 110,
  top: 110,
  bottom: -110,
  far: 300,
});
key.shadow.normalBias = 0.03;
const rim = new T.DirectionalLight(0xc6e5ff, 2.8);
rim.position.set(20, 20, -60);
scene.add(key, rim);
const floor = new T.Mesh(
  new T.PlaneGeometry(500, 500),
  new T.ShadowMaterial({ opacity: 0.48 }),
);
floor.rotation.x = -Math.PI / 2;
floor.position.y = -0.03;
floor.receiveShadow = true;
scene.add(floor);
const loader = new GLTFLoader(),
  cache = new Map();
const group = new T.Group();
scene.add(group);
async function mesh(id) {
  if (!cache.has(id))
    cache.set(id, loader.loadAsync("assets/" + id + "/visual.glb"));
  const obj = (await cache.get(id)).scene.clone();
  obj.scale.setScalar(1000);
  obj.traverse((m) => {
    if (m.isMesh) m.castShadow = m.receiveShadow = true;
  });
  return obj;
}
function draw() {
  camera.aspect = canvas.clientWidth / canvas.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
  renderer.render(scene, camera);
}
controls.addEventListener("change", draw);
new ResizeObserver(draw).observe(canvas);
const cube = new T.BoxGeometry();
const overlay = new T.MeshStandardMaterial({
  color: 0x45c6d5,
  roughness: 0.45,
});
const edge = new T.LineBasicMaterial({ color: 0x133c46 });
const pad = new T.MeshStandardMaterial({ color: 0xff7420 });
function box(center, size, angle, material) {
  const obj = new T.Mesh(cube, material);
  obj.scale.set(size[0] * 1000, size[2] * 1000, size[1] * 1000);
  obj.position.set(center[0] * 1000, center[2] * 1000, -center[1] * 1000);
  obj.rotation.y = angle;
  obj.add(new T.LineSegments(edges, edge));
  group.add(obj);
}
const edges = new T.EdgesGeometry(cube);
let mode = "visual",
  revision = 0;
const names = {
  "square-peg": "Square peg",
  "square-guide": "Square guide",
  "flanged-bushing": "Flanged bushing",
  spacer: "Turned spacer",
  "sealed-bearing": "Sealed bearing",
  "angle-bracket": "Mounting bracket",
  "keyed-housing": "Keyed socket",
  "locating-pin": "Locating pin",
};
for (const family of new Set(parts.map((p) => p.family))) {
  const group = document.createElement("optgroup");
  group.label = names[family] ?? family;
  for (const p of parts.filter((p) => p.family === family))
    group.append(new Option(p.id, p.id));
  $("part").append(group);
}
$("count").textContent = parts.length + " COMPONENTS";
function frame(target, offset) {
  controls.target.set(...target);
  camera.position.copy(controls.target).add(new T.Vector3(...offset));
  controls.update();
  draw();
}
async function update(reset) {
  const serial = ++revision;
  const p = parts.find((p) => p.id === $("part").value);
  const dim = p.bounds_m[1].map(
    (v, i) => Math.round((v - p.bounds_m[0][i]) * 10000) / 10,
  );
  const g = p.candidate_grasp;
  $("name").textContent = names[p.family] ?? p.family;
  $("notes").textContent =
    p.limitations +
    (mode === "grasp" ? " Orange pads show the nominal grasp axis only." : "");
  const stats = {
    "XYZ · mm": dim.join(" × "),
    "Est. mass": (p.mass_kg * 1000).toFixed(1) + " g",
    "Grip span": +(g.span_m * 1000).toFixed(1) + " mm",
    Triangles: p.triangles.toLocaleString(),
    "Collision boxes": p.collision_boxes.length,
  };
  if (p.features.bore_m) stats.Bore = p.features.bore_m * 1000 + " mm";
  if (p.features.opening_m)
    stats["Square opening"] = (p.features.opening_m * 1000).toFixed(1) + " mm";
  const mate = parts.find((other) => other.id === p.features.mate_id);
  $("mate").hidden = !mate;
  if (mate) {
    $("mate").href = "#" + mate.id;
    $("mate").textContent = "View matching " + names[mate.family].toLowerCase();
  }
  $("stats").replaceChildren();
  for (const [k, v] of Object.entries(stats)) {
    const dt = document.createElement("dt"),
      dd = document.createElement("dd");
    dt.textContent = k;
    dd.textContent = v;
    $("stats").append(dt, dd);
  }
  $("downloads").replaceChildren();
  for (const [label, file] of Object.entries({
    GLB: "visual.glb",
    STEP: "model.step",
    MJCF: "collision.xml",
  })) {
    const a = document.createElement("a");
    a.textContent = label;
    a.href = "assets/" + p.id + "/" + file;
    a.download = p.id + "." + file.split(".")[1];
    $("downloads").append(a);
  }
  const model = await mesh(p.id);
  if (serial !== revision) return;
  group.clear();
  if (mode === "collision") {
    for (const b of p.collision_boxes)
      box(b.center_m, b.size_m, b.yaw_rad, overlay);
  } else group.add(model);
  if (mode === "grasp") {
    for (const sign of [-1, 1]) {
      const [x, y, z] = g.center_m;
      box(
        [x + sign * (g.span_m / 2 + 0.001), y, z],
        [0.002, 0.003, 0.002],
        0,
        pad,
      );
    }
  }
  if (reset) {
    const k = Math.max(...dim) * Math.max(1, 1 / camera.aspect);
    frame([0, dim[2] / 2, 0], [1.38 * k, 1.42 * k, 2.06 * k]);
  }
  draw();
  canvas.dataset.ready = p.id + "-" + mode;
}
for (const id of ["visual", "collision", "grasp"])
  $(id).onclick = () => {
    mode = id;
    for (const button of document.querySelectorAll("button"))
      button.setAttribute("aria-pressed", button.id === mode);
    update(false);
  };
const select = () => {
  $("part").value =
    parts.find((p) => p.id === location.hash.slice(1))?.id ||
    "bearing-32-12-10";
  update(true);
};
$("part").onchange = () => (location.hash = $("part").value);
window.onhashchange = select;
draw();
select();
