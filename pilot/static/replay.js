// The Aeris pilot: a spray job replayed in three dimensions in the browser.
// The track and flow are the visitor's file; the colours on the ground are a simulation;
// the surroundings are invented and the aircraft is a schematic drawn at twice its size.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const box = document.getElementById('replay');
const D = await (await fetch(box.dataset.src)).json();
const T = D.track, N = T.p.length, W = D.nu * D.cell, H = D.nw * D.cell, SCALE = 2;
const $ = (id) => document.getElementById(id);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
box.prepend(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xa8c8e2);
scene.fog = new THREE.Fog(0xa8c8e2, 2500, 9000);
const camera = new THREE.PerspectiveCamera(50, 2, 1, 20000);
scene.add(new THREE.HemisphereLight(0xffffff, 0x556644, 1.15));
const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(-600, 900, 400); scene.add(sun);

// ---- the ground: an invented patchwork, then the field map on top
function patchwork() {
  const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d');
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const shades = ['#7f9a57', '#8aa35e', '#748f52', '#a3a86a', '#93a765', '#6f8a4f', '#b0ab73'];
  for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { g.fillStyle = shades[Math.floor(rnd() * shades.length)]; g.fillRect(i * 64, j * 64, 64, 64); }
  g.strokeStyle = 'rgba(60,75,45,0.55)'; g.lineWidth = 2; for (let i = 0; i <= 8; i++) { g.beginPath(); g.moveTo(i * 64, 0); g.lineTo(i * 64, 512); g.moveTo(0, i * 64); g.lineTo(512, i * 64); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(5, 5); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const ground = new THREE.Mesh(new THREE.PlaneGeometry(16000, 16000), new THREE.MeshLambertMaterial({ map: patchwork() }));
ground.rotation.x = -Math.PI / 2; ground.position.set(W / 2, -0.5, -H / 2); scene.add(ground);

const loader = new THREE.TextureLoader();
const load = (url, colour) => new Promise((ok) => loader.load(url, (t) => { t.flipY = false; t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.colorSpace = colour ? THREE.SRGBColorSpace : THREE.NoColorSpace; ok(t); }));
const maps = { dose: await load(D.maps.dose, true), under: await load(D.maps.under, true), agreement: await load(D.maps.agreement, true) };
const laid = await load(D.laid, false);
const fieldGeo = new THREE.BufferGeometry();
fieldGeo.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, W, 0, 0, W, 0, -H, 0, 0, -H], 3));
fieldGeo.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2));
fieldGeo.setIndex([0, 1, 2, 0, 2, 3]);
const fieldMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, uniforms: { map: { value: maps.dose }, laid: { value: laid }, now: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `uniform sampler2D map; uniform sampler2D laid; uniform float now; varying vec2 vUv;
    void main(){ vec4 c = texture2D(map, vUv); vec4 l = texture2D(laid, vUv); float when = (l.r * 255.0 * 256.0 + l.g * 255.0) / 65535.0;
      if (c.a < 0.05 || when > now) discard; gl_FragColor = vec4(c.rgb, c.a);
      #include <colorspace_fragment>
    }`,
});
const field = new THREE.Mesh(fieldGeo, fieldMat); field.position.y = 0.2; scene.add(field);

