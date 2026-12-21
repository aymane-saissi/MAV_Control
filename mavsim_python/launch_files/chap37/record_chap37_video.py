"""Record the chapter 37 video: the recorded AT-502B job with every spray run
painted by what the per-run flow check says of it; the fault on run 42; the
three runs with the spray switch on and no flow reported, and the runs that
fly them again; the rule as planned against the rule repaired afterwards.

What is data: the track and flow of the flight. The verdicts are the check of
water_release/flow_check.py. The scenery is invented; the aircraft is a
schematic. Reads water_release/chap37_results.json. A screenshot of the pilot
site can be given as a second argument; without it that part is left out.

usage: xvfb-run -a python launch_files/chap37/record_chap37_video.py out.mp4 [site.png]
"""
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).resolve().parents[2]))
ROOT = Path(__file__).resolve().parents[2]
import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt.QtGui import QImage
from PIL import Image, ImageDraw, ImageFont
from viewers.spray_replay_viewer import SprayReplayViewer

out = sys.argv[1]; SITE = sys.argv[2] if len(sys.argv) > 2 else None
RES = json.load(open(ROOT / 'water_release' / 'chap37_results.json'))
import runpy
DEMO = runpy.run_path(os.fspath(ROOT / 'launch_files' / 'chap37' / 'mavsim_chap37.py'), run_name='video')
W, H, FPS = 1600, 900, 25
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
PANEL = (8, 18, 10, 205); SOFT = (212, 230, 214); YEL = (255, 210, 100); GREY = (160, 168, 176); RED = (255, 107, 107); GREEN = (110, 231, 160)
KEY = (('learned from', 'learned'), ('nothing to say', None), ('flow fault', 'flow fault'), ('no flow', 'no flow'))
app = pg.QtWidgets.QApplication([])
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                       '-pix_fmt', 'yuv420p', '-crf', '24', '-preset', 'slow', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
T, REPAIRED = DEMO['checked'](None, 0, False); PLANNED = DEMO['checked'](None, 0, True)[1]; PS, CK, REP = RES['pass'], RES['checks'], RES['repaired_after_the_result']
RUN_OF = np.zeros(len(T['t']), int)
for k_, (a_, b_) in enumerate(T['runs']): RUN_OF[a_:b_ + 1] = k_ + 1


def grab(view):
    im = view.grabFramebuffer().convertToFormat(QImage.Format_RGB888)
    a = np.frombuffer(im.constBits().asstring(im.sizeInBytes()), np.uint8).reshape(im.height(), im.bytesPerLine())
    return Image.fromarray(a[:, :im.width() * 3].reshape(im.height(), im.width(), 3).copy()).resize((W, H))


def card(lines, secs):
    im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im)
    for txt, size, col, y in lines:
        d.text((W / 2, y), txt, fill=col, font=F(size, size >= 30), anchor='mm')
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


def flow_chart(d, box, t, span=24.0, top=520.0):
    x0, y0, x1, y1 = box; i = np.flatnonzero((T['t'] >= t - span) & (T['t'] <= t)); x = T['t'][i] - t; on = T['on'][i] == 1
    d.rounded_rectangle(box, radius=10, fill=PANEL); d.text((x0 + 14, y0 + 8), 'boom flow (L/min)', fill='white', font=F(15, True))
    for k, (lab, c) in enumerate((('asked for', GREY), ('reported', YEL), ('spray switch on', (70, 120, 90)))): d.rectangle((x0 + 190 + 150 * k, y0 + 13, x0 + 212 + 150 * k, y0 + 23), fill=c); d.text((x0 + 220 + 150 * k, y0 + 9), lab, fill=SOFT, font=F(13))
    px = lambda v: x0 + 50 + (v + span) / span * (x1 - x0 - 66); py = lambda v: y1 - 26 - np.clip(v, 0, top) / top * (y1 - y0 - 66)
    for a, o in zip(x, on):
        if o: d.rectangle((px(a) - 2, py(top), px(a) + 2, py(0)), fill=(40, 78, 56, 255))
    for g in (0, 200, 400): d.line((px(-span), py(g), px(0), py(g)), fill=(70, 86, 74), width=1); d.text((x0 + 12, py(g) - 7), f'{g}', fill=SOFT, font=F(11))
    for s_ in range(-20, 1, 5): d.text((px(s_), y1 - 20), f'{s_} s' if s_ else 'now', fill=SOFT, font=F(11), anchor='ma')
    if len(x) > 1:
        d.line([(px(a), py(b)) for a, b in zip(x, np.where(on, T['required'][i], 0.0))], fill=GREY, width=2)
        for a, b in zip(x, T['applied'][i]): d.ellipse((px(a) - 3, py(b) - 3, px(a) + 3, py(b) + 3), fill=YEL)


