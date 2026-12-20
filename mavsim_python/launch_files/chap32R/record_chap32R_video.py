"""Record the chapter 32-R video: the 2024 Air Tractor 502B replayed from its
recorder. First with the physical model learned from its first three spray
runs, with a running count of predicted against reported volume. Then, late
in the flight, with two models learned from a later group of three runs: the
physical refit (red) and a plain table (blue).

What is data: the track, the spray switch, the flow asked for and the flow
reported. The scenery is invented; the aircraft is a schematic.

usage: xvfb-run -a python launch_files/chap32R/record_chap32R_video.py out.mp4
"""
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).resolve().parents[2]))
ROOT = Path(__file__).resolve().parents[2]
import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt.QtGui import QImage
from PIL import Image, ImageDraw, ImageFont
from viewers.spray_replay_viewer import SprayReplayViewer, load_track, AIRCRAFT
from viewers.farm_world import ratio_colour

out = sys.argv[1]
RES = json.load(open(ROOT / 'water_release' / 'chap32R_results.json'))
import runpy
LEARN = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap32R' / 'mavsim_chap32R.py'), run_name='video')['learned_flow']
W, H, FPS = 1600, 900, 25
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
PANEL = (8, 18, 10, 205); SOFT = (212, 230, 214); BLUE = (90, 170, 255); YEL = (255, 210, 100); GREY = (160, 168, 176)
app = pg.QtWidgets.QApplication([])
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                       '-pix_fmt', 'yuv420p', '-crf', '24', '-preset', 'slow', '-movflags', '+faststart', out], stdin=subprocess.PIPE)


def grab(view):
    im = view.grabFramebuffer().convertToFormat(QImage.Format_RGB888)
    a = np.frombuffer(im.constBits().asstring(im.sizeInBytes()), np.uint8).reshape(im.height(), im.bytesPerLine())
    return Image.fromarray(a[:, :im.width() * 3].reshape(im.height(), im.width(), 3).copy()).resize((W, H))


def card(lines, secs):
    im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im)
    for txt, size, col, y in lines:
        d.text((W / 2, y), txt, fill=col, font=F(size, size >= 30), anchor='mm')
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


def flow_chart(d, box, x, req, app_, pred, prior=None, labels=('', ''), span=24.0, top=520.0):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=10, fill=PANEL)
    d.text((x0 + 14, y0 + 8), 'boom flow (L/min)', fill='white', font=F(15, True))
    for k, (lab, c) in enumerate((('asked for', GREY), ('reported', YEL), (labels[0], (255, 110, 110)), (labels[1], BLUE))):
        d.rectangle((x0 + 190 + 195 * k, y0 + 13, x0 + 212 + 195 * k, y0 + 23), fill=c); d.text((x0 + 220 + 195 * k, y0 + 9), lab, fill=SOFT, font=F(13))
    px = lambda v: x0 + 50 + (v + span) / span * (x1 - x0 - 66); py = lambda v: y1 - 26 - np.clip(v, 0, top) / top * (y1 - y0 - 66)
    for g in (0, 200, 400):
        d.line((px(-span), py(g), px(0), py(g)), fill=(70, 86, 74), width=1); d.text((x0 + 12, py(g) - 7), f'{g}', fill=SOFT, font=F(11))
    for s_ in range(-20, 1, 5):
        d.text((px(s_), y1 - 20), f'{s_} s' if s_ else 'now', fill=SOFT, font=F(11), anchor='ma')
    if len(x) > 1:
        d.line([(px(a), py(b)) for a, b in zip(x, req)], fill=GREY, width=2)
        if prior is not None: d.line([(px(a), py(b)) for a, b in zip(x, prior)], fill=(255, 110, 110), width=2)
        if pred is not None: d.line([(px(a), py(b)) for a, b in zip(x, pred)], fill=BLUE, width=3)
        for a, b in zip(x, app_):
            d.ellipse((px(a) - 3.5, py(b) - 3.5, px(a) + 3.5, py(b) + 3.5), fill=YEL)