// ---- the aircraft: a schematic low-wing spray plane, nose along +x
function aircraft(span) {
  const g = new THREE.Group(), yellow = new THREE.MeshStandardMaterial({ color: 0xf2c21a, roughness: 0.6 }), dark = new THREE.MeshStandardMaterial({ color: 0x2a2f36, roughness: 0.7 }), red = new THREE.MeshStandardMaterial({ color: 0xc23b22 });
  const add = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; };
  const body = add(new THREE.CylinderGeometry(0.75, 0.45, 8.5, 12), yellow, 0, 0.3, 0); body.rotation.z = -Math.PI / 2;
  const nose = add(new THREE.ConeGeometry(0.75, 1.6, 12), dark, 5.0, 0.3, 0); nose.rotation.z = -Math.PI / 2;
  add(new THREE.BoxGeometry(2.0, 0.22, span), yellow, 1.0, -0.25, 0); add(new THREE.BoxGeometry(0.5, 0.24, 1.2), red, 1.0, -0.25, span / 2 - 0.6); add(new THREE.BoxGeometry(0.5, 0.24, 1.2), red, 1.0, -0.25, -span / 2 + 0.6);
  add(new THREE.BoxGeometry(1.2, 0.15, 4.6), yellow, -3.9, 0.5, 0); add(new THREE.BoxGeometry(1.5, 1.9, 0.15), yellow, -3.9, 1.3, 0);
  add(new THREE.SphereGeometry(0.7, 10, 8), dark, 1.3, 0.95, 0).scale.set(1.5, 0.8, 0.8);
  add(new THREE.BoxGeometry(0.12, 0.12, span * 0.75), dark, 0.2, -0.75, 0);                    // the boom
  g.scale.setScalar(SCALE); return g;
}
const plane = aircraft(D.span); scene.add(plane);
const shadowMat = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.3, depthWrite: false }), shadow = new THREE.Group();
for (const [len, wid, x] of [[2.0, D.span, 1.0], [9.5, 1.3, 0.3], [1.2, 4.6, -3.9]]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(len * SCALE, wid * SCALE), shadowMat); m.rotation.x = -Math.PI / 2; m.position.x = x * SCALE; shadow.add(m); }
scene.add(shadow);
const MIST = 500, mistPos = new Float32Array(MIST * 3), mistGeo = new THREE.BufferGeometry(); mistGeo.setAttribute('position', new THREE.BufferAttribute(mistPos, 3));
const mist = new THREE.Points(mistGeo, new THREE.PointsMaterial({ color: 0xffffff, size: 1.6, transparent: true, opacity: 0.4, depthWrite: false })); mist.frustumCulled = false; scene.add(mist);

// ---- where the aircraft is at a given moment of the replay
function at(p) {
  let lo = 0, hi = N - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (T.p[m] <= p) lo = m; else hi = m; }
  const f = T.p[hi] > T.p[lo] ? (p - T.p[lo]) / (T.p[hi] - T.p[lo]) : 0, L = (a) => a[lo] + f * (a[hi] - a[lo]);
  return { i: lo, x: L(T.u), z: -L(T.w), dx: T.u[hi] - T.u[lo], dz: -(T.w[hi] - T.w[lo]), on: T.on[lo] === 1 && T.on[hi] === 1, v: L(T.v), asked: T.asked ? L(T.asked) : null, rep: T.reported ? L(T.reported) : null };
}
const HEIGHT = 4 * SCALE + 3; let heading = 0, bank = 0, now = 0, playing = true, speed = 5, follow = true, last = performance.now();
const controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.maxPolarAngle = Math.PI / 2 - 0.03; controls.enabled = false;
const camPos = new THREE.Vector3(), camAim = new THREE.Vector3();
function overview() { controls.target.set(W / 2, 0, -H / 2); const r = Math.max(W, H); camera.position.set(W / 2 - r * 0.12, r * 0.36, -H / 2 + r * 0.5); }

