"""
test_real_city
    - chapter 44, marks C1 to C7: the chapter 12 tour flown through the real
      building footprints of three districts. Plan: water_release/chap44_plan.json.
      Writes water_release/chap44_results.json.

    usage: xvfb-run -a python tools/test_real_city.py          (about 20 minutes on 4 cores; needs git)
"""
import json, os, subprocess, sys, tempfile, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, os.fspath(ROOT)); WR = ROOT / 'water_release'
CITIES = ('paris_la_defense', 'london_city', 'tokyo_shinjuku'); SEEDS = (0, 1, 2, 3, 4); BEFORE = 'e5d26a1'                 # the commit that froze the plan
RUNTIME = ('message_types/msg_real_city_map.py', 'planners/real_city_tour.py', 'planners/tour_planner_3d.py', 'planners/tour_mission_3d.py', 'planners/rrt_dubins_airplane.py', 'viewers/real_city_viewer.py', 'viewers/city_world_viewer.py')


def fly(job):
    """plan and fly one tour; everything judged against the footprints themselves"""
    key, seed = job
    import contextlib, io
    from message_types.msg_real_city_map import MsgRealCityMap
    from planners.tour_mission_3d import TourMission3D
    from planners.real_city_tour import RealCityTour
    c = MsgRealCityMap(key); out = dict(city=key, seed=seed)
    try:
        with contextlib.redirect_stdout(io.StringIO()): m = TourMission3D(c, seed=seed, planner_cls=RealCityTour)
    except RuntimeError as e: return dict(out, planned=False, why=str(e), finished=False)
    path = m.planner.path_points(3.0); ends = [m.planner.goals[0]['ned'].ravel(), m.planner.goals[2]['ned'].ravel()]; far = np.all([np.hypot(path[:, 0] - g[0], path[:, 1] - g[1]) > 150.0 for g in ends], axis=0)
    pc = np.array([c.clearance(p[0], p[1], -p[2]) for p in path]); inside = int(sum(c.exact_height(p[0], p[1]) >= -p[2] for p in path))
    out.update(planned=True, low_site_tried=m.planner.low_choice + 1, plan=dict(length_m=round(3.0 * len(path)), points=len(path), inside_a_building=inside, least_clearance_m=round(float(pc.min()), 1), least_clearance_away_from_the_low_ends_m=round(float(pc[far].min()), 1),
                                                                               highest_m=round(float(-path[:, 2].min())), lowest_m=round(float(-path[:, 2].max())), goals=[dict(label=g['label'], north=round(float(g['ned'][0, 0])), east=round(float(g['ned'][1, 0])), height=round(float(-g['ned'][2, 0]))) for g in m.planner.goals]))
    clear, off = [], []
    while m.phase != 'DONE' and m.t < 1200:
        m.step()
        if int(round(m.t / m.Ts)) % 10 == 0: s = m.uav.state; clear.append(c.clearance(s.north, s.east, s.altitude)); off.append(float(np.min(np.linalg.norm(path - np.array([s.north, s.east, -s.altitude]), axis=1))))
    ev = [e for _, e in m.events]
    out.update(finished='tour complete' in ev, touched='hit a building or the ground' in ev or min(clear) <= 0, flight=dict(seconds=round(m.t, 1), wind_m_s=round(float(np.hypot(*m.wind_ne)), 1), least_clearance_m=round(min(clear), 1), from_the_plan_95_m=round(float(np.percentile(off, 95)), 1), from_the_plan_most_m=round(max(off), 1), events=ev))
    return out


def no_network():
    """a tour planned and flown for 20 s with every socket refused"""
    code = "import socket, sys\nsys.path.insert(0, '.')\ndef refuse(*a, **k): raise OSError('no network in this test')\nsocket.socket = refuse; socket.create_connection = refuse\nfrom message_types.msg_real_city_map import MsgRealCityMap\nfrom planners.tour_mission_3d import TourMission3D\nfrom planners.real_city_tour import RealCityTour\nm = TourMission3D(MsgRealCityMap('london_city'), seed=0, planner_cls=RealCityTour)\nfor _ in range(2000): m.step()\nprint('OK', round(m.t, 1), m.phase)"
    r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=ROOT); return r.stdout.strip().split('\n')[-1]


