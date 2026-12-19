"""Record the chapter 33 video: an aircraft with rotary atomizers flies one long
pass while the conditions are changed under it. First the three new inputs of
the wider surrogate are moved inside what it was trained on (spectrum spread,
number of heads, outer head position) and the band on the ground is blue.
Then the drop size and the wind are pushed outside the trained ranges: the
unsupported-input check names the input and the band turns red. At five
places the spray model itself is run and planted on the ground as posts.

Everything shown is model output: the surrogate copies the spray model, and
neither is evidence about a real field here. The scenery is invented and the
aircraft is a schematic.

usage: xvfb-run -a python launch_files/chap33/record_chap33_video.py out.mp4
"""
import os, sys, json, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np, warnings; warnings.filterwarnings('ignore')
import pyqtgraph as pg
import pyqtgraph.opengl as gl
from pyqtgraph.Qt.QtGui import QImage
from PIL import Image, ImageDraw, ImageFont
from water_release import surrogate as SG
from viewers import farm_world as FW
from viewers.city_world_viewer import transform_from, R_NED_TO_ENU
from tools.rotations import euler_to_rotation
import make_surrogate_runs_wide as MR

out = sys.argv[1]
W, H, FPS = 1600, 900, 25
D = json.load(open(ROOT / 'water_release' / 'chap33_surrogate.json')); RES = json.load(open(ROOT / 'water_release' / 'chap33_results.json'))
SUR = SG.Surrogate.from_json(D['coverage']); BOUNDS = np.array(D['bounds']); LEV = np.array(D['levels'])
LABELS = ['wing span', 'mass', 'airspeed', 'height', 'wind speed', 'angle to the wind', 'median drop size', 'humidity', 'temperature', 'spectrum spread', 'rotary heads', 'outer head at']
UNITS = ['m', 'kg', 'm/s', 'm', 'm/s', '°', 'µm', '%', '°C', '', '', '']
NAMES = dict(zip(SG.INPUTS_WIDE, LABELS))
BASE = np.array([17.7, 4200.0, 50.0, 3.5, 1.5, 7.5, 200.0, 80.0, 12.0, 2.0, 6.0, 0.60])
# (seconds, input moved, from, to, what to say)
PHASES = [(8, 9, 2.0, 4.5, 'new input 1: how wide the drop-size spectrum is, at the same median'), (7, 10, 6.0, 14.0, 'new input 2: the number of rotary heads, from 6 to 14'),
          (7, 11, 0.60, 0.90, 'new input 3: how far out on the wing the outermost head sits'), (9, 6, 200.0, 55.0, 'finer and finer drops: below 100 µm the surrogate was never trained'),
          (4, 6, 55.0, 200.0, 'back inside the trained range'), (9, 4, 1.5, 7.5, 'more and more wind: above 5 m/s the surrogate was never trained')]
U = BASE[2]; T_TOTAL = sum(p[0] for p in PHASES); LEN = U * T_TOTAL + 200
REACH = 0.7                                                     # the bars of the panel show this share of each range beyond it


def inputs_at(t):
    x = BASE.copy(); t0 = 0.0; k_now = None; say = ''
    for secs, k, a, b, txt in PHASES:
        if t >= t0 + secs:
            x[k] = b
        elif t >= t0:
            x[k] = a + (b - a) * (t - t0) / secs; k_now = k; say = txt
        t0 += secs
    x[10] = 2 * round(x[10] / 2)
    return x, k_now, say


print('surrogate along the track', flush=True)
ts = np.arange(0.0, T_TOTAL + 1e-9, 0.2); XS = np.array([inputs_at(t)[0] for t in ts]); WHY = [SG.unsupported(x, BOUNDS) for x in XS]; BAD = np.array([bool(w) for w in WHY])
QM, QD = SUR.predict(XS, 300, seed=1); QM = np.maximum.accumulate(QM, axis=1); Wm, Cm = SG.width_and_centre(QM); Wd = SG.width_and_centre(QD)[0]
i05, i10, i25, i50, i75, i90, i95 = (int(np.argmin(np.abs(LEV - v))) for v in (0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95))
CHECK_T = [7.0, 21.0, 28.5, 30.5, 43.5]
print('five physics runs for the comparison', flush=True)
CHECK = [(t, np.array(MR.physics(inputs_at(t)[0], seed=5)['q_cov'])) for t in CHECK_T]
for t, q in CHECK:
    j = int(round(t / 0.2)); print('  t %.1f  %s  surrogate W80 %.1f  physics %.1f' % (t, 'outside' if BAD[j] else 'inside', Wm[j], q[i90] - q[i10]), flush=True)

