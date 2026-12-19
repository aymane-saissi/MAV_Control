"""Record the chapter 29 video: an aircraft with rotary atomizers flies one long
pass while the conditions are changed under it (wind, drop size, angle to the
wind, height). The band of deposit laid on the ground behind it is drawn from
the surrogate, which answers at once; at four places the spray model itself
is run and its answer is planted on the ground as posts, to compare.

Everything shown is model output: the surrogate copies the spray model, and
neither is evidence about a real field here. The scenery is invented and the
aircraft is a schematic.

usage: xvfb-run -a python launch_files/chap29/record_chap29_video.py out.mp4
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
import make_surrogate_runs as MR

out = sys.argv[1]
W, H, FPS = 1600, 900, 25
D = json.load(open(ROOT / 'water_release' / 'chap29_surrogate.json')); RES = json.load(open(ROOT / 'water_release' / 'chap29_results.json'))
SUR = SG.Surrogate.from_json(D['coverage']); BOUNDS = np.array(D['bounds']); LEV = np.array(D['levels'])
LABELS = ['wing span', 'mass', 'airspeed', 'height', 'wind speed', 'angle to the wind', 'median drop size', 'humidity', 'temperature']
UNITS = ['m', 'kg', 'm/s', 'm', 'm/s', '°', 'µm', '%', '°C']
BASE = np.array([17.7, 4200.0, 50.0, 3.0, 0.5, 0.0, 300.0, 80.0, 12.0])
BASE[5] = 7.5
# (seconds, input moved, from, to, what to say)
PHASES = [(11, 4, 0.5, 4.0, 'more wind: the deposit is carried to one side and smeared out'), (11, 6, 300.0, 120.0, 'finer drops: they hang longer, so the band widens and moves further'),
          (10, 5, 7.5, 15.0, 'flying further off the wind: more of it blows across the track'), (8, 3, 3.0, 5.0, 'flying higher: more time to drift before the spray lands')]
HOLD = {}                                                       # each moved input stays where its sweep ended
U = BASE[2]; T_TOTAL = sum(p[0] for p in PHASES); LEN = U * T_TOTAL + 200


def inputs_at(t):
    x = BASE.copy(); t0 = 0.0; k_now = None
    for secs, k, a, b, _ in PHASES:
        if t >= t0 + secs:
            x[k] = HOLD.get(k, b)
        elif t >= t0:
            x[k] = a + (b - a) * (t - t0) / secs; k_now = k
        t0 += secs
    return x, k_now


print('surrogate along the track', flush=True)
ts = np.arange(0.0, T_TOTAL + 1e-9, 0.2); XS = np.array([inputs_at(t)[0] for t in ts])
QM, QD = SUR.predict(XS, 300, seed=1); Wm, Cm = SG.width_and_centre(QM); Wd = SG.width_and_centre(QD)[0]
i05, i10, i25, i50, i75, i90, i95 = (int(np.argmin(np.abs(LEV - v))) for v in (0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95))
E10 = np.quantile(QD[:, :, i10], [0.05, 0.95], axis=0); E90 = np.quantile(QD[:, :, i90], [0.05, 0.95], axis=0)
CHECK_T = [8.0, 19.0, 29.0, 37.0]
print('four physics runs for the comparison', flush=True)
CHECK = [(t, np.array(MR.physics(inputs_at(t)[0], seed=5)['q_cov'])) for t in CHECK_T]

app = pg.QtWidgets.QApplication([])
view = gl.GLViewWidget(); view.resize(W, H); view.setBackgroundColor((168, 200, 226)); view.opts['fov'] = 50
n_ = 400; T = dict(x=np.linspace(-150, LEN + 150, n_), y=np.full(n_, 20.0), on=np.ones(n_), dirn=np.full(n_, 90.0), width=190.0)
FW.add_sky(view, (LEN / 2, 0.0)); FW.add_ground(view, T, margin=1200.0)
view.addItem(gl.GLLinePlotItem(pos=np.array([[-100, 0, 0.3], [LEN + 100, 0, 0.3]]), color=(1, 1, 1, 0.55), width=1.5))
xs_track = U * ts


def band(lo, hi, col, z=0.4):
    """a strip on the ground between two quantile positions, along the whole track"""
    q = []
    for k in range(len(ts) - 1):
        P = np.array([(xs_track[k], QM[k, lo], z), (xs_track[k + 1], QM[k + 1, lo], z), (xs_track[k + 1], QM[k + 1, hi], z), (xs_track[k], QM[k, hi], z)])
        q += [P[[0, 1, 2]], P[[0, 2, 3]]]
    it = gl.GLMeshItem(vertexes=np.array(q)[:2], color=col, smooth=False, shader=None, glOptions='translucent'); view.addItem(it)
    return it, np.array(q)


BANDS = [band(i05, i95, (0.55, 0.80, 1.0, 0.30), 0.40), band(i10, i90, (0.35, 0.65, 1.0, 0.40), 0.55), band(i25, i75, (0.15, 0.45, 0.95, 0.55), 0.70)]
edges = [gl.GLLinePlotItem(pos=np.zeros((2, 3)), color=(1, 1, 1, 0.9), width=1.2, antialias=True) for _ in range(4)]
for e in edges: view.addItem(e)
EDGE_Y = [E10[0], E10[1], E90[0], E90[1]]
posts = []
for tc, q in CHECK:
    xc = U * tc; seg = []
    for v, hgt in ((q[i10], 12.0), (q[i50], 18.0), (q[i90], 12.0)):
        seg += [(xc, v, 0.0), (xc, v, hgt)]
    it = gl.GLLinePlotItem(pos=np.array(seg), mode='lines', color=(1.0, 0.85, 0.15, 1), width=6); it.setVisible(False); view.addItem(it); posts.append((tc, it))
plane, body = FW.aircraft_item('m18b'); view.addItem(plane)
shadow = gl.GLMeshItem(vertexes=np.zeros((1, 3, 3)), color=(0, 0, 0, 0.33), smooth=False, shader=None, glOptions='translucent'); view.addItem(shadow)
mist = gl.GLScatterPlotItem(pos=np.zeros((1, 3)), size=0.8, color=(1, 1, 1, 0.3), pxMode=False); mist.setGLOptions('translucent'); view.addItem(mist)
Rb = R_NED_TO_ENU @ euler_to_rotation(0.0, 0.0, np.pi / 2); rng = np.random.default_rng(1)
view.show()
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
PANEL = (8, 18, 10, 205); SOFT = (212, 230, 214)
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


def hud(img, t, x, k_now, say, check_now):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); j = int(np.clip(round(t / 0.2), 0, len(ts) - 1))
    d.rounded_rectangle((14, 12, 900, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 29 · A SURROGATE OF THE SPRAY MODEL', fill='white', font=F(21, True))
    d.text((28, 52), 'the band on the ground is predicted at once as the conditions change; the spray model would need a minute for each', fill=SOFT, font=F(13))
    x0, y0 = 14, 96; d.rounded_rectangle((x0, y0, x0 + 390, y0 + 262), radius=10, fill=PANEL); d.text((x0 + 12, y0 + 8), 'conditions (the one in yellow is being changed)', fill='white', font=F(12, True))
    for k in range(9):
        yy = y0 + 34 + 25 * k; col = (255, 215, 80) if k == k_now else SOFT; fr = (x[k] - BOUNDS[k, 0]) / (BOUNDS[k, 1] - BOUNDS[k, 0])
        d.text((x0 + 12, yy), LABELS[k], fill=col, font=F(12)); d.rectangle((x0 + 150, yy + 5, x0 + 290, yy + 10), fill=(70, 86, 74)); d.rectangle((x0 + 150 + 140 * fr - 3, yy, x0 + 150 + 140 * fr + 3, yy + 15), fill=col)
        d.text((x0 + 300, yy), f'{x[k]:.0f} {UNITS[k]}' if BOUNDS[k, 1] > 20 else f'{x[k]:.1f} {UNITS[k]}', fill=col, font=F(12))
    d.rounded_rectangle((W - 420, 12, W - 14, 150), radius=10, fill=PANEL)
    d.text((W - 406, 20), f'width of the band (W80)  {Wm[j]:.0f} m', fill='white', font=F(19, True))
    d.text((W - 406, 50), f'surrogate\'s own 90 % range: {np.quantile(Wd[:, j], 0.05):.0f} to {np.quantile(Wd[:, j], 0.95):.0f} m', fill=SOFT, font=F(14))
    d.text((W - 406, 76), f'centre {Cm[j]:+.1f} m from the flight line', fill=SOFT, font=F(14))
    d.text((W - 406, 104), f"surrogate: {1e3 * RES['seconds_per_prediction']:.2f} ms an answer", fill=(150, 205, 255), font=F(14, True)); d.text((W - 406, 124), f"spray model: {RES['physics_seconds_mean_test']:.0f} s a run", fill=SOFT, font=F(14))
    yl = y0 + 276; d.rounded_rectangle((x0, yl, x0 + 390, yl + 112), radius=10, fill=PANEL)
    for i, (c, lab) in enumerate((((60, 120, 240), 'middle half of the deposit'), ((110, 170, 255), 'middle 80 % (the width quoted)'), ((170, 210, 255), 'middle 90 %'), ((255, 255, 255), 'white lines: where the 80 % edges may lie'))):
        d.rectangle((x0 + 12, yl + 12 + 24 * i, x0 + 36, yl + 26 + 24 * i), fill=c); d.text((x0 + 46, yl + 11 + 24 * i), lab, fill=SOFT, font=F(12))
    d.rounded_rectangle((14, H - 92, 1010, H - 14), radius=10, fill=PANEL)
    d.text((28, H - 84), say if not check_now else 'check: the spray model itself, run at this spot', fill='white', font=F(20, True))
    d.text((28, H - 52), 'the surrogate was trained on 240 runs of the spray model and never saw this pass' if not check_now else
           'yellow posts: where the spray model puts the 10 %, 50 % and 90 % points. They should stand on the band\'s edges and middle', fill=SOFT, font=F(14))
    d.rounded_rectangle((W - 560, H - 62, W - 14, H - 14), radius=8, fill=PANEL)
    d.text((W - 548, H - 56), 'all of this is model output: the surrogate copies the spray model, faults included', fill=SOFT, font=F(11))
    d.text((W - 548, H - 38), 'invented: the scenery · the aircraft is a schematic · no field data in this video', fill=SOFT, font=F(11))
    return Image.alpha_composite(img.convert('RGBA'), im).convert('RGB')


c = RES['coverage']
card([('A copy of the spray model that answers at once', 40, 'white', 290), ('The spray model follows tens of thousands of drops and takes up to minutes for one pass.', 21, SOFT, 365),
      ('A surrogate, trained on 240 of its runs, gives the same band in under a millisecond, with its own error bars.', 19, SOFT, 425),
      ('It copies the model, faults included. It is a tool for exploring, not evidence about a field.', 16, (150, 165, 190), 480)], 6.0)
cam = None; t = 0.0
while t < T_TOTAL:
    x, k_now = inputs_at(t); xp = U * t; pos = np.array([xp, 0.0, x[3] + 1.5])
    plane.setTransform(transform_from(Rb, pos)); tri = body @ Rb.T + pos; tri[:, :, 2] = 0.9; shadow.setMeshData(vertexes=tri)
    j = int(np.searchsorted(ts, t))
    for it, q in BANDS:
        if j >= 1: it.setMeshData(vertexes=q[:2 * j], smooth=False)
        it.setVisible(j >= 1)
    for e, yy in zip(edges, EDGE_Y):
        if j >= 2: e.setData(pos=np.column_stack((xs_track[:j], yy[:j], np.full(j, 0.85))))
    m = 600; back = rng.random(m) * 80; side = (rng.random(m) - 0.5) * (0.75 * x[0] + 0.15 * back)
    mist.setData(pos=np.column_stack((xp - back, side + back / 80 * (Cm[min(j, len(ts) - 1)]), np.clip(x[3] - back * 0.05 - rng.random(m) * 0.8, 0.2, None))))
    check_now = False
    for tc, it in posts:
        it.setVisible(t >= tc); check_now |= tc + 0.6 <= t < tc + 3.6
    say = [p[4] for p in PHASES if p[1] == k_now][0] if k_now is not None else ''
    s = t / T_TOTAL
    tgt = np.array([xp - 60, 12.0, 3.0, 210.0, 24.0, 196.0]) if not check_now else np.array([xp - 40, 12.0, 3.0, 230.0, 30.0, 200.0])
    cam = tgt.copy() if cam is None else cam + 0.08 * (tgt - cam)
    view.opts['center'] = pg.Vector(*cam[:3]); view.opts['distance'] = cam[3]; view.opts['elevation'] = cam[4]; view.opts['azimuth'] = cam[5]
    app.processEvents(); ff.stdin.write(hud(grab(), t, x, k_now, say, check_now).tobytes())
    t += 1.0 / FPS
ok = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107))
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 70), 'Judged on 60 runs of the spray model it never saw', fill='white', font=F(36, True))
rows = [('Width within 10 % of the spray model', RES['pass']['E1_width'], f"{100 * c['width_within_10pct']:.0f} % of the runs (mark: 80 %)"),
        ('Centre within 1.5 m', RES['pass']['E2_centre'], f"{100 * c['centre_within_1p5m']:.0f} % of the runs (mark: 80 %)"),
        ('Its 90 % error bars hold about 90 % of the time', RES['pass']['E4_honest_error_bars'], f"they held on {100 * c['interval_90_contains']:.0f} % of the runs"),
        ('Better than two simple predictors', RES['pass']['E5_better_than_simple'], f"width error {c['rms_width_m']['surrogate']:.1f} m against {c['rms_width_m']['nearest_run']:.1f} and {c['rms_width_m']['ridge']:.1f} m"),
        ('Same answer as the long runs on the eight field passes', RES['pass']['E6_higher_fidelity'] and RES['pass']['E7_same_conclusion'], f"within 10 % on {RES['field_passes']['against_physics']['1']['within_10pct']} of 8 passes"),
        ('Speed', RES['pass']['E8_speed'], f"{RES['speed_up']:,.0f} times faster")]
for k, (a, b, det) in enumerate(rows):
    y = 160 + 92 * k; v, col = ok(b); d.text((110, y), a, fill='white', font=F(24, True)); d.text((110, y + 36), det, fill=SOFT, font=F(17)); d.text((W - 110, y + 10), v, fill=col, font=F(22, True), anchor='ra')
d.text((110, 740), 'A fast copy of a model inherits the model\'s faults. It makes searching the unknown inputs possible; it validates nothing.', fill=SOFT, font=F(18))
for _ in range(9 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
