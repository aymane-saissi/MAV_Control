"""
mavsim_python
    - Chapter 44: the chapter 12 flight through a real city

    The city of chapters 12 to 17 is invented. Here the same 3D planner
    (an RRT of Dubins airplane paths) and the same full simulation (6-DOF
    dynamics, sensors, the 15-state EKF, the chapter 6 autopilot, the chapter
    10 path follower, wind and gusts) fly through the real building
    footprints of a district of Paris, London or Tokyo.

    CITY chooses the district, each 2.4 km on a side:
      'paris_la_defense'   La Defense and the Seine
      'london_city'        the City of London, the Thames and the Shard
      'tokyo_shinjuku'     Nishi-Shinjuku

    The tour is found from the map: start over the open ground furthest from
    the tallest tower, climb to pass over that tower, come down to 35 m over
    the nearest open ground that can be reached, and fly back.

    What is real: the outlines, and the heights that are tagged. Buildings
    with no tagged height stand at floors x 3.2 m or at 12 m; roofs and
    ground are flat. Nothing is fetched when this runs: the footprints are in
    worlds/ (made once by tools/make_real_city.py).
    Footprints (c) OpenStreetMap contributors, Open Database Licence.

    This is a planning exercise on real geometry. Flying like this over
    these places is not permitted.

    In the 3D view: cyan = planned path (thin lines drop to the ground to show
    its altitude), yellow = RRT trees, rings on poles = the tour goals.
    See water_release/chap44_report.md.
"""
import os, sys
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).parents[2]))
import time
import numpy as np
import pyqtgraph as pg
from message_types.msg_real_city_map import MsgRealCityMap
from planners.tour_mission_3d import TourMission3D
from planners.real_city_tour import RealCityTour
from viewers.real_city_viewer import RealCityViewer

CITY = 'london_city'     # 'paris_la_defense', 'london_city' or 'tokyo_shinjuku'
SEED = 0                 # the RRT's and the wind's seed
WIND_NE = None           # steady wind (north, east) in m/s; None = random, up to 4 m/s
SHOW_TREES = True        # draw the RRT trees of every leg
AUTO_CAMERA = True       # False: move the camera with the mouse
REAL_TIME_FACTOR = 4.0   # simulated seconds per wall-clock second (if the computer keeps up)

if __name__ == '__main__':
    city = MsgRealCityMap(CITY)
    print(f'Chapter 44: {city.name}, {len(city.polygons)} buildings, tallest {city.building_max_height:.0f} m, seed {SEED}')
    mission = TourMission3D(city, seed=SEED, wind_ne=WIND_NE, planner_cls=RealCityTour)
    for g in mission.planner.goals: print(f"  {g['label']:24s} north {g['ned'].item(0):5.0f} m, east {g['ned'].item(1):5.0f} m, {-g['ned'].item(2):4.0f} m up")
    app = pg.QtWidgets.QApplication([])
    viewer = RealCityViewer(app, city, [mission.uav.color], size=(1400, 850))
    viewer.show_path_3d(mission.planner.path_points(3.0))
    viewer.show_tree_3d(mission.planner.tree_segments(), color=(1.0, 0.95, 0.3, 0.5 if SHOW_TREES else 0.0))
    viewer.show_goals_3d(mission.planner.goals)
    hud = pg.QtWidgets.QLabel(viewer.window)
    hud.setStyleSheet('QLabel { background-color: rgba(10, 16, 24, 170); color: white; padding: 10px; border-radius: 8px; font-family: Menlo, monospace; font-size: 13px; }')
    hud.move(14, 14); hud.show()

    def hud_text():
        s = mission.uav.state; info = mission.leg_info()
        rows = [f'<b>{city.name.upper()} - DUBINS AIRPLANE RRT</b>', f'T+{mission.t:6.1f} s &nbsp; wind {np.hypot(*mission.wind_ne):.1f} m/s + gusts',
                f'altitude {s.altitude:5.1f} m &nbsp; nearest building {city.clearance(s.north, s.east, s.altitude):4.0f} m &nbsp; airspeed {s.Va:4.1f} m/s',
                f"<span style='color:#78e6ff'>leg {info['leg']}/{mission.waypoints.num_waypoints - 1}: {info['segment']}, planned {info['gamma']:+.1f} deg</span>"]
        rows += [f"<span style='color:#bbbbbb'>[{t:5.1f}s] {e}</span>" for t, e in mission.events[-3:]] + ["<span style='color:#999999'>footprints (c) OpenStreetMap contributors</span>"]
        return '<br>'.join(rows)

    cam = None; t_wall0 = time.time()
    while mission.phase != 'DONE' and viewer.window.isVisible():
        for _ in range(5): mission.step()
        viewer.update(mission); viewer.labels[0].setData(text='')
        if AUTO_CAMERA:
            s = mission.uav.state; az = np.degrees(np.arctan2(np.cos(s.chi), np.sin(s.chi))) + 205; target = np.array([s.east, s.north, s.altitude, 260, 16, az])
            if cam is None: cam = target
            else: d_az = (target[5] - cam[5] + 180) % 360 - 180; cam[:3] = target[:3]; cam[3:5] += 0.05 * (target[3:5] - cam[3:5]); cam[5] += 0.05 * d_az
            viewer.set_camera(cam[0:3], cam[3], cam[4], cam[5])
        hud.setText(hud_text()); hud.adjustSize(); app.processEvents()
        lag = mission.t / REAL_TIME_FACTOR - (time.time() - t_wall0)
        if lag > 0: time.sleep(lag)
    print('Mission log:')
    for t, e in mission.events: print(f'  [{t:6.1f} s] {e}')
    if viewer.window.isVisible(): pg.exec()