app = pg.QtWidgets.QApplication([])
view = gl.GLViewWidget(); view.resize(W, H); view.setBackgroundColor((168, 200, 226)); view.opts['fov'] = 50
n_ = 400; T = dict(x=np.linspace(-150, LEN + 150, n_), y=np.full(n_, 20.0), on=np.ones(n_), dirn=np.full(n_, 90.0), width=190.0)
FW.add_sky(view, (LEN / 2, 0.0)); FW.add_ground(view, T, margin=1200.0)
view.addItem(gl.GLLinePlotItem(pos=np.array([[-100, 0, 0.3], [LEN + 100, 0, 0.3]]), color=(1, 1, 1, 0.55), width=1.5))
xs_track = U * ts


def band(lo, hi, blue, red, z):
    """a strip on the ground between two quantile positions, along the whole track; a red mesh where the inputs are unsupported"""
    q = []; bad = []
    for k in range(len(ts) - 1):
        P = np.array([(xs_track[k], QM[k, lo], z), (xs_track[k + 1], QM[k + 1, lo], z), (xs_track[k + 1], QM[k + 1, hi], z), (xs_track[k], QM[k, hi], z)])
        q += [P[[0, 1, 2]], P[[0, 2, 3]]]; bad += [BAD[k]] * 2
    its = []
    for col in (blue, red):
        it = gl.GLMeshItem(vertexes=np.array(q)[:2], color=col, smooth=False, shader=None, glOptions='translucent'); view.addItem(it); its.append(it)
    return its, np.array(q), np.array(bad)


BANDS = [band(i05, i95, (0.55, 0.80, 1.0, 0.30), (1.0, 0.62, 0.55, 0.30), 0.40), band(i10, i90, (0.35, 0.65, 1.0, 0.40), (1.0, 0.40, 0.32, 0.42), 0.55), band(i25, i75, (0.15, 0.45, 0.95, 0.55), (0.92, 0.18, 0.15, 0.58), 0.70)]
posts = []
for tc, q in CHECK:
    xc = U * tc; seg = []
    for v, hgt in ((q[i10], 12.0), (q[i50], 18.0), (q[i90], 12.0)):
        seg += [(xc, v, 0.0), (xc, v, hgt)]
    it = gl.GLLinePlotItem(pos=np.array(seg), mode='lines', color=(1.0, 0.85, 0.15, 1), width=6); it.setVisible(False); view.addItem(it); posts.append((tc, it, q))
plane, body = FW.aircraft_item('m18b'); view.addItem(plane)
shadow = gl.GLMeshItem(vertexes=np.zeros((1, 3, 3)), color=(0, 0, 0, 0.33), smooth=False, shader=None, glOptions='translucent'); view.addItem(shadow)
mist = gl.GLScatterPlotItem(pos=np.zeros((1, 3)), size=0.8, color=(1, 1, 1, 0.3), pxMode=False); mist.setGLOptions('translucent'); view.addItem(mist)
Rb = R_NED_TO_ENU @ euler_to_rotation(0.0, 0.0, np.pi / 2); rng = np.random.default_rng(1)
view.show()
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
PANEL = (8, 18, 10, 205); SOFT = (212, 230, 214); RED = (255, 120, 105); GREEN = (120, 225, 150)
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                       '-crf', '24', '-preset', 'slow', '-movflags', '+faststart', out], stdin=subprocess.PIPE)


def grab():
    im = view.grabFramebuffer().convertToFormat(QImage.Format_RGB888)
    a = np.frombuffer(im.constBits().asstring(im.sizeInBytes()), np.uint8).reshape(im.height(), im.bytesPerLine())
    return Image.fromarray(a[:, :im.width() * 3].reshape(im.height(), im.width(), 3).copy()).resize((W, H))


def card(lines, secs):
    im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im)
    for txt, size, col, y in lines:
        d.text((W / 2, y), txt, fill=col, font=F(size, size >= 30), anchor='mm')
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


def plain(why):
    """the check's reason with the input's everyday name"""
    for n, lab in NAMES.items(): why = why.replace(n, lab)
    return why


