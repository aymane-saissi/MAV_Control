"""Record the chapter 38-R video: faults put into the recorded AT-502B job and
checked by the rule of chapter 37 and by the repaired rule, the curves of the
benchmark with the repaired rule, and the marks.

What is data: the track of the flight and its flow outside the planted
faults. The faults are planted by hand. The scenery is invented; the
aircraft is a schematic. Reads water_release/chap38R_results.json and
chap38R_benchmark.png.

usage: xvfb-run -a python launch_files/chap38R/record_chap38R_video.py out.mp4
"""
import json, os, subprocess, sys, textwrap
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).resolve().parents[2]))
ROOT = Path(__file__).resolve().parents[2]
import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt.QtGui import QImage
from PIL import Image, ImageDraw, ImageFont
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import flow_check as FC, flow_check_r as FR, flow_benchmark as FB

out = sys.argv[1]
RES = json.load(open(ROOT / 'water_release' / 'chap38R_results.json'))
import runpy
DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap38R' / 'mavsim_chap38R.py'), run_name='video'); C37 = DEMO['C37']
W, H, FPS = 1600, 900, 25
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
PANEL = (8, 18, 10, 205); SOFT = (212, 230, 214); YEL = (255, 210, 100); GREY = (160, 168, 176); RED = (255, 107, 107); GREEN = (110, 231, 160)
KEY = (('learned from', 'learned'), ('nothing to say', None), ('flow fault', 'flow fault'), ('no flow', 'no flow'))
app = pg.QtWidgets.QApplication([])
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                       '-pix_fmt', 'yuv420p', '-crf', '24', '-preset', 'slow', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
T0 = load_track('at502b'); PS, CK, NM = RES['pass'], RES['checks'], RES['without_a_mark']; RUN = 32


def grab(view):
    im = view.grabFramebuffer().convertToFormat(QImage.Format_RGB888)
    a = np.frombuffer(im.constBits().asstring(im.sizeInBytes()), np.uint8).reshape(im.height(), im.bytesPerLine())
    return Image.fromarray(a[:, :im.width() * 3].reshape(im.height(), im.width(), 3).copy()).resize((W, H))


def card(lines, secs):
    im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im)
    for txt, size, col, y in lines: d.text((W / 2, y), txt, fill=col, font=F(size, size >= 30), anchor='mm')
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


def flow_chart(d, box, T, t, span=20.0, top=520.0):
    x0, y0, x1, y1 = box; i = np.flatnonzero((T['t'] >= t - span) & (T['t'] <= t)); x = T['t'][i] - t; on = T['on'][i] == 1
    d.rounded_rectangle(box, radius=10, fill=PANEL); d.text((x0 + 14, y0 + 8), 'boom flow (L/min)', fill='white', font=F(15, True))
    for k, (lab, c) in enumerate((('asked for', GREY), ('reported, with the planted fault', YEL))): d.rectangle((x0 + 190 + 130 * k, y0 + 13, x0 + 212 + 130 * k, y0 + 23), fill=c); d.text((x0 + 220 + 130 * k, y0 + 9), lab, fill=SOFT, font=F(13))
    px = lambda v: x0 + 50 + (v + span) / span * (x1 - x0 - 66); py = lambda v: y1 - 26 - np.clip(np.nan_to_num(v), 0, top) / top * (y1 - y0 - 66)
    for g in (0, 200, 400): d.line((px(-span), py(g), px(0), py(g)), fill=(70, 86, 74), width=1); d.text((x0 + 12, py(g) - 7), f'{g}', fill=SOFT, font=F(11))
    for s_ in range(-15, 1, 5): d.text((px(s_), y1 - 20), f'{s_} s' if s_ else 'now', fill=SOFT, font=F(11), anchor='ma')
    if len(x) > 1:
        d.line([(px(a), py(b)) for a, b in zip(x, np.where(on, T['required'][i], 0.0))], fill=GREY, width=2)
        pts = [(px(a), py(b)) for a, b in zip(x, T['applied'][i]) if b == b]
        if len(pts) > 1: d.line(pts, fill=YEL, width=2)
        for q in pts: d.ellipse((q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3), fill=YEL)


