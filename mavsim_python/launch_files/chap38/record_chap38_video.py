"""Record the chapter 38 video: three faults put into run 30 of the recorded
AT-502B job (one found, one too small, one the rule cannot see), the curves
of the benchmark, a fault in a learning run, and the marks.

What is data: the track of the flight and its flow outside the planted
faults. The faults are planted by hand. The scenery is invented; the
aircraft is a schematic. Reads water_release/chap38_results.json and
chap38_benchmark.png.

usage: xvfb-run -a python launch_files/chap38/record_chap38_video.py out.mp4
"""
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).resolve().parents[2]))
ROOT = Path(__file__).resolve().parents[2]
import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt.QtGui import QImage
from PIL import Image, ImageDraw, ImageFont
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import flow_check as FC, flow_benchmark as FB

out = sys.argv[1]
RES = json.load(open(ROOT / 'water_release' / 'chap38_results.json'))
import runpy
DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap38' / 'mavsim_chap38.py'), run_name='video'); C37 = DEMO['C37']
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
    d.rounded_rectangle((14, 12, 980, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 38 · ' + title, fill='white', font=F(21, True)); d.text((28, 52), 'Air Tractor 502B (2024) · ' + sub, fill=SOFT, font=F(13))
    if speed: d.rounded_rectangle((994, 12, 1164, 52), radius=10, fill=(150, 60, 20, 225)); d.text((1008, 21), f'{speed:.0f}× faster', fill='white', font=F(17, True))
    d.rounded_rectangle((14, 96, 980, 156), radius=10, fill=PANEL); d.text((28, 104), 'Each spray run, painted by what the flow check says of it', fill='white', font=F(16, True))
    for k, (lab, c) in enumerate(KEY): d.rectangle((28 + 190 * k, 132, 46 + 190 * k, 146), fill=tuple(int(255 * v) for v in C37['COLOURS'][c])); d.text((54 + 190 * k, 130), lab, fill=SOFT, font=F(13))
    d.rounded_rectangle((W - 500, 12, W - 14, 150), radius=10, fill=PANEL); d.text((W - 486, 20), big[0], fill=SOFT, font=F(15)); d.text((W - 486, 42), big[1], fill='white', font=F(32, True))
    for k, line in enumerate(note.split('\n')): d.text((W - 486, 92 + 24 * k), line, fill=colour, font=F(16, True))


def viewer(T, c):
    w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True); w.T['applied'] = T['applied']; C37['paint'](w, c); w.view.show(); return w


def segment(family, size, title, sub, secs=8.0):
    T, c = DEMO['planted'](family, size, RUN); e = next(x for x in c['runs'] if x['run'] == RUN); a, b = T['runs'][RUN - 1]; t0, t1 = T['t'][a] - 3.0, T['t'][b] + 4.0; w = viewer(T, c); n = int(secs * FPS)
    verdict = ('LISTED', '\n'.join(e['what'][:2]), YEL) if e['what'] else ('NOT LISTED', 'the check has nothing to say of this run', RED)
    for f in range(n):
        t = t0 + (t1 - t0) * f / (n - 1); w.update(t, chase_distance=250.0, elevation=21.0, orbit=12.0 * np.sin(f / n * 2 * np.pi)); app.processEvents()
        img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); late = t > T['t'][b] - 2.0
        hud(d, title, sub, (f'run {RUN}, fault planted', verdict[0] if late else 'spraying …'), verdict[1] if late else '', verdict[2], (t1 - t0) / secs); flow_chart(d, (W - 640, H - 250, W - 14, H - 14), T, t)
        ff.stdin.write(Image.alpha_composite(img, ov).convert('RGB').tobytes())
    w.view.close()


def still_from_above(T, c, title, sub, big, note, colour, secs):
    w = viewer(T, c); on = T['on'] == 1; w.update(float(T['t'][-1]), follow=False); o = w.view.opts; o['center'] = pg.Vector(float(np.mean(T['x'][on])), float(np.mean(T['y'][on])), 0.0); o['distance'] = 2100.0; o['elevation'] = 89.0; o['azimuth'] = -90.0
    w.view.update(); app.processEvents(); app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); hud(d, title, sub, big, note, colour)
    fr = Image.alpha_composite(img, ov).convert('RGB').tobytes()
    for _ in range(int(secs * FPS)): ff.stdin.write(fr)
    w.view.close()


n_cases = CK['B4_cases']; fa = RES['made_up']['listed_without_a_fault']
card([('How good is the flow check, on faults it has not seen?', 36, 'white', 250), (f'{n_cases:,} faults of 13 kinds and 44 sizes, planted one at a time:', 22, SOFT, 325), ('in a recorded job, and in 16 made-up jobs with recorders reading every 0.1 to 1 second.', 22, SOFT, 357),
      ('The rule is exactly as chapter 37 left it. Nothing was tuned before the results.', 24, YEL, 425), ('The flight is real; the faults are planted. The scenery is invented.', 16, (150, 165, 190), 485)], 6.5)
