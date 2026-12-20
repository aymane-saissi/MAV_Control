"""Record the chapter 36 video. First the card lines: two field passes with the
spray model's pattern as the wind is turned from along the track to fully
across it. Then the recorded AT-502B job from above, each cell coloured by
whether the draws agree on it, at four levels of record and with and without
the sideways allowance. Then a stretch of the flight over the last of those
maps.

What is data: the cards; the track and flow of the flight. The maps are the
spray model for 40 draws of what is not known; for the levels above
"nothing recorded" the conditions are made up. The scenery is invented; the
aircraft is a schematic.

usage: xvfb-run -a python launch_files/chap36/record_chap36_video.py out.mp4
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
RES = json.load(open(ROOT / 'water_release' / 'chap36_results.json'))
import runpy
DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap36' / 'mavsim_chap36.py'), run_name='video')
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


sys.path.insert(0, os.fspath(ROOT / 'tools'))
import test_lateral_shift as LS
A, B, PS = RES['part_A'], RES['part_B'], RES['pass']; RUNS = json.load(open(ROOT / 'water_release' / 'chap36_runs.json')); PP = {pid: LS.Pass(pid, RUNS) for pid in LS.IDS}; C34 = DEMO['C34']; FR = DEMO['FR']


def chart(pid, angle, secs=None, frames=1):
    """one frame of the card chart: the cards, the model as stated, the model with the wind turned to `angle`"""
    p = PP[pid]; row = LS.ROWS[LS.IDS.index(pid)]; im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); x0, y0, x1, y1 = 130, 190, W - 90, H - 170; top = 18.0
    px = lambda v: x0 + (v - p.st[0] + 3) / (p.st[-1] - p.st[0] + 6) * (x1 - x0); py = lambda v: y1 - min(v, top) / top * (y1 - y0)
    d.text((90, 40), f"{'M-18B' if pid.startswith('M') else 'Thrush 510G'}, pass {pid[-1]}: a line of cards across the track", fill='white', font=F(32, True))
    d.text((90, 92), f"wind at the airfield station: {row['weather_wind_m_s']} m/s from {row['weather_wind_from']}, {row['weather_wind_behavior']}; flight recorded as '{row['flight_path_note']}'; no track, no wind at the cards", fill=SOFT, font=F(18))
    for g in (0, 5, 10, 15): d.line((x0, py(g), x1, py(g)), fill=(50, 62, 80), width=1); d.text((x0 - 14, py(g)), f'{g} %', fill=SOFT, font=F(14), anchor='rm')
    for v in range(int(p.st[0]), int(p.st[-1]) + 1, 6): d.text((px(v), y1 + 10), f'{v:+d} m' if v else 'flight line', fill=SOFT, font=F(14), anchor='ma')
    bw = (px(3) - px(0)) * 0.4
    for s_, sh in zip(p.st, p.share): d.rectangle((px(s_) - bw, py(100 * sh), px(s_) + bw, y1), fill=(120, 130, 145))
    d.line((px(p.centre), y0, px(p.centre), y1), fill='white', width=2); d.text((px(p.centre) + 8, y0 + 2), f"cards' centre {p.centre:+.0f} m", fill='white', font=F(16, True))
    n = p.shares('N', 0.0); d.line([(px(a), py(100 * b)) for a, b in zip(p.st, n)], fill=(200, 200, 200), width=2); m = p.shares('W', angle, 1.0); cm = LS.centre(m, p.st); d.line([(px(a), py(100 * b)) for a, b in zip(p.st, m)], fill=BLUE, width=4)
    d.line((px(cm), y1 - 60, px(cm), y1), fill=BLUE, width=3)
    for k, (lab, c) in enumerate((("cards: each card's share of the line's coverage", (120, 130, 145)), ('spray model as stated (wind 7.5 degrees off the flight line)', (200, 200, 200)), (f'spray model, wind turned to {angle:.0f} degrees off the flight line: centre {cm:+.1f} m', BLUE))):
        d.rectangle((x0 + 20, y0 + 10 + 30 * k, x0 + 50, y0 + 26 + 30 * k), fill=c); d.text((x0 + 62, y0 + 8 + 30 * k), lab, fill='white', font=F(17))
    d.text((90, H - 110), f"Wind fully across the track, at the stated speed, puts the model's centre at {p.predicted_centre('W', 90.0):+.0f} m. The cards' centre is at {p.centre:+.0f} m.", fill=YEL, font=F(21, True))
    short = abs(p.predicted_centre('W', 90.0) - p.centre) > 3.0
    d.text((90, H - 70), ('The record says the flight was within 15 degrees of the wind. Something is missing: a stronger wind at the cards, a track not over the middle card, or sideways carry the model lacks.' if short else
                          'Here the stated speed is enough, but only with the wind fully across the track, and the record says the flight was within 15 degrees of it.'), fill=SOFT, font=F(15))
    b = im.tobytes()
    for _ in range(frames): ff.stdin.write(b)


def sweep(pid, secs=7.0, hold=3.0):
    n = int(secs * FPS)
    for f in range(n): chart(pid, 7.5 + (90.0 - 7.5) * min(1.0, f / (0.75 * n)))
    chart(pid, 90.0, frames=int(hold * FPS))


LEVELS = [(0, 15.0, 'RECORDED: TRACK AND FLOW ONLY', 'what the log really holds'), (2, 15.0, 'IF WIND AND NOZZLE SETUP WERE RECORDED', 'made-up conditions: wind 3 m/s at 45 degrees to the lanes'), (3, 15.0, 'IF HEIGHT, WEIGHT AND WEATHER WERE RECORDED TOO', 'made-up conditions'),
          (3, 0.0, 'THE SAME, IF THE MODEL HAD NO SIDEWAYS ERROR', 'made-up conditions; the 15 m allowance for the error seen on field cards removed')]
MAPS = [DEMO['job'](lv, DEMO['MADE_UP_WIND'], sh) for lv, sh, _, _ in LEVELS]


def hud(d, title, sub, share, res, speed=None):
    d.rounded_rectangle((14, 12, 980, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 36 · ' + title, fill='white', font=F(21, True)); d.text((28, 52), 'Air Tractor 502B (2024) · ' + sub, fill=SOFT, font=F(13))
    if speed: d.rounded_rectangle((994, 12, 1164, 52), radius=10, fill=(150, 60, 20, 225)); d.text((1008, 21), f'{speed:.0f}× faster', fill='white', font=F(17, True))
    d.rounded_rectangle((14, 96, 980, 156), radius=10, fill=PANEL); d.text((28, 104), 'Each cell over 40 draws of what is not known: do the draws agree?', fill='white', font=F(16, True))
    for k, (lab, c) in enumerate((('too little', (215, 48, 39)), ('as asked', (247, 247, 200)), ('too much', (69, 117, 180)), ('not settled', (150, 150, 150)))): d.rectangle((28 + 170 * k, 132, 46 + 170 * k, 146), fill=c); d.text((54 + 170 * k, 130), lab, fill=SOFT, font=F(13))
    d.rounded_rectangle((W - 420, 12, W - 14, 150), radius=10, fill=PANEL); d.text((W - 406, 20), 'settled', fill=SOFT, font=F(15)); d.text((W - 406, 42), f'{100 * share:.0f} % of the field', fill='white', font=F(34, True))
    d.text((W - 406, 92), f"below 70 % of the dose: {100 * res['share_under'][1]:.0f} % of the field", fill=SOFT, font=F(14)); d.text((W - 406, 114), f"(anything from {100 * res['share_under'][0]:.0f} to {100 * res['share_under'][2]:.0f} %)", fill=SOFT, font=F(14))


def overview(secs_each):
    T0, res0, cls0, _ = MAPS[0]; w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True); w.view.show(); T = w.T; on = T['on'] == 1; t = float(T['t'][-1]); when = C34['laid_at'](res0); item = C34['add_map'](w.view, res0, DEMO['colours'](res0, cls0))
    w.update(t, follow=False); w.lanes.setVisible(False); o = w.view.opts; o['center'] = pg.Vector(float(np.mean(T['x'][on])), float(np.mean(T['y'][on])), 0.0); o['distance'] = 2100.0; o['elevation'] = 89.0; o['azimuth'] = -90.0
    for (lv, sh, title, sub), (_, res, cls, share) in zip(LEVELS, MAPS):
        C34['show_until'](item, DEMO['colours'](res, cls), when, t); w.view.update(); app.processEvents(); app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); hud(d, title, sub, share, res)
        fr = Image.alpha_composite(img, ov).convert('RGB').tobytes()
        for _ in range(int(secs_each * FPS)): ff.stdin.write(fr)
    w.view.close()


def segment(t0, t1, secs):
    (lv, sh, title, sub), (_, res, cls, share) = LEVELS[3], MAPS[3]; w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True); w.view.show(); rgba = DEMO['colours'](res, cls); when = C34['laid_at'](res); item = C34['add_map'](w.view, res, rgba); n = int(secs * FPS)
    for f in range(n):
        t = t0 + (t1 - t0) * f / (n - 1); wide = 0.5 < f / n < 0.7
        w.update(t, chase_distance=750.0 if wide else 240.0, elevation=42.0 if wide else 20.0, orbit=30.0 if wide else 18.0 * np.sin(f / n * 2 * np.pi)); w.lanes.setVisible(False); C34['show_until'](item, rgba, when, t)
        app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); hud(d, title, sub, share, res, (t1 - t0) / secs)
        ff.stdin.write(Image.alpha_composite(img, ov).convert('RGB').tobytes())
    w.view.close()


card([('On field cards the spray lands 4 to 20 m to one side of where the model puts it.', 34, 'white', 270), ('Chapter 34-R allowed 15 m either way for that and called it an admission, not a repair.', 21, SOFT, 345),
      ('What could cause it? And what does it do to a map of a whole field?', 24, YEL, 410)], 6.0)
sweep('M18B_3'); sweep('M18B_4', 6.0, 3.0)
m = B['settled_share']['mean']; extra = B['added_afterwards_everything_recorded_and_no_sideways_allowance']['mean']
card([('Now a whole field.', 40, 'white', 300), ('A cell is settled if 90 % of the draws agree whether it got too little, enough or too much.', 22, SOFT, 375), ('The flight is real. Above the first level the conditions are made up, to see what a record would buy.', 18, (150, 165, 190), 430)], 4.5)
overview(4.5); segment(1820.0, 1940.0, 12.0)
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 46), f'Five marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True)); ok = lambda b: ('met', (110, 231, 160)) if b else ('not met', (255, 107, 107)); ck = A['checks']; cb = B['checks']
rows = [('One cause predicts a pass from the aircraft\'s other three', PS['L1_one_cause_predicts_a_pass_from_the_others'], f"a larger crossing wind: {ck['best_median_error_m']:.1f} m median error against {ck['nothing_median_error_m']:.1f} m as stated"),
        ('Wind and a track offset can be told apart on the cards', PS['L2_wind_and_track_offset_can_be_told_apart'], f"the wind gives the better shape on {ck['passes_where_W_has_the_better_shape']} of 8 passes: not enough to tell"),
        ('The wind explanation fits the record', PS['L3_the_wind_explanation_is_within_the_record'], f"the M-18B needs the wind fully across the track ({ck['angle_needed_deg']['M-18B']:.0f} degrees), and is still short on three passes of four"),
        ('A common sideways shift moves the map but not the amounts', PS['F1_a_common_shift_moves_the_map_but_not_the_amounts'], f"under-dosed area changes by {cb['F1_points']:.1f} points (limit 3): the field's edges and gaps feel it"),
        ('Recording wind and nozzle setup doubles what is settled', PS['F2_recording_wind_and_nozzles_doubles_what_is_settled'], f"{100 * cb['F2_nothing']:.0f} % to {100 * cb['F2_wind_and_nozzles']:.0f} % of the field; {100 * m[FR.LEVELS[3]]:.0f} % with everything recorded (means over three made-up winds)")]
for k, (a_, b_, det) in enumerate(rows):
    y = 120 + 100 * k; v, col = ok(b_); d.text((110, y), a_, fill='white', font=F(24, True)); d.text((110, y + 38), det, fill=SOFT, font=F(18)); d.text((W - 110, y + 10), v, fill=col, font=F(23, True), anchor='ra')
d.text((110, 650), f"With everything recorded and no sideways error, {100 * extra:.0f} % of the field would be settled.", fill=YEL, font=F(22, True))
d.text((110, 690), 'The unexplained sideways error limits a cell-by-cell map more than the missing records do.', fill=SOFT, font=F(19))
d.text((110, 722), 'Totals for the field are much steadier than the place of any one stripe. The cause cannot be settled without a track and a wind at the cards.', fill=SOFT, font=F(19))
for _ in range(14 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