def mark_c7():
    """no module used at run time imports anything that reaches the network, and a tour runs with every socket refused"""
    import re
    pat = re.compile(r'^\s*(?:import|from)\s+(urllib|requests|socket|http|httpx|aiohttp|ftplib|websocket)\b|urlopen\(|https?://(?!www\.openstreetmap\.org/copyright)', re.M)
    found = {f: sorted(set(m.group(0).strip() for m in pat.finditer((ROOT / f).read_text()))) for f in RUNTIME}; off = no_network(); fetch = (ROOT / 'tools' / 'make_real_city.py').read_text()
    return dict(network_imports_or_addresses_in_the_run_time_modules={k: v for k, v in found.items() if v}, tour_with_every_socket_refused=off, fetch_script_sends='a bounding box in an Overpass query; the User-Agent is a generic name',
                first_run='not met: the check then searched for the bare word "requests" and found it in the planner\'s own variable manager_requests_waypoints. The search now looks for imports, calls and addresses. No module was changed.',
                ok=bool(not any(found.values()) and off.startswith('OK') and 'User-Agent' in fetch and "'city-footprints-script'" in fetch))


def main():
    if '--c7' in sys.argv:                                # this mark alone, into the results already written
        out = json.load(open(WR / 'chap44_results.json')); out['C7'] = mark_c7(); out['pass']['C7_nothing_fetched_at_run_time'] = out['C7']['ok']; json.dump(out, open(WR / 'chap44_results.json', 'w'), indent=1, ensure_ascii=False); print(json.dumps(out['C7'])); return
    from message_types.msg_real_city_map import MsgRealCityMap
    out = dict(plan=json.load(open(WR / 'chap44_plan.json'))); t0 = time.time()
    with Pool(4) as pool: flights = pool.map(fly, [(k, s) for s in SEEDS for k in CITIES], chunksize=1)
    out['flights'] = flights; c1, c2, extra = {}, {}, {}
    for key in CITIES:
        c = MsgRealCityMap(key); m = c.meta; hf = m['height_from']; c1[key] = dict(name=m['name'], buildings=len(c.polygons), height_from=hf, adds_up=sum(hf.values()) == len(c.polygons), credit=m['credit'], fetched=m['fetched'], tallest_m=c.building_max_height, over_100_m=int((c.heights > 100).sum()), ground=m['ground_share'], built_share=round(float((c.H > 0).mean()), 3))
        g = np.random.default_rng(44); P = g.uniform(0, c.city_width, (20000, 2)); a = np.array([c.height_at(*p) for p in P]); b = np.array([c.exact_height(*p) for p in P])
        c2[key] = dict(points=len(P), planner_lower_than_footprint=int((a < b - 1e-6).sum()), planner_higher_share=round(float((a > b + 1e-6).mean()), 4))
        # added after the plan was fixed and before its result was known, no mark: how much rests on the 12 m guess
        from planners.real_city_tour import RealCityTour
        from planners.tour_mission_3d import TourMission3D
        import contextlib, io, parameters.planner_parameters as PLAN
        p = RealCityTour(c, 1.2 * PLAN.R_min)
        with contextlib.redirect_stdout(io.StringIO()): p.plan(seed=0)
        path = p.path_points(3.0); tall = MsgRealCityMap(key, default_m=25.0); pc = np.array([tall.clearance(q[0], q[1], -q[2]) for q in path])
        extra[key] = dict(buildings_at_the_guess=hf['default_12_m'], share=round(hf['default_12_m'] / len(c.polygons), 3), same_plan_if_they_stood_at_25_m=dict(least_clearance_m=round(float(pc.min()), 1), points_within_10_m=int((pc < 10).sum()), points_inside=int(sum(tall.exact_height(q[0], q[1]) >= -q[2] for q in path)), points=len(path)))
    c1['ok'] = bool(all(v['buildings'] >= 1000 and v['adds_up'] and 'OpenStreetMap' in v['credit'] and 'ODbL' in v['credit'] for v in c1.values()))
    # the viewer's roofs
    code = "import sys, json\nsys.path.insert(0, '.')\nimport numpy as np, pyqtgraph as pg\nfrom message_types.msg_real_city_map import MsgRealCityMap\nfrom viewers.real_city_viewer import RealCityViewer\napp = pg.QtWidgets.QApplication([]); r = {}\nfor k in %r:\n    c = MsgRealCityMap(k); v = RealCityViewer(app, c, [(1, 0, 0)], size=(640, 360)); r[k] = dict(roofs=len(v.roof_heights), same=bool(np.array_equal(np.array(v.roof_heights), c.heights)), triangles=v.triangles)\nprint(json.dumps(r))" % (CITIES,)
    r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=ROOT); roofs = json.loads(r.stdout.strip().split('\n')[-1]) if r.returncode == 0 else dict(error=r.stderr[-400:])
    c2['viewer'] = roofs; c2['ok'] = bool(all(c2[k]['planner_lower_than_footprint'] == 0 and c2[k]['planner_higher_share'] <= 0.08 for k in CITIES) and all(roofs.get(k, {}).get('same') for k in CITIES))
    first = [f for f in flights if f['seed'] == SEEDS[0]]
    c3 = dict(tours={f['city']: f.get('plan') for f in first}, ok=bool(all(f['planned'] and f['plan']['inside_a_building'] == 0 and f['plan']['least_clearance_away_from_the_low_ends_m'] >= 10.0 for f in first)))
    c4 = dict(tours={f['city']: f.get('flight') for f in first}, ok=bool(all(f['planned'] and f['finished'] and not f['touched'] and f['flight']['least_clearance_m'] >= 5.0 and f['flight']['from_the_plan_95_m'] <= 20.0 for f in first)))
    good = [f for f in flights if f['planned'] and f['finished'] and not f['touched']]
    c5 = dict(tours=len(flights), planned=sum(f['planned'] for f in flights), flown_clean=len(good), by_city={k: sum(f['city'] == k for f in good) for k in CITIES}, least_clearance_m=min(f['flight']['least_clearance_m'] for f in good) if good else None,
              failures=[dict(city=f['city'], seed=f['seed'], why=f.get('why') or f['flight']['events'][-1]) for f in flights if f not in good], ok=bool(len(good) >= 13))
    # C6: the invented city as before
    dump = "import sys, json\nsys.path.insert(0, '.')\nimport numpy as np, contextlib, io\nfrom message_types.msg_city_map import MsgCityMap\nfrom planners.tour_mission_3d import TourMission3D\nwith contextlib.redirect_stdout(io.StringIO()): m = TourMission3D(MsgCityMap(seed=8), seed=8)\nw = m.waypoints; print(json.dumps(np.round(w.ned[:, :w.num_waypoints], 6).tolist()))"
    tmp = tempfile.mkdtemp(); subprocess.run(['git', 'worktree', 'add', '-f', '--detach', tmp, BEFORE], capture_output=True, cwd=ROOT.parent)
    was = subprocess.run([sys.executable, '-c', dump], capture_output=True, text=True, cwd=os.path.join(tmp, 'mavsim_python')).stdout.strip().split('\n')[-1]; now = subprocess.run([sys.executable, '-c', dump], capture_output=True, text=True, cwd=ROOT).stdout.strip().split('\n')[-1]
    subprocess.run(['git', 'worktree', 'remove', '--force', tmp], capture_output=True, cwd=ROOT.parent); tests = subprocess.run([sys.executable, '-m', 'pytest', '-q', 'tests'], capture_output=True, text=True, cwd=ROOT)
    c6 = dict(invented_city_seed_8_waypoints_same=bool(was == now and was.startswith('[[')), waypoints=len(json.loads(now)[0]) if now.startswith('[[') else None, compared_with_commit=BEFORE, tests=tests.stdout.strip().split('\n')[-1], ok=bool(was == now and was.startswith('[[') and tests.returncode == 0))
    c7 = mark_c7()
    unused = dict(network_words_in_the_run_time_modules={k: v for k, v in found.items() if v}, tour_with_every_socket_refused=off, fetch_script_sends='a bounding box in an Overpass query; the User-Agent is a generic name', ok=bool(not any(found.values()) and off.startswith('OK') and 'User-Agent' in fetch and "'city-footprints-script'" in fetch))
    out.update(C1=c1, C2=c2, C3=c3, C4=c4, C5=c5, C6=c6, C7=c7, added_afterwards_no_mark=dict(if_the_guessed_heights_were_25_m=extra), minutes=round((time.time() - t0) / 60, 1))
    out['pass'] = dict(C1_what_the_map_is_made_of=c1['ok'], C2_planner_and_picture_agree=c2['ok'], C3_the_plan_is_clear=c3['ok'], C4_the_flight_is_clear=c4['ok'], C5_not_one_lucky_seed=c5['ok'], C6_nothing_else_changed=c6['ok'], C7_nothing_fetched_at_run_time=c7['ok'])
    json.dump(out, open(WR / 'chap44_results.json', 'w'), indent=1, ensure_ascii=False)
    for k in ('C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7'): print(k, json.dumps(out[k], ensure_ascii=False)[:1500])
    print('added afterwards', json.dumps(extra)[:900])
    for k, v in out['pass'].items(): print(('met     ' if v else 'NOT MET ') + k)


if __name__ == '__main__': main()
