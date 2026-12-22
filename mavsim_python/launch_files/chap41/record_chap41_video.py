"""Record the chapter 41 video: a review without the spray model, in a real
browser on the site running on this machine: the sample job at its own speed
(the full review), the same job at 30 m/s and a made-up job at the scale of a
drone (recorder only), and the written report.

Everything shown is made up. Needs node with playwright.
Reads water_release/chap41_results.json.

usage: python launch_files/chap41/record_chap41_video.py out.mp4
"""
import io, json, os, subprocess, sys, tempfile, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; PILOT = ROOT.parent / 'pilot'; sys.path.insert(0, os.fspath(PILOT))
import runpy
from PIL import Image, ImageDraw, ImageFont
import app as web, check_pilot as CP, check_flow_only as CF
from werkzeug.serving import make_server

out = sys.argv[1]; RES = json.load(open(ROOT / 'water_release' / 'chap41_results.json')); DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap41' / 'mavsim_chap41.py'), run_name='video')
W, H, FPS = 1600, 900, 25
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
SOFT = (212, 230, 214); YEL = (255, 210, 100); RED = (255, 107, 107); GREEN = (110, 231, 160)
SHOTS = r"""
const { chromium } = require('playwright'); const base = process.argv[2], jobs = JSON.parse(process.argv[3]), out = process.argv[4];
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  const open = async (w) => { await p.goto(base + w); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.waitForTimeout(6000); };
  await open('/job/sample'); await p.locator('.item').nth(0).click(); await p.waitForTimeout(4500); await p.screenshot({ path: out + '/1.png' });
  await open(jobs.slowed); await p.waitForTimeout(3000); await p.screenshot({ path: out + '/2.png' }); await p.locator('.item').nth(0).click(); await p.waitForTimeout(4500); await p.screenshot({ path: out + '/3.png' });
  await open(jobs.small); await p.waitForTimeout(4000); await p.screenshot({ path: out + '/4.png' }); await p.locator('.item').nth(0).click(); await p.waitForTimeout(4500); await p.screenshot({ path: out + '/5.png' });
  await p.locator('.item').nth(1).click(); await p.waitForTimeout(4000); await p.screenshot({ path: out + '/6.png' });
  await p.goto(base + jobs.small + '/report'); await p.waitForTimeout(1200); await p.screenshot({ path: out + '/7.png' }); await b.close(); })();
"""
c = web.app.test_client(); CP.wait(c, '/job/sample'); jobs = {}
for name, text in (('slowed', CF.slowed()), ('small', CF.small_slow_job())):
    jobs[name] = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(text.encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']; assert CP.wait(c, jobs[name])['state'] == 'done'
srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start(); tmp = tempfile.mkdtemp()
with open(os.path.join(tmp, 'shots.js'), 'w') as f: f.write(SHOTS)
subprocess.run(['node', os.path.join(tmp, 'shots.js'), f'http://127.0.0.1:{srv.server_port}', json.dumps(jobs), tmp], check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())); srv.shutdown()
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '23', '-preset', 'slow', '-movflags', '+faststart', out], stdin=subprocess.PIPE)


def card(lines, secs):
    im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im)
    for txt, size, col, y in lines: d.text((W / 2, y), txt, fill=col, font=F(size, size >= 30), anchor='mm')
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


def shot(n, title, sub, secs):
    im = Image.open(os.path.join(tmp, f'{n}.png')).convert('RGBA').resize((W, H)); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle((330, H - 118, W - 330, H - 26), radius=12, fill=(8, 14, 24, 235), outline=(255, 178, 36, 255), width=2); d.text((W / 2, H - 88), 'CHAPTER 41 · ' + title, fill='white', font=F(21, True), anchor='mm'); d.text((W / 2, H - 54), sub, fill=SOFT, font=F(15), anchor='mm')
    fr = Image.alpha_composite(im, ov).convert('RGB').tobytes()
    for _ in range(int(secs * FPS)): ff.stdin.write(fr)


PS = RES['pass']; F2, F4, F6 = RES['F2'], RES['F4'], RES['F6']
card([('A review without the spray model', 40, 'white', 230), ('The site refused any job flown outside 45 to 75 m/s: slower aeroplanes, helicopters, drones.', 22, SOFT, 305), ('Yet two of its three kinds of finding, flow faults and lane gaps, use no spray model at all.', 22, SOFT, 337),
      ('Such a job now gets those two, and no map, no coverage figure and no claim about the ground.', 22, YEL, 405), ('Every job shown is made up. No file from a helicopter or a drone has been tried.', 16, (150, 165, 190), 465)], 7.5)
shot(1, 'THE SAMPLE JOB AT ITS OWN SPEED: THE FULL REVIEW', '62 m/s, inside the model: dose map, coverage ranges, the cost of the fault. Badge: SIMULATION', 5.5)
shot(2, 'THE SAME JOB AT 30 M/S: RECORDER ONLY', 'outside the model. No coverage panel; the right-hand side says why', 6.0)
shot(3, 'THE SAME FAULT, FOUND THE SAME WAY', 'run 15, from the recorder. The ground is coloured by flow reported over flow asked for', 5.5)
shot(4, 'A JOB AT THE SCALE OF A DRONE', '14 lanes 5 m apart at 5 m/s, 2.4 L/min. The view, the grid and the lane finder scale with the lane spacing', 6.0)
shot(5, 'THREE SECONDS AT HALF FLOW ON RUN 9', 'listed, and nothing else: the flow check does not depend on speed or size', 5.5)
shot(6, 'THE LANE LEFT OUT', '10 m between runs 6 and 7 where 5 m is usual', 5.0)
shot(7, 'THE WRITTEN REPORT SAYS THE SAME', 'no spray model was used; no dose, no coverage', 5.5)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 40), f'Six marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True)); ok_ = lambda b: ('met', GREEN) if b else ('not met', RED)
rows = [('A job at 30 m/s is reviewed, not refused', PS['F1_reviewed_not_refused'], 'same flow fault (run 15) and same lane gap (runs 9 and 10) as at its own speed'),
        ('A small slow job: 5 m lanes at 5 m/s', PS['F2_a_small_slow_job'], f"the faulty run and the missing lane listed, nothing else; lane spacing read as {F2['lane_spacing_m']:.2f} m"),
        ('No model output in a flow-only review', PS['F3_no_model_output'], 'no dose map, coverage share, ledger or footprint in the result, the workspace or the report; both say why'),
        ('Planted faults found as in chapter 38-R', PS['F4_faults_found_as_in_38R'], f"{F4['cases']} cases on the small job: every family {100 * min(F4['clear_found_by_family'].values()):.0f} %; no good run listed"),
        ('In a browser', PS['F5_in_a_browser'], '3D opens on both jobs, a click goes to the finding, verdicts and the record work; without 3D the report opens'),
        ('Nothing else changed', PS['F6_nothing_else_changed'], 'figures and maps of the sample job identical to before; but one existing test failed: it asserted the refusal this replaces')]
for k, (a_, b_, det) in enumerate(rows):
    y = 112 + 84 * k; v, col = ok_(b_); d.text((110, y), a_, fill='white', font=F(23, True)); d.text((110, y + 36), det, fill=SOFT, font=F(16)); d.text((W - 110, y + 10), v, fill=col, font=F(23, True), anchor='ra')
d.text((110, 650), 'That test was replaced afterwards; the mark stays as it was judged.', fill=SOFT, font=F(18))
d.text((110, 700), 'A flow-only review says what left the boom, by the recorder. It says nothing about what reached the crop.', fill=YEL, font=F(19, True))
for _ in range(15 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
