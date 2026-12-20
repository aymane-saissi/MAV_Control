"""Record the chapter 35 video: the recorded AT-502B job with the fast model
for booms of hydraulic nozzles. The wind's direction is not in the log, so
it is drawn all round the compass; the panel on the right shows the forty
winds drawn. Then the flow fault on run 42, the whole job from above, the
three recorded jobs side by side, and the marks.

What is data: the track, the spray switch, the flow asked for and the flow
reported. The map is the spray model (through its fast copy) for 40 draws of
what the log does not record. The scenery is invented; the aircraft is a
schematic.

usage: xvfb-run -a python launch_files/chap35/record_chap35_video.py out.mp4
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
RES = json.load(open(ROOT / 'water_release' / 'chap35_results.json'))
import runpy
DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap35' / 'mavsim_chap35.py'), run_name='video')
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


TRACK, RES_JOB, TABLE = DEMO['job']('at502b'); C34 = DEMO['C34']; WHEN = C34['laid_at'](RES_JOB); EVENTS = DEMO['events'](RES_JOB); PS, CK, JOBS = RES['pass'], RES['checks'], RES['job']
RGBA = {k: C34['colours'](RES_JOB, k) for k in ('median', 'p_under')}; R42 = JOBS['at502b']['run_42_draw_by_draw']; WD, WS = RES_JOB['draws']['wind_blows_towards_deg'], RES_JOB['draws']['wind_speed_m_s']
LEGEND = dict(median=('dose over the dose asked for, middle draw', 'red: too little · yellow: as asked · green: too much'), p_under=('probability of less than 70 % of the dose asked for', 'white: none · dark red: certain, whatever the conditions'))


def hud(d, title, which, t, speed=None, note=None):
    d.rounded_rectangle((14, 12, 900, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 35 · ' + title, fill='white', font=F(21, True))
    d.text((28, 52), 'Air Tractor 502B (2024), from its recorder · the colours on the ground are the spray model, not a measurement', fill=SOFT, font=F(13))
    if speed: d.rounded_rectangle((914, 12, 1084, 52), radius=10, fill=(150, 60, 20, 225)); d.text((928, 21), f'{speed:.0f}× faster', fill='white', font=F(17, True))
    d.rounded_rectangle((14, 96, 900, 156), radius=10, fill=PANEL); d.text((28, 104), 'On the ground: ' + LEGEND[which][0], fill='white', font=F(16, True)); d.text((28, 130), LEGEND[which][1], fill=SOFT, font=F(12))
    x0, y0 = W - 300, 12; d.rounded_rectangle((x0, y0, W - 14, y0 + 318), radius=10, fill=PANEL); d.text((x0 + 14, y0 + 8), 'the wind is not in the log', fill='white', font=F(15, True)); d.text((x0 + 14, y0 + 30), 'forty winds drawn: any direction, 0.5 to 6 m/s', fill=SOFT, font=F(11))
    cx, cy, rad = x0 + 143, y0 + 178, 112; d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(120, 140, 125), width=1); d.ellipse((cx - rad / 2, cy - rad / 2, cx + rad / 2, cy + rad / 2), outline=(70, 86, 74), width=1)
    for a, s_ in zip(WD, WS):
        ex, ey = cx + rad * s_ / 6.0 * np.cos(np.radians(a)), cy - rad * s_ / 6.0 * np.sin(np.radians(a)); d.line((cx, cy, ex, ey), fill=(120, 190, 255), width=1); d.ellipse((ex - 2.5, ey - 2.5, ex + 2.5, ey + 2.5), fill=(160, 215, 255))
    d.text((cx, y0 + 300), 'where each drawn wind blows to (north up)', fill=SOFT, font=F(10), anchor='ma')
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
        hud(d, 'THE WHOLE JOB FROM ABOVE', which, t, note=[(f"Below 70 % of the dose asked for: {100 * RES_JOB['share_under'][1]:.0f} % of the area ({100 * RES_JOB['share_under'][0]:.0f} to {100 * RES_JOB['share_under'][2]:.0f} %).", True),
                                                              ('The two runs flown across the lanes are assessed now: the fast model covers a wind from any side.', False), (f"Nothing had to be cut to the model's limits. Eleven of thirteen inputs are still guesses.", False),
                                                              (f"Under-dosed whatever the conditions: {RES_JOB['sure_under_ha']:.1f} ha, lane starts.", False)])
        fr = Image.alpha_composite(img, ov).convert('RGB').tobytes()
        for _ in range(int(secs_each * FPS)): ff.stdin.write(fr)
    w.view.close()


card([('The aircraft in these logs carried booms of nozzles.', 38, 'white', 250), ('The fast model of chapters 29 and 33 knew only rotary atomizers, and winds nearly along the lanes.', 21, SOFT, 325),
      ('This chapter makes the fast model for booms of hydraulic nozzles: 720 runs of the spray model,', 21, SOFT, 375), ('aircraft from 1.4 to 7.5 tonnes, the wind from any direction.', 21, SOFT, 410),
      ('The flight is real. The scenery around the treated crop is invented.', 16, (150, 165, 190), 480)], 6.5)
segment(1820.0, 1970.0, 17.0, 'THE MAP WITH THE MODEL FOR BOOMS OF NOZZLES', 'median')
card([('The flow fault on run 42, again.', 38, YEL, 330), ('It is in the recorder. Its footprint is model output, and with the wind unknown its place is uncertain.', 21, 'white', 400)], 3.5)
segment(2736.0, 2792.0, 13.0, 'A FLOW FAULT AND ITS FOOTPRINT', 'p_under', chart=True,
        note=[('The recorder: flow fell to 30 % of what was asked for 2 s.', True), (f"The ground: in {R42['draws_with_more_at_the_fault']} of {R42['draws']} draws there is more under-dosed ground here than on the 240 m before,", False),
              (f"by {R42['extra_m2'][1]:.0f} m2 ({R42['extra_m2'][0]:.0f} to {R42['extra_m2'][2]:.0f}). Chapter 34-R, with the other model: 2232 (1399 to 3454).", False)])
overview(5.0)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 50), 'The three recorded jobs through the same pipeline', fill='white', font=F(34, True))
cols = [110, 470, 590, 860, 1070, 1330]; hdr = ['aircraft', 'area', 'below 70 % of the dose', 'above 130 %', 'product on the field', 'not supported']
for x, h in zip(cols, hdr): d.text((x, 130), h, fill=SOFT, font=F(18, True))
for k, (name, lab) in enumerate((('at502b', 'Air Tractor 502B (flow recorded)'), ('at402b', 'Air Tractor 402B (flag only)'), ('at802', 'Air Tractor 802 (flag only)'))):
    o = JOBS[name]; y = 180 + 70 * k; rng = lambda v: f"{100 * v[1]:.0f} %  ({100 * v[0]:.0f} to {100 * v[2]:.0f})"
    vals = [lab, f"{o['area_ha']:.0f} ha", rng(o['share_under']), rng(o['share_over']), rng(o['ledger_share_of_released']['product_on_the_treated_area']), 'speed above 75 m/s' if o['cut'] else 'nothing']
    for x, v in zip(cols, vals): d.text((x, y), v, fill=(255, 150, 120) if v.startswith('speed') else 'white', font=F(19))
d.text((110, 410), 'Ranges are over everything the logs do not record: wind, height, load, drop size, nozzle pressure, boom length, weather.', fill=SOFT, font=F(18))
d.text((110, 442), 'They are wide because eleven of thirteen inputs are unknown. With a weather record and the nozzle setup they would narrow.', fill=SOFT, font=F(18))
d.text((90, 520), f'Six marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(30, True)); ok = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107))
rows = [('Copies the spray model', PS['P1_copies_the_spray_model'], f"width within 10 % on {100 * CK['P1_width']:.0f} % of 80 test runs; error bars hold on {100 * CK['P1_interval']:.0f} %"), ('How much lands', PS['P2_how_much_lands'], f"share landed to {100 * CK['P2_landed_rms']:.1f} points"),
        ('Says when it is asked too much', PS['P3_says_when_asked_too_much'], f"{CK['P3_outside_flagged']} of 40 flagged, none wrongly"), ('Wind from behind gives the same pattern', PS['P4_wind_from_behind'], f"{CK['P4_same']} of 20 pairs"),
        ('Agrees with the long runs of chapter 26', PS['P5_agrees_with_the_long_runs_of_chapter_26'], f"{CK['P5_within']} of 30 within 10 %, but {CK['P5_flagged']} of those setups lie just outside the ranges chosen"), ('The recorded job is inside the model', PS['P6_the_recorded_job_is_inside_the_family'], 'nothing cut, nothing set aside')]
for k, (a_, b_, det) in enumerate(rows):
    x = 110 + 760 * (k % 2); y = 580 + 88 * (k // 2); v, col = ok(b_); d.text((x, y), a_, fill='white', font=F(20, True)); d.text((x, y + 30), det, fill=SOFT, font=F(14)); d.text((x + 690, y + 4), v, fill=col, font=F(19, True), anchor='ra')
d.text((110, 850), 'Still a copy of the spray model, faults included. No new field measurement.', fill=SOFT, font=F(17))
for _ in range(15 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