segment('low_throughout_pct', 10, 'A FAULT IT FINDS: 10 % LOW THROUGHOUT', 'planted in run 32; found in 100 % of runs at this size, from about 7.5 %')
segment('low_throughout_pct', 3, 'A FAULT TOO SMALL: 3 % LOW', 'planted in run 32; listed in about 1 run in 6 at this size. The rule\'s line is 5 % of volume')
segment('swings_pct_with_a_2s_period', 40, 'A FAULT IT CANNOT SEE: FLOW SWINGING BY 40 %', 'planted in run 32; found in 2 % of runs. The swings average out, and the rule has no measure of unsteadiness')
im = Image.new('RGB', (W, H), (255, 255, 255)); fig = Image.open(ROOT / 'water_release' / 'chap38_benchmark.png').convert('RGB'); fig.thumbnail((W - 20, H - 70)); im.paste(fig, ((W - fig.width) // 2, 64)); d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 58), fill=(11, 18, 32)); d.text((W / 2, 29), 'Share of planted faults listed, against size. Black: the recorded job. Colours: made-up jobs by recorder interval.', fill='white', font=F(20, True), anchor='mm')
for _ in range(int(9 * FPS)): ff.stdin.write(im.tobytes())
card([('The weakest point: the runs the usual flow is learned from.', 34, 'white', 290), ('A fault on one of the first three runs is never listed.', 22, SOFT, 355), ('And it teaches the check the wrong "usual". Here run 1 is made 10 % low:', 22, YEL, 395)], 5.5)
T1 = FB.plant(T0, 1, 'low_throughout_pct', 10); c1 = FC.check(T1)
still_from_above(T1, c1, 'RUN 1 MADE 10 % LOW', 'the whole job from above; run 1 is the long blue lane', ('listed', f"{len(c1['listed'])} of {c1['checked']} runs"), 'run 1 itself: not listed\nthe others: "volume +8 %", all false', RED, 6.5)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 34), f'Seven marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True)); ok_ = lambda b: ('met', GREEN) if b else ('not met', RED)
b2 = CK['B2_clear_found_by_family']; b3 = CK['B3_clear_found_by_family_and_interval']; sw = 'swings_pct_with_a_2s_period'; b3min = min((v, f, dt) for dt, dd in b3.items() for f, v in dd.items() if f != sw)
rows = [('Few false alarms on made-up jobs', PS['B1_false_alarms_on_unseen_jobs'], f"{100 * CK['B1_listed_overall']:.1f} % overall (5 allowed), but {100 * fa['1.0']['share']:.0f} % with a recorder reading once a second (10 allowed); 0 to 1.5 % at 0.1 to 0.4 s"),
        ('Clear faults found on the recorded job, every family', PS['B2_clear_faults_recorded_job'], f"11 of 12 families at {100 * min(v for f, v in b2.items() if f != sw):.0f} to 100 %; swinging flow {100 * b2[sw]:.0f} %"),
        ('The same on made-up jobs, every recorder interval', PS['B3_clear_faults_made_up_jobs'], f"swinging flow 0 to 13 %; shutting early {100 * b3min[0]:.0f} % at {b3min[2]} s; everything else 90 % or more"),
        ('A fault never makes another run listed', PS['B4_the_right_run_only'], f"0 of {n_cases:,} cases"),
        ('The right name for the fault', PS['B5_the_right_kind'], 'no flow and blank readings named right every time; but a 2 s stop in mid-run is called "no flow", which the mark had not allowed for'),
        ('Not over-sensitive: negligible changes left alone', PS['B6_not_over_sensitive'], f"listed {100 * CK['B6_negligible_listed']['recorded']:.0f} % on the recorded job, {100 * CK['B6_negligible_listed']['made_up']:.0f} % on made-up jobs (10 allowed)"),
        ('A fault in a learning run', PS['B7_a_fault_in_a_learning_run'], f"never listed unless it is no flow; and up to {100 * CK['B7_others_worst']:.0f} % of the other runs are listed by mistake")]
for k, (a_, b_, det) in enumerate(rows):
    y = 96 + 82 * k; v, col = ok_(b_); d.text((110, y), a_, fill='white', font=F(22, True)); d.text((110, y + 34), det, fill=SOFT, font=F(15)); d.text((W - 110, y + 8), v, fill=col, font=F(22, True), anchor='ra')
d.text((110, 690), 'Where it works: steady losses from about 7.5 %, timing errors from about 1 s, stops, blanks, on recorders reading every 0.4 s or faster.', fill=YEL, font=F(18, True))
d.text((110, 724), 'Where it does not: unsteady flow, slow recorders, and faults on the first runs. The pilot site now says so. Nothing was repaired here.', fill=SOFT, font=F(18))
for _ in range(16 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