TRACK = load_track('at502b'); GROUP = 16
PRIOR, REFIT1, T_CAL, SC1 = LEARN(TRACK, 'M2_refit', 3)
_, REFIT16, T_CAL16, SC_R = LEARN(TRACK, 'M2_refit', 3, GROUP); _, TABLE16, _, SC_T = LEARN(TRACK, 'M3_table', 3, GROUP)
CK, PS = RES['checks'], RES['pass']; TR = np.concatenate(([0.0], np.cumsum(0.5 * (TRACK['t'][1:] - TRACK['t'][:-1]) / 60.0)))
cum = lambda v: np.concatenate(([0.0], np.cumsum(0.5 * (v[1:] + v[:-1]) * np.diff(TRACK['t']) / 60.0)))
CUM_A, CUM_P = cum(TRACK['applied']), cum(REFIT1)


def segment(t0, t1, secs, title, red, blue, labels, part):
    w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True, pred=blue, other=red); w.view.show(); T = w.T; n = int(secs * FPS); speed = (t1 - t0) / secs; i0 = int(np.searchsorted(T['t'], t0))
    for f in range(n):
        t = t0 + (t1 - t0) * f / (n - 1); wide = 0.55 < f / n < 0.68
        i, on = w.update(t, chase_distance=800.0 if wide else 210.0, elevation=40.0 if wide else 15.0, orbit=35.0 if wide else 20.0 * np.sin(f / n * 2 * np.pi))
        app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        d.rounded_rectangle((14, 12, 900, 82), radius=10, fill=PANEL)
        d.text((28, 19), 'CHAPTER 32-R · ' + title, fill='white', font=F(21, True))
        d.text((28, 52), 'Air Tractor 502B (2024), from its recorder · every model here is tested on runs it has not seen', fill=SOFT, font=F(13))
        d.rounded_rectangle((914, 12, 1084, 52), radius=10, fill=(150, 60, 20, 225)); d.text((928, 21), f'{speed:.0f}× faster', fill='white', font=F(17, True))
        d.rounded_rectangle((W - 330, 12, W - 14, 156), radius=10, fill=PANEL)
        d.text((W - 316, 20), f"{T['v'][i]:.0f} m/s  ·  {T['v'][i] * 3.6:.0f} km/h", fill='white', font=F(19, True))
        d.text((W - 316, 52), 'SPRAY ON' if on else 'spray off', fill=(150, 235, 160) if on else (170, 175, 180), font=F(19, True))
        d.text((W - 316, 86), f"reported {T['applied'][i]:4.0f} L/min", fill=YEL, font=F(16, True))
        d.text((W - 316, 110), f"{labels[1]} {blue[i]:4.0f} L/min", fill=BLUE, font=F(16, True))
        m = (T['t'] > t - 24) & (T['t'] <= t)
        flow_chart(d, (14, H - 300, 1000, H - 14), T['t'][m] - t, T['required'][m], T['applied'][m], blue[m], red[m], labels)
        if part == 1:
            va, vp = CUM_A[i] - CUM_A[i0], CUM_P[i] - CUM_P[i0]
            cap = (f"Volume since the test began: reported {va:5.0f} L, predicted {vp:5.0f} L" + (f"  ({100 * (vp / va - 1):+.1f} %)" if va > 50 else ''),
                   f"Over all {len(SC1['n'])} later windows of this replay the model predicts {SC1['volume_total_pct']:+.1f} % too much. Matching volume on the three calibration runs does not remove it.")
        else:
            cap = (f"Both learned from spray windows {GROUP} to {GROUP + 2} instead of the first three.",
                   f"On the windows after those: physical refit {SC_R['rms_pct']:.1f} %, plain table {SC_T['rms_pct']:.1f} % of steady flow. The refit depends more on which runs it is given.")
        d.rounded_rectangle((14, 96, 900, 156), radius=10, fill=PANEL); d.text((28, 104), cap[0], fill='white', font=F(16, True)); d.text((28, 130), cap[1], fill=SOFT, font=F(12))
        mm = w.minimap(t, (270, 270)); ov.alpha_composite(mm, (W - 284, H - 350)); d.text((W - 284, H - 370), 'the job from above (north up)', fill='white', font=F(13, True))
        d.rounded_rectangle((W - 560, H - 62, W - 14, H - 14), radius=8, fill=PANEL)
        d.text((W - 548, H - 56), 'recorded: track, speed, spray flag, flow asked for and flow reported', fill=SOFT, font=F(11))
        d.text((W - 548, H - 38), 'not recorded: bank, pitch, height · scenery invented · aircraft schematic, drawn 2× size', fill=SOFT, font=F(11))
        ff.stdin.write(Image.alpha_composite(img, ov).convert('RGB').tobytes())
    w.view.close()


