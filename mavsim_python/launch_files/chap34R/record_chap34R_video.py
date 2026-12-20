"""Record the chapter 34-R video: the replay of chapter 34 with the corrected
map. The two runs flown across the lanes, and the ground they feed, are grey
(not assessed); the panel on the right is the ledger of where the released
liquid went; the flow fault on run 42 is shown as the probability of
under-dosing, now with the sideways shift found necessary on field cards.

What is data: the track, the spray switch, the flow asked for and the flow
reported. The map is the spray model (through its surrogate) for 40 draws of
what the log does not record. The scenery is invented; the aircraft is a
schematic.

usage: xvfb-run -a python launch_files/chap34R/record_chap34R_video.py out.mp4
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
RES = json.load(open(ROOT / 'water_release' / 'chap34R_results.json'))
import runpy
DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap34R' / 'mavsim_chap34R.py'), run_name='video')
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
        if not lab: continue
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


TRACK, RES_JOB, TABLE = DEMO['job'](); C34 = DEMO['C34']; WHEN = C34['laid_at'](RES_JOB); EVENTS = C34['events'](RES_JOB); PS, CK = RES['pass'], RES['checks']
RGBA = {k: DEMO['colours'](RES_JOB, k) for k in ('median', 'p_under')}; LED = RES_JOB['ledger']; med = lambda k: float(np.median([l[k] for l in LED])); REL = LED[0]['released_L']; R42 = RES['run_42_draw_by_draw']
LEGEND = dict(median=('dose over the dose asked for, middle draw', 'red: too little · yellow: as asked · green: too much · grey: not assessed'), p_under=('probability of less than 70 % of the dose asked for', 'white: none · dark red: certain, whatever the conditions · grey: not assessed'))


def hud(d, title, which, t, speed=None, note=None):
    d.rounded_rectangle((14, 12, 900, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 34-R · ' + title, fill='white', font=F(21, True))
    d.text((28, 52), 'Air Tractor 502B (2024), from its recorder · the colours on the ground are the spray model, not a measurement', fill=SOFT, font=F(13))
    if speed: d.rounded_rectangle((914, 12, 1084, 52), radius=10, fill=(150, 60, 20, 225)); d.text((928, 21), f'{speed:.0f}× faster', fill='white', font=F(17, True))
    d.rounded_rectangle((14, 96, 900, 156), radius=10, fill=PANEL); d.text((28, 104), 'On the ground: ' + LEGEND[which][0], fill='white', font=F(16, True)); d.text((28, 130), LEGEND[which][1], fill=SOFT, font=F(12))
    d.rounded_rectangle((W - 400, 12, W - 14, 210), radius=10, fill=PANEL); d.text((W - 386, 20), f'where the {REL:.0f} L released went', fill='white', font=F(15, True))
    for k, (lab, key, col) in enumerate((('landed on the assessed area', 'product_on_assessed_area', (150, 235, 160)), ('on the not-assessed headlands', 'on_not_assessed_area', (190, 190, 190)), ('landed outside the treated area', 'outside_the_treated_area', (255, 190, 110)), ('not landed', 'not_landed', (255, 120, 120)))):
        y = 50 + 34 * k; v = med(key); d.text((W - 386, y), lab, fill=SOFT, font=F(13)); d.text((W - 30, y), f'{v:.0f} L', fill=col, font=F(13, True), anchor='ra'); d.rectangle((W - 386, y + 19, W - 386 + 356 * v / REL, y + 25), fill=col)
    d.text((W - 386, 50 + 34 * 4 - 2), 'medians over 40 draws of what the log does not record', fill=SOFT, font=F(11))
    if note:
        d.rounded_rectangle((W - 700, H - 150, W - 14, H - 14), radius=10, fill=PANEL)
        for k, (txt, bold) in enumerate(note): d.text((W - 686, H - 140 + 30 * k), txt, fill='white' if bold else SOFT, font=F(15 if bold else 13, bold))
    else:
        seen = [e for e in EVENTS if e[0] <= t]; d.rounded_rectangle((W - 700, H - 190, W - 14, H - 14), radius=10, fill=PANEL); d.text((W - 686, H - 182), f'discrepancies listed so far: {len(seen)}', fill='white', font=F(15, True))
        for k, (te, txt) in enumerate(seen[-5:]):
            d.text((W - 686, H - 154 + 26 * k), ('%5.0f s  ' % te) + (txt if len(txt) < 86 else txt[:83] + '...'), fill=(255, 200, 120) if txt.startswith('flow') else SOFT, font=F(12))


def segment(t0, t1, secs, title, which, chart=False, note=None):
    w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True, pred=TABLE); w.view.show(); item = C34['add_map'](w.view, RES_JOB, RGBA[which]); T = w.T; n = int(secs * FPS)
    for f in range(n):
        t = t0 + (t1 - t0) * f / (n - 1); wide = 0.5 < f / n < 0.7
        i, on = w.update(t, chase_distance=750.0 if wide else 240.0, elevation=42.0 if wide else 20.0, orbit=30.0 if wide else 18.0 * np.sin(f / n * 2 * np.pi)); w.lanes.setVisible(False); C34['show_until'](item, RGBA[which], WHEN, t)
        app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); hud(d, title, which, t, (t1 - t0) / secs, note)
        if chart:
            m = (T['t'] > t - 24) & (T['t'] <= t); flow_chart(d, (14, H - 300, 880, H - 14), T['t'][m] - t, T['required'][m], T['applied'][m], TABLE[m], None, ('', 'table from the first runs'))
        ff.stdin.write(Image.alpha_composite(img, ov).convert('RGB').tobytes())
    w.view.close()


def overview(secs_each):
    w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True, pred=TABLE); w.view.show(); T = w.T; on = T['on'] == 1; t = float(T['t'][-1]); item = C34['add_map'](w.view, RES_JOB, RGBA['median'])
    w.update(t, follow=False); w.lanes.setVisible(False); o = w.view.opts; o['center'] = pg.Vector(float(np.mean(T['x'][on])), float(np.mean(T['y'][on])), 0.0); o['distance'] = 2100.0; o['elevation'] = 89.0; o['azimuth'] = -90.0
    for which in ('median', 'p_under'):
        C34['show_until'](item, RGBA[which], WHEN, t); w.view.update(); app.processEvents(); app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        hud(d, 'THE WHOLE JOB FROM ABOVE', which, t, note=[(f"Below 70 % of the dose asked for: {100 * RES_JOB['share_under'][1]:.0f} % of the assessed area ({100 * RES_JOB['share_under'][0]:.0f} to {100 * RES_JOB['share_under'][2]:.0f} %).", True),
                                                              (f"Grey: {RES_JOB['area_not_assessed_ha']:.1f} ha fed by the two runs flown across the lanes, which the model does not cover.", False), ('Chapter 34 listed 11 over-dosed stretches there; they are no longer counted.', False),
                                                              (f"Under-dosed whatever the conditions: {RES_JOB['sure_under_ha']:.1f} ha, nearly all lane starts.", False)])
        fr = Image.alpha_composite(img, ov).convert('RGB').tobytes()
        for _ in range(int(secs_each * FPS)): ff.stdin.write(fr)
    w.view.close()


card([('A review found six faults in the job report of chapter 34.', 38, 'white', 240), ('Over-dosing listed on runs the model does not cover · head counts drawn as fractions', 20, SOFT, 320),
      ('speed and wind · all liquid placed on the ground · error bars too narrow for real cards', 20, SOFT, 356), ('card readings in memory before the predictions were sealed', 20, SOFT, 392),
      ('This is the same flight with each one corrected.', 24, YEL, 460), ('The flight is real. The scenery around the treated crop is invented.', 16, (150, 165, 190), 520)], 6.5)
segment(1820.0, 1970.0, 17.0, 'THE CORRECTED MAP', 'median')
card([('The flow fault on run 42 is in the recorder.', 38, YEL, 320), ('Where it landed is model output. With the sideways error seen on field cards allowed for,', 21, 'white', 395), ('no single cell is certain any more.', 21, 'white', 430)], 4.0)
segment(2736.0, 2792.0, 14.0, 'A FLOW FAULT AND ITS FOOTPRINT', 'p_under', chart=True,
        note=[('The recorder: flow fell to 30 % of what was asked for 2 s.', True), (f"The ground: in {R42['draws_with_more_at_the_fault']} of {R42['draws']} draws there is more under-dosed ground here than on the 240 m before,", False),
              (f"by {R42['extra_m2'][1]:.0f} m2 ({R42['extra_m2'][0]:.0f} to {R42['extra_m2'][2]:.0f}): roughly 70 to 170 m of one lane. Its exact place is not known.", False)])
overview(5.0)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 46), f'Six corrections, each with a mark fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True))
ok = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107)); cards = RES['cards']
rows = [('Ground the model does not cover is kept out of the totals', PS['R1_unsupported_kept_apart'], f"{RES_JOB['area_not_assessed_ha']:.1f} ha set aside; no listed stretch lies on it"),
        ('Head counts are whole numbers the fast model was trained on', PS['R2_head_counts'], 'every draw: 6, 8, 10, 12 or 14'),
        ('Wind from behind: the spray model gives the same pattern as wind from ahead', PS['R3_wind_from_behind'], f"{CK['R3_same']} of 20 pairs of runs the same, so return lanes can be assessed"),
        ('The liquid is accounted for', PS['R4_volume'], f"ledger closes to {CK['R4_ledger_worst_pct']:.3f} %; share landed emulated to {100 * CK['R4_landed_rms']:.1f} points; ranges still hold on {100 * CK['R4_cells_inside']:.0f} % of cells"),
        ('Error bars for real cards', PS['R5_cards'], f"with a sideways allowance chosen on the other seven passes: {100 * CK['R5_cards_inside']:.0f} % of 194 cards inside (was 77 %), centres {CK['R5_centres_inside']} of 8"),
        ('Blind procedure', PS['R6_blind'], 'a separate program with no readings on disk produces the same sealed predictions')]
for k, (a_, b_, det) in enumerate(rows):
    y = 120 + 92 * k; v, col = ok(b_); d.text((110, y), a_, fill='white', font=F(23, True)); d.text((110, y + 36), det, fill=SOFT, font=F(17)); d.text((W - 110, y + 10), v, fill=col, font=F(22, True), anchor='ra')
d.text((110, 690), 'Still software only. The sideways allowance is an admission of what the model gets wrong in the field, not a repair of it.', fill=SOFT, font=F(19))
d.text((110, 722), 'The aircraft in this log almost certainly had hydraulic nozzles, which the model does not yet cover.', fill=SOFT, font=F(19))
for _ in range(13 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
