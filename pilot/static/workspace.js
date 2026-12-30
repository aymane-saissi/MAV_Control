// Aeris workspace: a spray job reviewed in the browser. The track and flow are the visitor's file;
// the colours on the ground and the drops in the air are the spray model's; the surroundings are
// invented and the aircraft is of no particular make.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const $ = (id) => document.getElementById(id), app = $('app'), SRC = app.dataset.src;
const pct = (v) => (100 * v).toFixed(0), fmt = (v) => Math.round(v).toLocaleString('en-US');

// ---- wait for the job
async function load() {
  const t0 = Date.now(), li = [...document.querySelectorAll('#veil li')];
  for (;;) {
    const r = await fetch(SRC), d = await r.json();
    if (d.state === 'done') return d;
    if (d.state === 'error') { location.href = app.dataset.home + '?error=' + encodeURIComponent(d.error); await new Promise(() => {}); }
    const s = (Date.now() - t0) / 1000, k = s < 3 ? 0 : (s < 20 ? 1 : 2); li.forEach((e, i) => { e.className = i < k ? 'done' : (i === k ? 'now' : ''); });
    await new Promise((ok) => setTimeout(ok, 1500));
  }
}
const R = await load();
// no 3D graphics in this browser: the written report says everything the workspace does, without them
{ const c = document.createElement('canvas'); if (!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl')))) { location.replace(new URLSearchParams(location.search).has('open') ? '/upload' : app.dataset.report); await new Promise(() => {}); } }
const D = R.replay, T = D.track, N = T.p.length, W = D.nu * D.cell, H = D.nw * D.cell, FLOW_ONLY = !!R.flow_only, K = FLOW_ONLY ? Math.min(1, Math.max(0.2, D.usual_spacing_m / 20)) : 1, PL = D.plume || null, SCALE = PL ? 1 : 2 * K;   // with the spray model's own drops behind it the aircraft is drawn at its true size   // a flow-only review may be of a small, slow job: the view is scaled by its lane spacing

// ---- panels
$('jobname').textContent = R.sample ? 'Sample job' : 'Your job'; $('jobmeta').textContent = `${R.area_ha.toFixed(1)} ha · ${R.lanes} lanes`;
function gauge(el, label, v, colour, max) {
  const x = (q) => Math.min(100, 100 * q / max);
  el.innerHTML = `<div class="top"><span class="lab">${label}</span><span class="val">${pct(v[1])}<small>%</small></span></div>
    <div class="track"><div class="rng" style="left:${x(v[0])}%;width:${Math.max(1.5, x(v[2]) - x(v[0]))}%;background:${colour}"></div><div class="mid" style="left:${x(v[1])}%;background:${colour}"></div></div>
    <div class="sub"><span>${pct(v[0])} %</span><span>range over 40 sets of conditions</span><span>${pct(v[2])} %</span></div>`;
}
if (!FLOW_ONLY) {
gauge($('g-under'), 'Field likely under-dosed', R.share_under, 'var(--red)', Math.max(0.5, R.share_under[2] * 1.15));
gauge($('g-over'), 'Field likely over-dosed', R.share_over, 'var(--blue)', Math.max(0.5, R.share_over[2] * 1.15));
{ const l = R.ledger, a = l.on_field[1], b = l.outside[1], c = l.not_landed[1], n = (l.not_assessed || [0, 0, 0])[1], s = a + b + c + n;
  $('ledger').innerHTML = `<div class="stack"><i style="width:${100 * a / s}%;background:var(--green)"></i><i style="width:${100 * b / s}%;background:var(--amber)"></i><i style="width:${100 * c / s}%;background:var(--red)"></i><i style="width:${100 * n / s}%;background:#8a93a0"></i></div>
    <div class="legend"><div><span style="--c:var(--green)">lands on the field</span><b>${pct(a)} %</b></div><div><span style="--c:var(--amber)">lands outside it</span><b>${pct(b)} %</b></div><div><span style="--c:var(--red)">does not land nearby</span><b>${pct(c)} %</b></div>${n > 0.005 ? `<div><span style="--c:#8a93a0">lands on ground not assessed</span><b>${pct(n)} %</b></div>` : ''}</div>`; }
$('certainty').textContent = R.mean_agreement.toFixed(2);
} else {
  // no spray model was used: nothing about dose or coverage is shown
  for (const id of ['g-under', 'ledger', 'certainty']) $(id).closest('.sect').remove(); $('inputs').closest('.sect').querySelector('h2').firstChild.textContent = 'Spray model '; $('inputs').outerHTML = '<div id="inputs"></div>';
  document.querySelector('.side.right').insertAdjacentHTML('beforeend', `<div class="sect"><h2>No coverage map</h2><div class="limits"><p>This job was flown at <b>${(() => { const [a, b] = R.why.speed_m_s, d = b < 20 ? 1 : 0; return b - a < 0.5 ? 'about ' + ((a + b) / 2).toFixed(d) : a.toFixed(d) + ' to ' + b.toFixed(d); })()} m/s</b>. The spray model covers ${R.why.model_covers_m_s[0].toFixed(0)} to ${R.why.model_covers_m_s[1].toFixed(0)} m/s, so it was not used: there is no dose map, no coverage figure and no cost of a fault on the ground.</p><p>The flow faults and the lane gaps on the left do not need the model. They come from the recorder and the track alone. The ground is coloured by the flow reported over the flow asked for.</p></div></div>`);
  document.querySelector('.view .note').textContent = 'Ground colours are from the recorder · surroundings invented · aircraft of no particular make'; document.querySelector('.sim').textContent = 'RECORDER ONLY'; document.querySelector('.sim').title = 'No spray model was used for this job'; document.querySelectorAll('[data-layer]').forEach((b) => { b.closest('.seg').style.display = 'none'; }); document.querySelectorAll('.seglab').forEach((e) => { if (e.textContent === 'Ground') e.style.display = 'none'; });
}
{ const f = $('faults'), ev = D.events; $('n-faults').textContent = ev.length + ((R.flow && R.flow.more) || 0); $('n-faults').classList.toggle('hot', ev.length > 0);
  if (!R.has_flow) f.innerHTML = '<div class="none">No flow columns in the log, so the flow could not be checked.</div>';
  else if (!ev.length) f.innerHTML = `<div class="none">${R.flow ? R.flow.checked + (R.flow.could_not_learn ? ' spray runs looked at. None is without flow or without readings; there are too few to learn the usual flow, so nothing subtler can be listed.' : ' spray runs checked against the usual flow of this job. None stood out.') : 'Too few spray runs to check the flow.'}</div>`;
  if (R.flow && R.flow.whole_job) f.insertAdjacentHTML('afterbegin', `<div class="none" style="text-align:left;border:1px solid var(--red);border-radius:6px;padding:10px 12px;color:#ffb3a8;margin-bottom:10px"><b style="color:var(--red)">${{ 'no flow': 'No spray run in this file reports any flow.', 'readings missing': 'No spray run in this file has flow readings.' }[R.flow.whole_job] || 'No spray run in this file has usable flow readings.'}</b> Either nothing was sprayed or the flow meter did not work: the recorder cannot tell which.${FLOW_ONLY ? '' : ' The map assumes the flow asked for.'}</div>`);
  const HEAD = { 'no flow': 'NO FLOW', 'readings missing': 'NO READINGS', 'flow fault': 'FLOW FAULT' };
  ev.forEach((e, i) => { const b = document.createElement('button'); b.className = 'item' + (e.kind === 'flow fault' ? '' : ' loss'); b.dataset.k = 'f' + i;
    const cost = e.flown_again ? `<span>the same ground was flown again by run${e.flown_again_by.length > 1 ? 's' : ''} <em>${e.flown_again_by.join(', ')}</em></span>` : (e.footprint ? `<span class="est">likely cost: <em>${fmt(e.footprint.extra_m2[1])} m²</em> more under-dosed (${fmt(e.footprint.extra_m2[0])} to ${fmt(e.footprint.extra_m2[2])})<i>ESTIMATE · FROM THE SPRAY MODEL</i></span>` : (e.kind === 'readings missing' ? '<span>cost not known: the map assumes the flow asked for</span>' : ''));
    b.innerHTML = `<b>Spray run ${e.run}${e.kind === 'flow fault' ? '' : ' · ' + HEAD[e.kind].toLowerCase()}</b><span>${e.what.join(' · ')}</span><div class="where">FROM THE RECORDER · ${clock(e.t)}</div>${cost}`;
    b.onclick = () => { select(b); now = Math.max(0, e.t - 3); playing = true; paintPlay(); fly(e.u, -e.w, 260); }; f.append(b); });
  if (R.flow && R.flow.more) f.insertAdjacentHTML('beforeend', `<div class="none">and ${R.flow.more} more, in the full report.</div>`);
  for (const c of (R.flow && R.flow.cautions) || []) f.insertAdjacentHTML('beforeend', `<div class="none" style="text-align:left">${c}</div>`); }
{ const g = $('gaps'); $('n-gaps').textContent = D.gaps.length;
  if (!D.gaps.length) g.innerHTML = '<div class="none">No gap wider than one and a half lane spacings.</div>';
  D.gaps.forEach((e, i) => { const b = document.createElement('button'); b.className = 'item gap'; b.dataset.k = 'g' + i;
    b.innerHTML = `<b>Between runs ${e.between_runs[0]} and ${e.between_runs[1]}</b><span><em>${e.spacing_m.toFixed(0)} m</em> apart where ${e.usual_m.toFixed(0)} m is usual</span><span>not flown, or not part of the field</span><div class="where">FROM THE TRACK</div>`;
    b.onclick = () => { select(b); fly((e.u0 + e.u1) / 2, -e.w, Math.max(320, (e.u1 - e.u0) * 0.7)); }; g.append(b); }); }
if (!FLOW_ONLY) $('inputs').innerHTML = R.sheet.map((s) => { const rec = s.status !== 'assumed', v = s.wind ? (rec ? '±' + ((s.high - s.low) / 2).toFixed(0) + '°' : 'any') : (s.low === s.high ? (+s.low.toPrecision(4)) : `${+s.low.toPrecision(3)}–${+s.high.toPrecision(3)}`);
  return `<dt>${s.name.replace(/ \(.*\)$/, '')}<span class="pill ${rec ? 'rec' : ''}">${rec ? 'rec' : 'guess'}</span></dt><dd class="${rec ? 'r' : 'g'}">${v}</dd>`; }).join('');
$('n-inputs').textContent = FLOW_ONLY ? 'not used' : `${R.inputs - R.assumed}/${R.inputs}`; if (FLOW_ONLY) { const h = document.querySelector('#open2'); if (h) h.closest('p').textContent = 'The spray model was not used for this job: it was flown outside the speeds the model covers.'; }
if (R.not_assessed_ha > 0) $('jobmeta').textContent += ` · ${R.not_assessed_ha.toFixed(1)} ha not assessed`;
if (!FLOW_ONLY && (R.cut.length || R.log.spray_rows_outside_speed_range)) $('unsupported').innerHTML = '<p style="color:var(--red)"><b style="color:var(--red)">Outside what the model covers:</b> ' + [...R.cut.map((c) => c.input.replace(/_/g, ' ')), ...(R.log.spray_rows_outside_speed_range ? [R.log.spray_rows_outside_speed_range + ' spraying rows by speed; that ground is grey and left out of the totals'] : [])].join('; ') + '.</p>';
// ---- the pilot: a verdict on each finding, kept in this browser only, and a record to download (chapter 40)
const VERDICTS = [['act', 'Real, act on it'], ['minor', 'Real, minor'], ['not_real', 'Not real'], ['cannot_tell', 'Cannot tell']], VKEY = 'aeris-verdicts:' + location.pathname;
let verdicts = {}; try { verdicts = JSON.parse(sessionStorage.getItem(VKEY) || '{}'); } catch (e) { verdicts = {}; }
document.querySelectorAll('#faults .item, #gaps .item').forEach((item) => { const k = item.dataset.k, row = document.createElement('div'); row.className = 'verdict'; row.dataset.k = k;
  row.innerHTML = VERDICTS.map(([v, label]) => `<button type="button" data-v="${v}" aria-pressed="${verdicts[k] === v}">${label}</button>`).join('');
  row.onclick = (ev) => { const b = ev.target.closest('button'); if (!b) return; verdicts[k] = verdicts[k] === b.dataset.v ? undefined : b.dataset.v; try { sessionStorage.setItem(VKEY, JSON.stringify(verdicts)); } catch (e) { /* private mode: kept for this page only */ }
    row.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', verdicts[k] === x.dataset.v)); };
  item.after(row); });
let inView = 0, since = document.visibilityState === 'visible' ? performance.now() : null;
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') since = performance.now(); else if (since !== null) { inView += performance.now() - since; since = null; } });
const minutesInView = () => Math.round((inView + (since !== null ? performance.now() - since : 0)) / 6000) / 10;
function pilotRecord() {
  const findings = [...D.events.map((e, i) => ({ id: 'f' + i, type: 'flow', run: e.run, kind: e.kind, what: e.what, flown_again: !!e.flown_again, verdict: verdicts['f' + i] || null })),
    ...D.gaps.map((e, i) => ({ id: 'g' + i, type: 'lane gap', between_runs: e.between_runs, what: [`${e.spacing_m.toFixed(0)} m apart where ${e.usual_m.toFixed(0)} m is usual`], verdict: verdicts['g' + i] || null }))];
  const w = parseFloat($('rec-without').value);
  return { aeris_pilot_record: 1, job: { sample: !!R.sample, area_ha: +R.area_ha.toFixed(1), lanes: R.lanes, spray_runs: R.runs, recorder_interval_s: R.interval_s, has_flow: !!R.has_flow, flow_only: FLOW_ONLY, inputs_recorded: R.inputs - R.assumed, inputs: R.inputs, flow_findings_not_shown: (R.flow && R.flow.more) || 0 },
    findings, minutes_with_aeris: minutesInView(), minutes_without_stated: Number.isFinite(w) ? w : null, usual_way: $('rec-way').value.trim().slice(0, 200), note: $('rec-note').value.trim().slice(0, 400) };
}
$('record').onclick = () => { const r = pilotRecord(), judged = r.findings.filter((f) => f.verdict).length;
  $('rec-sum').innerHTML = `<p><b>${r.findings.length}</b> finding${r.findings.length === 1 ? '' : 's'} on this job, <b>${judged}</b> with your verdict. Open and in view for <b>${r.minutes_with_aeris.toFixed(1)}</b> minutes.</p>` + (R.sample ? '<p style="color:var(--amber)">This is the made-up sample job. A record of it is marked as such and is not counted.</p>' : '');
  $('rec-pre').style.display = 'none'; $('dlg-record').showModal(); };
$('close3').onclick = () => $('dlg-record').close();
$('rec-show').onclick = () => { const p = $('rec-pre'); p.textContent = JSON.stringify(pilotRecord(), null, 1); p.style.display = p.style.display === 'none' ? 'block' : 'none'; };
$('rec-save').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(pilotRecord(), null, 1)], { type: 'application/json' })); a.download = 'aeris-pilot-record.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); };
if (!R.sample && R.read_as && R.read_as.length) { $('readas').style.display = 'block'; $('readas-list').innerHTML = R.read_as.map((n) => `<li>${n.replace(/</g, '&lt;')}</li>`).join(''); }
window.aerisPilotRecord = pilotRecord;
function select(b) { document.querySelectorAll('.item.sel').forEach((e) => e.classList.remove('sel')); b.classList.add('sel'); }
function clock(s) { return `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`; }

