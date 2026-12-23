"""Record the chapter 41-R video: the cases a review found wrong, as the site
now handles them, in a real browser on the site running on this machine; the
upload and the verdicts in a browser with 3D switched off; and the finding
about the oscillation benchmark.

Every job shown is made up. Needs node with playwright.
Reads water_release/chap41R_results.json.

usage: python launch_files/chap41R/record_chap41R_video.py out.mp4
"""
import io, json, os, subprocess, sys, tempfile, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; PILOT = ROOT.parent / 'pilot'; sys.path.insert(0, os.fspath(PILOT))
import runpy
from PIL import Image, ImageDraw, ImageFont
import app as web, check_pilot as CP, check_flow_only as CF
from werkzeug.serving import make_server

out = sys.argv[1]; RES = json.load(open(ROOT / 'water_release' / 'chap41R_results.json')); DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap41R' / 'mavsim_chap41R.py'), run_name='video')
W, H, FPS = 1600, 900, 25
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
SOFT = (212, 230, 214); YEL = (255, 210, 100); RED = (255, 107, 107); GREEN = (110, 231, 160)
SHOTS = r"""
const { chromium } = require('playwright'); const base = process.argv[2], jobs = JSON.parse(process.argv[3]), out = process.argv[4], file = process.argv[5];
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  const open = async (w) => { await p.goto(base + w); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.waitForTimeout(6000); };
  await open(jobs.all_zero); await p.screenshot({ path: out + '/1.png' });
  await open(jobs.three_runs); await p.screenshot({ path: out + '/2.png' });
  await open(jobs.two_fast); await p.waitForTimeout(2000); await p.screenshot({ path: out + '/3.png' }); await b.close();
  const b2 = await chromium.launch({ args: ['--disable-3d-apis'] }); const q = await b2.newPage({ viewport: { width: 1600, height: 900 } });
  await q.goto(base + '/'); await q.locator('a:has-text("Review your own log")').first().click(); await q.waitForURL('**/upload**'); await q.setInputFiles('input[name=log]', file); await q.waitForTimeout(400); await q.screenshot({ path: out + '/4.png' });
  await Promise.all([q.waitForNavigation(), q.click('button[type=submit]')]); await q.waitForSelector('#verdicts', { timeout: 120000 }); await q.waitForTimeout(500); await q.screenshot({ path: out + '/5.png' });
  await q.locator('#verdicts').scrollIntoViewIfNeeded(); await q.locator('.vrow').nth(0).locator('button[data-v=act]').click(); await q.locator('.vrow').nth(1).locator('button[data-v=not_real]').click(); await q.fill('#rec-without', '25'); await q.click('#rec-show'); await q.waitForTimeout(400); await q.screenshot({ path: out + '/6.png' }); await b2.close(); })();
"""
c = web.app.test_client(); CP.wait(c, '/job/sample'); jobs = {}
for name in ('all_zero', 'three_runs', 'two_fast'):
    jobs[name] = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(DEMO['case_text'](name).encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']; assert CP.wait(c, jobs[name])['state'] == 'done'
srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start(); tmp = tempfile.mkdtemp(); own = os.path.join(tmp, 'my_job.csv'); open(own, 'w').write(CP.layouts()['flow_in_gallons'])
with open(os.path.join(tmp, 'shots.js'), 'w') as f: f.write(SHOTS)
subprocess.run(['node', os.path.join(tmp, 'shots.js'), f'http://127.0.0.1:{srv.server_port}', json.dumps(jobs), tmp, own], check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())); srv.shutdown()
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '23', '-preset', 'slow', '-movflags', '+faststart', out], stdin=subprocess.PIPE)


def card(lines, secs):
    im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im)
    for txt, size, col, y in lines: d.text((W / 2, y), txt, fill=col, font=F(size, size >= 30), anchor='mm')
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


def shot(n, title, sub, secs):
    im = Image.open(os.path.join(tmp, f'{n}.png')).convert('RGBA').resize((W, H)); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle((330, H - 118, W - 330, H - 26), radius=12, fill=(8, 14, 24, 235), outline=(255, 178, 36, 255), width=2); d.text((W / 2, H - 88), 'CHAPTER 41-R · ' + title, fill='white', font=F(21, True), anchor='mm'); d.text((W / 2, H - 54), sub, fill=SOFT, font=F(15), anchor='mm')
    fr = Image.alpha_composite(im, ov).convert('RGB').tobytes()
    for _ in range(int(secs * FPS)): ff.stdin.write(fr)


PS = RES['pass']; Q4, Q5, Q8 = RES['Q4'], RES['Q5'], RES['Q8']
card([('Six failures found by review', 40, 'white', 230), ('A reviewer wrote six new tests of the site. All six failed, and each was reproduced before anything was changed.', 22, SOFT, 305),
      ('He also showed that one result of chapter 38-R was an artefact of its benchmark.', 22, SOFT, 340), ('Here: the fixes, judged against marks fixed beforehand, and the correction.', 22, YEL, 405), ('Every job shown is made up.', 16, (150, 165, 190), 465)], 7.5)