def hud(d, title, sub, big, note, note_colour=YEL, speed=None, key=KEY):
    d.rounded_rectangle((14, 12, 980, 82), radius=10, fill=PANEL); d.text((28, 19), 'CHAPTER 37 · ' + title, fill='white', font=F(21, True)); d.text((28, 52), 'Air Tractor 502B (2024) · ' + sub, fill=SOFT, font=F(13))
    if speed: d.rounded_rectangle((994, 12, 1164, 52), radius=10, fill=(150, 60, 20, 225)); d.text((1008, 21), f'{speed:.0f}× faster', fill='white', font=F(17, True))
    d.rounded_rectangle((14, 96, 980, 156), radius=10, fill=PANEL); d.text((28, 104), 'Each spray run, painted by what the flow check says of it', fill='white', font=F(16, True))
    for k, (lab, c) in enumerate(key): d.rectangle((28 + 190 * k, 132, 46 + 190 * k, 146), fill=tuple(int(255 * v) for v in DEMO['COLOURS'][c])); d.text((54 + 190 * k, 130), lab, fill=SOFT, font=F(13))
    d.rounded_rectangle((W - 500, 12, W - 14, 150), radius=10, fill=PANEL); d.text((W - 486, 20), big[0], fill=SOFT, font=F(15)); d.text((W - 486, 42), big[1], fill='white', font=F(32, True)); 
    for k, line in enumerate(note.split('\n')): d.text((W - 486, 92 + 24 * k), line, fill=note_colour, font=F(16, True))


def viewer(c):
    w = SprayReplayViewer(app, 'at502b', (W, H), view_only=True); DEMO['paint'](w, c); w.view.show(); return w


def stills(items, secs):
    for title, sub, c, t, big, note, colour in items:
        w = viewer(c); on = T['on'] == 1; w.update(t, follow=False); o = w.view.opts; o['center'] = pg.Vector(float(np.mean(T['x'][on])), float(np.mean(T['y'][on])), 0.0); o['distance'] = 2100.0; o['elevation'] = 89.0; o['azimuth'] = -90.0
        w.view.update(); app.processEvents(); app.processEvents(); img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); hud(d, title, sub, big, note, colour)
        fr = Image.alpha_composite(img, ov).convert('RGB').tobytes()
        for _ in range(int(secs * FPS)): ff.stdin.write(fr)
        w.view.close()


def segment(t0, t1, secs, c, title, sub, says):
    """says(run, entry or None) -> (big, note, colour) for the run being flown (run 0: between runs)"""
    w = viewer(c); n = int(secs * FPS); by_run = {e['run']: e for e in c['runs']}
    for f in range(n):
        t = t0 + (t1 - t0) * f / (n - 1); i = int(np.searchsorted(T['t'], t)); r = int(RUN_OF[min(i, len(RUN_OF) - 1)])
        w.update(t, chase_distance=250.0, elevation=21.0, orbit=14.0 * np.sin(f / n * 2 * np.pi)); app.processEvents()
        img = grab(w.view).convert('RGBA'); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); big, note, colour = says(r, by_run.get(r)); hud(d, title, sub, big, note, colour, (t1 - t0) / secs)
        flow_chart(d, (W - 640, H - 250, W - 14, H - 14), t); ff.stdin.write(Image.alpha_composite(img, ov).convert('RGB').tobytes())
    w.view.close()


def says(r, e):
    if not r: return ('between runs', 'spray switch off'), '', YEL
    if e['kind'] is None: return ('spray run', f'run {r}'), 'nothing to say', GREEN
    again = '' if not e.get('flown_again') else '\nflown again by run ' + ', '.join(map(str, e['flown_again_by']))
    return ('spray run', f"run {r}: {e['kind']}"), '\n'.join(e['what'][:2]).replace('spray switch on, ', '') + again, RED if e['kind'] == 'no flow' else YEL


n_planned = len(PLANNED['listed']); n_rep = len(REPAIRED['listed'])
card([('The flow check named the wrong run and missed the worst fault.', 36, 'white', 250), ('A review found it: the check grouped spray runs into "windows", numbered the windows,', 21, SOFT, 325), ('and dropped any window that was mostly zero flow before looking at it.', 21, SOFT, 357),
      ('Here it is made for every spray run, and nothing is dropped.', 24, YEL, 425), ('The flight is real. The scenery around the treated crop is invented.', 16, (150, 165, 190), 485)], 6.5)
