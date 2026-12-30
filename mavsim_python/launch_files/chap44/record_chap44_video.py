"""Record a chapter 44 video: the chapter 12 tour flown through one real district.
A turn round the district, then the whole flight at eight times its speed from
behind the aircraft, then the marks.

usage: xvfb-run -a python launch_files/chap44/record_chap44_video.py london_city out.mp4
       (also paris_la_defense, tokyo_shinjuku; about 12 minutes each without a graphics card)
"""
import contextlib, io, json, os, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, os.fspath(ROOT))
import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt.QtGui import QImage
from PIL import Image, ImageDraw, ImageFont
from message_types.msg_real_city_map import MsgRealCityMap
from planners.tour_mission_3d import TourMission3D
from planners.real_city_tour import RealCityTour
from viewers.real_city_viewer import RealCityViewer

key, out = sys.argv[1], sys.argv[2]; W, H, FPS, SPEED = 1600, 900, 25, 8; RES = json.load(open(ROOT / 'water_release' / 'chap44_results.json'))
F = lambda s_, b=False: ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf', s_)
BG, INK, SOFT, AMBER, GREEN, RED = (13, 16, 20), (230, 234, 240), (154, 164, 178), (255, 178, 36), (95, 211, 141), (255, 107, 87)
city = MsgRealCityMap(key)
with contextlib.redirect_stdout(io.StringIO()): mission = TourMission3D(city, seed=0, planner_cls=RealCityTour)
app = pg.QtWidgets.QApplication([]); viewer = RealCityViewer(app, city, [mission.uav.color], size=(W, H))
viewer.show_path_3d(mission.planner.path_points(3.0)); viewer.show_tree_3d(mission.planner.tree_segments(), color=(1.0, 0.95, 0.3, 0.35)); viewer.show_goals_3d(mission.planner.goals)
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '23', '-preset', 'slow', '-movflags', '+faststart', out], stdin=subprocess.PIPE)


def grab():
    app.processEvents(); im = viewer.window.grabFramebuffer().convertToFormat(QImage.Format_RGB888)
    a = np.frombuffer(im.constBits().asstring(im.sizeInBytes()), np.uint8).reshape(im.height(), im.bytesPerLine())
    return Image.fromarray(a[:, :im.width() * 3].reshape(im.height(), im.width(), 3).copy()).resize((W, H))


def frame(lines, foot=True):
    im = grab(); g = ImageDraw.Draw(im, 'RGBA'); hgt = 22 + 27 * len(lines); g.rounded_rectangle((18, 18, 18 + max(g.textlength(t, font=F(19, k == 0)) for k, t in enumerate(lines)) + 28, 18 + hgt), 8, fill=(13, 16, 20, 205))
    for k, t in enumerate(lines): g.text((32, 28 + 27 * k), t, font=F(19, k == 0), fill=AMBER if k == 0 else INK)
    if foot: t = 'Footprints © OpenStreetMap contributors · heights not tagged are guessed · windows, colours and roofs drawn by rule · flat ground · a planning exercise, not a permitted flight'; g.rectangle((0, H - 34, W, H), fill=(13, 16, 20, 215)); g.text((18, H - 28), t, font=F(15), fill=SOFT)
    ff.stdin.write(im.tobytes())


def card(lines, secs):
    im = Image.new('RGB', (W, H), BG); g = ImageDraw.Draw(im); y = 150
    g.polygon([(110, 120), (134, 62), (158, 120), (146, 120), (134, 92), (122, 120)], fill=AMBER); g.text((176, 76), 'A E R I S', font=F(30, True), fill=INK)
    for text, size, colour, bold in lines: y += int(size * 0.5); g.text((110, y), text, font=F(size, bold), fill=colour); y += int(size * 1.25)
    for _ in range(int(secs * FPS)): ff.stdin.write(im.tobytes())