// ---- the scene
const view = $('view'), renderer = new THREE.WebGLRenderer({ antialias: true }); renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2)); renderer.setScissorTest(true); view.prepend(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x9fbdd6); scene.fog = new THREE.Fog(0x9fbdd6, 2600, 9500);
const camera = new THREE.PerspectiveCamera(48, 2, 1, 26000), top = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 5000);
// ---- the world: farmland made up in code. Nothing here is the real place; the caption says so.
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
scene.background = new THREE.Color(0xbfd3e2); scene.fog = new THREE.Fog(0xc9d8e2, 900, 10500);
scene.add(new THREE.HemisphereLight(0xe6f0fa, 0x6b7a4a, 1.35)); const sun = new THREE.DirectionalLight(0xfff0d8, 2.3), SUN = new THREE.Vector3(-0.52, 0.62, 0.36).normalize(); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024);
{ const c = sun.shadow.camera, r = 110 * K; c.left = -r; c.right = r; c.top = r; c.bottom = -r; c.near = 10; c.far = 1500; sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.6; } scene.add(sun); scene.add(sun.target);
let seed_ = 7; const rnd = () => (seed_ = (seed_ * 16807) % 2147483647) / 2147483647, pick = (a) => a[Math.floor(rnd() * a.length)];
{ // sky: a dome shaded from haze at the horizon to blue overhead, with the sun in it
  const sky = new THREE.Mesh(new THREE.SphereGeometry(15000, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { sunDir: { value: SUN } },
    vertexShader: 'varying vec3 d; void main(){ d = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec3 d; uniform vec3 sunDir; void main(){ float h = clamp(d.y, 0.0, 1.0); vec3 c = mix(vec3(0.79, 0.85, 0.89), vec3(0.30, 0.52, 0.80), pow(h, 0.55)); float s = max(dot(normalize(d), sunDir), 0.0);
      c += vec3(1.0, 0.86, 0.62) * (0.35 * pow(s, 8.0) + 1.4 * pow(s, 900.0)); if (d.y < 0.0) c = vec3(0.79, 0.85, 0.89); gl_FragColor = vec4(c, 1.0);
      #include <colorspace_fragment>
    }` })); sky.layers.set(2); sky.frustumCulled = false; scene.add(sky);
  const cv = document.createElement('canvas'); cv.width = cv.height = 256; const g = cv.getContext('2d');
  for (let k = 0; k < 26; k++) { const x = 60 + rnd() * 136, y = 96 + rnd() * 64, r = 26 + rnd() * 44, gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, 'rgba(255,255,255,0.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 256); }
  const ct = new THREE.CanvasTexture(cv); ct.colorSpace = THREE.SRGBColorSpace;
  for (let k = 0; k < 46; k++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: ct, transparent: true, opacity: 0.55 + 0.35 * rnd(), depthWrite: false, fog: false })), a = rnd() * Math.PI * 2, d = 1800 + rnd() * 7500, sz = 900 + rnd() * 1500;
    sp.position.set(W / 2 + Math.cos(a) * d, 700 + rnd() * 900, -H / 2 + Math.sin(a) * d); sp.scale.set(sz, sz * 0.42, 1); sp.layers.set(2); scene.add(sp); } }
camera.layers.enable(2);                                                       // sky and clouds are for the 3D view only; the map from above looks through them
// ---- the fields: every pixel works out which row of the crop it is on (chapter 45). Kinds: 0 row crop, 1 cereal, 2 stubble, 3 ploughed, 4 grass, 5 rape in flower, 6 young crop
const KINDS = [['#8fbd52', '#7a6548', 0.75, 0.66], ['#c9b45c', '#a8905a', 0.25, 0.92], ['#cdbb86', '#9c8a66', 0.30, 0.55], ['#6e5740', '#4f3d2c', 0.60, 0.50], ['#7fae4e', '#6c9a44', 6.0, 0.50], ['#dccb3a', '#7f9a3a', 0.5, 0.90], ['#8fb556', '#7a6248', 0.75, 0.38]];
const FIELD_GLSL = `uniform vec3 uPlant; uniform vec3 uSoil; uniform vec4 uRow; uniform vec4 uBox; varying vec3 vW;
  float h21(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float vnoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y); }`;
function fieldMaterial(kind, turn, x0, z0, x1, z1, rowScale) {
  const [plant, soil, row, cover] = KINDS[kind], m = new THREE.MeshLambertMaterial({ color: 0xffffff });
  m.onBeforeCompile = (s) => {
    s.uniforms.uPlant = { value: new THREE.Color(plant) }; s.uniforms.uSoil = { value: new THREE.Color(soil) }; s.uniforms.uRow = { value: new THREE.Vector4(row * rowScale, cover, turn ? 1 : 0, kind) }; s.uniforms.uBox = { value: new THREE.Vector4(x0, z0, x1, z1) };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + FIELD_GLSL).replace('#include <map_fragment>', `
      float edge = min(min(vW.x - uBox.x, uBox.z - vW.x), min(vW.z - uBox.y, uBox.w - vW.z)); bool head = edge < 14.0 * uRow.x / max(uRow.x, 0.75);       // the headland is worked the other way
      vec2 p = (uRow.z > 0.5) != head ? vW.zx : vW.xz; float kind = uRow.w; float a = p.y / uRow.x; float w = fwidth(a); float near = clamp(1.25 - 2.0 * w, 0.0, 1.0);
      float fr = abs(fract(a) - 0.5) * 2.0; float rowOn = smoothstep(uRow.y + 0.14, uRow.y - 0.14, fr); float grow = 0.90 + 0.30 * vnoise(vW.xz / 46.0);
      vec3 plant = uPlant * grow; vec3 soil = uSoil; if (near > 0.02) soil *= 0.92 + 0.16 * vnoise(vW.xz / 3.0);                      // the fine grain only where it can be seen (chapter 45, repair for speed)
      if (kind > 3.5 && kind < 4.5) { rowOn = 1.0; plant *= 0.94 + 0.10 * step(0.5, fract(a)); }                                                         // grass: mown in stripes
      vec3 c = mix(mix(soil, plant, uRow.y), mix(soil, plant, rowOn), near); if (near > 0.02) c *= 0.94 + 0.12 * vnoise(vW.xz * 2.2) * near;
      if (kind < 2.5 || kind > 4.5) { float t = abs(mod(p.y, 24.0) - 12.0); float rut = (1.0 - smoothstep(0.16, 0.32, abs(t - 0.95))) * clamp(1.3 - 0.9 * fwidth(p.y), 0.25, 1.0); c = mix(c, uSoil * 0.86, rut * 0.8); }   // wheelings every 24 m
      c = mix(c, uSoil * 1.05, (1.0 - smoothstep(0.0, 1.6, edge)) * 0.8);                                                                               // a bare margin
      diffuseColor.rgb *= c;`);
  }; m.customProgramCacheKey = () => 'aeris-field'; return m;
}
const land = new THREE.Group(); scene.add(land);
function patch(x0, z0, x1, z1, kind, turn, rowScale) {                          // one field: its own crop, its rows running one way or the other
  const m = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, z1 - z0), fieldMaterial(kind, turn, x0, z0, x1, z1, rowScale || 1)); m.rotation.x = -Math.PI / 2; m.position.set((x0 + x1) / 2, -0.35, (z0 + z1) / 2); m.receiveShadow = true; land.add(m); return m;
}
const base = new THREE.Mesh(new THREE.PlaneGeometry(18000, 18000, 24, 24), new THREE.MeshLambertMaterial({ color: 0x86a45c })); base.rotation.x = -Math.PI / 2; base.position.set(W / 2, -4, -H / 2); land.add(base);   // only seen beyond the fields; well below them and in small pieces, so that it is never drawn over them
// the field that was sprayed, with a headland round it; its crop rows run along the lanes
const FX0 = -70 * K, FX1 = W + 70 * K, FZ0 = -H - 55 * K, FZ1 = 55 * K, KS = Math.max(K, 0.5); patch(FX0, FZ0, FX1, FZ1, 0, false, K);
{ // the neighbours, all invented: fields, tracks and a road, hedges, trees of two kinds, woods, a stream, two farms, hills
  const xs = [FX0], zs = [FZ0]; for (let x = FX0; x > FX0 - 3400;) { x -= (260 + rnd() * 420) * KS; xs.unshift(x); } xs.push(FX1); for (let x = FX1; x < FX1 + 3400;) { x += (260 + rnd() * 420) * KS; xs.push(x); }
  for (let z = FZ0; z > FZ0 - 3400;) { z -= (220 + rnd() * 380) * KS; zs.unshift(z); } zs.push(FZ1); for (let z = FZ1; z < FZ1 + 3400;) { z += (220 + rnd() * 380) * KS; zs.push(z); }
  const NEAR = 1500 * KS, near = (x, z) => Math.abs(x - W / 2) < W / 2 + NEAR && Math.abs(z + H / 2) < H / 2 + NEAR, own = (x, z) => x > FX0 - 6 && x < FX1 + 6 && z > FZ0 - 6 && z < FZ1 + 6;
  const leafy = [], pointed = [], hedges = [], roads = [], woods = []; const tree = (x, z, s, kind) => { if (!near(x, z) || own(x, z) || leafy.length + pointed.length >= 1200) return; (kind ? pointed : leafy).push([x, z, s]); };
  const FARMS = [[FX1 + 130 * K, FZ1 + 95 * K, 0], [FX0 - 520 * KS, FZ0 - 380 * KS, 1.2]]; for (const [cx, cz] of FARMS) for (let k = 0; k < 12; k++) tree(cx + (rnd() - 0.5) * 130 * KS, cz + (50 + rnd() * 16) * KS * (rnd() < 0.5 ? 1 : -1), 0.9 + rnd() * 0.6, rnd() < 0.25 ? 1 : 0);   // trees round the yards
  const iOwn = xs.indexOf(FX0), jOwn = zs.indexOf(FZ0), jRoad = Math.min(zs.length - 2, jOwn + 2), iStream = Math.max(1, iOwn - 2);          // a paved road two fields to one side, a stream two fields to another
  for (let i = 0; i < xs.length - 1; i++) for (let j = 0; j < zs.length - 1; j++) {
    const mine = i === iOwn && j === jOwn, wood = !mine && near(xs[i], zs[j]) && rnd() < 0.06 && woods.length < 3;
    if (!mine) patch(xs[i], zs[j], xs[i + 1], zs[j + 1], wood ? 4 : Math.floor(rnd() * 7), rnd() < 0.5, KS);
    if (wood) { woods.push([i, j]); const cx = (xs[i] + xs[i + 1]) / 2, cz = (zs[j] + zs[j + 1]) / 2, rx = (xs[i + 1] - xs[i]) * 0.36, rz = (zs[j + 1] - zs[j]) * 0.36;
      for (let k = 0; k < 150; k++) { const a = rnd() * 6.283, r = Math.sqrt(rnd()); tree(cx + Math.cos(a) * r * rx, cz + Math.sin(a) * r * rz, 0.8 + rnd() * 0.9, rnd() < 0.3 ? 1 : 0); } }
    const edge = (xa, za, xb, zb) => { const kind = rnd(); if (kind < 0.25) return; const L = Math.hypot(xb - xa, zb - za); if (kind < 0.62) hedges.push([xa, za, xb, zb]); const row = kind > 0.9;
      for (let d = 6 + rnd() * 30; d < L; d += row ? 7 + rnd() * 3 : (kind < 0.62 ? 60 + rnd() * 200 : 14 + rnd() * 22)) tree(xa + (xb - xa) * d / L + (rnd() - 0.5) * 3, za + (zb - za) * d / L + (rnd() - 0.5) * 3, row ? 1.2 + rnd() * 0.3 : 0.7 + rnd() * 0.8, row ? 1 : 0); };
    edge(xs[i], zs[j], xs[i + 1], zs[j]); edge(xs[i], zs[j], xs[i], zs[j + 1]);
  }
  const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), P3 = new THREE.Vector3(), S3 = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0), col = new THREE.Color();
  const paint = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); return t; };
  const speckle = (g, w, h, n, a) => { for (let k = 0; k < n; k++) { g.fillStyle = `rgba(${rnd() < 0.5 ? '0,0,0' : '255,255,255'},${a * rnd()})`; g.fillRect(rnd() * w, rnd() * h, 1 + rnd() * 3, 1 + rnd() * 3); } };
  // tracks of gravel with two ruts and a grass crown; one paved road with a worn centre line, poles and wires
  const trackT = paint(64, 256, (g, w, h) => { g.fillStyle = '#b3a283'; g.fillRect(0, 0, w, h); g.fillStyle = '#7f9a55'; g.fillRect(0, 0, 9, h); g.fillRect(w - 9, 0, 9, h); g.fillStyle = '#93a763'; g.fillRect(27, 0, 10, h); g.fillStyle = '#9c8c70'; g.fillRect(14, 0, 9, h); g.fillRect(41, 0, 9, h); speckle(g, w, h, 900, 0.16); });
  const roadT = paint(64, 256, (g, w, h) => { g.fillStyle = '#7f9a55'; g.fillRect(0, 0, w, h); g.fillStyle = '#4c4d50'; g.fillRect(8, 0, w - 16, h); g.fillStyle = '#d8d6cc'; g.fillRect(31, 0, 2, h * 0.45); g.fillRect(10, 0, 1, h); g.fillRect(w - 11, 0, 1, h); speckle(g, w, h, 1200, 0.10); });
  for (let i = 1; i < xs.length - 1; i += 2 + Math.floor(rnd() * 2)) roads.push([xs[i], zs[0], xs[i], zs[zs.length - 1], 0]); for (let j = 1; j < zs.length - 1; j += 2 + Math.floor(rnd() * 2)) if (j !== jRoad) roads.push([xs[0], zs[j], xs[xs.length - 1], zs[j], 0]);
  roads.push([xs[0], zs[jRoad], xs[xs.length - 1], zs[jRoad], 1]);
  for (const [xa, za, xb, zb, paved] of roads) { const L = Math.hypot(xb - xa, zb - za), wd = paved ? 9 : 5, t = (paved ? roadT : trackT).clone(); t.needsUpdate = true; t.repeat.set(1, L / (paved ? 18 : 12)); const m = new THREE.Mesh(new THREE.PlaneGeometry(wd, L), new THREE.MeshLambertMaterial({ map: t }));
    m.rotation.x = -Math.PI / 2; if (xa !== xb) m.rotation.z = Math.PI / 2; m.position.set((xa + xb) / 2, paved ? -0.16 : -0.2, (za + zb) / 2); m.receiveShadow = true; land.add(m); }
  { const zr = zs[jRoad] + 7, poles = [], wire = []; for (let x = W / 2 - NEAR; x < W / 2 + NEAR; x += 62) poles.push(x);
    const pi = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.14, 0.2, 9, 6), new THREE.MeshLambertMaterial({ color: 0x5a4a3a }), poles.length), bi = new THREE.InstancedMesh(new THREE.BoxGeometry(0.14, 0.14, 2.4), new THREE.MeshLambertMaterial({ color: 0x4a3d30 }), poles.length);
    poles.forEach((x, k) => { P3.set(x, 4.5, zr); S3.set(1, 1, 1); pi.setMatrixAt(k, M4.compose(P3, Q, S3)); P3.set(x, 8.4, zr); bi.setMatrixAt(k, M4.compose(P3, Q, S3));
      if (k) for (const dz of [-1.0, 0, 1.0]) for (let q = 0; q < 6; q++) { const sag = (u) => 8.45 - 3.2 * u * (1 - u); wire.push(poles[k - 1] + 62 * q / 6, sag(q / 6), zr + dz, poles[k - 1] + 62 * (q + 1) / 6, sag((q + 1) / 6), zr + dz); } });
    pi.castShadow = true; land.add(pi); land.add(bi); const wg = new THREE.BufferGeometry(); wg.setAttribute('position', new THREE.Float32BufferAttribute(wire, 3)); land.add(new THREE.LineSegments(wg, new THREE.LineBasicMaterial({ color: 0x2c2c2c, transparent: true, opacity: 0.7 }))); }
  // hedges: short lengths of uneven height and width, so that no hedge is a ruler-straight box
  { const segs = []; for (const [xa, za, xb, zb] of hedges) { const L = Math.hypot(xb - xa, zb - za), fine = near((xa + xb) / 2, (za + zb) / 2), step = fine ? 7 : L; for (let d = 0; d < L; d += step) { const l = Math.min(step, L - d), m = (d + l / 2) / L; if (fine && rnd() < 0.04) continue; segs.push([xa + (xb - xa) * m, za + (zb - za) * m, l + 0.6, xa === xb, 1.6 + rnd() * 1.3, 2.0 + rnd() * 1.2]); } }
    const hi = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshLambertMaterial({ color: 0xffffff }), segs.length);
    segs.forEach(([x, z, l, ns, h, wd], k) => { P3.set(x, h / 2 - 0.2, z); S3.set(ns ? wd : l, h, ns ? l : wd); hi.setMatrixAt(k, M4.compose(P3, Q, S3)); hi.setColorAt(k, col.setHSL(0.27 + rnd() * 0.05, 0.48 + rnd() * 0.14, 0.10 + rnd() * 0.05)); }); hi.castShadow = true; land.add(hi); }
  // trees: a trunk, and a crown that is three lumps for a broadleaf or a stack of cones for a conifer or a poplar; every vertex shaded by where it sits in the crown
  const merge = (parts) => { const pos = [], nor = [], colr = []; for (const [g, m, shade] of parts) { const t = g.toNonIndexed(); t.applyMatrix4(m); const p = t.attributes.position.array, n = t.attributes.normal.array; let lo = 1e9, hi = -1e9; for (let k = 1; k < p.length; k += 3) { lo = Math.min(lo, p[k]); hi = Math.max(hi, p[k]); }
      for (let k = 0; k < p.length; k += 3) { pos.push(p[k], p[k + 1], p[k + 2]); nor.push(n[k], n[k + 1], n[k + 2]); const s = shade * (0.62 + 0.38 * (p[k + 1] - lo) / Math.max(hi - lo, 1e-6)); colr.push(s, s, s); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(colr, 3)); return g; };
  const at3 = (x, y, z, sx, sy, sz) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion(), new THREE.Vector3(sx, sy, sz));
  const crownA = merge([[new THREE.IcosahedronGeometry(3.0, 0), at3(0, 6.2, 0, 1.15, 0.95, 1.1), 1.0], [new THREE.IcosahedronGeometry(2.2, 0), at3(1.9, 5.0, 0.6, 1, 0.9, 1), 0.9], [new THREE.IcosahedronGeometry(2.0, 0), at3(-1.6, 5.2, -1.1, 1, 0.9, 1), 0.86]]);
  const crownB = merge([[new THREE.ConeGeometry(2.3, 5.0, 7), at3(0, 4.6, 0, 1, 1, 1), 0.82], [new THREE.ConeGeometry(1.8, 4.4, 7), at3(0, 7.2, 0, 1, 1, 1), 0.92], [new THREE.ConeGeometry(1.2, 3.6, 7), at3(0, 9.6, 0, 1, 1, 1), 1.0]]);
  const trunkG = new THREE.CylinderGeometry(0.28, 0.46, 4.2, 6, 1, true), trunkM = new THREE.MeshLambertMaterial({ color: 0x5b4632 }), leafM = new THREE.MeshLambertMaterial({ color: 0xffffff, vertexColors: true });
  for (const [list, crown, hue] of [[leafy, crownA, 0.27], [pointed, crownB, 0.33]]) { const ti = new THREE.InstancedMesh(trunkG, trunkM, list.length), ci = new THREE.InstancedMesh(crown, leafM, list.length);
    list.forEach(([x, z, sc], k) => { Q.setFromAxisAngle(UP, rnd() * 6.283); P3.set(x, 2.1 * sc, z); S3.set(sc, sc, sc); ti.setMatrixAt(k, M4.compose(P3, Q, S3)); P3.set(x, 0, z); S3.set(sc * (0.85 + rnd() * 0.35), sc * (0.9 + rnd() * 0.3), sc * (0.85 + rnd() * 0.35)); ci.setMatrixAt(k, M4.compose(P3, Q, S3)); ci.setColorAt(k, col.setHSL(hue + (rnd() - 0.5) * 0.08, 0.36 + rnd() * 0.22, 0.24 + rnd() * 0.14)); });
    Q.identity(); ti.castShadow = ci.castShadow = true; land.add(ti); land.add(ci); }
  // a stream: a ribbon of water that wanders, in a grass strip, two fields away
  { const pts = []; let x = xs[iStream] + 40 * KS; for (let z = zs[0]; z <= zs[zs.length - 1]; z += 40) { x += (rnd() - 0.5) * 26; pts.push([x + 22 * Math.sin(z / 170), z]); }
    const pos = [], gp = []; for (let k = 0; k < pts.length - 1; k++) { const [xa, za] = pts[k], [xb, zb] = pts[k + 1]; for (const [arr, hw, y] of [[pos, 3.2, -0.12], [gp, 9, -0.22]]) arr.push(xa - hw, y, za, xa + hw, y, za, xb + hw, y, zb, xa - hw, y, za, xb + hw, y, zb, xb - hw, y, zb); }
    const mk = (arr, mat) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(arr, 3)); g.computeVertexNormals(); const m = new THREE.Mesh(g, mat); m.receiveShadow = true; land.add(m); };
    mk(gp, new THREE.MeshLambertMaterial({ color: 0x6f9448, side: THREE.DoubleSide })); mk(pos, new THREE.MeshStandardMaterial({ color: 0x4f7186, roughness: 0.18, metalness: 0.35, side: THREE.DoubleSide })); }
  // farms: a house with windows and a chimney, barns with doors, sheds, silos, a yard, a tractor
  const brick = paint(256, 128, (g, w, h) => { g.fillStyle = '#b9ad98'; g.fillRect(0, 0, w, h); speckle(g, w, h, 500, 0.08); for (let k = 0; k < 4; k++) { const x = 22 + k * 60; g.fillStyle = '#e9e6dc'; g.fillRect(x - 3, 30, 30, 44); g.fillStyle = '#2b3a48'; g.fillRect(x, 33, 24, 38); g.fillStyle = '#e9e6dc'; g.fillRect(x + 11, 33, 2, 38); g.fillRect(x, 51, 24, 2); } g.fillStyle = '#5a3d2a'; g.fillRect(120, 78, 22, 50); });
  const tinT = paint(128, 128, (g, w, h) => { g.fillStyle = '#9aa3a8'; g.fillRect(0, 0, w, h); for (let x = 0; x < w; x += 6) { g.fillStyle = 'rgba(0,0,0,0.10)'; g.fillRect(x, 0, 2, h); g.fillStyle = 'rgba(255,255,255,0.10)'; g.fillRect(x + 3, 0, 1, h); } g.fillStyle = 'rgba(120,70,40,0.10)'; for (let k = 0; k < 14; k++) g.fillRect(rnd() * w, rnd() * h, 3, 20 + rnd() * 50); });
  const doorT = paint(128, 128, (g, w, h) => { g.drawImage(tinT.image, 0, 0); g.fillStyle = '#5d3a2c'; g.fillRect(34, 40, 60, 88); g.strokeStyle = '#3c241b'; g.lineWidth = 3; g.strokeRect(34, 40, 60, 88); g.beginPath(); g.moveTo(64, 40); g.lineTo(64, 128); g.stroke(); });
  const tileT = paint(128, 128, (g, w, h) => { g.fillStyle = '#8c4a37'; g.fillRect(0, 0, w, h); for (let y = 0; y < h; y += 8) { g.fillStyle = 'rgba(0,0,0,0.16)'; g.fillRect(0, y, w, 2); } speckle(g, w, h, 500, 0.10); });
  const lam = (t, rx, ry) => { const c = t.clone(); c.needsUpdate = true; c.repeat.set(rx || 1, ry || 1); return new THREE.MeshLambertMaterial({ map: c }); };
  const farm = (cx, cz, turn) => { const yard = new THREE.Group(), put = (m, x, y, z) => { m.position.set(x, y, z); yard.add(m); return m; };
    const gable = (x, z, w, d, h, sides, ends, roof, rise) => { put(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [sides, sides, sides, sides, ends, ends]), x, h / 2, z);
      const s = new THREE.Shape(); s.moveTo(-w / 2 - 0.5, 0); s.lineTo(w / 2 + 0.5, 0); s.lineTo(0, w * rise); s.closePath(); put(new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: d + 1.0, bevelEnabled: false }), roof), x, h, z - d / 2 - 0.5); };
    gable(0, 0, 16, 34, 6.5, lam(tinT, 5, 1), lam(doorT), lam(tinT, 6, 2), 0.26); gable(27, 6, 12, 24, 5.2, lam(tinT, 4, 1), lam(doorT), lam(tileT, 5, 3), 0.34); gable(-22, 20, 9, 14, 5.6, lam(brick, 1, 1), lam(brick, 1, 1), lam(tileT, 4, 3), 0.42);
    put(new THREE.Mesh(new THREE.BoxGeometry(0.9, 2.6, 0.9), lam(brick, 0.1, 0.1)), -22, 9.0, 23); gable(46, -14, 8, 18, 3.6, lam(tinT, 3, 1), lam(tinT, 1, 1), lam(tinT, 3, 2), 0.2);
    for (const [x, z, r, h] of [[15, -24, 3, 13], [22, -24, 3, 13], [30, -25, 4.2, 8]]) { put(new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, 18), lam(tinT, 8, 2)), x, h / 2, z); put(new THREE.Mesh(new THREE.ConeGeometry(r + 0.2, r * 0.75, 18), lam(tinT, 6, 1)), x, h + r * 0.37, z); }
    const pad = put(new THREE.Mesh(new THREE.PlaneGeometry(110, 90), new THREE.MeshLambertMaterial({ map: paint(128, 128, (g, w, h) => { g.fillStyle = '#a79c86'; g.fillRect(0, 0, w, h); speckle(g, w, h, 1500, 0.14); }) })), 10, -0.15, 0); pad.rotation.x = -Math.PI / 2; pad.receiveShadow = true;
    const red = new THREE.MeshLambertMaterial({ color: 0xb8322a }), tyre = new THREE.MeshLambertMaterial({ color: 0x1f1f21 }); put(new THREE.Mesh(new THREE.BoxGeometry(3.4, 1.3, 1.7), red), 8, 1.5, 26); put(new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.5, 1.6), new THREE.MeshLambertMaterial({ color: 0x26313a })), 7.2, 2.7, 26);
    for (const [x, r] of [[6.9, 0.95], [9.3, 0.6]]) for (const z of [25, 27]) { const wm = put(new THREE.Mesh(new THREE.CylinderGeometry(r, r, 0.45, 14), tyre), x, r, z); wm.rotation.x = Math.PI / 2; }
    yard.traverse((o) => { if (o.isMesh && o !== pad) { o.castShadow = true; o.receiveShadow = true; } }); yard.rotation.y = turn; yard.scale.setScalar(KS); yard.position.set(cx, 0, cz); land.add(yard); };
  for (const f of FARMS) farm(...f);
  // hills on the horizon: low ridges far beyond the fields, mostly haze
  { const pos = [], n = 96; const hgt = (a) => 170 + 150 * Math.sin(a * 3.0 + 1.0) * Math.sin(a * 7.0 + 0.4) + 90 * Math.sin(a * 13.0 + 2.0);
    for (let k = 0; k < n; k++) { const a0 = k / n * 6.2832, a1 = (k + 1) / n * 6.2832, r0 = 7000, r1 = 9800; const P = (a, r, y) => [W / 2 + Math.cos(a) * r, y, -H / 2 + Math.sin(a) * r];
      pos.push(...P(a0, r0, -4), ...P(a1, r0, -4), ...P(a1, r1, Math.max(20, hgt(a1))), ...P(a0, r0, -4), ...P(a1, r1, Math.max(20, hgt(a1))), ...P(a0, r1, Math.max(20, hgt(a0)))); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.computeVertexNormals(); const hills = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ color: 0x5f7a52, side: THREE.DoubleSide })); hills.layers.set(2); land.add(hills); }
}
const loader = new THREE.TextureLoader();
const tex = (url, colour) => new Promise((ok) => loader.load(url, (t) => { t.flipY = false; t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.colorSpace = colour ? THREE.SRGBColorSpace : THREE.NoColorSpace; ok(t); }));
const maps = FLOW_ONLY ? { flow: await tex(D.maps.flow, true) } : { dose: await tex(D.maps.dose, true), under: await tex(D.maps.under, true), agreement: await tex(D.maps.agreement, true) }, laid = await tex(D.laid, false);
const fieldGeo = new THREE.BufferGeometry(); fieldGeo.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, W, 0, 0, W, 0, -H, 0, 0, -H], 3)); fieldGeo.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2)); fieldGeo.setIndex([0, 1, 2, 0, 2, 3]);
const fieldMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { map: { value: maps.dose }, laid: { value: laid }, now: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `uniform sampler2D map; uniform sampler2D laid; uniform float now; varying vec2 vUv;
    void main(){ vec4 c = texture2D(map, vUv); vec4 l = texture2D(laid, vUv); float when = (l.r * 255.0 * 256.0 + l.g * 255.0) / 65535.0;
      if (c.a < 0.05 || when > now) discard; gl_FragColor = vec4(c.rgb, c.a);
      #include <colorspace_fragment>
    }` });
const field = new THREE.Mesh(fieldGeo, fieldMat); field.position.y = 0.2; scene.add(field);
if (D.not_assessed) { const na = new THREE.Mesh(fieldGeo, new THREE.MeshBasicMaterial({ map: await tex(D.not_assessed, true), transparent: true, depthWrite: false })); na.position.y = 0.3; scene.add(na); }   // ground flown outside the model's speed range: grey
// markers for what was found: an amber ring where a flow fault is, a cyan outline along a lane gap
const marks = new THREE.Group(); scene.add(marks);
for (const e of D.events) { const r = new THREE.Mesh(new THREE.RingGeometry(34 * K, 40 * K, 48), new THREE.MeshBasicMaterial({ color: e.kind === 'flow fault' ? 0xffb224 : 0xff6b57, transparent: true, opacity: 0.95, side: THREE.DoubleSide, depthTest: false })); r.rotation.x = -Math.PI / 2; r.position.set(e.u, 1.2, -e.w); r.renderOrder = 5; r.userData.t = e.t; marks.add(r); }
for (const g of D.gaps) { const w2 = Math.max(4 * K, (g.spacing_m - g.usual_m) / 2), pts = [[g.u0, -g.w - w2], [g.u1, -g.w - w2], [g.u1, -g.w + w2], [g.u0, -g.w + w2], [g.u0, -g.w - w2]].map(([x, z]) => new THREE.Vector3(x, 1.0, z));
  const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineDashedMaterial({ color: 0x56c7e8, dashSize: 14 * K, gapSize: 9 * K, depthTest: false })); l.computeLineDistances(); l.renderOrder = 5; marks.add(l); }
function aircraft(span, boom) {
  // an agricultural aeroplane of no particular make: low wing, tail wheel, hopper ahead of the cockpit, a boom under the trailing edge
  const g = new THREE.Group(), paint = new THREE.MeshStandardMaterial({ color: 0xf2c21a, roughness: 0.5, metalness: 0.1 }), trim = new THREE.MeshStandardMaterial({ color: 0x1f3f7a, roughness: 0.5 }), dark = new THREE.MeshStandardMaterial({ color: 0x22262c, roughness: 0.75 }), glass = new THREE.MeshStandardMaterial({ color: 0x1d2a35, roughness: 0.15, metalness: 0.4 }), metal = new THREE.MeshStandardMaterial({ color: 0xaab0b6, roughness: 0.4, metalness: 0.6 });
  const add = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; };
  const prof = [[0, 5.1], [0.42, 5.0], [0.78, 4.3], [0.86, 3.0], [0.86, 1.2], [0.8, -0.4], [0.58, -2.4], [0.3, -4.6], [0.12, -5.4], [0, -5.45]].map(([r, x]) => new THREE.Vector2(r, x));
  const body = add(new THREE.LatheGeometry(prof, 18), paint, 0, 0.45, 0); body.rotation.z = -Math.PI / 2; body.scale.set(1.12, 1, 0.92);
  add(new THREE.CylinderGeometry(0.44, 0.8, 0.5, 18), metal, 4.95, 0.45, 0).rotation.z = -Math.PI / 2; add(new THREE.ConeGeometry(0.3, 0.8, 14), dark, 5.6, 0.45, 0).rotation.z = -Math.PI / 2;
  const disc = add(new THREE.CircleGeometry(1.45, 28), new THREE.MeshBasicMaterial({ color: 0xdfe6ea, transparent: true, opacity: 0.16, side: THREE.DoubleSide, depthWrite: false }), 5.35, 0.45, 0); disc.rotation.y = Math.PI / 2;
  const canopy = add(new THREE.SphereGeometry(0.72, 16, 10), glass, 0.3, 1.2, 0); canopy.scale.set(1.9, 0.85, 0.82);
  const wing = (half, root, tip, sweep, thick) => { const s = new THREE.Shape(); s.moveTo(root * 0.42, 0); s.lineTo(root * 0.42 - sweep, half); s.lineTo(root * 0.42 - sweep - tip, half); s.lineTo(-root * 0.58, 0); s.lineTo(root * 0.42 - sweep - tip, -half); s.lineTo(root * 0.42 - sweep, -half); s.closePath();
    const e = new THREE.ExtrudeGeometry(s, { depth: thick, bevelEnabled: true, bevelThickness: thick * 0.35, bevelSize: thick * 0.5, bevelSegments: 2 }); e.rotateX(Math.PI / 2); return e; };
  add(wing(span / 2, 2.35, 1.5, 0.35, 0.16), paint, 1.2, -0.05, 0); for (const sgn of [1, -1]) add(new THREE.BoxGeometry(1.5, 0.2, 0.7), trim, 0.78, -0.13, sgn * (span / 2 - 0.35));
  add(wing(2.5, 1.35, 0.85, 0.3, 0.1), paint, -4.75, 0.72, 0);
  { const s = new THREE.Shape(); s.moveTo(0.9, 0); s.lineTo(-0.55, 0); s.lineTo(-0.75, 1.9); s.lineTo(-0.15, 1.9); s.closePath(); const fin = add(new THREE.ExtrudeGeometry(s, { depth: 0.1, bevelEnabled: false }), trim, -4.75, 0.7, -0.05); }
  add(new THREE.BoxGeometry(2.6, 0.5, 0.04), trim, 1.2, 0.5, 0.86 * 0.92 + 0.01); add(new THREE.BoxGeometry(2.6, 0.5, 0.04), trim, 1.2, 0.5, -0.86 * 0.92 - 0.01);
  for (const sgn of [1, -1]) { const leg = add(new THREE.CylinderGeometry(0.07, 0.09, 1.5, 8), metal, 1.9, -0.8, sgn * 1.25); leg.rotation.x = sgn * 0.32; const wh = add(new THREE.CylinderGeometry(0.42, 0.42, 0.26, 16), dark, 1.95, -1.5, sgn * 1.5); wh.rotation.x = Math.PI / 2; }
  add(new THREE.CylinderGeometry(0.16, 0.16, 0.12, 10), dark, -4.9, -0.35, 0).rotation.x = Math.PI / 2;
  // the boom: where the model lets the drops go, at the length the review was run for
  const bar = add(new THREE.CylinderGeometry(0.045, 0.045, boom, 8), metal, 0.05, -0.62, 0); bar.rotation.x = Math.PI / 2; for (let k = 0; k < 24; k++) add(new THREE.CylinderGeometry(0.03, 0.045, 0.16, 6), dark, 0.02, -0.72, (k + 0.5) / 24 * boom - boom / 2);
  for (const sgn of [1, -1]) for (const z of [0.25, 0.55, 0.85]) add(new THREE.CylinderGeometry(0.025, 0.025, 0.5, 6), metal, 0.2, -0.38, sgn * z * boom / 2);
  g.traverse((o) => { if (o.isMesh && o !== disc) o.castShadow = true; }); g.scale.setScalar(SCALE); return g;
}
const BOOM = PL ? PL.drawn_for.boom_m : D.span * 0.72, plane = aircraft(D.span, BOOM); scene.add(plane);
const shadow = new THREE.Group(); scene.add(shadow);                           // (the sun casts the shadow now)
// ---- the spray: the spray model's own drops (chapter 43). Each point is a drop of the model's run, at the place the model put it at that age.
const NP = PL ? 6000 : 0, mistPos = new Float32Array(Math.max(NP, 1) * 3), mistSize = new Float32Array(Math.max(NP, 1)), mistGeo = new THREE.BufferGeometry(); mistGeo.setAttribute('position', new THREE.BufferAttribute(mistPos, 3)); mistGeo.setAttribute('size', new THREE.BufferAttribute(mistSize, 1));
const mist = new THREE.Points(mistGeo, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { px: { value: 1 } },
  vertexShader: 'attribute float size; uniform float px; varying float a; void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = clamp(size * px / -mv.z, 1.0, 5.0); a = size > 0.0 ? 1.0 : 0.0; }',
  fragmentShader: 'varying float a; void main(){ vec2 d = gl_PointCoord - 0.5; float r = dot(d, d); if (r > 0.25 || a < 0.5) discard; gl_FragColor = vec4(0.97, 0.985, 1.0, 0.5 * (1.0 - r * 3.2)); }' })); mist.frustumCulled = false; scene.add(mist);
const PATHS = [], LIFE = [], AGE = PL ? PL.times[PL.times.length - 1] : 0;
if (PL) for (const r of PL.runs) { const bin = atob(r.paths), buf = new Uint8Array(bin.length); for (let k = 0; k < bin.length; k++) buf[k] = bin.charCodeAt(k); const P = new Int16Array(buf.buffer), nt = PL.times.length, life = new Float32Array(PL.drops); for (let j = 0; j < PL.drops; j++) { let k = nt - 1; while (k >= 0 && P[(j * nt + k) * 3 + 2] === -32768) k--; life[j] = k < 0 ? 0 : PL.times[Math.min(k + 1, nt - 1)]; } PATHS.push(P); LIFE.push(life); }
const hash = (i, k) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };
function drop(i, when) {
  // particle i at replay time `when`: which of the model's drops it is, how old, where the model put a drop of that age, and where that is in the scene. null if it is not in the air.
  const age = ((when + hash(i, 1) * AGE) % AGE + AGE) % AGE, tau = when - age; if (tau < 0 || age > Math.max(LIFE[PL.ways[0]][i % PL.drops], LIFE[PL.ways[1]][i % PL.drops])) return null;
  const s = at(tau), frac = !s.on ? 0 : (s.rep === null ? 1 : (Number.isNaN(s.rep) ? 0 : (s.asked > 0 ? s.rep / s.asked : 0))); if (hash(i, 2) >= frac) return null;      // the number of drops follows the flow reported when it left the boom
  const L = Math.hypot(s.dx, s.dz) || 1, fx = s.dx / L, fz = s.dz / L, way = fx >= 0 ? 0 : 1, P = PATHS[PL.ways[way]], j = i % PL.drops, tt = PL.times, nt = tt.length;
  let b = 0; while (b < nt - 1 && tt[b] < age) b++; const a0 = Math.max(0, b - 1), f = b === a0 || tt[b] === tt[a0] ? 0 : Math.min(1, Math.max(0, (age - tt[a0]) / (tt[b] - tt[a0]))), o0 = (j * nt + a0) * 3, o1 = (j * nt + b) * 3;
  if (age < tt[0]) return null; if (P[o0 + 2] === -32768 || P[o1 + 2] === -32768) return { landed: true, tau, age, j, way };
  const ahead = (P[o0] + f * (P[o1] - P[o0])) / 100, across = (P[o0 + 1] + f * (P[o1 + 1] - P[o0 + 1])) / 100, up = (P[o0 + 2] + f * (P[o1 + 2] - P[o0 + 2])) / 100;
  return { landed: false, tau, age, j, way, ahead, across, up, x: s.x + ahead * fx, y: up, z: s.z + ahead * fz - across * PL.side, um: PL.runs[PL.ways[way]].diameter_um[j] };
}
window.aerisPlume = PL ? { n: NP, drop, age: AGE, plume: PL } : null;
window.aerisView = { seek: (t) => { now = Math.max(0, Math.min(D.total_s, t)); playing = false; paintPlay(); }, at: (t) => at(t), get camera() { return camera; }, get controls() { return controls; }, free: () => { flight = null; setCam('orbit'); }, map: (on) => { field.visible = on; }, light: () => LIGHT.slice(), total: D.total_s, follow: () => { flight = null; setCam('chase'); } };   // for the checks and the video recorder
if (PL) { const f = PL.drawn_for; document.querySelector('.view .note').textContent = `Ground colours and spray drops are the spray model's, the drops for the middle of every range: wind ${f.wind_m_s.toFixed(1)} m/s ${f.wind_direction_known ? 'from the direction given' : 'taken across the lanes (its direction is not recorded)'}, boom at ${f.height_m.toFixed(1)} m, median drop ${f.median_drop_um.toFixed(0)} µm · surroundings invented`; }
// in the map pane the aircraft is a marker big enough to see
const blip = new THREE.Mesh(new THREE.ConeGeometry(14 * K, 40 * K, 3), new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false })); blip.renderOrder = 6; blip.layers.set(1); scene.add(blip); top.layers.enable(1);