shot(1, 'A WHOLE RECORDING WITH NO FLOW', 'was read as "no flow columns" and nothing was said. Now the review opens with it, and every run is listed', 6.5)
shot(2, 'THREE RUNS, ONE WITHOUT FLOW', 'was silently dropped: too few runs to learn from. Now listed, with a line saying nothing subtler can be', 6.0)
shot(3, 'TWO RUNS FLOWN TOO FAST FOR THE MODEL', 'product landing on that ground was counted "outside the field". Bottom right: it is now its own part', 6.5)
shot(4, 'A BROWSER WITHOUT 3D GRAPHICS', '"Review your own log" led back to the sample job. Now it leads to an upload page that needs no 3D', 6.0)
shot(5, 'THE UPLOAD ENDS ON ITS OWN WRITTEN REPORT', 'the same findings, the maps as pictures', 5.0)
shot(6, 'VERDICTS AND THE PILOT RECORD, WITHOUT THE WORKSPACE', 'an operator without 3D can now take part in the pilot', 6.5)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((W / 2, 110), 'A result corrected: swinging flow at one reading a second', fill='white', font=F(34, True), anchor='mm')
d.text((W / 2, 170), 'Chapter 38-R said such a swing "is not seen at all". The benchmark had planted every swing on its zero crossings.', fill=SOFT, font=F(20), anchor='mm')
for k, (lab, n, col) in enumerate((('as planted in the benchmark', 0, RED), ('a quarter-cycle later', 21, GREEN), ('at a random phase', 18, YEL))):
    y = 270 + 120 * k; d.text((330, y), lab, fill='white', font=F(24, True), anchor='lm'); d.rounded_rectangle((760, y - 22, 760 + 480, y + 22), radius=6, outline=(60, 72, 88), width=2); d.rounded_rectangle((760, y - 22, 760 + max(6, 480 * n // 24), y + 22), radius=6, fill=col); d.text((1262, y), f'{n} of 24 found', fill=SOFT, font=F(22), anchor='lm')
d.text((W / 2, 660), 'Whether unsteady flow shows at this rate depends on where the readings fall in each swing.', fill=YEL, font=F(22, True), anchor='mm')
d.text((W / 2, 705), 'The report and the site now say so. A benchmark of rate, phase, jitter and noise is the next chapter.', fill=SOFT, font=F(20), anchor='mm')
for _ in range(int(9 * FPS)): ff.stdin.write(im.tobytes())
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 30), f'Eight marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True)); ok_ = lambda b: ('met', GREEN) if b else ('not met', RED)
rows = [('A whole recording without flow is said at the head', PS['Q1_whole_recording_zero'], 'all 23 runs listed as "no flow", in the full and in the flow-only review'),
        ('The same for a recording with blank readings', PS['Q2_whole_recording_blank'], 'all 23 listed as "readings missing"'),
        ('A dead run is listed however few runs there are', PS['Q3_few_runs'], 'three runs with one at zero flow; two runs with one blank'),
        ('Volume is not taken across gaps in the file', PS['Q4_volume'], f"a file of spraying rows only: {Q4['released_L_whole_file_and_spraying_rows_only']['flow_only'][1]:,.0f} L, the same as the whole file (was 12,226 L)"),
        ('Ground set aside is not "outside the field"', PS['Q5_ledger'], f"outside {100 * Q5['two_runs_too_fast']['outside']:.1f} % (was 12.7 %; fully mapped {100 * Q5['fully_mapped']['outside']:.1f} %); on ground not assessed {100 * Q5['two_runs_too_fast']['not_assessed']:.1f} %"),
        ('The time mark needs most jobs to state both times', PS['Q6_time_mark'], 'one timing in 30 jobs: not judged, and the summary says why. Changed while no record existed'),
        ('Without 3D: upload, report, verdicts, record', PS['Q7_without_3d'], 'from the main page to a record downloaded, with no request to the server'),
        ('Nothing else changed', PS['Q8_nothing_else_changed'], f"sample job identical; {Q8['check_listings_same']} of {Q8['check_listings_compared']} listings of the flow check identical; {Q8['site_tests'].split(' in ')[0]}")]
for k, (a_, b_, det) in enumerate(rows):
    y = 92 + 72 * k; v, col = ok_(b_); d.text((110, y), a_, fill='white', font=F(21, True)); d.text((110, y + 31), det, fill=SOFT, font=F(15)); d.text((W - 110, y + 8), v, fill=col, font=F(22, True), anchor='ra')
d.text((110, 700), 'The tests are mine, written to the reviewer\'s descriptions; his own script was not in hand. He should run his six again.', fill=YEL, font=F(18, True))
for _ in range(15 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
