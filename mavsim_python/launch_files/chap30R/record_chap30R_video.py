"""Record the chapter 30-R video: one field pass of the PZL M-18B (Zhang et al.
2015, pass 4), where a third of the cards read nothing. What chapter 30 did
with those empty cards, what the repaired method does, how its error bars
then held up on made-up card lines with known answers, and what changes for
the two real aircraft.

What is data: the cards. Everything else is model output through the
surrogate of chapter 33. The scenery is invented; the aircraft is a schematic.

usage: xvfb-run -a python launch_files/chap30R/record_chap30R_video.py out.mp4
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
from water_release import surrogate as SG, infer_inputs_r as IR
from viewers import farm_world as FW
from viewers.city_world_viewer import transform_from, R_NED_TO_ENU
from tools.rotations import euler_to_rotation
import test_inference_r as TI

out = sys.argv[1]
SCR = Path(os.environ.get('TMPDIR', '/tmp'))
W, H, FPS = 1600, 900, 25
RES = json.load(open(ROOT / 'water_release' / 'chap30R_results.json')); OLD = json.load(open(ROOT / 'water_release' / 'chap30_results.json'))
PID = 'M18B_4'; V = RES['passes'][PID]; ST = np.array(V['stations']); CARDS = np.array(V['cards']); LOW = CARDS <= IR.DETECT
DS = RES['drop_size']['M-18B']; ANGLE, OFFSET = V['angle_deg'][1], V['offset_m'][1]
PG = IR.quantile_grids(TI.SUR, TI.known_inputs(PID))[0]; P = PG[int(np.argmin(np.abs(IR.D_GRID - DS['median']))), int(round(abs(ANGLE)))]
U, HEIGHT, PASS_LEN, XM, SPAN = 50.0, 5.0, 360.0, 200.0, 17.7

app = pg.QtWidgets.QApplication([])
view = gl.GLViewWidget(); view.resize(W, H); view.setBackgroundColor((168, 200, 226)); view.opts['fov'] = 50
n_ = 200; T = dict(x=np.linspace(-150, PASS_LEN + 150, n_), y=np.full(n_, 12.0), on=np.ones(n_), dirn=np.full(n_, 90.0), width=150.0)
FW.add_sky(view, (XM, 0.0)); FW.add_ground(view, T, margin=1300.0, res=2.0)
cards = np.column_stack((np.full(len(ST), XM), ST, np.full(len(ST), 0.6)))
view.addItem(gl.GLScatterPlotItem(pos=cards[~LOW], size=1.1, color=(1, 1, 0.85, 1), pxMode=False)); view.addItem(gl.GLScatterPlotItem(pos=cards[LOW], size=1.5, color=(1.0, 0.35, 0.3, 1), pxMode=False))
poles = np.empty((2 * len(ST), 3)); poles[0::2] = cards * [1, 1, 0]; poles[1::2] = cards
view.addItem(gl.GLLinePlotItem(pos=poles, mode='lines', color=(0.9, 0.9, 0.85, 0.9), width=1.5))
view.addItem(gl.GLLinePlotItem(pos=np.array([[XM, 0, 0.0], [XM, 0, 14.0]]), color=(1, 1, 1, 1), width=3)); view.addItem(gl.GLTextItem(pos=(XM, 0, 15.0), text='middle card', color=(255, 255, 255, 255)))
K = 5.0
bar_meas = gl.GLLinePlotItem(pos=np.zeros((2, 3)), mode='lines', color=(0.95, 0.95, 0.95, 1), width=7); view.addItem(bar_meas)
bar_lo = gl.GLLinePlotItem(pos=np.zeros((2, 3)), color=(0.35, 0.75, 1.0, 1), width=3); bar_hi = gl.GLLinePlotItem(pos=np.zeros((2, 3)), color=(0.35, 0.75, 1.0, 1), width=3); view.addItem(bar_lo); view.addItem(bar_hi)
band = gl.GLMeshItem(vertexes=np.zeros((1, 3, 3)), color=(0.35, 0.70, 1.0, 0.40), smooth=False, shader=None, glOptions='translucent'); band.setVisible(False); view.addItem(band)
plane, body = FW.aircraft_item('m18b'); view.addItem(plane)
shadow = gl.GLMeshItem(vertexes=np.zeros((1, 3, 3)), color=(0, 0, 0, 0.33), smooth=False, shader=None, glOptions='translucent'); view.addItem(shadow)
mist = gl.GLScatterPlotItem(pos=np.zeros((1, 3)), size=0.8, color=(1, 1, 1, 0.3), pxMode=False); mist.setGLOptions('translucent'); view.addItem(mist)
Rb = R_NED_TO_ENU @ euler_to_rotation(0.0, 0.0, np.pi / 2); rng = np.random.default_rng(1)
view.show()
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
PANEL = (8, 18, 10, 205); SOFT = (212, 230, 214); BLUE = (100, 190, 255); RED = (255, 110, 95)
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                       '-crf', '24', '-preset', 'slow', '-movflags', '+faststart', out], stdin=subprocess.PIPE)


def grab():
    im = view.grabFramebuffer().convertToFormat(QImage.Format_RGB888)
    a = np.frombuffer(im.constBits().asstring(im.sizeInBytes()), np.uint8).reshape(im.height(), im.bytesPerLine())
    return Image.fromarray(a[:, :im.width() * 3].reshape(im.height(), im.width(), 3).copy()).resize((W, H))


def bars(item, v, frac, dx):
    seg = np.empty((2 * len(ST), 3)); seg[0::2] = np.column_stack((np.full(len(ST), XM + dx), ST, np.full(len(ST), 0.7))); seg[1::2] = seg[0::2] + np.column_stack((np.zeros(len(ST)), np.zeros(len(ST)), K * v * frac + 0.01)); item.setData(pos=seg)


def hud(img, title, sub, extra=None):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 12, 960, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 30-R · THE ESTIMATE REPAIRED', fill='white', font=F(21, True))
    d.text((28, 52), 'PZL M-18B, pass 4 of Zhang et al. (2015) · nobody recorded the drop sizes, the wind angle or the track', fill=SOFT, font=F(13))
    x0, y0 = 14, 96; d.rounded_rectangle((x0, y0, x0 + 470, y0 + 112), radius=10, fill=PANEL)
    d.rectangle((x0 + 14, y0 + 14, x0 + 38, y0 + 28), fill=(240, 240, 240)); d.text((x0 + 48, y0 + 12), f'cards with a reading ({int((~LOW).sum())}): real', fill=SOFT, font=F(13))
    d.ellipse((x0 + 19, y0 + 42, x0 + 33, y0 + 56), fill=RED); d.text((x0 + 48, y0 + 40), f'cards that read nothing ({int(LOW.sum())}): real', fill=SOFT, font=F(13))
    d.rectangle((x0 + 14, y0 + 70, x0 + 38, y0 + 84), fill=BLUE); d.text((x0 + 48, y0 + 68), 'blue lines and band: the repaired estimate (90 % range on each card)', fill=SOFT, font=F(13))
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


def chart(draw_fn, name):
    fig, ax = plt.subplots(figsize=(6.6, 4.1), facecolor=(0.04, 0.08, 0.05)); ax.set_facecolor((0.04, 0.08, 0.05)); ax.tick_params(colors='w', labelsize=8); [s_.set_color('w') for s_ in ax.spines.values()]
    draw_fn(ax); fig.tight_layout(); fig.savefig(SCR / name, dpi=100, facecolor=fig.get_facecolor()); plt.close(fig)
    return Image.open(SCR / name).convert('RGBA')


Hd, Cal = RES['held_out'], RES['calibration']; LOO = RES['leave_one_out']; T_ = Cal['t_chosen']
def c_cover(ax):
    st = ['as_chapter_30', 'zero_readings_repaired', 'all_repairs_recalibrated']; x = np.arange(3)
    ax.bar(x - 0.2, [100 * Hd[s]['drop_size_inside'] for s in st], 0.4, color='#64beff', label='drop size'); ax.bar(x + 0.2, [100 * Hd[s]['centre_inside'] for s in st], 0.4, color='#ffb347', label='centre of the pattern')
    for k, s in enumerate(st): ax.text(k - 0.2, 100 * Hd[s]['drop_size_inside'] + 1.5, f"{100 * Hd[s]['drop_size_inside']:.0f}", color='w', ha='center', fontsize=9); ax.text(k + 0.2, 100 * Hd[s]['centre_inside'] + 1.5, f"{100 * Hd[s]['centre_inside']:.0f}", color='w', ha='center', fontsize=9)
    ax.axhline(90, color='w', ls='--', lw=1); ax.text(2.45, 91, 'should be 90', color='w', fontsize=8, ha='right'); ax.set_ylim(0, 108); ax.set_xticks(x); ax.set_xticklabels(["chapter 30's rule", '+ empty cards\nrepaired', "+ the surrogate's\nown error"], color='w', fontsize=8)
    ax.set_ylabel('truth inside the 90 % range (% of 80 cases)', color='w', fontsize=8); ax.legend(fontsize=7, facecolor=(0.1, 0.15, 0.1), labelcolor='w', loc='lower right'); ax.set_title('80 made-up card lines with known answers', color='w', fontsize=10)
def c_drop(ax):
    for name, col, sh in (('M-18B', '#64beff', 0.0), ('Thrush 510G', '#ffb347', 0.0)):
        d = RES['drop_size'][name]; o = OLD['drop_size'][name]; ax.fill_between(IR.D_GRID, d['density'], color=col, alpha=.6, label=f"{name}: {d['lo']:.0f} to {d['hi']:.0f} µm (chapter 30: {o['lo']:.0f} to {o['hi']:.0f})"); ax.plot(OLD['grids']['drop_size_um'], o['density'], color=col, lw=1, ls='--')
    ax.set_xlabel('median drop size (µm)', color='w', fontsize=9); ax.set_yticks([]); ax.legend(fontsize=7, facecolor=(0.1, 0.15, 0.1), labelcolor='w', loc='upper left'); ax.set_title('the two real aircraft (dashed: chapter 30)', color='w', fontsize=10)
def c_loo(ax):
    for k, (i, v) in enumerate(LOO['passes'].items()):
        col = '#64beff' if v['inside'] else '#ff6e5f'; ax.plot([k, k], [v['predicted'][0], v['predicted'][2]], color=col, lw=5, alpha=.8); ax.plot(k, v['predicted'][1], '_', color='w', ms=12); ax.plot(k, v['measured_w80'], 'o', color='#fff3b0', ms=7)
    ax.set_xticks(range(8)); ax.set_xticklabels([i.replace('M18B_', 'M-18B ').replace('T510G_', 'Thrush ') for i in LOO['passes']], color='w', fontsize=7, rotation=30); ax.set_ylabel('width of the pattern, W80 (m)', color='w', fontsize=8)
    ax.set_title('each pass predicted from the other three (dots: measured)', color='w', fontsize=10)


card([('Chapter 30 was too sure of itself. Why, and is it fixed?', 38, 'white', 280), ('It worked back unrecorded inputs from a line of cards, and its 90 % ranges held the truth only 65 % of the time.', 20, SOFT, 350),
      ('Four repairs: a leak removed, empty cards treated as empty, the fast model\'s own error carried through, and a recalibration step.', 19, SOFT, 400),
      ('The cards are real. The answers come from the spray model, so they are only as good as it is.', 16, (150, 165, 190), 460)], 7.0)
cam = None; bars(bar_meas, CARDS, 1.0, -1.0); lo_b, hi_b = np.array(V['band_lo']), np.array(V['band_hi'])
t = -1.2; T_pass = PASS_LEN / U
while t < T_pass + 5.0:
    xp = U * t; flying = t < T_pass; pos = np.array([xp, OFFSET, HEIGHT + 0.9]); plane.setVisible(flying); shadow.setVisible(flying)
    if flying:
        plane.setTransform(transform_from(Rb, pos)); tri = body @ Rb.T + pos; tri[:, :, 2] = 0.9; shadow.setMeshData(vertexes=tri)
        m = 500; back = rng.random(m) * 70; drift = back / 70 * P[10]; side = (rng.random(m) - 0.5) * (0.75 * SPAN + 0.15 * back)
        mist.setData(pos=np.column_stack((xp - back, OFFSET + side + drift, np.clip(HEIGHT - back * 0.06 - rng.random(m) * 0.8, 0.2, None))), color=(1, 1, 1, 0.3))
    else:
        mist.setData(color=(0, 0, 0, 0))
    x_to = float(np.clip(xp - 30, -59, PASS_LEN + 60)); lo, hi = P[2] + OFFSET, P[18] + OFFSET
    band.setMeshData(vertexes=np.array([[(-60, lo, 0.45), (x_to, lo, 0.45), (x_to, hi, 0.45)], [(-60, lo, 0.45), (x_to, hi, 0.45), (-60, hi, 0.45)]]), smooth=False); band.setVisible(True)
    g = float(np.clip((t - XM / U - 0.6) / 1.5, 0, 1))
    for item, v in ((bar_lo, lo_b), (bar_hi, hi_b)): item.setData(pos=np.column_stack((np.full(len(ST), XM + 0.4), ST, 0.7 + K * v * g)))
    tgt = np.array([min(xp, XM) - 10, 12.0, 3.0, 130.0, 17.0, 205.0]) if flying and xp < XM + 30 else np.array([XM, 14.0, 4.0, 112.0, 22.0, 186.0])
    cam = tgt.copy() if cam is None else cam + 0.07 * (tgt - cam); set_cam(cam); app.processEvents()
    ff.stdin.write(hud(grab(), f'a real card line: {int(LOW.sum())} of {len(ST)} cards read nothing (red)', 'white bars: what each card read. The band on the ground is where the model lays the middle 80 % of the spray').tobytes())
    t += 1.0 / FPS
plane.setVisible(False); shadow.setVisible(False)
z30 = OLD['B1_synthetic']
TEXT = [(8, 'chapter 30 counted every empty card as an exact reading of zero', 'that rewards any explanation that lines cards up where it expects nothing, and makes it too sure. Now an empty card only says "below detection"', None),
        (9, f"with the repairs, its 90 % ranges held {100 * Hd['all_repairs_recalibrated']['drop_size_inside']:.0f} % of the time, on cases never used to set anything",
         f"chapter 30's rule on the same cards: {100 * Hd['as_chapter_30']['drop_size_inside']:.0f} %. The recalibration step turned out not to be needed (factor {T_:g})", chart(c_cover, '_c30r_a.png')),
        (9, 'for the real aircraft the M-18B hardly moves; the Thrush moves coarser, to the edge of the range', 'its four passes disagree with each other, and the answer still moves with the assumed weight, head layout and spectrum', chart(c_drop, '_c30r_b.png')),
        (9, f"predicting a pass from the other three: inside the range on {LOO['inside']} of 8 (chapter 30: {RES['chapter_30']['leave_one_out_inside']})",
         f"but only because the ranges are wider. The middle of the prediction is no closer: {LOO['median_error_m']:.1f} m off against {LOO['median_error_repair_only_28cR_m']:.1f} m for simply assuming 200 µm", chart(c_loo, '_c30r_c.png'))]
for secs, title, sub, ch in TEXT:
    for i in range(int(secs * FPS)):
        tgt = np.array([XM, 14.0, 4.0, 118.0, 24.0, 196.0]); cam = cam + 0.05 * (tgt - cam); set_cam(cam); app.processEvents()
        ff.stdin.write(hud(grab(), title, sub, ch).tobytes())
ok = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107)); hr = Hd['all_repairs_recalibrated']; PS = RES['pass']
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 60), 'Six marks, fixed beforehand', fill='white', font=F(36, True))
rows = [('Its 90 % ranges hold on cases not used to set them', PS['R1_intervals_hold_on_cases_not_used_to_set_them'], f"drop size {100 * hr['drop_size_inside']:.0f} %, centre {100 * hr['centre_inside']:.0f} % of 80 cases (mark: 80 to 97 %)"),
        ('The ranges still say something', PS['R2_intervals_still_say_something'], f"typical range {hr['drop_size_interval_width_median_um']:.0f} µm wide (a blank guess: 180); typical error {hr['drop_size_error_median_um']:.0f} µm"),
        ('The repairs help before any recalibration', PS['R3_repairs_help_before_recalibration'], f"from {100 * Hd['as_chapter_30']['drop_size_inside']:.0f} % to {100 * Hd['all_repairs_t1']['drop_size_inside']:.0f} % (mark: 10 points)"),
        ('It predicts a pass from the other three', PS['R4_predicts_a_pass_it_did_not_use'], f"measured width inside the predicted range on {LOO['inside']} of 8 passes (mark: 6)"),
        ('No worse than simply assuming 200 µm', PS['R5_better_than_an_assumed_spectrum'], f"error {LOO['median_error_m']:.1f} m against {LOO['median_error_repair_only_28cR_m']:.1f} m: worse"),
        ('The cards fit the estimate', PS['R6_cards_fit_the_estimate'], f"{100 * RES['cards_inside']:.0f} % inside their ranges (mark: 80 to 97 %)")]
for k, (a, b, det) in enumerate(rows):
    y = 140 + 96 * k; v, col = ok(b); d.text((110, y), a, fill='white', font=F(24, True)); d.text((110, y + 36), det, fill=SOFT, font=F(17)); d.text((W - 110, y + 10), v, fill=col, font=F(22, True), anchor='ra')
d.text((110, 740), 'The method is now honest about what it does not know. It still cannot read the drop size of these flights off the cards.', fill=SOFT, font=F(18))
d.text((110, 772), 'The verdicts of chapter 30 stand as recorded.', fill=SOFT, font=F(18))
for _ in range(11 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
