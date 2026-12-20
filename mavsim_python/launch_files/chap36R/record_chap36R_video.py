"""Record the chapter 36-R video: the recorded AT-502B job from above while
the draws behind the map are pooled from 40 to 1,280, then the levels of
record at 640 draws, then a stretch of the flight.

What is data: the track and flow of the flight. The maps are the spray model
for pooled draws of what is not known; above "nothing recorded" the
conditions are made up. The scenery is invented; the aircraft is a schematic.
Reads the batches of tools/test_field_reliability_r.py (set CHAP36R_CACHE to
where they are; missing ones are computed, half a minute each).

usage: xvfb-run -a python launch_files/chap36R/record_chap36R_video.py out.mp4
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
RES = json.load(open(ROOT / 'water_release' / 'chap36R_results.json'))
import runpy
DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap36R' / 'mavsim_chap36R.py'), run_name='video')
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


FRR, C34 = DEMO['FRR'], DEMO['C34']; T, GR = DEMO['grid'](); WHEN = C34['laid_at'](GR); PS, CK, LAD, R42, BD = RES['pass'], RES['checks'], RES['ladder_mean_of_three_winds'], RES['run_42'], RES['boundary']
files = lambda name, k: [FRR.batch(name, b) for b in range(k)]


def hud(d, title, sub, share, note, speed=None):
    d.rounded_rectangle((14, 12, 980, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 36-R · ' + title, fill='white', font=F(21, True)); d.text((28, 52), 'Air Tractor 502B (2024) · ' + sub, fill=SOFT, font=F(13))
    if speed: d.rounded_rectangle((994, 12, 1164, 52), radius=10, fill=(150, 60, 20, 225)); d.text((1008, 21), f'{speed:.0f}× faster', fill='white', font=F(17, True))
    d.rounded_rectangle((14, 96, 980, 156), radius=10, fill=PANEL); d.text((28, 104), 'Each cell: do at least 90 % of the draws agree on it?', fill='white', font=F(16, True))
    for k, (lab, c) in enumerate((('too little', (215, 48, 39)), ('as asked', (247, 247, 200)), ('too much', (69, 117, 180)), ('not settled', (150, 150, 150)))): d.rectangle((28 + 170 * k, 132, 46 + 170 * k, 146), fill=c); d.text((54 + 170 * k, 130), lab, fill=SOFT, font=F(13))
    d.rounded_rectangle((W - 420, 12, W - 14, 150), radius=10, fill=PANEL); d.text((W - 406, 20), 'settled', fill=SOFT, font=F(15)); d.text((W - 406, 42), f'{100 * share:.1f} % of the field', fill='white', font=F(34, True)); d.text((W - 406, 100), note, fill=YEL, font=F(17, True))


def stills(items, secs):
    w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True); w.view.show(); Tv = w.T; on = Tv['on'] == 1; t = float(Tv['t'][-1]); item = None
    w.update(t, follow=False); w.lanes.setVisible(False); o = w.view.opts; o['center'] = pg.Vector(float(np.mean(Tv['x'][on])), float(np.mean(Tv['y'][on])), 0.0); o['distance'] = 2100.0; o['elevation'] = 89.0; o['azimuth'] = -90.0
    for title, sub, name, k, note in items:
        cls, ok, share = FRR.pooled_map(files(name, k)); rgba = DEMO['colours'](cls, ok)
        if item is None: item = C34['add_map'](w.view, GR, rgba)
        C34['show_until'](item, rgba, WHEN, t); w.view.update(); app.processEvents(); app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); hud(d, title, sub, share, note)
        fr = Image.alpha_composite(img, ov).convert('RGB').tobytes()
        for _ in range(int(secs * FPS)): ff.stdin.write(fr)
    w.view.close()


def segment(t0, t1, secs, name, k, title, sub, note):
    cls, ok, share = FRR.pooled_map(files(name, k)); rgba = DEMO['colours'](cls, ok); w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True); w.view.show(); item = C34['add_map'](w.view, GR, rgba); n = int(secs * FPS)
    for f in range(n):
        t = t0 + (t1 - t0) * f / (n - 1); wide = 0.5 < f / n < 0.7
        w.update(t, chase_distance=750.0 if wide else 240.0, elevation=42.0 if wide else 20.0, orbit=30.0 if wide else 18.0 * np.sin(f / n * 2 * np.pi)); w.lanes.setVisible(False); C34['show_until'](item, rgba, WHEN, t)
        app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); hud(d, title, sub, share, note, (t1 - t0) / secs)
        ff.stdin.write(Image.alpha_composite(img, ov).convert('RGB').tobytes())
    w.view.close()


card([('Chapter 36 said 11 % of this field could be classed cell by cell.', 36, 'white', 270), ('A review found that number moved with the random seed: 3 % to 17 % from one run of 40 draws to the next.', 21, SOFT, 345),
      ('Here the draws are pooled until the picture stops changing.', 24, YEL, 410), ('The flight is real. The scenery around the treated crop is invented.', 16, (150, 165, 190), 470)], 6.0)
stills([('WHAT THE LOG HOLDS: TRACK AND FLOW ONLY', 'the same case, more and more draws pooled', 'nothing', k, f'{40 * k} draws pooled') for k in (1, 2, 4, 8, 16, 32)], 2.6)
card([('With nothing but track and flow, about 2 to 3 % of the field can be classed.', 34, 'white', 310), ('Now what a record would buy, at 640 draws. The conditions are made up: wind 3 m/s at 45 degrees to the lanes.', 20, SOFT, 385)], 4.5)
stills([('IF WIND AND NOZZLE SETUP WERE RECORDED', 'made-up conditions · 640 draws', 'truth1_level2', 16, '640 draws pooled'), ('IF HEIGHT, WEIGHT AND WEATHER WERE RECORDED TOO', 'made-up conditions · 640 draws', 'truth1_level3', 16, '640 draws pooled'),
        ('THE SAME, IF THE MODEL HAD NO SIDEWAYS ERROR', 'made-up conditions; the 15 m allowance removed · 640 draws', 'truth1_level3_no_allowance', 16, '640 draws pooled')], 4.0)
segment(1820.0, 1930.0, 11.0, 'truth1_level3_no_allowance', 16, 'THE SAME, IF THE MODEL HAD NO SIDEWAYS ERROR', 'made-up conditions; the 15 m allowance removed · 640 draws', '640 draws pooled')
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 46), f'Five marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True)); ok_ = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107))
rows = [('The settled share has stopped moving by 640 draws', PS['S1_converged'], f"nothing recorded: {100 * CK['S1_nothing_640_and_1280'][0]:.1f} % at 640 draws, {100 * CK['S1_nothing_640_and_1280'][1]:.1f} % at 1,280: still falling. Wind and nozzles: {100 * CK['S1_wind_and_nozzles_640_and_1280'][0]:.1f} % and {100 * CK['S1_wind_and_nozzles_640_and_1280'][1]:.1f} %"),
        ('Recording wind and nozzle setup at least doubles what is settled', PS['S2_recording_wind_and_nozzles_doubles_what_is_settled'], f"{100 * LAD['nothing']:.0f} % to {100 * LAD['wind_and_nozzles']:.0f} % of the field; {100 * LAD['everything']:.0f} % with everything; {100 * LAD['everything_no_allowance']:.0f} % with no sideways error"),
        ('The fault on run 42, on the same ground against the flow asked for', PS['S3_run_42_on_the_same_ground'], f"more under-dosed ground in {R42['draws']} of {R42['draws']} draws: {R42['extra_m2'][1]:.0f} m2 ({R42['extra_m2'][0]:.0f} to {R42['extra_m2'][2]:.0f})" if R42['share_of_draws_with_more_under_dosed'] == 1.0 else f"{100 * R42['share_of_draws_with_more_under_dosed']:.1f} % of draws"),
        ('Ground flown outside the model\'s speed range is set aside', PS['S4_unsupported_speeds_set_aside'], f"AT-802: {BD['at802']['not_assessed_ha']:.0f} ha of {BD['at802']['not_assessed_ha'] + BD['at802']['assessed_ha']:.0f} not assessed"),
        ('A field boundary can be supplied, or inferred by a stated rule', PS['S5_boundary'], f"a lane left out inside a supplied boundary is counted; by the rule the AT-502B field gains {BD['at502b_rule']['added_ha']:.0f} ha between lanes")]
for k, (a_, b_, det) in enumerate(rows):
    y = 120 + 100 * k; v, col = ok_(b_); d.text((110, y), a_, fill='white', font=F(24, True)); d.text((110, y + 38), det, fill=SOFT, font=F(17)); d.text((W - 110, y + 10), v, fill=col, font=F(23, True), anchor='ra')
d.text((110, 650), 'Chapter 36\'s low numbers were too high; its high ones stand. The conclusion is firmer: from this log, almost no cell can be classed.', fill=YEL, font=F(19, True))
d.text((110, 690), 'A statement at the 90 % level about single cells needs hundreds of draws, not forty.', fill=SOFT, font=F(19))
d.text((110, 722), 'All of this is simulation. What reached the ground on this flight has not been measured.', fill=SOFT, font=F(19))
for _ in range(14 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
