// The 3D shield: a dome with a fixed middle (the elephant stays upright) and a
// ring of six panels that turns. The page tells it which panel to bring to the top.
import * as THREE from './three.module.min.js';

const TAU = Math.PI * 2, STEP = TAU / 6, SPLIT = 0.392, PANEL_R = 0.65;

const smooth = t => { t = Math.min(1, Math.max(0, t)); return t * t * (3 - 2 * t); };
const dome = r => 0.24 * (1 - smooth(r / 0.9)) + (r < SPLIT ? 0.02 + 0.05 * (1 - (r / SPLIT) ** 2) : 0);

// A flat disc or ring bent into the dome. Texture is projected straight from the front.
function disc(from, to, rings) {
  const turns = 160, pos = [], uv = [], index = [];
  for (let i = 0; i <= rings; i++) {
    const r = from + (to - from) * i / rings;
    for (let j = 0; j <= turns; j++) {
      const a = j / turns * TAU, x = Math.cos(a) * r, y = Math.sin(a) * r;
      pos.push(x, y, dome(Math.min(r, to - 1e-6)));
      uv.push(x / 2 + 0.5, y / 2 + 0.5);
    }
  }
  for (let i = 0; i < rings; i++) for (let j = 0; j < turns; j++) {
    const a = i * (turns + 1) + j, b = a + turns + 1;
    index.push(a, b, a + 1, b, b + 1, a + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

// Metal is only as good as what it reflects: a dark room with a few soft lights.
function room(renderer) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0.10, 0.035, 0.06);
  const lamp = (colour, power, w, h, x, y, z) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(colour).multiplyScalar(power), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); scene.add(m);
  };
  lamp('#ffe3bd', 9, 5, 4, -4, 5, 5);
  lamp('#ffd0a0', 5, 1.2, 7, 6, 1, 3);
  lamp('#c78bb0', 2.2, 8, 2, 0, -6, 4);
  lamp('#fff4e2', 2.4, 3, 3, 1.5, 1, 8);
  const pmrem = new THREE.PMREMGenerator(renderer), map = pmrem.fromScene(scene, 0.03).texture;
  pmrem.dispose();
  return map;
}