function at(p) {
  let lo = 0, hi = N - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (T.p[m] <= p) lo = m; else hi = m; }
  const f = T.p[hi] > T.p[lo] ? (p - T.p[lo]) / (T.p[hi] - T.p[lo]) : 0, L = (a) => a[lo] + f * (a[hi] - a[lo]);
  return { x: L(T.u), z: -L(T.w), dx: T.u[hi] - T.u[lo], dz: -(T.w[hi] - T.w[lo]), on: T.on[lo] === 1 && T.on[hi] === 1, v: L(T.v), asked: T.asked ? L(T.asked) : null, rep: T.reported ? (T.reported[lo] === null || T.reported[hi] === null ? NaN : L(T.reported)) : null, run: T.run[lo] || T.run[hi] };
}
const HEIGHT = PL ? PL.drawn_for.height_m + 0.72 : 4 * SCALE + 3 * K; /* the boom at the height the model released from */ let heading = 0, bank = 0, now = 0, playing = true, speed = 5, cam = 'chase', mode = 'split', last = performance.now(), flight = null;
const controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.maxPolarAngle = Math.PI / 2 - 0.03; controls.enabled = false;
const camPos = new THREE.Vector3(), camAim = new THREE.Vector3();
// the extent of the treated ground, for framing
let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity; for (let i = 0; i < N; i++) if (T.on[i]) { x0 = Math.min(x0, T.u[i]); x1 = Math.max(x1, T.u[i]); z0 = Math.min(z0, -T.w[i]); z1 = Math.max(z1, -T.w[i]); }
const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, ext = Math.max(x1 - x0, z1 - z0);
function orbit() { controls.target.set(cx, 0, cz); camera.position.set(cx - ext * 0.15, ext * 0.55, cz + ext * 0.8); }
function fly(x, z, dist) { dist *= K; setCam('orbit'); flight = { t: 0, fromP: camera.position.clone(), fromT: controls.target.clone(), toP: new THREE.Vector3(x - dist * 0.25, dist * 0.6, z + dist * 0.75), toT: new THREE.Vector3(x, 0, z) }; }