stills([('EVERY SPRAY RUN CHECKED', 'the job from above, 62 minutes in: before runs 43 to 45 are flown again', REPAIRED, 3700.0, ('listed', f'{n_rep} of {REPAIRED["checked"]} runs'), 'run 42: flow fault · runs 43, 44, 45: no flow', YEL)], 6.0)
segment(2742.0, 2774.0, 11.0, REPAIRED, 'RUN 42: THE FAULT, UNDER ITS OWN NUMBER', 'the old check called this "window 30" and worked out its cost on run 41', says)
card([('Runs 43, 44 and 45: the spray switch is on and the recorder shows no flow at all.', 30, 'white', 300), ('About 2,950 m of lane. No chapter since 34 had listed them: their windows were dropped by rule.', 20, SOFT, 365), ('The same lanes are flown again by runs 46, 47 and 48. Why there was no flow is not known and is not guessed here.', 20, YEL, 410)], 6.5)
segment(3536.0, 3568.0, 9.0, REPAIRED, 'RUN 43: SPRAY SWITCH ON, NO FLOW REPORTED', 'listed as "no flow"; the check also says whether the ground was flown again', says)
segment(3742.0, 3772.0, 8.0, REPAIRED, 'RUN 46 FLIES THE SAME LANE AGAIN', 'the red ground ahead is run 43', says)
card([('One mark was not met.', 36, 'white', 270), (f'The check as planned listed {n_planned} runs of this job: {100 * CK["K4_ordinary_runs_listed"]:.0f} % of its ordinary runs, where the plan allowed 10 %.', 21, SOFT, 345),
      ('The cause was the new shut-off rule. It was repaired after the result; the verdict stays "not met".', 22, YEL, 400)], 6.0)
stills([('THE RULE AS PLANNED', 'the whole job from above', PLANNED, float(T['t'][-1]), ('listed', f'{n_planned} of {PLANNED["checked"]} runs'), 'false alarms: mark K4 not met', RED),
        ('THE RULE REPAIRED AFTERWARDS (NO MARK)', 'the whole job from above; runs 43 to 45 lie under the runs that flew them again', REPAIRED, float(T['t'][-1]), ('listed', f'{n_rep} of {REPAIRED["checked"]} runs'), f'ordinary runs listed: {100 * REP["ordinary_runs_listed"]:.1f} % (run 42 itself)', GREEN)], 5.0)
if SITE:
    im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); shot = Image.open(SITE).convert('RGB'); shot.thumbnail((W - 420, H - 150)); im.paste(shot, ((W - shot.width) // 2, 110))
    d.text((W / 2, 36), 'The pilot site now uses this check', fill='white', font=F(30, True), anchor='mm'); d.text((W / 2, 78), 'made-up sample job with a run of no flow planted: named by its run, with its likely cost. Simulation, not measurement.', fill=SOFT, font=F(17), anchor='mm')
    for _ in range(int(6.5 * FPS)): ff.stdin.write(im.tobytes())
im = Image.new('RGB', (W, H), (11, 18, 32)); d = ImageDraw.Draw(im); d.text((90, 40), f'Six marks, fixed beforehand: {sum(PS.values())} met', fill='white', font=F(34, True)); ok_ = lambda b: ('met', GREEN) if b else ('not met', RED)
fnd = CK['K4_found']; site = RES['site']
rows = [('Every fault carries the number of the run it lies in', PS['K1_the_right_run'], f"run 42 listed; its likely cost {CK['K1_footprint_median_m2']:,.0f} m2 more under-dosed ground, inside chapter 36-R's range"),
        ('A run with no flow at all is listed, every time', PS['K2_total_loss'], 'each later run in turn set to zero flow, on both jobs: 100 % listed as "no flow"'),
        ('A run with its readings missing is listed, and not as "no flow"', PS['K3_missing_readings'], 'each later run in turn blanked, on both jobs: 100 % listed as "readings missing"'),
        ('Nothing lost: the four faults of chapter 34 found, few false alarms', PS['K4_nothing_lost'], f"found {100 * min(fnd.values()):.0f} to 100 %, but {100 * CK['K4_ordinary_runs_listed']:.0f} % of ordinary runs listed (10 % allowed). Repaired after: {100 * REP['ordinary_runs_listed']:.1f} %"),
        ('The recorded loss: runs 43, 44, 45 listed and marked flown again', PS['K5_the_recorded_loss'], 'by runs 46, 47 and 48'),
        ('The pilot site: no-3D fallback, uploads in memory, boundary, speed set-aside', PS['K6_the_pilot'], f"without 3D the visitor ends on the report; a 5 MB upload writes {site['upload_5_MB']['moved_to_disk']} files; {site['pilot_tests']}")]
for k, (a_, b_, det) in enumerate(rows):
    y = 108 + 92 * k; v, col = ok_(b_); d.text((110, y), a_, fill='white', font=F(23, True)); d.text((110, y + 36), det, fill=SOFT, font=F(16)); d.text((W - 110, y + 10), v, fill=col, font=F(23, True), anchor='ra')
d.text((110, 680), 'The flow check reads the recorder alone: no spray model is involved, and what it lists is real.', fill=YEL, font=F(19, True))
d.text((110, 716), 'What a fault cost on the ground is still a simulation. Faults were planted by hand; a wider benchmark is the next chapter.', fill=SOFT, font=F(19))
for _ in range(15 * FPS): ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
