"""Record the chapter 32 video: the 2024 Air Tractor 502B replayed from its
recorder while a flow model, started with another aircraft's valve behaviour,
learns this one from its first three spray runs. During those runs the red
line (the other aircraft's model) is all there is; afterwards the blue line
is the learned model, on runs it has not seen.

What is data: the track, the spray switch, the flow asked for and the flow
reported. The scenery is invented; the aircraft is a schematic.

usage: xvfb-run -a python launch_files/chap32/record_chap32_video.py out.mp4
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
RES = json.load(open(ROOT / 'water_release' / 'chap32_results.json'))
import runpy
LEARN = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap32' / 'mavsim_chap32.py'), run_name='video')['learned_flow']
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


def flow_chart(d, box, x, req, app_, pred, prior=None, span=24.0, top=520.0):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=10, fill=PANEL)
    d.text((x0 + 14, y0 + 8), 'boom flow (L/min)', fill='white', font=F(15, True))
    for k, (lab, c) in enumerate((('asked for', GREY), ('reported', YEL), ('other aircraft\'s model', (255, 110, 110)), ('learned', BLUE))):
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


TRACK = load_track('at502b'); PRIOR, LEARNED, T_CAL = LEARN(TRACK, 'M2_refit', 3)
S3 = RES['learner_2024']['3']['scores']


def segment(t0, t1, secs, learning):
    w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True, pred=LEARNED, other=PRIOR); w.view.show(); T = w.T; n = int(secs * FPS); speed = (t1 - t0) / secs
    for f in range(n):
        t = t0 + (t1 - t0) * f / (n - 1); wide = 0.55 < f / n < 0.68
        i, on = w.update(t, chase_distance=800.0 if wide else 210.0, elevation=40.0 if wide else 15.0, orbit=35.0 if wide else 20.0 * np.sin(f / n * 2 * np.pi))
        app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        d.rounded_rectangle((14, 12, 900, 82), radius=10, fill=PANEL)
        d.text((28, 19), 'CHAPTER 32 · ' + ('LEARNING: THE FIRST THREE SPRAY RUNS' if learning else 'AFTER LEARNING: RUNS IT HAS NOT SEEN'), fill='white', font=F(21, True))
        d.text((28, 52), 'Air Tractor 502B (2024), from its recorder · the model starts with another aircraft\'s valve behaviour', fill=SOFT, font=F(13))
        d.rounded_rectangle((914, 12, 1084, 52), radius=10, fill=(150, 60, 20, 225)); d.text((928, 21), f'{speed:.0f}× faster', fill='white', font=F(17, True))
        d.rounded_rectangle((W - 330, 12, W - 14, 156), radius=10, fill=PANEL)
        d.text((W - 316, 20), f"{T['v'][i]:.0f} m/s  ·  {T['v'][i] * 3.6:.0f} km/h", fill='white', font=F(19, True))
        d.text((W - 316, 52), 'SPRAY ON' if on else 'spray off', fill=(150, 235, 160) if on else (170, 175, 180), font=F(19, True))
        d.text((W - 316, 86), f"reported {T['applied'][i]:4.0f} L/min", fill=YEL, font=F(16, True))
        d.text((W - 316, 110), (f"learned  {LEARNED[i]:4.0f} L/min" if not learning else f"other a/c {PRIOR[i]:4.0f} L/min"), fill=BLUE if not learning else (255, 110, 110), font=F(16, True))
        m = (T['t'] > t - 24) & (T['t'] <= t)
        flow_chart(d, (14, H - 300, 1000, H - 14), T['t'][m] - t, T['required'][m], T['applied'][m], None if learning else LEARNED[m], PRIOR[m])
        if learning:
            cap = ('The model watches three spray runs.', 'Red: what the other aircraft\'s valve would do. This aircraft opens faster and overshoots; the model has not learned that yet.')
        elif on and T['applied'][i] < 0.8 * T['required'][i]:
            cap = ('Spray just switched on, on a run the model has not seen.', 'Blue, the learned model, now rises with the reported flow; red, the other aircraft\'s, still lags.')
        elif on:
            cap = ('Steady spraying: all models agree here.', 'Steady flow carried over between aircraft already; only start-up and shut-off had to be learned.')
        else:
            cap = ('Spray off: the aircraft turns for the next lane.', f"Over the {RES['learner_2024']['3']['n_eval_windows']} later windows the error fell from {S3['M0_prior']['rms_pct']:.1f} % to {S3['M2_refit']['rms_pct']:.1f} % of steady flow.")
        d.rounded_rectangle((14, 96, 860, 156), radius=10, fill=PANEL); d.text((28, 104), cap[0], fill='white', font=F(16, True)); d.text((28, 130), cap[1], fill=SOFT, font=F(12))
        mm = w.minimap(t, (270, 270)); ov.alpha_composite(mm, (W - 284, H - 350)); d.text((W - 284, H - 370), 'the job from above (north up)', fill='white', font=F(13, True))
        d.rounded_rectangle((W - 560, H - 62, W - 14, H - 14), radius=8, fill=PANEL)
        d.text((W - 548, H - 56), 'recorded: track, speed, spray flag, flow asked for and flow reported', fill=SOFT, font=F(11))
        d.text((W - 548, H - 38), 'not recorded: bank, pitch, height · scenery invented · aircraft schematic, drawn 2× size', fill=SOFT, font=F(11))
        ff.stdin.write(Image.alpha_composite(img, ov).convert('RGB').tobytes())
    w.view.close()


card([('Can a model learn a new aircraft from its first few spray runs?', 38, 'white', 300), ('Every aircraft\'s spray valve opens and shuts a little differently.', 22, SOFT, 375),
      ('A model built on one Air Tractor 502B is given three runs of another, then tested on fifty more.', 19, SOFT, 435), ('The flight is real. The scenery around the treated crop is invented.', 16, (150, 165, 190), 490)], 5.0)
t_first = TRACK['t'][TRACK['runs'][0][0]] - 6
segment(t_first, T_CAL + 1.0, 20.0, True)
card([('Three runs seen. Now the test.', 40, BLUE, 340), ('The physical model\'s six numbers are refitted to those three runs.', 22, 'white', 415), ('Everything after this is on runs the model has not seen.', 19, SOFT, 470)], 3.5)
segment(T_CAL + 1.0, T_CAL + 150.0, 26.0, False)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 60), 'On fifty runs it had not seen (error, % of steady flow)', fill='white', font=F(34, True))
LAB = [('M0_prior', 'the other aircraft\'s model, unchanged'), ('M1_gain', 'gain refitted only'), ('M2_refit', 'physical model refitted'), ('M3_table', 'a plain table, no physics'), ('M4_learned_alone', 'learned, no physics'), ('M5_hybrid', 'hybrid: physics + learned correction')]
for k, (mth, lab) in enumerate(LAB):
    y = 140 + 62 * k; v = S3[mth]['rms_pct']; d.text((110, y), lab, fill='white', font=F(22)); d.rectangle((640, y + 6, 640 + 50 * v, y + 26), fill=(90, 170, 255) if v < 10 else (255, 110, 110)); d.text((650 + 50 * v, y + 2), f'{v:.1f} %', fill=SOFT, font=F(20, True))
ok = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107))
rows = [('Learning from three runs works', None, 'error down from 12.0 % to about 8.6 %, near the 8.1 % floor (though refitting the gain alone did nothing)'),
        ('The hybrid "AI" correction beats refitting the physical model', RES['pass']['F2_hybrid_beats_refit'], '8.7 % against 8.5 %: no; the four full methods cannot be told apart'),
        ('The best method keeps the volume within 1 %', RES['pass']['F4_volume_kept'], 'every method over-predicts volume by 1.2 to 1.9 %')]
for k, (a_, b_, det) in enumerate(rows):
    y = 540 + 88 * k; v, col = ok(b_) if b_ is not None else ('shown', SOFT); d.text((110, y), a_, fill='white', font=F(23, True)); d.text((110, y + 34), det, fill=SOFT, font=F(17)); d.text((W - 110, y + 8), v, fill=col, font=F(22, True), anchor='ra')
d.text((110, 815), 'Six marks were set beforehand; three were met. One flight per aircraft: whether the learning lasts to another day is not tested.', fill=SOFT, font=F(17))
for _ in range(11 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