// ---- the timeline: flow asked for and reported over the whole job, spray-on bands, what was found
const strip = $('strip'), sc = strip.querySelector('canvas'), g2 = sc.getContext('2d'); let back = null;
function drawBack() {
  const w = strip.clientWidth, h = strip.clientHeight, dpr = Math.min(window.devicePixelRatio, 2); sc.width = w * dpr; sc.height = h * dpr; const c = document.createElement('canvas'); c.width = sc.width; c.height = sc.height; const g = c.getContext('2d'); g.scale(dpr, dpr);
  const L = 46, Rr = 10, Tt = 8, B = 18, X = (p) => L + (p / D.total_s) * (w - L - Rr), top_ = T.asked ? Math.max(...T.asked, ...T.reported.map((v) => v || 0)) * 1.15 : 1, Y = (v) => Tt + (1 - v / top_) * (h - Tt - B);
  g.fillStyle = '#14181e'; g.fillRect(0, 0, w, h); g.font = '10px ui-monospace,Menlo,monospace'; g.textBaseline = 'middle';
  g.fillStyle = 'rgba(95,211,141,0.10)'; let s = null; for (let i = 0; i < N; i++) { if (T.on[i] && s === null) s = T.p[i]; if ((!T.on[i] || i === N - 1) && s !== null) { g.fillRect(X(s), Tt, Math.max(1, X(T.p[i]) - X(s)), h - Tt - B); s = null; } }
  g.strokeStyle = '#262d38'; g.fillStyle = '#6b7684'; g.lineWidth = 1;
  if (T.asked) for (const v of (top_ > 115 ? [0, Math.round(top_ / 2.3 / 50) * 50, Math.round(top_ / 1.15 / 50) * 50] : [0, +(top_ / 2.3).toPrecision(1), +(top_ / 1.15).toPrecision(2)])) { g.beginPath(); g.moveTo(L, Y(v) + 0.5); g.lineTo(w - Rr, Y(v) + 0.5); g.stroke(); g.textAlign = 'right'; g.fillText(v, L - 6, Y(v)); }
  const step = [30, 60, 120, 300, 600, 1200].find((q) => D.total_s / q <= 12) || 1800; g.textAlign = 'center'; for (let p = 0; p <= D.total_s; p += step) { g.fillText(clock(p), X(p), h - 8); g.beginPath(); g.moveTo(X(p) + 0.5, h - B); g.lineTo(X(p) + 0.5, h - B + 3); g.stroke(); }
  if (T.asked) { const line = (a, colour, lw) => { g.strokeStyle = colour; g.lineWidth = lw; g.beginPath(); let pen = false; for (let i = 0; i < N; i++) { if (a[i] === null) { pen = false; continue; } const x = X(T.p[i]), y = Y(T.on[i] ? a[i] : (a === T.reported ? a[i] : 0)); pen ? g.lineTo(x, y) : g.moveTo(x, y); pen = true; } g.stroke(); }; line(T.asked, '#5b6675', 1); line(T.reported, '#ffb224', 1.3);
    g.textAlign = 'left'; g.fillStyle = '#6b7684'; g.fillText('L/min', 6, Tt + 2); }
  else { g.fillStyle = '#6b7684'; g.textAlign = 'left'; g.fillText('SPRAY', 6, h / 2); }
  for (const e of D.events) { const x = X(e.t); g.fillStyle = e.kind === 'flow fault' ? '#ffb224' : '#ff6b57'; g.fillRect(x - 1, Tt, 2, h - Tt - B); g.beginPath(); g.moveTo(x - 5, Tt); g.lineTo(x + 5, Tt); g.lineTo(x, Tt + 7); g.fill(); }
  back = { c, X, L, Rr, w, h, Tt, B };
}
function drawStrip() { if (!back) return; g2.setTransform(1, 0, 0, 1, 0, 0); g2.drawImage(back.c, 0, 0); const dpr = sc.width / back.w, x = back.X(now) * dpr; g2.fillStyle = 'rgba(255,255,255,0.08)'; g2.fillRect(back.L * dpr, 0, x - back.L * dpr, sc.height); g2.fillStyle = '#e6eaf0'; g2.fillRect(x - dpr / 2, 0, dpr * 1.5, sc.height); }
function scrub(ev) { const r = strip.getBoundingClientRect(); now = THREE.MathUtils.clamp((ev.clientX - r.left - back.L) / (back.w - back.L - back.Rr), 0, 1) * D.total_s; }
strip.addEventListener('pointerdown', (e) => { strip.setPointerCapture(e.pointerId); scrub(e); strip.onpointermove = scrub; }); strip.addEventListener('pointerup', () => { strip.onpointermove = null; });

