"""Record the chapter 31-R video: one pass over a line of cards, flown again
and again, each time with one more thing measured. For each, two bars: how
much it reduced the error of the estimate when the cards came from the
surrogate, and when they came from the spray model itself with the width
elsewhere judged against an independent run. The same passes, card noise and
instrument readings in both.

Everything shown is simulation inside the spray model. The scenery is
invented; the aircraft is a schematic.

usage: xvfb-run -a python launch_files/chap31R/record_chap31R_video.py out.mp4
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
from viewers import farm_world as FW
from viewers.city_world_viewer import transform_from, R_NED_TO_ENU
from tools.rotations import euler_to_rotation

out = sys.argv[1]
W, H, FPS = 1600, 900, 25
RES = json.load(open(ROOT / 'water_release' / 'chap31R_results.json')); SA, SB = RES['surrogate_world'], RES['spray_model_world']; NP = RES['passes']
U, HEIGHT, PASS_LEN, XM, SPAN, OFFSET = 50.0, 5.0, 340.0, 190.0, 17.7, 6.0
ST = np.arange(-30.0, 39.1, 3.0)
TARGETS = [('T1_drop_size', 'drop size', 'µm'), ('T2_width_elsewhere', 'width at another condition', 'm')]
STEPS = [('cards_only', 'cards only', 'a line of cards across the track: all that the field trial recorded'),
         ('weight', 'add: the aircraft\'s weight', 'from the load sheet, to 2 %'), ('drop_size', 'add: the drop sizes', 'a laser measurement behind the atomizers, median to 10 %'),
         ('track', 'add: the track over the cards', 'GPS, to 1 m'), ('wind_direction', 'add: the wind direction at the pass', 'an anemometer on site, to 3°'),
         ('second_card_line', 'add: a second line of cards', '24 more cards on the same pass'), ('weight_and_drop_size', 'weight and drop sizes together', 'the pair chapter 31 found, now judged against an independent run of the spray model')]

app = pg.QtWidgets.QApplication([])
view = gl.GLViewWidget(); view.resize(W, H); view.setBackgroundColor((168, 200, 226)); view.opts['fov'] = 50
n_ = 200; T = dict(x=np.linspace(-150, PASS_LEN + 150, n_), y=np.full(n_, 5.0), on=np.ones(n_), dirn=np.full(n_, 90.0), width=140.0)
FW.add_sky(view, (XM, 0.0)); FW.add_ground(view, T, margin=1300.0, res=2.0)


def card_line(x, step=3.0, visible=True):
    st = np.arange(-30.0, 39.1, step); c = np.column_stack((np.full(len(st), x), st, np.full(len(st), 0.6)))
    a = gl.GLScatterPlotItem(pos=c, size=1.0, color=(1, 1, 0.85, 1), pxMode=False); p = np.empty((2 * len(st), 3)); p[0::2] = c * [1, 1, 0]; p[1::2] = c
    b = gl.GLLinePlotItem(pos=p, mode='lines', color=(0.9, 0.9, 0.85, 0.9), width=1.5)
    for it in (a, b): it.setVisible(visible); view.addItem(it)
    return (a, b)


card_line(XM); second = card_line(XM + 45.0, visible=False)
view.addItem(gl.GLLinePlotItem(pos=np.array([[XM, 0, 0.0], [XM, 0, 12.0]]), color=(1, 1, 1, 1), width=3)); view.addItem(gl.GLTextItem(pos=(XM, 0, 13.0), text='middle card', color=(255, 255, 255, 255)))
track_line = gl.GLLinePlotItem(pos=np.array([[-60, OFFSET, 0.7], [PASS_LEN + 60, OFFSET, 0.7]]), color=(1.0, 0.85, 0.15, 1), width=4); track_line.setVisible(False); view.addItem(track_line)
mast = gl.GLLinePlotItem(pos=np.array([[XM - 40, -34, 0], [XM - 40, -34, 10], [XM - 40, -34, 10], [XM - 28, -31, 10], [XM - 28, -31, 10], [XM - 31, -29, 10.8], [XM - 28, -31, 10], [XM - 31, -33, 9.2]]), mode='lines', color=(1, 1, 1, 1), width=4)
mast.setVisible(False); view.addItem(mast); mast_txt = gl.GLTextItem(pos=(XM - 40, -34, 11.5), text='', color=(255, 255, 255, 255)); view.addItem(mast_txt)
gate = gl.GLLinePlotItem(pos=np.array([[60, -12, 0], [60, -12, 9], [60, 24, 0], [60, 24, 9], [60, -12, 4.2], [60, 24, 4.2]]), mode='lines', color=(1.0, 0.3, 0.3, 1), width=3); gate.setVisible(False); view.addItem(gate)
gate_txt = gl.GLTextItem(pos=(60, 24, 10), text='', color=(255, 120, 120, 255)); view.addItem(gate_txt); weight_txt = gl.GLTextItem(pos=(0, 0, 0), text='', color=(255, 235, 120, 255)); view.addItem(weight_txt)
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


def hud(img, key, title, sub):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 12, 960, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 31-R · WHICH MEASUREMENT TO ASK FOR FIRST, RERUN', fill='white', font=F(21, True))
    d.text((28, 52), f'the same {NP} passes in two worlds · same card noise, same instrument readings · only the source of the cards differs', fill=SOFT, font=F(13))
    x0, y0, w = W - 560, 96, 546; d.rounded_rectangle((x0, y0, x0 + w, y0 + 268), radius=10, fill=PANEL); d.text((x0 + 14, y0 + 8), 'error of the estimate (shorter is better)', fill='white', font=F(14, True))
    for k, (t, lab, unit) in enumerate(TARGETS):
        yy = y0 + 40 + 112 * k; d.text((x0 + 14, yy), lab, fill='white', font=F(13, True))
        for j, (S_, name, base_col) in enumerate(((SA, 'cards from the surrogate', (150, 200, 255)), (SB, 'cards from the spray model', (255, 190, 120)))):
            y2 = yy + 24 + 42 * j; base = S_[t]['options']['cards_only']['median_error']; o = S_[t]['options'][key]; fr = o['median_error'] / base; clear = o['reduction_90'][0] > 0 and key != 'cards_only'
            d.text((x0 + 14, y2), name, fill=base_col, font=F(11)); d.rectangle((x0 + 14, y2 + 16, x0 + 14 + 270, y2 + 20), fill=(70, 86, 74)); d.text((x0 + 292, y2 + 1), f'cards only {base:.1f} {unit}', fill=(150, 160, 150), font=F(11))
            col = (110, 231, 160) if clear else base_col; d.rectangle((x0 + 14, y2 + 22, x0 + 14 + 270 * min(fr, 1.0), y2 + 32), fill=col)
            d.text((x0 + 292, y2 + 18), f'{o["median_error"]:.1f} {unit}' + ('' if key == 'cards_only' else (f'  {-100 * o["reduction"]:+.0f} %  ' + ('clear' if clear else 'not clear'))), fill=col, font=F(12, True))
    d.rounded_rectangle((14, H - 92, 1016, H - 14), radius=10, fill=PANEL); d.text((28, H - 84), title, fill='white', font=F(20, True)); d.text((28, H - 52), sub, fill=SOFT, font=F(14))
    d.rounded_rectangle((W - 566, H - 62, W - 14, H - 14), radius=8, fill=PANEL)
    d.text((W - 554, H - 56), 'all of this is simulation inside the spray model: it ranks ways to pin down the model\'s inputs', fill=SOFT, font=F(11))
    d.text((W - 554, H - 38), 'invented: the scenery · the aircraft is a schematic · no field data in this video', fill=SOFT, font=F(11))
    return Image.alpha_composite(img.convert('RGBA'), im).convert('RGB')


def card(lines, secs):
    im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im)
    for txt, size, col, y in lines:
        d.text((W / 2, y), txt, fill=col, font=F(size, size >= 30), anchor='mm')
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


card([('Chapter 31 could not rank the measurements. Was that the experiment?', 36, 'white', 280), ('Its two versions used different passes, and one target was judged against the fast model, not the spray model.', 20, SOFT, 350),
      (f'Rerun: the same {NP} passes in both versions, and {NP} separate runs of the spray model as the reference.', 20, SOFT, 400),
      ('Simulation inside the spray model: it says what pins down the model\'s inputs, not whether the model is right.', 16, (150, 165, 190), 460)], 7.0)
cam = None
for key, title, sub in STEPS:
    parts = dict(weight_and_drop_size=('weight', 'drop_size')).get(key, (key,))
    track_line.setVisible('track' in parts); mast.setVisible('wind_direction' in parts); mast_txt.setData(text='wind' if 'wind_direction' in parts else '')
    gate.setVisible('drop_size' in parts); gate_txt.setData(text='drop sizes' if 'drop_size' in parts else '')
    for it in second: it.setVisible(key == 'second_card_line')
    t = -1.2; T_pass = PASS_LEN / U
    while t < T_pass + 1.2:
        xp = U * t; pos = np.array([xp, OFFSET, HEIGHT + 0.9]); flying = t < T_pass; plane.setVisible(flying); shadow.setVisible(flying)
        plane.setTransform(transform_from(Rb, pos)); tri = body @ Rb.T + pos; tri[:, :, 2] = 0.9; shadow.setMeshData(vertexes=tri)
        weight_txt.setData(pos=(xp, OFFSET, HEIGHT + 6), text='4,350 kg' if ('weight' in parts and flying) else '')
        m = 500; back = rng.random(m) * 70; side = (rng.random(m) - 0.5) * (0.75 * SPAN + 0.15 * back)
        mist.setData(pos=np.column_stack((xp - back, OFFSET + side + back / 70 * 3.0, np.clip(HEIGHT - back * 0.06 - rng.random(m) * 0.8, 0.2, None))), color=(1, 1, 1, 0.3 if flying else 0.0))
        tgt = np.array([min(max(xp, 60), XM) - 5, 6.0, 3.0, 150.0, 21.0, 205.0])
        cam = tgt.copy() if cam is None else cam + 0.07 * (tgt - cam)
        view.opts['center'] = pg.Vector(*cam[:3]); view.opts['distance'] = cam[3]; view.opts['elevation'] = cam[4]; view.opts['azimuth'] = cam[5]
        app.processEvents(); ff.stdin.write(hud(grab(), key, title, sub).tobytes()); t += 1.0 / FPS
ok = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107)); C = RES['checks']; PS = RES['pass']; B2 = SB['T2_width_elsewhere']['options']; B1 = SB['T1_drop_size']['options']; BC = RES['spray_model_world_scored_on_the_surrogate_reference']['options']
nice = lambda s: s.replace('_', ' ')
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 60), f"Four marks, fixed beforehand: {sum(PS.values())} met", fill='white', font=F(36, True))
rows = [('The same answer whether the cards come from the surrogate or the spray model', PS['W1_same_answer_in_both_worlds'],
         f"drop size: best is {nice(C['W1']['T1_drop_size']['best_surrogate_world'])} / {nice(C['W1']['T1_drop_size']['best_spray_model_world'])}, rank agreement {C['W1']['T1_drop_size']['rank_correlation']:.2f}; width: {nice(C['W1']['T2_width_elsewhere']['best_surrogate_world'])} / {nice(C['W1']['T2_width_elsewhere']['best_spray_model_world'])}, {C['W1']['T2_width_elsewhere']['rank_correlation']:.2f}"),
        ('On the spray model, one measurement clearly helps each target', PS['W2_a_clear_winner_on_the_spray_model'], f"drop size: {'clear' if C['W2']['T1_drop_size'] else 'not clear'}; width elsewhere: {'clear' if C['W2']['T2_width_elsewhere'] else 'not clear'}"),
        ('Weight and drop sizes together help predict the width elsewhere', PS['W3_weight_and_drop_size_together'], f"error down {100 * B2['weight_and_drop_size']['reduction']:.0f} % against an independent reference (mark: 20 %); against the surrogate's own reference it would read {100 * BC['weight_and_drop_size']['reduction']:.0f} %"),
        ('Nothing clearly worse; all four instruments as good as the best one', PS['W4_no_nonsense'], f"clearly worse: {len(C['W4']['clearly_worse'])} of 18 cases")]
for k, (a, b, det) in enumerate(rows):
    y = 150 + 104 * k; v, col = ok(b); d.text((110, y), a, fill='white', font=F(23, True)); d.text((110, y + 38), det, fill=SOFT, font=F(16)); d.text((W - 110, y + 10), v, fill=col, font=F(22, True), anchor='ra')
d.text((110, 600), f"Measuring the drop sizes cuts the error in drop size by {100 * B1['drop_size']['reduction']:.0f} % on the spray model, and in the width elsewhere by {100 * RES['spray_model_world']['T2_width_elsewhere']['options']['drop_size']['reduction']:.0f} %.", fill=SOFT, font=F(19)); d.text((110, 630), 'Knowing the weight as well adds nothing to that.', fill=SOFT, font=F(19))
d.text((110, 668), 'The track and the wind direction are still needed for another reason: only they can show', fill=SOFT, font=F(19)); d.text((110, 698), 'whether the model carries the spray sideways far enough. No estimate inside the model can.', fill=SOFT, font=F(19))
d.text((110, 730), 'The verdicts of chapter 31 stand as recorded.', fill=SOFT, font=F(18))
for _ in range(11 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
