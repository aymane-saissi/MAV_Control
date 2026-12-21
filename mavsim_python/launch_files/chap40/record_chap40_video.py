"""Record the chapter 40 video: the pilot as an operator meets it, in a real
browser on the site running on this machine: the pilot as the main page explains it, a job written
the way another recorder might export it, how the site says it read the file,
a verdict on each finding, and the pilot record.

Everything shown is the made-up sample job. Needs node with playwright.
Reads water_release/chap40_results.json.

usage: python launch_files/chap40/record_chap40_video.py out.mp4
"""
import io, json, os, subprocess, sys, tempfile, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; PILOT = ROOT.parent / 'pilot'; sys.path.insert(0, os.fspath(PILOT))
import runpy
from PIL import Image, ImageDraw, ImageFont
import app as web, check_pilot as CP
from werkzeug.serving import make_server

out = sys.argv[1]; RES = json.load(open(ROOT / 'water_release' / 'chap40_results.json')); DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap40' / 'mavsim_chap40.py'), run_name='video')
W, H, FPS = 1600, 900, 25
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
SOFT = (212, 230, 214); YEL = (255, 210, 100); RED = (255, 107, 107); GREEN = (110, 231, 160)
SHOTS = r"""
const { chromium } = require('playwright'); const base = process.argv[2], job = process.argv[3], out = process.argv[4];
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  await p.goto(base + '/'); await p.waitForTimeout(800); await p.locator('#pilot').scrollIntoViewIfNeeded(); await p.evaluate(() => { const y = document.querySelector('#pilot').getBoundingClientRect().top + window.scrollY; window.scrollTo(0, y - 10); }); await p.waitForTimeout(600); await p.screenshot({ path: out + '/1.png' }); await p.mouse.wheel(0, 520); await p.waitForTimeout(500); await p.screenshot({ path: out + '/2.png' });
  await p.goto(base + job); await p.waitForSelector('.verdict', { timeout: 120000 }); await p.waitForTimeout(7000); await p.screenshot({ path: out + '/3.png' });
  await p.locator('#readas summary').click(); await p.locator('#readas').scrollIntoViewIfNeeded(); await p.waitForTimeout(500); await p.screenshot({ path: out + '/4.png' });
  await p.locator('.item').nth(0).click(); await p.waitForTimeout(5000); await p.locator('.verdict').nth(0).scrollIntoViewIfNeeded(); await p.locator('.verdict').nth(0).locator('button[data-v=act]').click(); await p.waitForTimeout(600); await p.screenshot({ path: out + '/5.png' });
  await p.locator('.item').nth(1).click(); await p.waitForTimeout(3500); await p.locator('.verdict').nth(1).locator('button[data-v=not_real]').click(); await p.waitForTimeout(600); await p.screenshot({ path: out + '/6.png' });
  await p.click('#record'); await p.fill('#rec-without', '25'); await p.fill('#rec-way', "the recorder's own map, on a laptop"); await p.click('#rec-show'); await p.waitForTimeout(400); await p.screenshot({ path: out + '/7.png' }); await b.close(); })();
"""
c = web.app.test_client(); CP.wait(c, '/job/sample'); where = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(DEMO['foreign']().encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']; assert CP.wait(c, where)['state'] == 'done'
srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start(); tmp = tempfile.mkdtemp()
with open(os.path.join(tmp, 'shots.js'), 'w') as f: f.write(SHOTS)
subprocess.run(['node', os.path.join(tmp, 'shots.js'), f'http://127.0.0.1:{srv.server_port}', where, tmp], check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())); srv.shutdown()
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '23', '-preset', 'slow', '-movflags', '+faststart', out], stdin=subprocess.PIPE)


def card(lines, secs):
    im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im)
    for txt, size, col, y in lines: d.text((W / 2, y), txt, fill=col, font=F(size, size >= 30), anchor='mm')
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


def shot(n, title, sub, secs):
    im = Image.open(os.path.join(tmp, f'{n}.png')).convert('RGBA').resize((W, H)); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle((330, H - 118, W - 330, H - 26), radius=12, fill=(8, 14, 24, 235), outline=(255, 178, 36, 255), width=2); d.text((W / 2, H - 88), 'CHAPTER 40 · ' + title, fill='white', font=F(21, True), anchor='mm'); d.text((W / 2, H - 54), sub, fill=SOFT, font=F(15), anchor='mm')
    fr = Image.alpha_composite(im, ov).convert('RGB').tobytes()
    for _ in range(int(secs * FPS)): ff.stdin.write(fr)