// ---- sizes and view modes
function size() { const w = view.clientWidth, h = view.clientHeight; renderer.setSize(w, h, false); drawBack(); }
new ResizeObserver(size).observe(view); new ResizeObserver(drawBack).observe(strip);
function panes() { const w = view.clientWidth, h = view.clientHeight, narrow = w < 620; if (mode === '3d') return { p: [0, 0, w, h], m: null }; if (mode === 'map') return { p: null, m: [0, 0, w, h] };
  return narrow ? { p: [0, h * 0.45, w, h * 0.55], m: [0, 0, w, h * 0.45] } : { p: [0, 0, Math.round(w * 0.58), h], m: [Math.round(w * 0.58), 0, w - Math.round(w * 0.58), h] }; }
function press(group, value) { document.querySelectorAll(`[data-${group}]`).forEach((b) => b.setAttribute('aria-pressed', b.dataset[group] === value)); }
function setMode(m) { mode = m; press('mode', m); }
function setCam(c) { cam = c; press('cam', c); controls.enabled = c === 'orbit'; if (c === 'orbit' && !flight) orbit(); }
const LEG = { flow: ['none', 'linear-gradient(90deg,#a50026,#f46d43,#fee08b,#ffffbf,#a6d96a,#1a9850)', 'more than asked', R.has_flow ? 'FLOW REPORTED / FLOW ASKED · FROM THE RECORDER' : 'GROUND FLOWN WITH THE SPRAY SWITCH ON'], dose: ['too little', 'linear-gradient(90deg,#a50026,#f46d43,#fee08b,#ffffbf,#a6d96a,#1a9850)', 'too much', 'DOSE / DOSE ASKED FOR'], under: ['never', 'linear-gradient(90deg,#fff5f0,#fc9272,#cb181d,#67000d)', 'always', 'CHANCE OF TOO LITTLE'], agreement: ['draws disagree', 'linear-gradient(90deg,#440154,#3b528b,#21918c,#5ec962,#fde725)', 'draws agree', 'HOW SURE'] };
function setLayer(k) { fieldMat.uniforms.map.value = maps[k]; press('layer', k); const l = LEG[k]; $('legendbar').innerHTML = `<b>${l[3]}</b><span>${l[0]}</span><i style="background:${l[1]}"></i><span>${l[2]}</span>`; }
document.querySelectorAll('[data-mode]').forEach((b) => { b.onclick = () => setMode(b.dataset.mode); }); document.querySelectorAll('[data-cam]').forEach((b) => { b.onclick = () => { flight = null; setCam(b.dataset.cam); }; });
document.querySelectorAll('[data-layer]').forEach((b) => { b.onclick = () => setLayer(b.dataset.layer); }); document.querySelectorAll('[data-speed]').forEach((b) => { b.onclick = () => { speed = +b.dataset.speed; press('speed', b.dataset.speed); }; });
function paintPlay() { $('play').innerHTML = playing ? '<svg viewBox="0 0 12 12"><rect x="1.5" y="1" width="3" height="10" fill="currentColor"/><rect x="7.5" y="1" width="3" height="10" fill="currentColor"/></svg>' : '<svg viewBox="0 0 12 12"><path d="M2 1l9 5-9 5z" fill="currentColor"/></svg>'; $('play').setAttribute('aria-label', playing ? 'Pause' : 'Play'); }
$('play').onclick = () => { if (now >= D.total_s) now = 0; playing = !playing; paintPlay(); };
addEventListener('keydown', (e) => { if (e.target.closest('input,select,textarea,dialog')) return; if (e.code === 'Space') { e.preventDefault(); $('play').click(); } if (e.code === 'ArrowRight') now = Math.min(D.total_s, now + 5); if (e.code === 'ArrowLeft') now = Math.max(0, now - 5); });