export async function createShield(canvas, { onSelect, onStrike, calm = false }) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(26, 1, 0.1, 20);
  camera.position.z = 4.78;
  scene.environment = room(renderer);

  const small = Math.min(innerWidth, innerHeight) < 700 ? '-small' : '', loader = new THREE.TextureLoader();
  const load = (name, colour) => loader.loadAsync(new URL(`./${name}${small}.webp`, import.meta.url).href).then(t => {
    if (colour) t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8; return t;
  });
  const [map, normalMap, surface] = await Promise.all([load('colour', true), load('normal'), load('surface')]);
  const bronze = new THREE.MeshStandardMaterial({
    map, normalMap, normalScale: new THREE.Vector2(1.15, 1.15), metalnessMap: surface, roughnessMap: surface, metalness: 1, roughness: 1,
  });

  const body = new THREE.Group(), wheel = new THREE.Group();
  wheel.add(new THREE.Mesh(disc(SPLIT, 1, 40), bronze));
  body.add(wheel, new THREE.Mesh(disc(0, SPLIT, 24), bronze));
  const edge = new THREE.Mesh(new THREE.TorusGeometry(0.985, 0.022, 12, 160), new THREE.MeshStandardMaterial({ color: '#8a5228', metalness: 1, roughness: 0.42 }));
  edge.position.z = -0.018;
  const halo = new THREE.Mesh(new THREE.TorusGeometry(0.176, 0.0055, 10, 90), new THREE.MeshBasicMaterial({ color: '#fff1d6', transparent: true, toneMapped: false }));
  halo.position.set(0, PANEL_R, dome(PANEL_R) + 0.03);
  halo.rotation.x = -0.36;
  body.add(edge, halo);
  scene.add(body);

  const sun = new THREE.PointLight('#ffdcae', 9, 0, 2), torch = new THREE.PointLight('#ffe9c8', 1.1, 1.6, 2);
  sun.position.set(-1.2, 1.4, 2.4);
  torch.position.set(0, PANEL_R + 0.1, 0.8);
  scene.add(sun, torch);

  /* ---- movement ---- */
  let angle = calm ? 0 : -STEP * 2.2, speed = 0, target = 0, held = null, active = 0;
  const lean = { x: 0, y: 0, tx: 0, ty: 0 }, hit = { t: 9, x: 0, y: 0 };
  let visible = true, frame = 0, last = 0;

  const settle = (index, tell) => {
    active = ((index % 6) + 6) % 6;
    // Panels run clockwise, so turning anticlockwise (positive) brings the next one up.
    const turns = Math.round((target - active * STEP) / TAU);
    const options = [turns - 1, turns, turns + 1].map(k => active * STEP + k * TAU);
    target = options.reduce((a, b) => Math.abs(b - angle) < Math.abs(a - angle) ? b : a);
    if (tell) onSelect(active);
    wake();
  };

  function tick(now) {
    frame = 0;
    const dt = Math.min(0.033, (now - last) / 1000 || 0.016); last = now;
    if (!held) {
      if (calm) { angle = target; speed = 0; }
      else { speed += ((target - angle) * 46 - speed * 9.5) * dt; angle += speed * dt; }
    }
    lean.x += (lean.tx - lean.x) * Math.min(1, dt * 5);
    lean.y += (lean.ty - lean.y) * Math.min(1, dt * 5);
    hit.t += dt;
    const ring = hit.t < 2.2 ? Math.exp(-hit.t * 2.4) * Math.sin(hit.t * 34) : 0, s = calm ? 0 : now / 1000;
    body.rotation.x = -0.05 + lean.y * 0.3 + Math.sin(s * 0.7) * 0.025 + ring * 0.05;
    body.rotation.y = lean.x * 0.42 + Math.sin(s * 0.5) * 0.06 + ring * 0.08;
    wheel.rotation.z = angle;
    sun.position.set(-1.1 + lean.x * 2.4, 1.3 - lean.y * 2, 2.4);
    halo.material.opacity = 0.95 * Math.max(0, 1 - Math.abs(target - angle) * 5) * (held ? 0 : 1);
    renderer.render(scene, camera);
    const moving = Math.abs(target - angle) > 1e-3 || Math.abs(lean.tx - lean.x) > 1e-3 || Math.abs(lean.ty - lean.y) > 1e-3 || held;
    if (visible && (!calm || moving)) wake();
  }
  function wake() { if (!frame && visible && !document.hidden) frame = requestAnimationFrame(tick); }

  const size = () => {
    const box = canvas.getBoundingClientRect();
    if (!box.width) return;
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(box.width, box.height, false);
    camera.aspect = box.width / box.height;
    camera.updateProjectionMatrix();
    wake();
  };
  new ResizeObserver(size).observe(canvas);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; last = performance.now(); wake(); }).observe(canvas);
  document.addEventListener('visibilitychange', () => { last = performance.now(); wake(); });

  /* ---- hands ---- */
  const spot = e => {
    const b = canvas.getBoundingClientRect(), half = Math.min(b.width, b.height) / 2 * 0.9;
    return { x: (e.clientX - b.left - b.width / 2) / half, y: -(e.clientY - b.top - b.height / 2) / half };
  };
  addEventListener('pointermove', e => {
    if (e.pointerType === 'mouse' && !held) {
      const p = spot(e);
      lean.tx = Math.max(-1, Math.min(1, p.x * 0.6)); lean.ty = Math.max(-1, Math.min(1, -p.y * 0.6));
      wake();
    }
  }, { passive: true });
  canvas.addEventListener('pointerdown', e => {
    if (e.button) return;
    held = { from: spot(e), last: spot(e), moved: 0, v: 0, t: e.timeStamp };
    canvas.setPointerCapture(e.pointerId); wake();
  });
  canvas.addEventListener('pointermove', e => {
    if (!held) return;
    const p = spot(e), a = Math.atan2(p.y, p.x) - Math.atan2(held.last.y, held.last.x);
    let turn = Math.atan2(Math.sin(a), Math.cos(a));
    if (Math.hypot(p.x, p.y) < 0.3) turn = 0;                     // too close to the middle to mean anything
    angle += turn;
    held.v = turn / Math.max(1, e.timeStamp - held.t) * 1000; held.t = e.timeStamp;
    held.moved += Math.hypot(p.x - held.last.x, p.y - held.last.y);
    lean.tx = p.x * 0.4; lean.ty = -p.y * 0.4;
    held.last = p;
  });
  const drop = e => {
    if (!held) return;
    const { from, moved, v } = held; held = null;
    if (e.type === 'pointerup' && moved < 0.06) {
      const r = Math.hypot(from.x, from.y);
      if (r < SPLIT) strike();
      else if (r < 1.05) settle(Math.round((Math.atan2(from.x, from.y) + angle) / STEP), true);
    } else {
      speed = Math.max(-9, Math.min(9, v));
      target = angle;
      settle(Math.round((angle + speed * 0.22) / STEP), true);
    }
    if (e.pointerType !== 'mouse') { lean.tx = 0; lean.ty = 0; }
    wake();
  };
  canvas.addEventListener('pointerup', drop);
  canvas.addEventListener('pointercancel', drop);

  function strike() { hit.t = 0; onStrike?.(); wake(); }

  size();
  settle(0, false);
  if (!calm) angle = -STEP * 2.2;
  return { select: i => settle(i, false), strike, canvas };
}

// A bronze bell made from a few fading tones. No sound file needed.
let audio;
export function clang() {
  try {
    audio ||= new (window.AudioContext || window.webkitAudioContext)();
    audio.resume();
    const now = audio.currentTime, out = audio.createGain();
    out.gain.value = 0.16; out.connect(audio.destination);
    [[1, 1, 2.6], [1.51, 0.7, 2], [2.07, 0.5, 1.5], [2.74, 0.4, 1], [3.76, 0.3, 0.6], [5.4, 0.2, 0.3]].forEach(([k, g, s]) => {
      const o = audio.createOscillator(), v = audio.createGain();
      o.frequency.value = 172 * k; v.gain.setValueAtTime(g, now); v.gain.exponentialRampToValueAtTime(0.001, now + s);
      o.connect(v).connect(out); o.start(now); o.stop(now + s);
    });
  } catch { /* sound is a bonus */ }
}