m = city.meta; hf = m['height_from']; n = len(city.polygons)
card([('Chapter 44', 26, AMBER, True), (f"The chapter 12 flight through {m['name']}", 46, INK, True), ('', 10, INK, False),
      (f"{n:,} real building footprints from OpenStreetMap, 2.4 km on a side, tallest {city.building_max_height:.0f} m.", 25, SOFT, False),
      (f"Height from a tag: {100 * hf['height_tag'] / n:.0f} %. From a floor count: {100 * hf['floors_times_3_2_m'] / n:.0f} %. Guessed at 12 m: {100 * hf['default_12_m'] / n:.0f} %.", 25, SOFT, False), ('', 10, INK, False),
      ('The same 3D planner and the same full simulation as in the invented city. Nothing is fetched at run time.', 25, SOFT, False)], 4.5)
viewer.update(mission); viewer.labels[0].setData(text=''); Wd = city.city_width
for k in range(175):                                               # a turn round the district
    viewer.set_camera(np.array([Wd / 2, Wd / 2, 80.0]), 2500 - 4 * k, 20 + 0.03 * k, -130 + 0.9 * k)
    frame([m['name'], f'{n:,} buildings · cyan: the planned tour · yellow: the planner’s tree'])
cam = None; least = 1e9
while mission.phase != 'DONE':
    for _ in range(4 * SPEED): mission.step()
    viewer.update(mission); viewer.labels[0].setData(text=''); s = mission.uav.state; cl = city.clearance(s.north, s.east, s.altitude); least = min(least, cl)
    az = np.degrees(np.arctan2(np.cos(s.chi), np.sin(s.chi))) + 205; target = np.array([s.east, s.north, s.altitude, 270, 15, az])
    if cam is None: cam = target
    else: d_az = (target[5] - cam[5] + 180) % 360 - 180; cam[:3] = target[:3]; cam[3:5] += 0.2 * (target[3:5] - cam[3:5]); cam[5] += 0.2 * d_az
    viewer.set_camera(cam[0:3], cam[3], cam[4], cam[5])
    frame([f"{m['name']} · {SPEED}× speed", f'T+{mission.t:5.0f} s   altitude {s.altitude:4.0f} m   nearest building {cl:3.0f} m (least so far {least:.0f} m)', mission.events[-1][1]])
for k in range(100):                                               # pull back over what was flown
    viewer.set_camera(np.array([Wd / 2, Wd / 2, 80.0]), 3000, 32, 40 + 0.5 * k); frame([m['name'], f'flown in {mission.t:.0f} s · never nearer than {least:.0f} m to a building'])
P = RES['pass']; C5 = RES['C5']; me = [f for f in RES['flights'] if f['city'] == key]
rows = [('C1', f"{RES['C1'][key]['buildings']:,} buildings; every height’s source recorded"), ('C2', f"planner’s map never below a footprint; fatter at {100 * RES['C2'][key]['planner_higher_share']:.0f} % of points"),
        ('C3', 'the plan is clear of every footprint by 10 m'), ('C4', 'flown clear, by 5 m or more, within 20 m of the plan'), ('C5', f"{C5['flown_clean']} of {C5['tours']} tours over five seeds and three cities flown clean"),
        ('C6', 'the invented city’s tour is unchanged'), ('C7', 'nothing fetched at run time')]
card([('Seven marks, fixed before the code', 26, AMBER, True)] + [(f"{'met      ' if P[[k for k in P if k.startswith(a)][0]] else 'NOT MET  '}{a}  {b}", 23, GREEN if P[[k for k in P if k.startswith(a)][0]] else RED, False) for a, b in rows]
     + [('', 8, INK, False), (f"Here: {sum(f['planned'] and f['finished'] and not f['touched'] for f in me)} of {len(me)} tours clean.", 21, SOFT, False),
        ('Real outlines; many heights are guesses; flat roofs and ground. Whether it looks good is judged by eye.', 21, SOFT, False), ('Footprints © OpenStreetMap contributors, Open Database Licence.', 21, SOFT, False)], 8)
ff.stdin.close(); ff.wait(); print('wrote', out)