def hud(d, title, sub, big, note, colour, speed=None):
    d.rounded_rectangle((14, 12, 980, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 38-R · ' + title, fill='white', font=F(21, True)); d.text((28, 52), 'Air Tractor 502B (2024) · ' + sub, fill=SOFT, font=F(13))
    if speed: d.rounded_rectangle((994, 12, 1164, 52), radius=10, fill=(150, 60, 20, 225)); d.text((1008, 21), f'{speed:.0f}× faster', fill='white', font=F(17, True))
    d.rounded_rectangle((14, 96, 980, 156), radius=10, fill=PANEL); d.text((28, 104), 'Each spray run, painted by what the flow check says of it', fill='white', font=F(16, True))
    for k, (lab, c) in enumerate(KEY): d.rectangle((28 + 190 * k, 132, 46 + 190 * k, 146), fill=tuple(int(255 * v) for v in C37['COLOURS'][c])); d.text((54 + 190 * k, 130), lab, fill=SOFT, font=F(13))
    d.rounded_rectangle((W - 500, 12, W - 14, 150), radius=10, fill=PANEL); d.text((W - 486, 20), big[0], fill=SOFT, font=F(15)); d.text((W - 486, 42), big[1], fill='white', font=F(32, True))
    for k, line in enumerate(note.split('\n')): d.text((W - 486, 88 + 21 * k), line, fill=colour, font=F(15, True))


def viewer(T, c):
    w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True); w.T['applied'] = T['applied']; C37['paint'](w, c); w.view.show(); return w


def segment(family, size, title, sub, rule, secs=7.0):
    T, c = DEMO['planted'](family, size, RUN, rule); e = next(x for x in c['runs'] if x['run'] == RUN); a, b = T['runs'][RUN - 1]; t0, t1 = T['t'][a] - 3.0, T['t'][b] + 4.0; w = viewer(T, c); n = int(secs * FPS)
    verdict = ('LISTED', '\n'.join(textwrap.wrap('; '.join(x.split(' (usual')[0] for x in e['what']), 50)[:3]), YEL) if e['what'] else ('NOT LISTED', 'the check has nothing to say of this run', RED)
    for f in range(n):
        t = t0 + (t1 - t0) * f / (n - 1); w.update(t, chase_distance=250.0, elevation=21.0, orbit=12.0 * np.sin(f / n * 2 * np.pi)); app.processEvents()
        img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); late = t > T['t'][b] - 2.0
        hud(d, title, sub, (f'run {RUN}, fault planted · rule: {rule}', verdict[0] if late else 'spraying …'), verdict[1] if late else '', verdict[2], (t1 - t0) / secs); flow_chart(d, (W - 640, H - 250, W - 14, H - 14), T, t)
        ff.stdin.write(Image.alpha_composite(img, ov).convert('RGB').tobytes())
    w.view.close()


def still_from_above(T, c, title, sub, big, note, colour, secs):
    w = viewer(T, c); on = T['on'] == 1; w.update(float(T['t'][-1]), follow=False); o = w.view.opts; o['center'] = pg.Vector(float(np.mean(T['x'][on])), float(np.mean(T['y'][on])), 0.0); o['distance'] = 2100.0; o['elevation'] = 89.0; o['azimuth'] = -90.0
    w.view.update(); app.processEvents(); app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); hud(d, title, sub, big, note, colour)
    fr = Image.alpha_composite(img, ov).convert('RGB').tobytes()
    for _ in range(int(secs * FPS)): ff.stdin.write(fr)
    w.view.close()


R3 = CK['R3_clear_found_by_family_and_interval']; R7 = CK['R7_by_fault']; SEV = NM['several_runs_10pct_low_at_once']; n_cases = CK['R4_cases']
card([('The flow check, repaired against its benchmark', 36, 'white', 250), ('Chapter 38 found four plain failures: unsteady flow not seen, false alarms on slow recorders,', 21, SOFT, 325), ('a fault on the first runs spoiling the rest, and asked flow written as zero between runs.', 21, SOFT, 357),
      ('Four plain repairs, fixed in a plan before the new rule was written, judged on the same benchmark and on 16 new made-up jobs.', 21, YEL, 425), ('The flight is real; the faults are planted. The scenery is invented.', 16, (150, 165, 190), 485)], 7.0)
