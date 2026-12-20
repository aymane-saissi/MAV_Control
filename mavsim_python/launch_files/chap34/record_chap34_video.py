"""Record the chapter 34 video: the 2024 Air Tractor 502B replayed from its
recorder while the deposit map of water_release/job_report.py appears under
it, lane by lane, and the list of discrepancies fills in. Then the moment
the flow fails on one lane, drawn as the probability of under-dosing; then
the whole job from above, as median, range and probability.

What is data: the track, the spray switch, the flow asked for and the flow
reported. The map is the spray model (through its surrogate) for 40 draws of
what the log does not record. The scenery is invented; the aircraft is a
schematic.

usage: xvfb-run -a python launch_files/chap34/record_chap34_video.py out.mp4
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
RES = json.load(open(ROOT / 'water_release' / 'chap34_results.json'))
import runpy
DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap34' / 'mavsim_chap34.py'), run_name='video')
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


TRACK, RES_JOB, TABLE = DEMO['job'](); WHEN = DEMO['laid_at'](RES_JOB); EVENTS = DEMO['events'](RES_JOB); PS, CK = RES['pass'], RES['checks']
RGBA = {k: DEMO['colours'](RES_JOB, k) for k in ('median', 'range', 'p_under', 'p_over')}
SHEET = RES_JOB['sheet']; NICE = dict(wing_span_m='wing span', mass_kg='weight', airspeed_m_s='speed', release_height_above_cards_m='height', wind_speed_m_s='wind speed', angle_between_flight_and_wind_deg='wind direction',
                                       median_drop_size_um='drop size', relative_humidity_pct='humidity', temperature_C='temperature', spectrum_spread='spectrum spread', heads='atomizers', outer_head_position='outer atomizer')
LEGEND = dict(median=('deposit over the amount asked for, middle draw', 'red: too little · yellow: as asked · green: too much'), range=('how much the unrecorded conditions change it', 'dark: hardly · bright: a lot'),
              p_under=('probability of less than 70 % of the amount asked for', 'white: none · dark red: certain, whatever the conditions'), p_over=('probability of more than 130 %', 'white: none · dark blue: certain'))


def hud(d, title, which, t, speed=None):
    d.rounded_rectangle((14, 12, 900, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 34 · ' + title, fill='white', font=F(21, True))
    d.text((28, 52), 'Air Tractor 502B (2024), from its recorder · the colours on the ground are the spray model, not a measurement', fill=SOFT, font=F(13))
    if speed: d.rounded_rectangle((914, 12, 1084, 52), radius=10, fill=(150, 60, 20, 225)); d.text((928, 21), f'{speed:.0f}× faster', fill='white', font=F(17, True))
    d.rounded_rectangle((14, 96, 900, 156), radius=10, fill=PANEL); d.text((28, 104), 'On the ground: ' + LEGEND[which][0], fill='white', font=F(16, True)); d.text((28, 130), LEGEND[which][1], fill=SOFT, font=F(12))
    d.rounded_rectangle((W - 330, 12, W - 14, 330), radius=10, fill=PANEL); d.text((W - 316, 20), 'what the map is built on', fill='white', font=F(15, True))
    for k, (name, (a, b, st)) in enumerate(SHEET.items()):
        col = (150, 235, 160) if st != 'assumed' else (255, 170, 110); d.text((W - 316, 48 + 22 * k), NICE[name], fill=SOFT, font=F(13)); d.text((W - 30, 48 + 22 * k), st, fill=col, font=F(13, True), anchor='ra')
    seen = [e for e in EVENTS if e[0] <= t]; d.rounded_rectangle((W - 700, H - 190, W - 14, H - 14), radius=10, fill=PANEL); d.text((W - 686, H - 182), f'discrepancies listed so far: {len(seen)}', fill='white', font=F(15, True))
    for k, (te, txt) in enumerate(seen[-5:]):
        d.text((W - 686, H - 154 + 26 * k), ('%5.0f s  ' % te) + (txt if len(txt) < 86 else txt[:83] + '...'), fill=(255, 200, 120) if txt.startswith('flow') else SOFT, font=F(12))


def segment(t0, t1, secs, title, which, chart=False):
    w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True, pred=TABLE); w.view.show(); item = DEMO['add_map'](w.view, RES_JOB, RGBA[which]); T = w.T; n = int(secs * FPS)
    for f in range(n):
        t = t0 + (t1 - t0) * f / (n - 1); wide = 0.5 < f / n < 0.7
        i, on = w.update(t, chase_distance=750.0 if wide else 240.0, elevation=42.0 if wide else 20.0, orbit=30.0 if wide else 18.0 * np.sin(f / n * 2 * np.pi)); w.lanes.setVisible(False); DEMO['show_until'](item, RGBA[which], WHEN, t)
        app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); hud(d, title, which, t, (t1 - t0) / secs)
        if chart:
            m = (T['t'] > t - 24) & (T['t'] <= t); flow_chart(d, (14, H - 300, 880, H - 14), T['t'][m] - t, T['required'][m], T['applied'][m], TABLE[m], None, ('', 'table from the first runs'))
        ff.stdin.write(Image.alpha_composite(img, ov).convert('RGB').tobytes())
    w.view.close()


def overview(secs_each):
    w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True, pred=TABLE); w.view.show(); T = w.T; on = T['on'] == 1; t = float(T['t'][-1]); item = DEMO['add_map'](w.view, RES_JOB, RGBA['median'])
    w.update(t, follow=False); w.lanes.setVisible(False); o = w.view.opts; o['center'] = pg.Vector(float(np.mean(T['x'][on])), float(np.mean(T['y'][on])), 0.0); o['distance'] = 2100.0; o['elevation'] = 89.0; o['azimuth'] = -90.0
    for which in ('median', 'range', 'p_under'):
        DEMO['show_until'](item, RGBA[which], WHEN, t); w.view.update(); app.processEvents(); app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); hud(d, 'THE WHOLE JOB FROM ABOVE', which, t)
        d.rounded_rectangle((14, H - 120, 880, H - 14), radius=10, fill=PANEL)
        d.text((28, H - 110), f"Below 70 % of the amount asked for: {100 * RES_JOB['share_under'][1]:.0f} % of the area, or anything from {100 * RES_JOB['share_under'][0]:.0f} to {100 * RES_JOB['share_under'][2]:.0f} %,", fill='white', font=F(16, True))
        d.text((28, H - 84), 'depending on wind, height, load and atomizers, none of which the log records.', fill='white', font=F(16, True))
        d.text((28, H - 52), f"Under-dosed whatever those were: {RES_JOB['sure_under_ha']:.1f} ha of {RES_JOB['area_ha']:.0f}. Between two lanes the spacing is {RES_JOB['lane_gaps'][0]['spacing_m']:.0f} m, not 20: not flown, or not field.", fill=SOFT, font=F(14))
        fr = Image.alpha_composite(img, ov).convert('RGB').tobytes()
        for _ in range(int(secs_each * FPS)): ff.stdin.write(fr)
    w.view.close()


card([('From a flight log to a map of what reached the ground,', 36, 'white', 270), ('with its uncertainty and a written list of what does not add up.', 36, 'white', 320),
      ('One run joins the log reader, the flow table, the fast spray model and its error bars.', 21, SOFT, 395), ('It is the procedure a blind field test would follow. It tests the software, not the spray model.', 19, SOFT, 435),
      ('The flight is real. The scenery around the treated crop is invented.', 16, (150, 165, 190), 495)], 6.0)
t_first = 1820.0                # half an hour into the job, with a third of the lanes laid
segment(t_first, t_first + 150.0, 18.0, 'THE MAP APPEARS AS EACH LANE IS FLOWN', 'median')
card([('Forty-five minutes later the flow fails on one lane.', 38, YEL, 330), ('The pipeline lists it twice: in the flow, and on the ground.', 22, 'white', 400), ('The ground is now coloured by the probability of under-dosing.', 19, SOFT, 450)], 3.5)
segment(2736.0, 2792.0, 14.0, 'A FLOW FAULT, AND WHERE IT LANDS', 'p_under', chart=True)
overview(4.5)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 46), f'Six checks of the software, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True))
ok = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107)); f5 = CK['H5_found']
rows = [('The map holds all the liquid the recorder reports', PS['H1_volume_kept'], f"worst difference over 40 draws: {CK['H1_worst_pct']:.2f} %"),
        ('One straight pass on the map is the fast model\'s own pattern', PS['H2_one_pass_is_the_surrogate'], f"width within {CK['H2_worst_pct']:.1f} % on 20 settings"),
        ('The ranges hold when the truth is the full spray model', PS['H3_ranges_hold_on_made_up_jobs'], f"80 made-up jobs: truth inside the 90 % range on {100 * CK['H3_cells_inside']:.0f} % of cells; unevenness inside on {100 * CK['H3_cv_inside']:.0f} % of jobs"),
        ('A lane left out is found', PS['H4_a_skipped_lane_is_found'], f"each of 35 lanes removed in turn: found every time; as flown, {100 * CK['H4_as_flown_share']:.1f} % of the area is listed"),
        ('Flow faults are found', PS['H5_flow_faults_are_found'], f"10 % low {100 * f5['low_10pct']:.0f} %, opening 1 s late {100 * f5['opens_1s_late']:.0f} %, shut-off 1 s late {100 * f5['shuts_1s_late']:.0f} %, 3 s at half flow {100 * f5['half_flow_3s']:.0f} %; false alarms on {100 * CK['H5_clean_listed']:.0f} % of windows"),
        ('Predictions at the collectors are sealed before the readings are opened', PS['H6_sealed_before_opened'], 'a changed, missing or re-sealed file is refused, on all eight field passes')]
for k, (a_, b_, det) in enumerate(rows):
    y = 120 + 92 * k; v, col = ok(b_); d.text((110, y), a_, fill='white', font=F(23, True)); d.text((110, y + 36), det, fill=SOFT, font=F(17)); d.text((W - 110, y + 10), v, fill=col, font=F(22, True), anchor='ra')
d.text((110, 690), 'None of this is a test against a field measurement. For this flight ten of twelve inputs were not recorded,', fill=SOFT, font=F(19))
d.text((110, 722), 'so its map shows what the model allows, not what happened. The blind field test (28d) still waits for data.', fill=SOFT, font=F(19))
for _ in range(13 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
