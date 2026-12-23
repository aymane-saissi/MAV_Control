"""Record the chapter 42 video: what a recorder can show. The same fault read at
two phases and by two kinds of recorder, as charts of the true flow against the
readings kept, and as the site shows it, in a real browser on the site running
on this machine; then the benchmark's curves and the marks.

Every job shown is made up. Needs node with playwright.
Reads water_release/chap42_results.json and chap42_recorder.png.

usage: python launch_files/chap42/record_chap42_video.py out.mp4
"""
import io, json, os, subprocess, sys, tempfile, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; PILOT = ROOT.parent / 'pilot'; sys.path.insert(0, os.fspath(PILOT))
import runpy
from PIL import Image, ImageDraw, ImageFont
import app as web, check_pilot as CP, check_flow_only as CF
from werkzeug.serving import make_server

out = sys.argv[1]; RES = json.load(open(ROOT / 'water_release' / 'chap42_results.json')); DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap42' / 'mavsim_chap42.py'), run_name='video')
W, H, FPS = 1600, 900, 25
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
SOFT = (212, 230, 214); YEL = (255, 210, 100); RED = (255, 107, 107); GREEN = (110, 231, 160)
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.fspath(ROOT)); from water_release import recorder_bench as RB
SHOTS = r"""
const { chromium } = require('playwright'); const base = process.argv[2], jobs = JSON.parse(process.argv[3]), out = process.argv[4];
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  for (const [name, w] of Object.entries(jobs)) { await p.goto(base + w); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.waitForTimeout(5000); if (await p.locator('.item').count()) { await p.locator('.item').first().click(); await p.waitForTimeout(4000); } await p.screenshot({ path: `${out}/${name}.png` }); }
  await b.close(); })();
"""
c = web.app.test_client(); CP.wait(c, '/job/sample'); jobs = {}; made = {}
for name, kw in (('1', dict(phase_deg=0.0)), ('2', dict(phase_deg=90.0))):
    made[name] = DEMO['made'](**kw); jobs[name] = c.post('/run', data=dict(span='15.9', lane_spacing='20', log=(io.BytesIO(DEMO['as_csv'](made[name][2]).encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']; assert CP.wait(c, jobs[name])['state'] == 'done'
srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start(); tmp = tempfile.mkdtemp()
with open(os.path.join(tmp, 'shots.js'), 'w') as f: f.write(SHOTS)
subprocess.run(['node', os.path.join(tmp, 'shots.js'), f'http://127.0.0.1:{srv.server_port}', json.dumps(jobs), tmp], check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())); srv.shutdown()
DARK = {'figure.facecolor': '#0b1220', 'axes.facecolor': '#0d1014', 'savefig.facecolor': '#0b1220', 'text.color': '#e6eaf0', 'axes.labelcolor': '#9aa4b2', 'axes.edgecolor': '#323b48', 'xtick.color': '#9aa4b2', 'ytick.color': '#9aa4b2', 'font.size': 13, 'grid.color': '#262d38'}


def chart(path, cases, title):
    """the true flow of one run against the readings a recorder keeps"""
    with plt.rc_context(DARK):
        fig, ax = plt.subplots(len(cases), 1, figsize=(16, 9), sharex=True)
        for a, (label, kw) in zip(np.atleast_1d(ax), cases):
            job, clean, T, seen, listed = DEMO['made'](**kw); k = DEMO['RUN'] - 1; r = job['runs'][k]; tt = np.linspace(r['ta'] - 1, r['ta'] + 13, 3000); g = np.random.default_rng(42)
            m = (clean['k'] == k) & (clean['on'] == 1); first = clean['t'][m][0]; fam = kw.get('fault', DEMO['FAULT']); size = kw.get('size', DEMO['SIZE']); per = 2.0 if fam == 'swing_pct_period_2s' else float(size)
            ph = kw.get('phase_deg', DEMO['PHASE_DEG']); f = RB.plant(job, k, fam, size, g, None if ph is None else np.radians(ph) - 2 * np.pi * (first - r['ta']) / per)
            a.plot(tt - r['ta'], RB.flow(job, k, tt, f), color='#6b7684', lw=1.6, label='the true flow'); mm = (T['k'] == k) & (T['t'] <= r['ta'] + 13); a.plot(T['t'][mm] - r['ta'], T['applied'][mm], 'o-', color='#ffb224', ms=8, lw=1.4, label='the readings kept')
            a.set_title(f"{label}     in the record: {'yes' if seen else 'NO'}     listed: {'yes' if listed else 'NO'}", loc='left', fontsize=15, color='#5fd38d' if listed else '#ff6b57'); a.grid(alpha=.5); a.set_ylabel('L/min')
        np.atleast_1d(ax)[0].legend(loc='lower right', fontsize=11); np.atleast_1d(ax)[-1].set_xlabel('seconds after the spray switch'); fig.suptitle(title, fontsize=19, fontweight='bold'); fig.tight_layout(); fig.savefig(path, dpi=100); plt.close(fig)


def still(path, secs):
    im = Image.open(path).convert('RGB').resize((W, H))
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '23', '-preset', 'slow', '-movflags', '+faststart', out], stdin=subprocess.PIPE)


def card(lines, secs):
    im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im)
    for txt, size, col, y in lines: d.text((W / 2, y), txt, fill=col, font=F(size, size >= 30), anchor='mm')
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