segment('swings_pct_with_a_2s_period', 40, 'FLOW SWINGING BY 40 %: THE RULE OF CHAPTER 37', 'planted in run 32; the old rule has no measure of unsteadiness', 'chapter 37')
segment('swings_pct_with_a_2s_period', 40, 'FLOW SWINGING BY 40 %: THE REPAIRED RULE', 'planted in run 32; a sixth measure, the spread of the flow in steady spraying against the usual spread', 'repaired')
card([('A fault on the first run', 36, 'white', 300), ('The old rule learned the usual flow from the first three runs and never checked them.', 22, SOFT, 365), ('The repaired rule takes the middle of all runs, and checks every one. Run 1 is made 10 % low:', 22, YEL, 405)], 5.5)
T1 = FB.plant(T0, 1, 'low_throughout_pct', 10); c_old = FC.check(T1); c_new = FR.check(T1)
still_from_above(T1, c_old, 'RUN 1 MADE 10 % LOW: THE RULE OF CHAPTER 37', 'the whole job from above; run 1 is the long blue lane', ('listed', f"{len(c_old['listed'])} of {c_old['checked']} runs"), 'run 1 itself: not listed\nthe others: "volume +8 %", all false', RED, 5.0)
still_from_above(T1, c_new, 'RUN 1 MADE 10 % LOW: THE REPAIRED RULE', 'the whole job from above; runs 42 to 45 are the faults the recorder really holds', ('listed', f"{len(c_new['listed'])} of {c_new['checked']} runs"), 'run 1: volume low. Plus the real ones:\n42 (fault), 43, 44, 45 (no flow)', GREEN, 6.0)
im = Image.new('RGB', (W, H), (255, 255, 255)); fig = Image.open(ROOT / 'water_release' / 'chap38R_benchmark.png').convert('RGB'); fig.thumbnail((W - 20, H - 70)); im.paste(fig, ((W - fig.width) // 2, 64)); d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 58), fill=(11, 18, 32)); d.text((W / 2, 29), 'Planted faults listed, against size. Grey: recorded job, old rule. Black: repaired. Colours: new made-up jobs. Red (once a second) falls away.', fill='white', font=F(18, True), anchor='mm')
for _ in range(int(9 * FPS)): ff.stdin.write(im.tobytes())
low1 = RES['new_rule_new_jobs']['made_up']['curves']['1.0']['low_throughout_pct']; fa_old = RES['old_rule_new_jobs']['checks']['B1_listed_by_interval']['1.0']
card([('The mark not met: a recorder that reads once a second', 34, 'white', 270), (f"False alarms there fell from {100 * fa_old:.0f} % to {100 * CK['R1_listed_by_interval']['1.0']:.0f} %, by widening the lines to the recorder's own timing error.", 21, SOFT, 340),
      (f"The price: a steady loss of 10 % is found {100 * low1['10']:.0f} % of the time there, 15 % {100 * low1['15']:.0f} %, 25 % every time. Swinging flow is not seen at all.", 21, YEL, 385), ('At one reading a second the check now says less, and what it says can be relied on. The site tells the visitor so.', 20, SOFT, 440)], 8.0)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 30), f'Nine marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True)); ok_ = lambda b: ('met', GREEN) if b else ('not met', RED)
b2 = CK['R2_clear_found_by_family']; worst = min((v, f, dt) for dt, dd in R3.items() for f, v in dd.items() if dt != '1.0')
rows = [('Few false alarms on new made-up jobs', PS['R1_false_alarms'], f"{100 * CK['R1_listed_overall']:.1f} % overall; {100 * CK['R1_listed_by_interval']['1.0']:.1f} % at one reading a second (the old rule: {100 * fa_old:.0f} %)"),
        ('Clear faults found on the recorded job, every family', PS['R2_clear_faults_recorded_job'], f"all twelve at {100 * min(b2.values()):.0f} to 100 %; swinging flow {100 * b2['swings_pct_with_a_2s_period']:.0f} % (was 2 %)"),
        ('The same on new made-up jobs, every recorder interval', PS['R3_clear_faults_made_up_jobs'], f"at 0.1 to 0.4 s every family {100 * worst[0]:.0f} % or more; at 1.0 s five families fall short ({100 * min(R3['1.0'].values()):.0f} to {100 * R3['1.0']['high_throughout_pct']:.0f} %)"),
        ('A fault never makes another run listed', PS['R4_the_right_run_only'], f"{100 * CK['R4_another_run_listed']:.1f} % of {n_cases:,} cases (1 % allowed)"),
        ('The right name for the fault', PS['R5_the_right_kind'], 'a stop inside a run is now a flow fault, "no flow for N s"; "no flow" is a run mostly without flow'),
        ('Negligible changes left alone', PS['R6_not_over_sensitive'], f"listed {100 * CK['R6_negligible_listed']['recorded']:.1f} % recorded, {100 * CK['R6_negligible_listed']['made_up']:.1f} % made-up"),
        ('A fault in an early run is listed, and spoils nothing', PS['R7_a_fault_in_an_early_run'], f"listed {100 * min(v['listed'] for v in R7.values()):.0f} to 100 %; other runs made listed: at most {100 * max(v['others_made_listed_worst'] for v in R7.values()):.0f} % (was up to 86 %)"),
        ('Asked flow zero between runs', PS['R8_asked_flow_zero_between_runs'], f"{100 * CK['R8_asked_zero_listed']['overall']:.1f} % of good runs listed (was about 25 %)"),
        ('The recorded job as before', PS['R9_the_recorded_job_as_before'], 'run 42 flow fault; runs 43, 44, 45 no flow and flown again; nothing else, the first runs included')]
for k, (a_, b_, det) in enumerate(rows):
    y = 84 + 66 * k; v, col = ok_(b_); d.text((110, y), a_, fill='white', font=F(20, True)); d.text((110, y + 29), det, fill=SOFT, font=F(15)); d.text((W - 110, y + 6), v, fill=col, font=F(21, True), anchor='ra')
d.text((110, 700), 'On recorders reading every 0.4 s or faster, every failure chapter 38 found is repaired. At one reading a second the check is honest but blunt.', fill=YEL, font=F(18, True))
d.text((110, 734), 'Faults are planted and most jobs are made up. The pilot site now uses the repaired rule.', fill=SOFT, font=F(18))
for _ in range(16 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
