"""Record the chapter 39 video: three flow detectors on the benchmark of chapter 42:
the site's present check, hand-written rules on new measures, and a learned
detector. One example in the site, charts of what each lists, and the marks.

Every job shown is made up. Needs node with playwright.
Reads water_release/chap39_results.json and chap39_detectors.png.

usage: python launch_files/chap39/record_chap39_video.py out.mp4
"""
import io, json, os, subprocess, sys, tempfile, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; PILOT = ROOT.parent / 'pilot'; sys.path.insert(0, os.fspath(PILOT))
import runpy
from PIL import Image, ImageDraw, ImageFont
import app as web, check_pilot as CP, check_flow_only as CF
from werkzeug.serving import make_server

out = sys.argv[1]; RES = json.load(open(ROOT / 'water_release' / 'chap39_results.json')); DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap39' / 'mavsim_chap39.py'), run_name='video')
W, H, FPS = 1600, 900, 25
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
SOFT = (212, 230, 214); YEL = (255, 210, 100); RED = (255, 107, 107); GREEN = (110, 231, 160)
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
SHOTS = r"""
const { chromium } = require('playwright'); const base = process.argv[2], w = process.argv[3], out = process.argv[4];
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  await p.goto(base + w); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.waitForTimeout(5000); await p.evaluate(() => { const c = document.querySelector('#strip'); if (c) { const r = c.getBoundingClientRect(); c.dispatchEvent(new MouseEvent('click', { clientX: r.left + r.width * 0.37, clientY: r.top + 30, bubbles: true })); } }); await p.waitForTimeout(3500);
  await p.screenshot({ path: out + '/1.png' }); await b.close(); })();
"""
C42 = DEMO['C42']; job, clean, T, seen, _ = C42['made'](DEMO['FAULT'], DEMO['SIZE'], DEMO['RUN'], DEMO['INTERVAL_S'], DEMO['READING'], None, 0.0, 0.0, 0.015, DEMO['JOB']); VER = DEMO['verdicts'](T, job, DEMO['RUN'])
c = web.app.test_client(); CP.wait(c, '/job/sample'); where = c.post('/run', data=dict(span='15.9', lane_spacing='20', log=(io.BytesIO(C42['as_csv'](T).encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']; assert CP.wait(c, where)['state'] == 'done'
srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start(); tmp = tempfile.mkdtemp()
with open(os.path.join(tmp, 'shots.js'), 'w') as f: f.write(SHOTS)
subprocess.run(['node', os.path.join(tmp, 'shots.js'), f'http://127.0.0.1:{srv.server_port}', where, tmp], check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())); srv.shutdown()
DARK = {'figure.facecolor': '#0b1220', 'axes.facecolor': '#0d1014', 'savefig.facecolor': '#0b1220', 'text.color': '#e6eaf0', 'axes.labelcolor': '#9aa4b2', 'axes.edgecolor': '#323b48', 'xtick.color': '#9aa4b2', 'ytick.color': '#9aa4b2', 'font.size': 13, 'grid.color': '#262d38'}
COL = dict(present='#9aa4b2', rules='#56c7e8', learned='#ffb224')


def bars(path, title, rows, names, note):
    """listed, % of trials, by detector, for a few faults on a few recorders"""
    G = RES['grid']
    with plt.rc_context(DARK):
        fig, ax = plt.subplots(1, 1, figsize=(16, 9)); x = np.arange(len(rows))
        for i, d in enumerate(('present', 'rules', 'learned')): ax.bar(x + 0.27 * (i - 1), [100 * np.mean([G[n]['faults'][key]['found'][d] for n in names]) for key, _ in rows], 0.26, color=COL[d], label={'present': 'the present check', 'rules': 'rules on new measures', 'learned': 'the learned detector'}[d])
        ax.plot(x, [100 * np.mean([G[n]['faults'][key]['in_the_record'] for n in names]) for key, _ in rows], 'w_', ms=60, mew=2, label='in the record at all'); ax.set_xticks(x); ax.set_xticklabels([lab for _, lab in rows], fontsize=13); ax.set_ylim(0, 108); ax.set_ylabel('listed, % of trials'); ax.grid(axis='y', alpha=.5); ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.07), fontsize=12, ncol=4, frameon=False)
        fig.suptitle(title, fontsize=20, fontweight='bold'); fig.text(0.5, 0.02, note, ha='center', fontsize=14, color='#ffb224'); fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(path, dpi=100); plt.close(fig)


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
    d.rounded_rectangle((330, H - 118, W - 330, H - 26), radius=12, fill=(8, 14, 24, 235), outline=(255, 178, 36, 255), width=2); d.text((W / 2, H - 88), 'CHAPTER 39 · ' + title, fill='white', font=F(21, True), anchor='mm'); d.text((W / 2, H - 54), sub, fill=SOFT, font=F(15), anchor='mm')
    fr = Image.alpha_composite(im, ov).convert('RGB').tobytes()
    for _ in range(int(secs * FPS)): ff.stdin.write(fr)


PS, CK = RES['pass'], RES['checks']; pc = lambda x: f'{100 * x:.0f} %'; A = CK['D1_found_of_those_in_the_record_at_1s']; FA = CK['D2_false_alarms']
card([('Can a better detector close the gap?', 40, 'white', 220), ('Chapter 42 found faults that are in the readings and not listed, mostly at one reading a second.', 22, SOFT, 295),
      ('Two candidates were built on seven new measures: hand-written rules, and a learned detector that names what moved it.', 22, SOFT, 330), ('Both were judged against the present check on the same benchmark, with marks fixed beforehand.', 22, YEL, 395), ('Neither beat it. Every job shown is made up.', 22, 'white', 450)], 8.0)
say = '   '.join(f"{n}: {'LISTED' if l else 'not listed'}" for n, (l, w) in VER.items())
shot(1, 'A RUN THAT SHUTS OFF A SECOND EARLY, READ ONCE A SECOND', say, 7.0)
bars(os.path.join(tmp, 'b1.png'), 'Where the new measures help: one reading a second', [('steady_loss_pct=5', '5 % loss'), ('steady_loss_pct=10', '10 % loss'), ('ramp_down_to_pct=85', 'ramp to 85 %'), ('swing_pct_period_2s=20', '20 % swing'), ('swing_pct_period_2s=40', '40 % swing')], ['1|sampled', '1|averaged'],
     'A level taken from steady readings, a slope and a spread: the learned detector lists nearly every one of these.')
still(os.path.join(tmp, 'b1.png'), 8.5)
bars(os.path.join(tmp, 'b2.png'), 'Where they fail: faults of timing', [('opens_late_s=1', 'opens 1 s late\nevery 0.4 s'), ('shuts_early_s=1', 'shuts 1 s early\nevery 0.4 s')], ['0.4|sampled'], '')
bars(os.path.join(tmp, 'b2.png'), 'Where they fail: faults of timing, read by an averaging recorder once a second', [('opens_late_s=1', 'opens 1 s late'), ('opens_late_s=2', 'opens 2 s late'), ('shuts_early_s=1', 'shuts 1 s early'), ('shuts_early_s=2', 'shuts 2 s early')], ['1|averaged'],
     'My two timing measures are too scattered at this rate to see a second. The present check, with all its caution, does better.')
still(os.path.join(tmp, 'b2.png'), 8.5)
with plt.rc_context(DARK):
    fig, ax = plt.subplots(1, 1, figsize=(16, 9)); names = list(FA['present']); x = np.arange(len(names))
    for i, d in enumerate(('present', 'rules', 'learned')): ax.bar(x + 0.27 * (i - 1), [100 * FA[d][n] for n in names], 0.26, color=COL[d], label={'present': 'the present check', 'rules': 'rules on new measures', 'learned': 'the learned detector'}[d])
    ax.axhline(5, color='#ff6b57', ls=':'); ax.set_xticks(x); ax.set_xticklabels([n.replace('|', ' s\n') for n in names]); ax.set_ylabel('good runs listed, %'); ax.grid(axis='y', alpha=.5); ax.legend(fontsize=12)
    fig.suptitle('False alarms: nothing planted', fontsize=20, fontweight='bold'); fig.text(0.5, 0.02, 'Set to 1.5 % on the training jobs as a whole. On a sampling recorder read once a second: 13 to 15 %, all from the two timing measures.', ha='center', fontsize=14, color='#ffb224'); fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(os.path.join(tmp, 'b3.png'), dpi=100); plt.close(fig)
still(os.path.join(tmp, 'b3.png'), 8.0)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 30), f'Seven marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True)); ok_ = lambda b: ('met', GREEN) if b else ('not met', RED); N = CK['D6_first_measure_matches']
rows = [('At one reading a second, 15 points more of what is in the record', PS['D1_the_gap_at_one_reading_a_second'], f"present {pc(A['present'])}, rules {pc(A['rules'])}, learned {pc(A['learned'])}: both new detectors list less"),
        ('No more false alarms', PS['D2_no_more_false_alarms'], f"{pc(FA['learned']['1|sampled'])} of good runs on a sampling recorder read once a second (present: {pc(FA['present']['1|sampled'])})"),
        ('Nothing lost at fast recorders', PS['D3_nothing_lost_at_fast_recorders'], f"late openings at 0.4 s fall by {-100 * CK['D3_largest_loss']:.0f} points; 1 s early shut-offs {pc(CK['D3_early_shut_off_1s_at_0p4'][CK['D1_better']])} (present {pc(CK['D3_early_shut_off_1s_at_0p4']['present'])}; 90 % wanted)"),
        ('The recorded jobs', PS['D4_the_recorded_jobs'], 'run 42 and the three no-flow runs listed by both, and one more run (19); nothing on the 2018 job'),
        ('Outside its training: another generator of jobs', PS['D5_outside_its_training'], f"{pc(CK['D5']['rules']['by_interval']['1'])} and {pc(CK['D5']['learned']['by_interval']['1'])} of good runs listed at one reading a second (10 % allowed)"),
        ('It says why: the first measure named matches the fault', PS['D6_it_says_why'], f"rules {pc(N['rules'])}, learned {pc(N['learned'])} (80 % wanted)"),
        ('The learned detector beats the rules by 5 points', PS['D7_learned_beats_rules'], f"by {CK['D7_learned_minus_rules_points']:.1f} points")]
for k, (a_, b_, det) in enumerate(rows):
    y = 90 + 80 * k; v, col = ok_(b_); d.text((110, y), a_, fill='white', font=F(21, True)); d.text((110, y + 32), det, fill=SOFT, font=F(15)); d.text((W - 110, y + 8), v, fill=col, font=F(22, True), anchor='ra')
d.text((110, 668), 'The site keeps the present check. Learning added about 4 points to the rules and did not make up for two bad measures.', fill=YEL, font=F(18, True))
d.text((110, 702), 'What did work (level, slope, spread) and what did not (the two timing measures) is now known; a rerun would keep the first and drop the second.', fill=SOFT, font=F(17))
d.text((110, 736), 'I expected four of these marks to be met. Trained and tested on jobs from one generator; no operator data.', fill=SOFT, font=F(17))
for _ in range(16 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