def shot(n, title, sub, secs):
    im = Image.open(os.path.join(tmp, f'{n}.png')).convert('RGBA').resize((W, H)); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle((330, H - 118, W - 330, H - 26), radius=12, fill=(8, 14, 24, 235), outline=(255, 178, 36, 255), width=2); d.text((W / 2, H - 88), 'CHAPTER 42 · ' + title, fill='white', font=F(21, True), anchor='mm'); d.text((W / 2, H - 54), sub, fill=SOFT, font=F(15), anchor='mm')
    fr = Image.alpha_composite(im, ov).convert('RGB').tobytes()
    for _ in range(int(secs * FPS)): ff.stdin.write(fr)


PS, CK, G = RES['pass'], RES['checks'], RES['base_grid']; GF = lambda name, key: G[name]['faults'][key]; pc = lambda x: f'{100 * x:.0f} %'
card([('What can a recorder show?', 42, 'white', 230), ('A fault can be missed for two different reasons:', 22, SOFT, 305), ('it is not in the readings at all, or it is there and the check does not list it.', 22, SOFT, 337),
      ('Here faults are planted in continuous time, at random moments, and read by a model of a recorder.', 22, YEL, 405), ('Every job is made up. How real recorders take their readings is not known to me.', 16, (150, 165, 190), 465)], 7.5)
chart(os.path.join(tmp, 'c1.png'), [('Read once a second, each reading on a zero crossing', dict(phase_deg=0.0)), ('The same swing, read a quarter-cycle later', dict(phase_deg=90.0))], 'A 40 % swing of the flow, every 2 seconds, read once a second')
still(os.path.join(tmp, 'c1.png'), 9.0)
shot(1, 'ON THE ZERO CROSSINGS: NOTHING TO SEE', 'the timeline under the replay is flat on run 8. This is how chapter 38 planted every swing', 6.0)
shot(2, 'A QUARTER-CYCLE LATER: LISTED AS UNSTEADY', 'the same fault, the same recorder. At a random phase it is found 84 times in 100', 6.0)
chart(os.path.join(tmp, 'c2.png'), [('A recorder that samples: the flow at that instant', dict(fault='stop_for_s', size=0.5, phase_deg=None, run=8)), ('A recorder that averages since its last reading', dict(fault='stop_for_s', size=0.5, phase_deg=None, run=8, reading='averaged'))], 'A stop of half a second, read once a second')
still(os.path.join(tmp, 'c2.png'), 9.0)
card([('A short stop, and the kind of reading', 36, 'white', 250), ('A recorder that samples loses a stop shorter than its interval with chance 1 − (length / interval).', 22, SOFT, 325),
      (f"Half a second at one reading a second: in the record {pc(RES['added_afterwards_no_mark']['short_stop_sampled_with_more_trials']['0.5 s every 1 s']['in_the_record'])} of the time (3,000 trials).", 22, SOFT, 360),
      ('A recorder that averages never loses it: every stop of a quarter second or more is in its readings.', 22, YEL, 420), ('What a recorder does between two readings matters more than how often it reads.', 20, SOFT, 480)], 8.0)
