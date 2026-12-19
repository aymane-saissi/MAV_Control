"""Record the chapter 30 video: one field pass of the PZL M-18B (Zhang et al.
2015, pass 2) explained two ways that the cards can hardly tell apart: more
crosswind with the aircraft less far off the middle card, or less crosswind
with the aircraft further off. Then what the cards say about drop size,
and why that answer is not to be trusted.

What is data: the cards. Everything else is model output through the
surrogate of chapter 29. The scenery is invented; the aircraft is a schematic.

usage: xvfb-run -a python launch_files/chap30/record_chap30_video.py out.mp4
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
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from water_release import surrogate as SG, infer_inputs as IN
from viewers import farm_world as FW
from viewers.city_world_viewer import transform_from, R_NED_TO_ENU
from tools.rotations import euler_to_rotation
import test_inference as TI

out = sys.argv[1]
SCR = Path(os.environ.get('TMPDIR', '/tmp'))
W, H, FPS = 1600, 900, 25
RES = json.load(open(ROOT / 'water_release' / 'chap30_results.json'))
PID = 'M18B_2'; V = RES['passes'][PID]; ST = np.array(V['stations']); CARDS = np.array(V['cards'])
DS = RES['drop_size']['M-18B']; D0 = DS['median']; SIGMA = RES['scatter']['median']
PG = IN.quantile_grid(TI.SUR, TI.known_inputs(PID)); iD = int(np.argmin(np.abs(IN.D_GRID - D0)))
centre = lambda ang: float(PG[iD, int(round(ang / 0.5)), 1:-1].mean())
STORIES = []
PASS = IN.Pass(TI.SUR, TI.known_inputs(PID), ST, CARDS); iS = int(np.argmin(np.abs(IN.SIG - SIGMA)))
for ang, name in ((15.0, 'more crosswind, flown less far off the middle card'), (5.0, 'less crosswind, flown further off the middle card')):
    j = int(np.where(IN.ANG == ang)[0][0]); k = int(np.argmax(PASS.L[iD, j, :, iS])); off = float(IN.OFF[k]); P = PG[iD, int(round(ang / 0.5))]     # the offset that fits best at this angle
    sh = IN.cell_shares(P, ST, 1.0, off); ll, A = IN.loglik(CARDS, sh[None], IN.SIG[iS])
    STORIES.append(dict(angle=ang, offset=off, P=P, pred=A[0] * sh, ll=float(ll[0]), name=name))
U, HEIGHT, PASS_LEN, XM, SPAN = 50.0, 5.0, 360.0, 200.0, 17.7

app = pg.QtWidgets.QApplication([])
view = gl.GLViewWidget(); view.resize(W, H); view.setBackgroundColor((168, 200, 226)); view.opts['fov'] = 50
n_ = 200; T = dict(x=np.linspace(-150, PASS_LEN + 150, n_), y=np.full(n_, 5.0), on=np.ones(n_), dirn=np.full(n_, 90.0), width=140.0)
FW.add_sky(view, (XM, 0.0)); FW.add_ground(view, T, margin=1300.0, res=2.0)
cards = np.column_stack((np.full(len(ST), XM), ST, np.full(len(ST), 0.6)))
view.addItem(gl.GLScatterPlotItem(pos=cards, size=1.1, color=(1, 1, 0.85, 1), pxMode=False))
poles = np.empty((2 * len(ST), 3)); poles[0::2] = cards * [1, 1, 0]; poles[1::2] = cards
view.addItem(gl.GLLinePlotItem(pos=poles, mode='lines', color=(0.9, 0.9, 0.85, 0.9), width=1.5))
mid = gl.GLLinePlotItem(pos=np.array([[XM, 0, 0.0], [XM, 0, 14.0]]), color=(1, 1, 1, 1), width=3); view.addItem(mid); view.addItem(gl.GLTextItem(pos=(XM, 0, 15.0), text='middle card', color=(255, 255, 255, 255)))
K = 2.2
bar_meas = gl.GLLinePlotItem(pos=np.zeros((2, 3)), mode='lines', color=(0.95, 0.95, 0.95, 1), width=7); view.addItem(bar_meas)
bar_pred = [gl.GLLinePlotItem(pos=np.zeros((2, 3)), mode='lines', color=c, width=6) for c in ((1.0, 0.55, 0.15, 1), (0.35, 0.75, 1.0, 1))]
for b in bar_pred: view.addItem(b)
track = [gl.GLLinePlotItem(pos=np.zeros((2, 3)), color=c, width=2.5) for c in ((1.0, 0.55, 0.15, 0.9), (0.35, 0.75, 1.0, 0.9))]
for t_ in track: view.addItem(t_)
bands = [gl.GLMeshItem(vertexes=np.zeros((1, 3, 3)), color=c, smooth=False, shader=None, glOptions='translucent') for c in ((1.0, 0.60, 0.20, 0.40), (0.35, 0.70, 1.0, 0.40))]
for b in bands: b.setVisible(False); view.addItem(b)
plane, body = FW.aircraft_item('m18b'); view.addItem(plane)
shadow = gl.GLMeshItem(vertexes=np.zeros((1, 3, 3)), color=(0, 0, 0, 0.33), smooth=False, shader=None, glOptions='translucent'); view.addItem(shadow)
mist = gl.GLScatterPlotItem(pos=np.zeros((1, 3)), size=0.8, color=(1, 1, 1, 0.3), pxMode=False); mist.setGLOptions('translucent'); view.addItem(mist)
Rb = R_NED_TO_ENU @ euler_to_rotation(0.0, 0.0, np.pi / 2); rng = np.random.default_rng(1)
view.show()
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
PANEL = (8, 18, 10, 205); SOFT = (212, 230, 214); ORANGE = (255, 150, 50); BLUE = (100, 190, 255)
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                       '-crf', '24', '-preset', 'slow', '-movflags', '+faststart', out], stdin=subprocess.PIPE)


def grab():
    im = view.grabFramebuffer().convertToFormat(QImage.Format_RGB888)
    a = np.frombuffer(im.constBits().asstring(im.sizeInBytes()), np.uint8).reshape(im.height(), im.bytesPerLine())
    return Image.fromarray(a[:, :im.width() * 3].reshape(im.height(), im.width(), 3).copy()).resize((W, H))


def bars(item, v, frac, dx):
    seg = np.empty((2 * len(ST), 3)); seg[0::2] = np.column_stack((np.full(len(ST), XM + dx), ST, np.full(len(ST), 0.7))); seg[1::2] = seg[0::2] + np.column_stack((np.zeros(len(ST)), np.zeros(len(ST)), K * v * frac + 0.01)); item.setData(pos=seg)


def band_mesh(s, x_to):
    P = s['P']; lo, hi = P[2] + s['offset'], P[18] + s['offset']                # the 10 % and 90 % positions
    z = 0.45 + 0.2 * STORIES.index(s)                               # the second band a little higher, so the two do not flicker
    return np.array([[(-60, lo, z), (x_to, lo, z), (x_to, hi, z)], [(-60, lo, z), (x_to, hi, z), (-60, hi, z)]])


def hud(img, title, sub, extra=None, show=(False, False)):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 12, 960, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 30 · WHAT THE CARDS CAN AND CANNOT TELL', fill='white', font=F(21, True))
    d.text((28, 52), 'PZL M-18B, pass 2 of Zhang et al. (2015) · nobody recorded the drop sizes, the wind angle or the track', fill=SOFT, font=F(13))
    x0, y0 = 14, 96; d.rounded_rectangle((x0, y0, x0 + 470, y0 + 132), radius=10, fill=PANEL)
    d.rectangle((x0 + 14, y0 + 14, x0 + 38, y0 + 28), fill=(240, 240, 240)); d.text((x0 + 48, y0 + 12), 'the cards: real readings', fill=SOFT, font=F(13))
    for k, (s, c) in enumerate(zip(STORIES, (ORANGE, BLUE))):
        yy = y0 + 42 + 42 * k; d.rectangle((x0 + 14, yy + 2, x0 + 38, yy + 16), fill=c if show[k] else (70, 86, 74))
        d.text((x0 + 48, yy), f"story {k + 1}: {s['name']}", fill=SOFT if show[k] else (120, 130, 124), font=F(13))
        d.text((x0 + 48, yy + 18), f"wind {s['angle']:.0f}° off the nose · flown {s['offset']:+.1f} m from the middle card" + (f" · fit {s['ll']:.1f}" if show[k] else ''), fill=SOFT if show[k] else (120, 130, 124), font=F(12))
    d.rounded_rectangle((14, H - 92, 1016, H - 14), radius=10, fill=PANEL); d.text((28, H - 84), title, fill='white', font=F(19, True)); d.text((28, H - 52), sub, fill=SOFT, font=F(13))
    d.rounded_rectangle((W - 566, H - 62, W - 14, H - 14), radius=8, fill=PANEL)
    d.text((W - 554, H - 56), 'data: the cards · everything else: the spray model, through its fast surrogate', fill=SOFT, font=F(11))
    d.text((W - 554, H - 38), 'invented: the scenery · the aircraft is a schematic of its type', fill=SOFT, font=F(11))
    if extra is not None: im.alpha_composite(extra, (W - extra.width - 14, 96))
    return Image.alpha_composite(img.convert('RGBA'), im).convert('RGB')


def set_cam(c):
    view.opts['center'] = pg.Vector(*c[:3]); view.opts['distance'] = c[3]; view.opts['elevation'] = c[4]; view.opts['azimuth'] = c[5]


def card(lines, secs):
    im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im)
    for txt, size, col, y in lines:
        d.text((W / 2, y), txt, fill=col, font=F(size, size >= 30), anchor='mm')
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


card([('What can a line of cards tell us about a flight?', 40, 'white', 290), ('The paper gives no drop sizes, no exact wind angle and no track of the aircraft.', 21, SOFT, 365),
      ('Can they be worked back from where the spray landed?', 19, SOFT, 425), ('The cards are real. The answers come from the spray model, so they are only as good as it is.', 16, (150, 165, 190), 480)], 6.0)
cam = None; bars(bar_meas, CARDS, 1.0, -1.0); shown = [False, False]
for k, s in enumerate(STORIES):
    t = -1.2; T_pass = PASS_LEN / U
    while t < T_pass + 4.0:
        xp = U * t; flying = t < T_pass
        pos = np.array([xp, s['offset'], HEIGHT + 0.9]); plane.setVisible(flying); shadow.setVisible(flying)
        if flying:
            plane.setTransform(transform_from(Rb, pos)); tri = body @ Rb.T + pos; tri[:, :, 2] = 0.9; shadow.setMeshData(vertexes=tri)
            m = 500; back = rng.random(m) * 70; drift = back / 70 * (s['P'][10]) ; side = (rng.random(m) - 0.5) * (0.75 * SPAN + 0.15 * back)
            mist.setData(pos=np.column_stack((xp - back, s['offset'] + side + drift, np.clip(HEIGHT - back * 0.06 - rng.random(m) * 0.8, 0.2, None))), color=(1, 1, 1, 0.3))
        else:
            mist.setData(color=(0, 0, 0, 0))
        x_to = float(np.clip(xp - 30, -59, PASS_LEN + 60)); bands[k].setMeshData(vertexes=band_mesh(s, x_to), smooth=False); bands[k].setVisible(True)
        track[k].setData(pos=np.array([[-60, s['offset'], 0.6], [max(min(xp, PASS_LEN + 60), -59), s['offset'], 0.6]]))
        g = float(np.clip((t - XM / U - 0.6) / 1.5, 0, 1)); bars(bar_pred[k], s['pred'], g, 0.2 + 1.0 * k); shown[k] = g > 0
        tgt = np.array([min(xp, XM) - 10, 6.0, 3.0, 120.0, 17.0, 205.0]) if flying and xp < XM + 30 else np.array([XM, 8.0, 4.0, 105.0, 22.0, 186.0])
        cam = tgt.copy() if cam is None else cam + 0.07 * (tgt - cam); set_cam(cam); app.processEvents()
        ff.stdin.write(hud(grab(), f"story {k + 1}: {s['name']}", 'the band on the ground is where the model lays the middle 80 % of the spray; the coloured bars are what it predicts on each card', None, tuple(shown)).tobytes())
        t += 1.0 / FPS
plane.setVisible(False); shadow.setVisible(False)
for i in range(int(7 * FPS)):
    tgt = np.array([XM, 8.0, 4.0, 98.0, 20.0, 180.0]); cam = cam + 0.06 * (tgt - cam); set_cam(cam); app.processEvents()
    ff.stdin.write(hud(grab(), 'two different flights, the same cards', f"fit {STORIES[0]['ll']:.1f} against {STORIES[1]['ll']:.1f}: wind and track both move the pattern sideways. Either way the track was 6 to 10 m off the middle card, or the model drifts too little",
                       None, (True, True)).tobytes())
fig, ax = plt.subplots(figsize=(6.6, 4.1), facecolor=(0.04, 0.08, 0.05)); ax.set_facecolor((0.04, 0.08, 0.05)); ax.tick_params(colors='w'); [s_.set_color('w') for s_ in ax.spines.values()]
ax.fill_between(IN.D_GRID, DS['density'], color=(0.35, 0.7, 1.0), alpha=.7, label='all four passes, weight as assumed')
cols = ['#ffd166', '#ff9f1c', '#e76f51', '#c9ada7']
for c_, (i, e) in zip(cols, DS['each_pass_alone'].items()): ax.plot([e[0], e[2]], [0.02 + 0.012 * int(i[-1])] * 2, color=c_, lw=3); ax.plot(e[1], 0.02 + 0.012 * int(i[-1]), 'o', color=c_)
ax.text(105, 0.085, 'each pass on its own', color='#ffd166', fontsize=8)
S_ = RES['sensitivity']
for key, lab in (('mass_minus_15pct', 'aircraft 15 % lighter'), ('mass_plus_15pct', '15 % heavier')):
    x = S_[key]['M-18B'][1]; ax.axvline(x, color='w', ls='--', lw=1); ax.text(x + 2, max(DS['density']) * 0.9, lab, color='w', fontsize=7, rotation=90, va='top')
ax.set_xlabel('median drop size (µm)', color='w', fontsize=9); ax.set_yticks([]); ax.legend(fontsize=7, facecolor=(0.1, 0.15, 0.1), labelcolor='w', loc='upper left'); ax.set_title('M-18B: what the cards say about drop size', color='w', fontsize=10)
fig.tight_layout(); fig.savefig(SCR / '_c30.png', dpi=100, facecolor=fig.get_facecolor()); plt.close(fig); chart = Image.open(SCR / '_c30.png').convert('RGBA')
b1 = RES['B1_synthetic']
TEXT = [(8, f"drop size: about {DS['median']:.0f} µm, but the four passes disagree", 'one aircraft, one set of atomizers, yet each pass alone points to a different drop size (the coloured bars)'),
        (8, 'and the answer moves with the aircraft\'s weight, which nobody recorded', 'a heavier aircraft has a stronger wake, which spreads the spray as finer drops would: 15 % in weight moves the estimate by 65 µm'),
        (8, f"tested on made-up cards with known answers: its 90 % ranges held only {100 * b1['drop_size_inside']:.0f} % of the time", 'the method is too sure of itself. The drop size of these flights cannot be read off the cards')]
for secs, title, sub in TEXT:
    for i in range(int(secs * FPS)):
        tgt = np.array([XM, 8.0, 4.0, 110.0, 24.0, 196.0]); cam = cam + 0.05 * (tgt - cam); set_cam(cam); app.processEvents()
        ff.stdin.write(hud(grab(), title, sub, chart, (True, True)).tobytes())
ok = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107)); L = RES['leave_one_out']
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 70), 'Four marks, fixed beforehand', fill='white', font=F(36, True))
rows = [('The method finds inputs it was not told, on test cards', RES['pass']['B1_method_recovers_known_inputs'], f"its 90 % ranges held {100 * b1['drop_size_inside']:.0f} % (drop size) and {100 * b1['centre_inside']:.0f} % (centre) of the time"),
        ('It predicts a pass from the other three', RES['pass']['B2_predicts_a_pass_it_did_not_use'], f"the measured width was inside the predicted range on {L['inside']} of 8 passes (mark: 6)"),
        ('No worse than simply assuming 200 µm', RES['pass']['B3_better_than_an_assumed_spectrum'], f"error {L['median_error_m']:.1f} m against {L['median_error_repair_only_28cR_m']:.1f} m: no gain"),
        ('The cards fit the estimate', RES['pass']['B4_cards_fit_the_estimate'], f"{100 * RES['B4_cards_inside']:.0f} % inside their ranges, which with this much freedom means little")]
for k, (a, b, det) in enumerate(rows):
    y = 170 + 115 * k; v, col = ok(b); d.text((110, y), a, fill='white', font=F(25, True)); d.text((110, y + 40), det, fill=SOFT, font=F(18)); d.text((W - 110, y + 12), v, fill=col, font=F(23, True), anchor='ra')
d.text((110, 680), 'What would settle it: the aircraft\'s weight at each pass, its track over the cards,', fill=SOFT, font=F(20)); d.text((110, 712), 'the wind direction at the time, and the drop sizes themselves.', fill=SOFT, font=F(20))
for _ in range(10 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