card([('Chapter 32 said: three spray runs are enough to learn a new aircraft.', 36, 'white', 290), ('A review asked three things. Was every comparison scored on the same runs?', 21, SOFT, 365),
      ('Why does every method predict a little too much volume? Does it matter which three runs?', 21, SOFT, 405), ('The flight is real. The scenery around the treated crop is invented.', 16, (150, 165, 190), 470)], 5.5)
segment(T_CAL + 1.0, T_CAL + 150.0, 22.0, 'LEARNED FROM THE FIRST THREE RUNS', PRIOR, REFIT1, ("other aircraft's model", 'physical refit'), 1)
card([('Now a different three runs.', 40, BLUE, 330), (f'Two models learn from spray windows {GROUP} to {GROUP + 2}: the physical refit and a plain table.', 22, 'white', 405), ('Both are then tested on the runs after those.', 19, SOFT, 455)], 3.5)
T2 = float(TRACK['t'][np.where((TRACK['t'] > T_CAL16 + 1.0) & (np.nan_to_num(TRACK['on']) == 1))[0][0]]) - 6.0      # the next spraying after that group (a ferry leg may come between)
segment(T2, T2 + 150.0, 24.0, 'LEARNED FROM A LATER GROUP OF RUNS', REFIT16, TABLE16, ('physical refit', 'plain table'), 2)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 50), f'Five marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True))
ok = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107)); g1, g2, g3, g4, g5 = (CK[k] for k in ('G1', 'G2', 'G3', 'G4', 'G5'))
rows = [('Three runs are enough, judged on the same 45 runs throughout', PS['G1_three_runs_are_enough'], f"physical refit: {g1['refit_by_k'][0]:.1f} % after one run, {g1['refit_by_k'][2]:.1f} % after three, {g1['refit_by_k'][7]:.1f} % after eight"),
        ('Volume can be kept within 1 % by matching it on the calibration runs', PS['G2_volume_can_be_kept'], f"still {g2['total_pct']:+.1f} %: the first three runs were not over-predicted, the later ones are"),
        ('The result is not an accident of the first three runs', PS['G3_not_an_accident_of_the_first_three_runs'], f"nine groups of three runs: physical refit between {min(g3['refit_by_triple']):.1f} and {max(g3['refit_by_triple']):.1f} % on the same last 25 runs"),
        ('No method beats refitting the physical model', PS['G4_no_method_beats_the_physical_refit'], f"averaged over the nine groups the plain table is ahead: {g4['mean_by_method']['M3_table']:.1f} against {g4['mean_by_method']['M2_refit']:.1f} %"),
        ('Still works with only every third row of the recorder', PS['G5_coarser_still'], f"{g5['full']:.1f} % on the full log, {g5['every_second']:.1f} % with every second row, {g5['every_third']:.1f} % with every third")]
for k, (a_, b_, det) in enumerate(rows):
    y = 135 + 108 * k; v, col = ok(b_); d.text((110, y), a_, fill='white', font=F(24, True)); d.text((110, y + 38), det, fill=SOFT, font=F(18)); d.text((W - 110, y + 10), v, fill=col, font=F(23, True), anchor='ra')
d.text((110, 700), 'Chapter 32 advised refitting the physical model. On other groups of runs a plain table is as good and steadier.', fill=SOFT, font=F(19))
d.text((110, 734), 'One flight of one aircraft; the flow channel is the recorder\'s own. The verdicts of chapter 32 stand as recorded.', fill=SOFT, font=F(19))
for _ in range(12 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