// ---- every frame
const toasts = D.events.map((e) => { const d = document.createElement('div'); d.className = 'toast'; d.innerHTML = `<b>${{ 'no flow': 'NO FLOW', 'readings missing': 'NO READINGS', 'flow fault': 'FLOW FAULT' }[e.kind]} · RUN ${e.run}</b>${e.what.join(' · ')}${e.flown_again ? ' · flown again by run ' + e.flown_again_by.join(', ') : ''}`; if (e.kind !== 'flow fault') d.classList.add('loss'); $('toasts').append(d); return d; });
let lastDom = 0, slow = 0, frames = 0; const LIGHT = [];
function frame(t) {
  if (!location.search.includes('full') && frames < 600) { frames++;                                    // a machine that cannot keep about 18 frames a second is given less to draw: first no shadows, then a coarser picture
    if (frames > 30 && frames <= 150) { slow += (t - last) > 55 ? 1 : 0; if (frames === 150 && slow > 60) { sun.castShadow = false; renderer.shadowMap.enabled = false; scene.traverse((o) => { if (o.material && !Array.isArray(o.material)) o.material.needsUpdate = true; }); LIGHT.push('shadows'); slow = 0; } else if (frames === 150) frames = 600; }
    if (frames > 200 && frames <= 320) { slow += (t - last) > 55 ? 1 : 0; if (frames === 320 && slow > 60) { renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2) * 0.7); size(); LIGHT.push('three tenths of the sharpness'); } } }
  const dt = Math.min(0.1, (t - last) / 1000); last = t;
  if (playing) { now += dt * speed; if (now >= D.total_s) { now = D.total_s; playing = false; paintPlay(); } }
  const s = at(now);
  if (Math.hypot(s.dx, s.dz) > 0.5) { const h = Math.atan2(-s.dz, s.dx); let d = h - heading; d = Math.atan2(Math.sin(d), Math.cos(d)); heading += d * Math.min(1, dt * 6 * Math.max(1, speed / 5)); bank += (THREE.MathUtils.clamp(d * 4, -0.9, 0.9) - bank) * Math.min(1, dt * 4); }
  const cs = Math.cos(heading), sn = Math.sin(heading); plane.position.set(s.x, HEIGHT, s.z); plane.rotation.set(0, 0, 0); plane.rotateY(heading); plane.rotateX(bank); sun.position.set(s.x + SUN.x * 600, SUN.y * 600, s.z + SUN.z * 600); sun.target.position.set(s.x, 0, s.z);
  blip.position.set(s.x, 60, s.z); blip.rotation.set(0, 0, 0); blip.rotateY(heading); blip.rotateZ(-Math.PI / 2);
  const flowing = s.on && (s.rep === null || Number.isNaN(s.rep) || s.rep > 0.05 * (s.asked || 400));
  for (let i = 0; i < NP; i++) { const d = drop(i, now); if (d && !d.landed) { mistPos[3 * i] = d.x; mistPos[3 * i + 1] = d.y; mistPos[3 * i + 2] = d.z; mistSize[i] = 0.35 + d.um / 420; } else mistSize[i] = 0; }
  if (NP) { mistGeo.attributes.position.needsUpdate = true; mistGeo.attributes.size.needsUpdate = true; mist.material.uniforms.px.value = renderer.domElement.height * 0.9; }
  fieldMat.uniforms.now.value = now / D.total_s + 1e-4; marks.children.forEach((m) => { if (m.userData.t !== undefined) m.visible = now >= m.userData.t; });
  if (flight) { flight.t = Math.min(1, flight.t + dt / 0.9); const k = flight.t * flight.t * (3 - 2 * flight.t); camera.position.lerpVectors(flight.fromP, flight.toP, k); controls.target.lerpVectors(flight.fromT, flight.toT, k); camera.lookAt(controls.target); if (flight.t >= 1) flight = null; }
  else if (cam === 'chase') { const C = PL ? 0.22 : K; camAim.set(s.x + 30 * C * cs, Math.max(1, HEIGHT - 6 * C), s.z - 30 * C * sn); camPos.set(s.x - 175 * C * cs, HEIGHT + 62 * C, s.z + 175 * C * sn); camera.position.lerp(camPos, Math.min(1, dt * 2.5)); controls.target.lerp(camAim, Math.min(1, dt * 5)); camera.lookAt(controls.target); } else controls.update();
  const P = panes(), w = view.clientWidth, h = view.clientHeight;
  if (P.p) { const [x, y, ww, hh] = P.p; renderer.setViewport(x, y, ww, hh); renderer.setScissor(x, y, ww, hh); camera.aspect = ww / hh; camera.updateProjectionMatrix(); mist.visible = NP > 0; renderer.render(scene, camera); }
  if (P.m) { const [x, y, ww, hh] = P.m, a = ww / hh, turn = (ww < hh) !== ((x1 - x0) < (z1 - z0)), fw = turn ? z1 - z0 : x1 - x0, fh = turn ? x1 - x0 : z1 - z0, half = Math.max(fw / 2 / a, fh / 2) * 1.12 + 30;   // the long side of the field along the long side of the pane
    top.left = -half * a; top.right = half * a; top.top = half; top.bottom = -half; top.position.set(cx, 2000, cz); if (turn) top.up.set(1, 0, 0); else top.up.set(0, 0, -1); top.lookAt(cx, 0, cz); top.updateProjectionMatrix();
    renderer.setViewport(x, y, ww, hh); renderer.setScissor(x, y, ww, hh); const fog = scene.fog; scene.fog = null; mist.visible = false; plane.visible = false; renderer.render(scene, top); scene.fog = fog; plane.visible = true; }
  $('tag3d').style.display = P.p ? 'block' : 'none'; const tm = $('tagmap'); tm.style.display = P.m ? 'block' : 'none'; if (P.m) { tm.style.left = (P.m[0] + 10) + 'px'; tm.style.top = (h - P.m[1] - P.m[3] + 10) + 'px'; } $('camseg').style.display = P.p ? 'block' : 'none'; if (P.p) $('camseg').style.right = (w - P.p[0] - P.p[2] + 10) + 'px';
  drawStrip();
  if (t - lastDom > 100) { lastDom = t; $('clock').innerHTML = `${clock(now)} <small>/ ${clock(D.total_s)}</small>`;
    $('l-state').innerHTML = flowing ? '<span class="on">SPRAY ON</span>' : '<span class="off">spray off</span>'; $('l-speed').innerHTML = `${s.v.toFixed(s.v < 20 ? 1 : 0)} <small>m/s</small>`; $('l-run').innerHTML = s.run ? `${s.run} <small>of ${R.runs}</small>` : '<span class="off">turning</span>';
    const low = s.on && s.rep !== null && s.asked > 0 && s.rep < 0.8 * s.asked; $('l-flow').innerHTML = s.rep === null ? '<span class="off">not in the log</span>' : Number.isNaN(s.rep) ? (s.on ? '<span class="warn">no reading</span>' : '<span class="off">–</span>') : `<span class="${low ? 'warn' : ''}">${s.rep.toFixed(s.asked < 50 ? 1 : 0)}</span> <small>of ${s.asked.toFixed(s.asked < 50 ? 1 : 0)} L/min asked</small>`;
    D.events.forEach((e, i) => { toasts[i].style.display = now >= e.t && now < e.t + 14 * Math.max(1, speed / 5) ? 'block' : 'none'; }); }
  requestAnimationFrame(frame);
}
{ const s = at(0), h = Math.atan2(-s.dz, s.dx); heading = h; const C = PL ? 0.22 : K; camera.position.set(s.x - 150 * C * Math.cos(h), HEIGHT + 55 * C, s.z + 150 * C * Math.sin(h)); controls.target.set(s.x, HEIGHT, s.z); }
size(); setMode(view.clientWidth < 620 ? '3d' : 'split'); setLayer(FLOW_ONLY ? 'flow' : 'dose'); press('cam', 'chase'); press('speed', '5'); paintPlay(); $('veil').remove(); app.classList.add('ready'); requestAnimationFrame(frame);