im = Image.new('RGB', (W, H), (255, 255, 255)); fig = Image.open(ROOT / 'water_release' / 'chap42_recorder.png').convert('RGB'); fig.thumbnail((W - 20, H - 70)); im.paste(fig, ((W - fig.width) // 2, 64)); d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 58), fill=(11, 18, 32)); d.text((W / 2, 29), 'Listed, against size. Colours: the interval. Solid: sampled; dashed: averaged; dotted: in the record at all.', fill='white', font=F(19, True), anchor='mm')
for _ in range(int(9 * FPS)): ff.stdin.write(im.tobytes())
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 30), f'Seven marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True)); ok_ = lambda b: ('met', GREEN) if b else ('not met', RED); w7 = CK['W7']
rows = [('A 40 % swing read once a second, at random phase: found 60 to 90 %', PS['W1_the_swing_at_one_reading_a_second'], f"{pc(CK['W1_found'])} ({pc(CK['W1_interval'][0])} to {pc(CK['W1_interval'][1])}); it is in the record {pc(CK['W1_in_the_record'])} of the time"),
        ('A short stop, sampled: in the record with chance length / interval', PS['W2_a_short_stop_sampled'], f"one cell of 16 off by {100 * CK['W2_largest_gap']:.0f} points (8 allowed) on 96 trials. With 3,000 trials: within 1 point"),
        ('A short stop, averaged: always in the record', PS['W3_a_short_stop_averaged'], 'every stop of 0.25 s or more, at every interval'),
        ('The check never lists more than is in the record', PS['W4_never_more_than_is_there'], 'no cell above its false-alarm rate'),
        ('Little lost at 0.4 s and faster', PS['W5_little_lost_at_fast_recorders'], f"shutting early by 1 s is found {pc(GF('0.4|sampled', 'shuts_early_s=1')['found'])} of the time at 0.4 s though always in the record; every other family 95 % or more"),
        ('False alarms 5 % or less', PS['W6_false_alarms'], f"at most {pc(max(CK['W6'].values()))}, at one reading a second, sampled"),
        ('Jitter and lost rows do little harm', PS['W7_jitter_and_lost_rows'], f"fine at 0.4 s. At 1 s with jitter of 30 %: a 1 s stop found {100 * w7['1 s, jitter 0.3']['largest_fall_in_found']:.0f} points less often")]
for k, (a_, b_, det) in enumerate(rows):
    y = 90 + 80 * k; v, col = ok_(b_); d.text((110, y), a_, fill='white', font=F(21, True)); d.text((110, y + 32), det, fill=SOFT, font=F(15)); d.text((W - 110, y + 8), v, fill=col, font=F(22, True), anchor='ra')
d.text((110, 668), 'At one reading a second most misses are in the record: the check is holding back, the recorder is not hiding them.', fill=YEL, font=F(18, True))
d.text((110, 702), f"A 10 % loss is in the record every time and listed {pc(GF('1|sampled', 'steady_loss_pct=10')['found'])} of the time. That gap is room for a better detector, and the place to try one.", fill=SOFT, font=F(18))
d.text((110, 736), 'Nothing was changed in the check. The recorder here is a model; real ones may filter, round or repeat.', fill=SOFT, font=F(18))
for _ in range(16 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
