"""Record the chapter 45 video: the 3D replay of the sample job on the site
running on this machine, in a real browser, frame by frame, in the detailed
farm world. The track, the dose map and the drops are the review's own; the
fields, hedges, trees, farms, stream, road and hills are made up in code.

Needs node with playwright. Reads water_release/chap45_results.json.
About 20 minutes on a machine without a graphics card. With CHAP45_FRAMES set to a
folder of frames recorded before, only the cards and captions are made again.

usage: python launch_files/chap45/record_chap45_video.py out.mp4
"""
import json, os, subprocess, sys, tempfile, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; PILOT = ROOT.parent / 'pilot'; sys.path.insert(0, os.fspath(PILOT))
from PIL import Image, ImageDraw, ImageFont
import app as web, check_pilot as CP, check_43 as C43
from werkzeug.serving import make_server

out = sys.argv[1]; RES = json.load(open(ROOT / 'water_release' / 'chap45_results.json')); W, H, FPS = 1600, 900, 25
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
BG, INK, SOFT, AMBER, GREEN, RED = (13, 16, 20), (230, 234, 240), (154, 164, 178), (255, 178, 36), (95, 211, 141), (255, 107, 87)

FRAMES = r"""
const { chromium } = require('playwright'); const base = process.argv[2], scenes = JSON.parse(process.argv[3]), out = process.argv[4];
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  await p.goto(base + '/job/sample?full'); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.click('[data-mode="3d"]'); await p.waitForTimeout(1500); let n = 0;
  for (const s of scenes) {
    await p.evaluate((k) => (k === 'follow' ? window.aerisView.follow() : window.aerisView.free()), s.view);
    for (let i = 0; i < s.frames; i++) { const t = s.t0 + (s.t1 - s.t0) * i / (s.frames - 1);
      s.k = i / (s.frames - 1); await p.evaluate(([t, s, warm]) => new Promise((ok) => { const V = window.aerisView, a = V.at(t), L = Math.hypot(a.dx, a.dz) || 1, fx = a.dx / L, fz = a.dz / L; V.seek(t);
        if (s.view === 'side') { V.camera.position.set(a.x - s.back * fx, s.up, a.z - s.back * fz + s.aside); V.controls.target.set(a.x - s.aim * fx, 2, a.z - s.aim * fz); }
        if (s.view === 'high') { V.camera.position.set(...s.from); V.controls.target.set(...s.to); }
        if (s.view === 'round') { const ang = 0.6 + 2.2 * s.k; V.camera.position.set(s.centre[0] + s.radius * Math.cos(ang), s.up, s.centre[1] + s.radius * Math.sin(ang)); V.controls.target.set(s.centre[0], 5, s.centre[1]); }
        let k = warm; const f = () => (--k <= 0 ? ok() : requestAnimationFrame(f)); requestAnimationFrame(f); }), [t, s, i === 0 ? 40 : 2]);
      await p.screenshot({ path: `${out}/f${String(n++).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 92 }); } }
  await b.close(); })();
"""

c = web.app.test_client(); d = CP.wait(c, '/job/sample'); T = d['replay']['track']; Wd, Hd = d['replay']['nu'] * d['replay']['cell'], d['replay']['nw'] * d['replay']['cell']
r3 = C43.windows(T, 3, seconds=8.0); r8 = C43.windows(T, 8, seconds=6.0); fa, fb = C43.windows(T, 15, low=0.5)
yard = [Wd + 70 + 130, 55 + 95]                                       # where the nearer farm stands (see workspace.js)
SCENES = [dict(view='round', t0=r3[0], t1=r3[0] + 0.01, frames=150, centre=[yard[0] + 10, yard[1]], radius=150, up=38, text='Made up in code, and said to be: farms, hedges, trees, tracks, crops row by row'),
          dict(view='follow', t0=r3[0], t1=r3[1], frames=200, text='The track, the dose map and the drops are the review’s own. The scenery is not the real place'),
          dict(view='side', t0=r8[0], t1=r8[1], frames=150, back=34, up=7, aside=30, aim=6, text='Every white point is still a drop from the spray model’s run (chapter 43)'),
          dict(view='high', t0=0.0, t1=d['replay']['total_s'], frames=225, **{'from': [-260, 300, 240], 'to': [Wd * 0.55, 0, -Hd * 0.5]}, text='The whole job, speeded up. Nothing is fetched: a field is never looked up anywhere')]