def hud(img, t, x, k_now, say, check):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); j = int(np.clip(round(t / 0.2), 0, len(ts) - 1)); why = SG.unsupported(x, BOUNDS)
    d.rounded_rectangle((14, 12, 900, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 33 · A SURROGATE THAT SAYS WHEN IT IS ASKED TOO MUCH', fill='white', font=F(21, True))
    d.text((28, 52), 'the band on the ground is predicted at once from twelve inputs; blue inside what it was trained on, red outside', fill=SOFT, font=F(13))
    x0, y0 = 14, 96; d.rounded_rectangle((x0, y0, x0 + 400, y0 + 340), radius=10, fill=PANEL); d.text((x0 + 12, y0 + 8), 'twelve inputs · green bar: the trained range', fill='white', font=F(12, True))
    for k in range(12):
        yy = y0 + 34 + 25 * k; lo, hi = BOUNDS[k]; fr = (x[k] - lo) / (hi - lo); outside = fr < -1e-9 or fr > 1 + 1e-9; col = RED if outside else ((255, 215, 80) if k == k_now else SOFT)
        if k == 9: d.line((x0 + 8, yy - 5, x0 + 392, yy - 5), fill=(90, 110, 95))
        px = lambda f: x0 + 150 + 130 * (np.clip(f, -REACH, 1 + REACH) + REACH) / (1 + 2 * REACH)
        d.text((x0 + 12, yy), LABELS[k] + (' (new)' if k >= 9 else ''), fill=col, font=F(12)); d.rectangle((x0 + 150, yy + 6, x0 + 280, yy + 9), fill=(70, 86, 74)); d.rectangle((px(0), yy + 4, px(1), yy + 11), fill=(70, 160, 95))
        d.rectangle((px(fr) - 3, yy, px(fr) + 3, yy + 15), fill=col)
        d.text((x0 + 292, yy), (f'{x[k]:.0f} {UNITS[k]}' if hi > 20 or k == 10 else f'{x[k]:.2f}' if k == 11 else f'{x[k]:.1f} {UNITS[k]}') + ('  OUT' if outside else ''), fill=col, font=F(12))
    d.rounded_rectangle((W - 420, 12, W - 14, 128), radius=10, fill=PANEL)
    d.text((W - 406, 20), f'width of the band (W80)  {Wm[j]:.0f} m', fill=RED if why else 'white', font=F(19, True))
    d.text((W - 406, 50), f'surrogate\'s own 90 % range: {np.quantile(Wd[:, j], 0.05):.0f} to {np.quantile(Wd[:, j], 0.95):.0f} m', fill=SOFT, font=F(14))
    d.text((W - 406, 76), f'centre {Cm[j]:+.1f} m from the flight line', fill=SOFT, font=F(14)); d.text((W - 406, 100), f"an answer in {1e3 * RES['seconds_per_prediction']:.1f} ms", fill=(150, 205, 255), font=F(13))
    if why:
        d.rounded_rectangle((430, 96, W - 440, 168), radius=10, fill=(120, 18, 14, 235)); d.text(((430 + W - 440) / 2, 118), 'NOT SUPPORTED', fill='white', font=F(22, True), anchor='mm')
        d.text(((430 + W - 440) / 2, 148), plain(why[0]), fill=(255, 225, 220), font=F(15), anchor='mm')
    else:
        d.rounded_rectangle((430, 96, W - 440, 134), radius=10, fill=(14, 84, 44, 225)); d.text(((430 + W - 440) / 2, 115), 'supported: every input is inside the trained ranges', fill='white', font=F(15, True), anchor='mm')
    d.rounded_rectangle((14, H - 92, 1010, H - 14), radius=10, fill=PANEL)
    if check is None:
        d.text((28, H - 84), say, fill='white', font=F(20, True)); d.text((28, H - 52), 'trained on 600 runs of the spray model; it never saw this pass', fill=SOFT, font=F(14))
    else:
        tc, q = check; jc = int(round(tc / 0.2)); wp = q[i90] - q[i10]
        d.text((28, H - 84), f'check: the spray model run at this spot gives {wp:.0f} m; the surrogate said {Wm[jc]:.0f} m', fill='white', font=F(20, True))
        d.text((28, H - 52), 'yellow posts: where the spray model puts the 10 %, 50 % and 90 % points' + (' · here the inputs are outside the trained ranges' if BAD[jc] else ' · here the inputs are inside the trained ranges'), fill=RED if BAD[jc] else SOFT, font=F(14))
    d.rounded_rectangle((W - 560, H - 62, W - 14, H - 14), radius=8, fill=PANEL)
    d.text((W - 548, H - 56), 'all of this is model output: the surrogate copies the spray model, faults included', fill=SOFT, font=F(11))
    d.text((W - 548, H - 38), 'invented: the scenery · the aircraft is a schematic · no field data in this video', fill=SOFT, font=F(11))
    return Image.alpha_composite(img.convert('RGBA'), im).convert('RGB')


card([('A fast copy of the spray model, now for more kinds of sprayer', 38, 'white', 270), ('Chapter 29 knew one shape of drop-size spectrum and one layout of ten rotary heads.', 21, SOFT, 345),
      ('This one also takes the spread of the spectrum, the number of heads and where the outermost head sits.', 20, SOFT, 395),
      ('And when it is asked about something it was not trained on, it says so instead of answering quietly.', 20, (255, 215, 80), 445),
      ('It copies the model, faults included. It is a tool for exploring, not evidence about a field.', 16, (150, 165, 190), 505)], 7.0)
cam = None; t = 0.0
while t < T_TOTAL:
    x, k_now, say = inputs_at(t); xp = U * t; pos = np.array([xp, 0.0, x[3] + 1.5])
    plane.setTransform(transform_from(Rb, pos)); tri = body @ Rb.T + pos; tri[:, :, 2] = 0.9; shadow.setMeshData(vertexes=tri)
    j = int(np.searchsorted(ts, t))
    for its, q, bad in BANDS:
        for it, sel in zip(its, (~bad[:2 * j], bad[:2 * j])):
            if sel.any(): it.setMeshData(vertexes=q[:2 * j][sel], smooth=False)
            it.setVisible(bool(sel.any()))
    m = 600; back = rng.random(m) * 80; side = (rng.random(m) - 0.5) * (2 * x[11] * x[0] / 2 + 0.15 * back)
    mist.setData(pos=np.column_stack((xp - back, side + back / 80 * (Cm[min(j, len(ts) - 1)]), np.clip(x[3] - back * 0.05 - rng.random(m) * 0.8, 0.2, None))))
    check = None
    for tc, it, q in posts:
        it.setVisible(t >= tc)
        if tc + 0.4 <= t < tc + (1.9 if tc == CHECK_T[2] else 3.4): check = (tc, q)
    tgt = np.array([xp - 60, 12.0, 3.0, 210.0, 24.0, 196.0]) if check is None else np.array([xp - 40, 12.0, 3.0, 230.0, 30.0, 200.0])
    cam = tgt.copy() if cam is None else cam + 0.08 * (tgt - cam)
    view.opts['center'] = pg.Vector(*cam[:3]); view.opts['distance'] = cam[3]; view.opts['elevation'] = cam[4]; view.opts['azimuth'] = cam[5]
    app.processEvents(); ff.stdin.write(hud(grab(), t, x, k_now, say, check).tobytes())
    t += 1.0 / FPS
ok = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107))
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 60), 'Judged on runs of the spray model it never saw', fill='white', font=F(36, True))
T_, O_, P_ = RES['test'], RES['outside'], RES['pass']
rows = [('Width within 10 % of the spray model, 80 new runs inside the ranges', P_['X1_width'], f"{100 * T_['within_10pct']:.0f} % of the runs (mark: 80 %)"),
        ('Centre within 1.5 m', P_['X2_centre'], f"{100 * T_['centre_within_1p5m']:.0f} % of the runs (mark: 80 %)"),
        ('Its 90 % error bars hold about 90 % of the time', P_['X3_error_bars'], f"they held on {100 * T_['interval_90_contains']:.0f} % of the runs"),
        ('Measured spectra and another head layout (long runs of chapter 28c-R)', P_['X4_measured_spectra_and_layouts'], f"within 10 % on {RES['measured_spectra']['count_within_10pct']} of 8 and {RES['king_layout']['count_within_10pct']} of 8 (mark: 6 each)"),
        ('The check flags every run with an input outside, and almost none inside', P_['X5_flags'], f"flagged {RES['flags']['outside_flagged']} of 40 outside and {RES['flags']['test_flagged']} of 80 inside"),
        ('Error bars still hold when an input is outside', P_['X6_error_bars_outside'], f"they held on {100 * O_['interval_90_contains']:.0f} % of 40 such runs (mark: 70 %); width within 10 % on {100 * O_['within_10pct']:.0f} %"),
        ('Nothing lost on the test runs of chapter 29', P_['X7_nothing_lost'], f"within 10 % on {100 * RES['old_test_runs']['within_10pct']:.0f} % of 60 runs (mark: 80 %)")]
for k, (a, b, det) in enumerate(rows):
    y = 140 + 84 * k; v, col = ok(b); d.text((110, y), a, fill='white', font=F(23, True)); d.text((110, y + 34), det, fill=SOFT, font=F(17)); d.text((W - 110, y + 10), v, fill=col, font=F(22, True), anchor='ra')
d.text((110, 760), 'The check knows which inputs it was trained on. It cannot know whether the spray model itself is right for the case.', fill=SOFT, font=F(18))
for _ in range(10 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
