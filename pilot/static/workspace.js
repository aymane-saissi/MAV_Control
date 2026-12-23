// Aeris workspace: a spray job reviewed in the browser. The track and flow are the visitor's file;
// the colours on the ground are a simulation; the surroundings are invented and the aircraft is a
// schematic drawn at twice its size.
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
const D = R.replay, T = D.track, N = T.p.length, W = D.nu * D.cell, H = D.nw * D.cell, FLOW_ONLY = !!R.flow_only, K = FLOW_ONLY ? Math.min(1, Math.max(0.2, D.usual_spacing_m / 20)) : 1, SCALE = 2 * K;   // a flow-only review may be of a small, slow job: the view is scaled by its lane spacing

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
  document.querySelector('.view .note').textContent = 'Ground colours are from the recorder · surroundings invented · aircraft is a schematic'; document.querySelector('.sim').textContent = 'RECORDER ONLY'; document.querySelector('.sim').title = 'No spray model was used for this job'; document.querySelectorAll('[data-layer]').forEach((b) => { b.closest('.seg').style.display = 'none'; }); document.querySelectorAll('.seglab').forEach((e) => { if (e.textContent === 'Ground') e.style.display = 'none'; });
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
const camera = new THREE.PerspectiveCamera(48, 2, 1, 20000), top = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 5000);
scene.add(new THREE.HemisphereLight(0xffffff, 0x4f5d44, 1.1)); const sun = new THREE.DirectionalLight(0xfff1dc, 1.7); sun.position.set(-600, 900, 400); scene.add(sun);
function patchwork() {
  const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'); let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const shades = ['#6f8552', '#7a8f58', '#66794c', '#8f9360', '#84955c', '#5f7447', '#9a9566'];
  for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { g.fillStyle = shades[Math.floor(rnd() * shades.length)]; g.fillRect(i * 64, j * 64, 64, 64); }
  g.strokeStyle = 'rgba(45,58,36,0.6)'; g.lineWidth = 2; for (let i = 0; i <= 8; i++) { g.beginPath(); g.moveTo(i * 64, 0); g.lineTo(i * 64, 512); g.moveTo(0, i * 64); g.lineTo(512, i * 64); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(5, 5); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const ground = new THREE.Mesh(new THREE.PlaneGeometry(16000, 16000), new THREE.MeshLambertMaterial({ map: patchwork() })); ground.rotation.x = -Math.PI / 2; ground.position.set(W / 2, -0.5, -H / 2); scene.add(ground);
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
function aircraft(span) {
  const g = new THREE.Group(), yellow = new THREE.MeshStandardMaterial({ color: 0xf2c21a, roughness: 0.55 }), dark = new THREE.MeshStandardMaterial({ color: 0x23272e, roughness: 0.7 }), red = new THREE.MeshStandardMaterial({ color: 0xc23b22 });
  const add = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; };
  add(new THREE.CylinderGeometry(0.75, 0.45, 8.5, 14), yellow, 0, 0.3, 0).rotation.z = -Math.PI / 2; add(new THREE.ConeGeometry(0.75, 1.6, 14), dark, 5.0, 0.3, 0).rotation.z = -Math.PI / 2;
  add(new THREE.BoxGeometry(2.0, 0.22, span), yellow, 1.0, -0.25, 0); add(new THREE.BoxGeometry(0.5, 0.24, 1.2), red, 1.0, -0.25, span / 2 - 0.6); add(new THREE.BoxGeometry(0.5, 0.24, 1.2), red, 1.0, -0.25, -span / 2 + 0.6);
  add(new THREE.BoxGeometry(1.2, 0.15, 4.6), yellow, -3.9, 0.5, 0); add(new THREE.BoxGeometry(1.5, 1.9, 0.15), yellow, -3.9, 1.3, 0); add(new THREE.SphereGeometry(0.7, 12, 8), dark, 1.3, 0.95, 0).scale.set(1.5, 0.8, 0.8);
  add(new THREE.BoxGeometry(0.12, 0.12, span * 0.75), dark, 0.2, -0.75, 0); g.scale.setScalar(SCALE); return g;
}
const plane = aircraft(D.span); scene.add(plane);
const shadowMat = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.3, depthWrite: false }), shadow = new THREE.Group();
for (const [len, wid, x] of [[2.0, D.span, 1.0], [9.5, 1.3, 0.3], [1.2, 4.6, -3.9]]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(len * SCALE, wid * SCALE), shadowMat); m.rotation.x = -Math.PI / 2; m.position.x = x * SCALE; shadow.add(m); } scene.add(shadow);
const MIST = 500, mistPos = new Float32Array(MIST * 3), mistGeo = new THREE.BufferGeometry(); mistGeo.setAttribute('position', new THREE.BufferAttribute(mistPos, 3));
const mist = new THREE.Points(mistGeo, new THREE.PointsMaterial({ color: 0xffffff, size: 1.6, transparent: true, opacity: 0.4, depthWrite: false })); mist.frustumCulled = false; scene.add(mist);
// in the map pane the aircraft is a marker big enough to see
const blip = new THREE.Mesh(new THREE.ConeGeometry(14 * K, 40 * K, 3), new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false })); blip.renderOrder = 6; blip.layers.set(1); scene.add(blip); top.layers.enable(1);