PS = RES['pass']; C1, C2, C3, C5 = RES['C1_layouts'], RES['C2_refusals'], RES['C3_record'], RES['C5_promises']
card([('The commercial pilot', 40, 'white', 230), ('It is meant to measure two things with real operators:', 22, SOFT, 305), ('the time a review takes with Aeris against without it, and how many findings are real and worth acting on.', 22, SOFT, 337),
      ('Neither can be measured from here. This chapter fixes what will count, and builds what an operator needs to take part.', 22, YEL, 405), ('Everything shown is the made-up sample job, in a real browser. No operator has used the site yet.', 16, (150, 165, 190), 465)], 7.5)
shot(1, 'THE PILOT, ON THE MAIN PAGE', 'what an operator does', 5.0)
shot(2, 'WHAT WILL BE COUNTED, AND WHAT AERIS WILL NOT FIND', 'fixed beforehand; the limits are those measured in chapter 38-R', 6.5)
shot(3, 'A JOB AS ANOTHER RECORDER MIGHT WRITE IT', 'semicolons, decimal commas, feet, mph, gallons a minute, on/off words: read as the same job', 5.5)
shot(4, 'THE SITE SAYS HOW IT READ THE FILE', 'bottom left: every column, and every conversion made', 6.0)
shot(5, 'A VERDICT ON EACH FINDING', 'real and worth acting on · real but minor · not real · cannot tell. Kept in the browser only', 5.5)
shot(6, 'THE LANE GAP: HERE THE OPERATOR SAYS "NOT REAL"', 'the verdicts are the operator\'s opinion; that is what the pilot counts', 5.0)
shot(7, 'THE PILOT RECORD', 'made in the browser and downloaded: no position, no date, no file name, no track. The site does not receive it', 7.0)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 40), f'Five software marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True)); ok_ = lambda b: ('met', GREEN) if b else ('not met', RED)
rows = [('The same job in 12 other layouts reads as the same job', PS['C1_importer_same_job'], f"{sum(v['ok'] for v in C1.values())} of {len(C1)}: same spray runs, same findings, volumes within {max(v.get('volume_off_pct', 0) for v in C1.values()):.1f} %"),
        ('A file that cannot be read is refused with a reason', PS['C2_importer_refuses_with_a_reason'], f"{sum(v['ok'] for v in C2.values())} of {len(C2)} refused, each message naming the column or the fault"),
        ('The pilot record holds no location', PS['C3_record_holds_no_location'], f"{C3['numbers_in_the_record']} numbers in it, none near a latitude or longitude; no date, clock time or file name"),
        ('The summary of records is right', PS['C4_summary_is_right'], '30 made-up records with known answers; and no verdict is given with fewer than 5 operators and 30 jobs'),
        ('The site keeps its promises', PS['C5_site_keeps_its_promises'], f"verdicts and the record made {C5['requests_made_by_verdicts_and_the_record']} requests to the server; a 5 MB upload wrote {C5['upload_5_MB_foreign_layout']['moved_to_disk']} files")]
for k, (a_, b_, det) in enumerate(rows):
    y = 120 + 88 * k; v, col = ok_(b_); d.text((110, y), a_, fill='white', font=F(23, True)); d.text((110, y + 36), det, fill=SOFT, font=F(16)); d.text((W - 110, y + 10), v, fill=col, font=F(23, True), anchor='ra')
d.text((110, 590), 'The pilot itself: not run. Records received: 0.', fill=RED, font=F(24, True))
d.text((110, 634), 'Fixed beforehand, for at least 5 operators and 30 jobs: the review takes half the time or less; 70 % of judged findings real;', fill=SOFT, font=F(18)); d.text((110, 662), '3 findings worth acting on per 10 jobs; no more than 20 % not real; 80 % of findings judged.', fill=SOFT, font=F(18))
d.text((110, 716), 'No claim is made about time saved or actionable discrepancies until operators have said so.', fill=YEL, font=F(19, True))
for _ in range(15 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