tmp = os.environ.get('CHAP45_FRAMES')                     # a folder of frames recorded before: only the cards and captions are made again
if not tmp:
  srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start(); tmp = tempfile.mkdtemp(); print('frames in', tmp)
  with open(os.path.join(tmp, 'frames.js'), 'w') as f: f.write(FRAMES)
  subprocess.run(['node', os.path.join(tmp, 'frames.js'), f'http://127.0.0.1:{srv.server_port}', json.dumps(SCENES), tmp], check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())); srv.shutdown()

ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '21', '-preset', 'slow', out], stdin=subprocess.PIPE)


def card(lines, secs):
    im = Image.new('RGB', (W, H), BG); g = ImageDraw.Draw(im); y = 150
    g.polygon([(110, 120), (134, 62), (158, 120), (146, 120), (134, 92), (122, 120)], fill=AMBER); g.text((176, 76), 'A E R I S', font=F(30, True), fill=INK)
    for text, size, colour, bold in lines: y += int(size * 0.5); g.text((110, y), text, font=F(size, bold), fill=colour); y += int(size * 1.25)
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


card([('Chapter 45', 26, AMBER, True), ('The farm world of the replay, in detail', 50, INK, True), ('', 10, INK, False),
      ('Crop rows worked out for every pixel, hedges, trees of several kinds, woods, a stream, a road,', 25, SOFT, False), ('two farms and hills. All of it invented, and the caption says so.', 25, SOFT, False), ('', 10, INK, False),
      ('The cities of chapter 44 are real outlines. A customer’s field is never looked up, so this is not.', 25, SOFT, False)], 4.5)
n = 0
for s in SCENES:
    for i in range(s['frames']):
        im = Image.open(os.path.join(tmp, f'f{n:05d}.jpg')).convert('RGB'); n += 1; g = ImageDraw.Draw(im, 'RGBA'); tw = g.textlength(s['text'], font=F(19, True)); x0 = 292 + (1004 - tw) / 2
        g.rounded_rectangle((x0 - 16, 104, x0 + tw + 16, 146), 8, fill=(13, 16, 20, 225), outline=(255, 178, 36, 255)); g.text((x0, 113), s['text'], font=F(19, True), fill=INK); ff.stdin.write(im.tobytes())
P = RES['pass']; V = RES; sh = V['D2']['share_of_the_3d_view_that_changes_when_the_map_is_switched_off']; fp = V['D4']['frames_a_second']
rows = [('D1', 'nothing fetched', f"{V['D1']['requests']} requests, all to the site itself"), ('D2', 'the map is seen', ' / '.join(f"{100 * v:.0f} %" for v in sh.values()) + ' of the view is the map, from behind / the side / high up'),
        ('D3', 'the spray is still the model’s', 'chapter 43’s seven marks again'), ('D4', 'not slower than it can bear', f"{fp['shadows_on']:.0f} frames a second without a graphics card (13 before); {fp['as_a_slow_machine_gets_it']:.0f} lightened"),
        ('D5', 'says what it is', V['D5']['site_tests'].split(' in ')[0] + '; the caption says the surroundings are invented')]
card([('Five marks, fixed before the code', 26, AMBER, True)] + [(f"{'met      ' if P[[k for k in P if k.startswith(a)][0]] else 'NOT MET  '}{a}  {b}:  {c_}", 23, GREEN if P[[k for k in P if k.startswith(a)][0]] else RED, False) for a, b, c_ in rows]
     + [('', 8, INK, False), ('The ground under the job is flat, as the spray model assumes. Whether it looks good is judged by eye.', 21, SOFT, False)], 8)
ff.stdin.close(); ff.wait(); print('wrote', out)