function at(p) {
  let lo = 0, hi = N - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (T.p[m] <= p) lo = m; else hi = m; }
  const f = T.p[hi] > T.p[lo] ? (p - T.p[lo]) / (T.p[hi] - T.p[lo]) : 0, L = (a) => a[lo] + f * (a[hi] - a[lo]);
  return { x: L(T.u), z: -L(T.w), dx: T.u[hi] - T.u[lo], dz: -(T.w[hi] - T.w[lo]), on: T.on[lo] === 1 && T.on[hi] === 1, v: L(T.v), asked: T.asked ? L(T.asked) : null, rep: T.reported ? (T.reported[lo] === null || T.reported[hi] === null ? NaN : L(T.reported)) : null, run: T.run[lo] || T.run[hi] };
}
const HEIGHT = 4 * SCALE + 3 * K; let heading = 0, bank = 0, now = 0, playing = true, speed = 5, cam = 'chase', mode = 'split', last = performance.now(), flight = null;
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
let lastDom = 0;
function frame(t) {
  const dt = Math.min(0.1, (t - last) / 1000); last = t;
  if (playing) { now += dt * speed; if (now >= D.total_s) { now = D.total_s; playing = false; paintPlay(); } }
  const s = at(now);
  if (Math.hypot(s.dx, s.dz) > 0.5) { const h = Math.atan2(-s.dz, s.dx); let d = h - heading; d = Math.atan2(Math.sin(d), Math.cos(d)); heading += d * Math.min(1, dt * 6 * Math.max(1, speed / 5)); bank += (THREE.MathUtils.clamp(d * 4, -0.9, 0.9) - bank) * Math.min(1, dt * 4); }
  const cs = Math.cos(heading), sn = Math.sin(heading); plane.position.set(s.x, HEIGHT, s.z); plane.rotation.set(0, 0, 0); plane.rotateY(heading); plane.rotateX(bank); shadow.position.set(s.x, 0.45, s.z); shadow.rotation.y = heading;
  blip.position.set(s.x, 60, s.z); blip.rotation.set(0, 0, 0); blip.rotateY(heading); blip.rotateZ(-Math.PI / 2);
  const flowing = s.on && (s.rep === null || Number.isNaN(s.rep) || s.rep > 0.05 * (s.asked || 400));
  if (flowing) for (let k = 0; k < MIST; k++) { const b = Math.random() * 80 * K, side = (Math.random() - 0.5) * (D.span * 0.75 * SCALE * 0.5 + 0.12 * b) * 2; mistPos[3 * k] = s.x - b * cs - side * sn; mistPos[3 * k + 1] = Math.max(0.3, HEIGHT - 2 - b * 0.09 - Math.random()); mistPos[3 * k + 2] = s.z + b * sn - side * cs; }
  mist.visible = flowing; mist.material.opacity = s.rep === null || Number.isNaN(s.rep) || !s.asked ? 0.4 : THREE.MathUtils.clamp(0.45 * s.rep / s.asked, 0.08, 0.5); mistGeo.attributes.position.needsUpdate = true;
  fieldMat.uniforms.now.value = now / D.total_s + 1e-4; marks.children.forEach((m) => { if (m.userData.t !== undefined) m.visible = now >= m.userData.t; });
  if (flight) { flight.t = Math.min(1, flight.t + dt / 0.9); const k = flight.t * flight.t * (3 - 2 * flight.t); camera.position.lerpVectors(flight.fromP, flight.toP, k); controls.target.lerpVectors(flight.fromT, flight.toT, k); camera.lookAt(controls.target); if (flight.t >= 1) flight = null; }
  else if (cam === 'chase') { camAim.set(s.x + 45 * K * cs, HEIGHT - 6 * K, s.z - 45 * K * sn); camPos.set(s.x - 175 * K * cs, HEIGHT + 62 * K, s.z + 175 * K * sn); camera.position.lerp(camPos, Math.min(1, dt * 2.5)); controls.target.lerp(camAim, Math.min(1, dt * 5)); camera.lookAt(controls.target); } else controls.update();
  const P = panes(), w = view.clientWidth, h = view.clientHeight;
  if (P.p) { const [x, y, ww, hh] = P.p; renderer.setViewport(x, y, ww, hh); renderer.setScissor(x, y, ww, hh); camera.aspect = ww / hh; camera.updateProjectionMatrix(); mist.visible = flowing; renderer.render(scene, camera); }
  if (P.m) { const [x, y, ww, hh] = P.m, a = ww / hh, turn = (ww < hh) !== ((x1 - x0) < (z1 - z0)), fw = turn ? z1 - z0 : x1 - x0, fh = turn ? x1 - x0 : z1 - z0, half = Math.max(fw / 2 / a, fh / 2) * 1.12 + 30;   // the long side of the field along the long side of the pane
    top.left = -half * a; top.right = half * a; top.top = half; top.bottom = -half; top.position.set(cx, 2000, cz); if (turn) top.up.set(1, 0, 0); else top.up.set(0, 0, -1); top.lookAt(cx, 0, cz); top.updateProjectionMatrix();
    renderer.setViewport(x, y, ww, hh); renderer.setScissor(x, y, ww, hh); const fog = scene.fog; scene.fog = null; mist.visible = false; plane.visible = false; shadow.visible = false; renderer.render(scene, top); scene.fog = fog; plane.visible = true; shadow.visible = true; }
  $('tag3d').style.display = P.p ? 'block' : 'none'; const tm = $('tagmap'); tm.style.display = P.m ? 'block' : 'none'; if (P.m) { tm.style.left = (P.m[0] + 10) + 'px'; tm.style.top = (h - P.m[1] - P.m[3] + 10) + 'px'; } $('camseg').style.display = P.p ? 'block' : 'none'; if (P.p) $('camseg').style.right = (w - P.p[0] - P.p[2] + 10) + 'px';
  drawStrip();
  if (t - lastDom > 100) { lastDom = t; $('clock').innerHTML = `${clock(now)} <small>/ ${clock(D.total_s)}</small>`;
    $('l-state').innerHTML = flowing ? '<span class="on">SPRAY ON</span>' : '<span class="off">spray off</span>'; $('l-speed').innerHTML = `${s.v.toFixed(s.v < 20 ? 1 : 0)} <small>m/s</small>`; $('l-run').innerHTML = s.run ? `${s.run} <small>of ${R.runs}</small>` : '<span class="off">turning</span>';
    const low = s.on && s.rep !== null && s.asked > 0 && s.rep < 0.8 * s.asked; $('l-flow').innerHTML = s.rep === null ? '<span class="off">not in the log</span>' : Number.isNaN(s.rep) ? (s.on ? '<span class="warn">no reading</span>' : '<span class="off">–</span>') : `<span class="${low ? 'warn' : ''}">${s.rep.toFixed(s.asked < 50 ? 1 : 0)}</span> <small>of ${s.asked.toFixed(s.asked < 50 ? 1 : 0)} L/min asked</small>`;
    D.events.forEach((e, i) => { toasts[i].style.display = now >= e.t && now < e.t + 14 * Math.max(1, speed / 5) ? 'block' : 'none'; }); }
  requestAnimationFrame(frame);
}
{ const s = at(0), h = Math.atan2(-s.dz, s.dx); heading = h; camera.position.set(s.x - 150 * K * Math.cos(h), HEIGHT + 55 * K, s.z + 150 * K * Math.sin(h)); controls.target.set(s.x, HEIGHT, s.z); }
size(); setMode(view.clientWidth < 620 ? '3d' : 'split'); setLayer(FLOW_ONLY ? 'flow' : 'dose'); press('cam', 'chase'); press('speed', '5'); paintPlay(); $('veil').remove(); app.classList.add('ready'); requestAnimationFrame(frame);