function frame(t) {
  const dt = Math.min(0.1, (t - last) / 1000); last = t;
  if (playing) { now += dt * speed; if (now >= D.total_s) { now = D.total_s; playing = false; $('rp-play').textContent = 'Replay'; } $('rp-scrub').value = now / D.total_s * 1000; }
  const s = at(now);
  if (Math.hypot(s.dx, s.dz) > 0.5) { const h = Math.atan2(-s.dz, s.dx); let d = h - heading; d = Math.atan2(Math.sin(d), Math.cos(d)); heading += d * Math.min(1, dt * 6 * Math.max(1, speed / 5)); bank += (THREE.MathUtils.clamp(d * 4, -0.9, 0.9) - bank) * Math.min(1, dt * 4); }
  plane.position.set(s.x, HEIGHT, s.z); plane.rotation.set(0, 0, 0); plane.rotateY(heading); plane.rotateX(bank);
  shadow.position.set(s.x, 0.45, s.z); shadow.rotation.y = heading;
  const flowing = s.on && (s.rep === null || s.rep > 20), cs = Math.cos(heading), sn = Math.sin(heading);
  if (flowing) for (let k = 0; k < MIST; k++) { const back = Math.random() * 80, side = (Math.random() - 0.5) * (D.span * 0.75 * SCALE * 0.5 + 0.12 * back) * 2; mistPos[3 * k] = s.x - back * cs - side * sn; mistPos[3 * k + 1] = Math.max(0.3, HEIGHT - 2 - back * 0.09 - Math.random()); mistPos[3 * k + 2] = s.z + back * sn - side * cs; }
  mist.visible = flowing; mist.material.opacity = s.rep === null || !s.asked ? 0.4 : THREE.MathUtils.clamp(0.45 * s.rep / s.asked, 0.08, 0.5); mistGeo.attributes.position.needsUpdate = true;
  fieldMat.uniforms.now.value = now / D.total_s + 1e-4;
  if (follow) { camAim.set(s.x, HEIGHT, s.z); camPos.set(s.x - 150 * cs, HEIGHT + 55, s.z + 150 * sn); camera.position.lerp(camPos, Math.min(1, dt * 2.5)); controls.target.lerp(camAim, Math.min(1, dt * 5)); camera.lookAt(controls.target); } else controls.update();
  const m = Math.floor(now / 60), sec = Math.floor(now % 60);
  $('rp-hud').innerHTML = `<b>${m}:${String(sec).padStart(2, '0')}</b> of ${Math.floor(D.total_s / 60)}:${String(Math.floor(D.total_s % 60)).padStart(2, '0')} · ${s.v.toFixed(0)} m/s · <span class="${flowing ? 'on' : 'off'}">${flowing ? 'SPRAY ON' : 'spray off'}</span>` + (s.rep !== null && s.on ? ` · flow ${s.rep.toFixed(0)} of ${s.asked.toFixed(0)} L/min` : '');
  for (const e of D.events) { if (!e.el) { e.el = document.createElement('div'); e.el.className = 'rp-event'; e.el.textContent = e.text; $('rp-events').append(e.el); } e.el.style.display = now >= e.t ? 'block' : 'none'; }
  renderer.render(scene, camera); requestAnimationFrame(frame);
}
function size() { const w = box.clientWidth, h = document.fullscreenElement === box ? box.clientHeight : Math.max(320, Math.min(560, w * 0.56)); renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); }
new ResizeObserver(size).observe(box); document.addEventListener('fullscreenchange', size); size();

$('rp-play').onclick = () => { if (now >= D.total_s) now = 0; playing = !playing; $('rp-play').textContent = playing ? 'Pause' : 'Play'; };
$('rp-speed').onchange = (e) => { speed = +e.target.value; };
$('rp-scrub').oninput = (e) => { now = e.target.value / 1000 * D.total_s; };
$('rp-view').onclick = () => { follow = !follow; controls.enabled = !follow; $('rp-view').textContent = follow ? 'See the whole field' : 'Follow the aircraft'; if (!follow) overview(); };
$('rp-map').onchange = (e) => { fieldMat.uniforms.map.value = maps[e.target.value]; $('rp-legend').textContent = { dose: 'red: too little · yellow: about right · green: too much', under: 'darker red: more of the forty sets of conditions give this spot too little', agreement: 'yellow: the forty agree about this spot · purple: they do not' }[e.target.value]; };
$('rp-full').onclick = () => { document.fullscreenElement ? document.exitFullscreen() : box.requestFullscreen(); };
for (const e of D.events) { const tick = document.createElement('i'); tick.style.left = (e.t / D.total_s * 100) + '%'; tick.title = e.text; $('rp-ticks').append(tick); }
{ const s = at(0), h = Math.atan2(-s.dz, s.dx); heading = h; camera.position.set(s.x - 150 * Math.cos(h), HEIGHT + 55, s.z + 150 * Math.sin(h)); controls.target.set(s.x, HEIGHT, s.z); }
box.classList.add('ready'); requestAnimationFrame(frame);
