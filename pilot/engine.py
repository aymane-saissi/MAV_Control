"""The Aeris pilot: a spray-job log in, the job report of chapters 34 to 36-R out.

    read_log(text)            a CSV as text -> the track the pipeline needs
    run(T, span, known, ...)  -> numbers, lists and three pictures

Nothing is written to disk. Positions given as latitude and longitude are
turned into metres from the first point and the originals are dropped.
"""
import os, sys, io, csv, json, base64
from pathlib import Path
import numpy as np
import importer
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1] / 'mavsim_python'
sys.path.insert(0, os.fspath(ROOT))
from water_release import job_report as JR, job_report_h as JH, boom_family as BF, flow_check as FC, flow_check_r as FR

WR = ROOT / 'water_release'
MAX_ROWS, MAX_SPRAY_ROWS, MAX_CELLS, SIDEWAYS_M = 80000, 25000, 450000, 15.0
_FAM = {}
# what a visitor may fill in: form name -> (input of the fast model, label, unit)
KNOWN = dict(wind_speed=('wind_speed_m_s', 'wind speed', 'm/s'), height=('release_height_m', 'height of the boom above the crop', 'm'), drop_size=('median_drop_size_um', 'median drop size (Dv50)', 'µm'),
             boom_share=('boom_share_of_span', 'boom length as a share of the wing span', ''), pressure=('nozzle_pressure_kPa', 'nozzle pressure', 'kPa'), deflection=('nozzle_deflection_deg', 'nozzle deflection', 'degrees'),
             mass=('mass_kg', 'aircraft weight while spraying', 'kg'), humidity=('relative_humidity_pct', 'relative humidity', '%'), temperature=('temperature_C', 'temperature', '°C'))
PLAIN = dict(wing_span_m='wing span (m)', mass_kg='aircraft weight (kg)', speed_over_the_ground_m_s='speed over the ground (m/s)', release_height_m='height above the crop (m)', wind_speed_m_s='wind speed (m/s)', median_drop_size_um='median drop size (µm)',
             spectrum_spread='spread of drop sizes (Dv90/Dv10)', boom_share_of_span='boom length / wing span', nozzle_pressure_kPa='nozzle pressure (kPa)', nozzle_deflection_deg='nozzle deflection (degrees)', relative_humidity_pct='relative humidity (%)',
             temperature_C='temperature (°C)', wind_blows_towards_deg='wind direction')


class LogError(ValueError):
    """something about the file a visitor can put right"""


def family():
    if not _FAM: _FAM.update(fam=BF.load(WR / 'chap35_surrogate.json'), prior=json.load(open(WR / 'chap28b_results.json'))['refit_on_2018']['parameters'])
    return _FAM['fam'], _FAM['prior']


def read_log(text, lane_spacing=None):
    try: cols, read_as = importer.read(text)
    except importer.ReadError as e: raise LogError(str(e))
    n = len(next(iter(cols.values()))) if cols else 0
    if not n: raise LogError('The file has no rows.')
    if n > MAX_ROWS: raise LogError(f'The file has {n} rows; this pilot takes up to {MAX_ROWS}.')
    head = cols
    def col(name, needed=True):
        if name not in cols:
            if needed: raise LogError("The file needs a column for the spray switch (for example 'spray' or 'boom_on'), or a flow asked for that is zero when not spraying." if name == 'spray' else f"The file needs a column called '{name}'.")
            return None
        return cols[name]
    t = col('t'); on = col('spray')
    origin = None
    if 'x' in head and 'y' in head: x, y, north_up = col('x'), col('y'), False
    elif 'lat' in head and 'lon' in head:
        lat, lon = col('lat'), col('lon'); origin = (float(lat[0]), float(lon[0])); x, y = to_metres(lat, lon, origin); north_up = True
    else: raise LogError("The file needs positions: columns 'x' and 'y' in metres, or 'lat' and 'lon' in degrees.")
    if np.any(~np.isfinite(t)) or np.any(~np.isfinite(x)) or np.any(~np.isfinite(y)): raise LogError('Time and position must be filled in on every row.')
    if np.any(np.diff(t) < 0): raise LogError("Column 't' must not go backwards.")
    on = (np.nan_to_num(on) > 0.5).astype(float)
    if on.sum() < 20: raise LogError("Fewer than 20 rows have 'spray' set to 1.")
    if on.sum() > MAX_SPRAY_ROWS: raise LogError(f'{int(on.sum())} rows are spraying; this pilot takes up to {MAX_SPRAY_ROWS}.')
    v = col('speed', False)
    if v is None:
        dt = np.gradient(t); dt[dt <= 0] = np.nan; v = np.nan_to_num(np.hypot(np.gradient(x), np.gradient(y)) / dt, nan=0.0)
    T = dict(t=t, x=x, y=y, v=np.nan_to_num(v), on=on); asked, rep = col('flow_asked', False), col('flow_reported', False)
    if asked is not None and rep is not None: T['required'], T['applied'] = np.nan_to_num(asked), rep                 # a blank reading stays missing: it is not a zero
    runs, s = [], None
    for i in range(len(on)):
        brk = i > 0 and t[i] - t[i - 1] > 2.0
        if on[i] and (s is None or brk):
            if s is not None and i - 1 > s: runs.append((s, i - 1))
            s = i
        elif not on[i] and s is not None:
            if i - 1 > s: runs.append((s, i - 1))
            s = None
    if s is not None and len(on) - 1 > s: runs.append((s, len(on) - 1))
    slow = float(np.median(np.nan_to_num(v)[on == 1])) < SLOW_M_S; shortest = 10.0 if slow else 30.0                # a helicopter or a drone: shorter runs, closer lanes (chapter 41)
    runs = [(a, b) for a, b in runs if np.hypot(x[b] - x[a], y[b] - y[a]) > shortest]
    if len(runs) < 2: raise LogError(f'Fewer than two spray runs longer than {shortest:.0f} m were found.')
    T['runs'] = runs; T['width'] = 20.0; T['north_up'] = north_up; T['origin'] = origin; T['read_as'] = read_as
    T['lane_tol'] = 6.0
    if slow and not lane_spacing:
        T['width'] = 5.0; J = JR.Job(filled(T), cell=2.0, reach=4.0); wm = np.sort([r['w_mean'] for r in J.runs if not r['off_axis']]); gaps = np.diff(wm); gaps = gaps[gaps > 1.0]      # runs flown twice on one line leave gaps near zero
        if len(gaps): T['width'] = float(np.clip(np.median(gaps), 2.0, 40.0))
    if slow: T['lane_tol'] = 0.3 * float(lane_spacing or T['width'])
    if lane_spacing: T['width'] = float(lane_spacing)
    elif not slow:
        J = JR.Job(filled(T), cell=8.0, reach=10.0); wm = sorted(float(np.mean([J.runs[j]['w_mean'] for j in ln])) for ln in J.lanes()); gaps = np.diff(wm)
        if len(gaps): T['width'] = float(np.clip(np.median(gaps), 8.0, 40.0))
    return T


def to_metres(lat, lon, origin):
    return 6371000.0 * np.radians(np.asarray(lon) - origin[1]) * np.cos(np.radians(origin[0])), 6371000.0 * np.radians(np.asarray(lat) - origin[0])


def filled(T):
    """the track with missing flow readings replaced by the flow asked for, for laying the map (the flow check keeps them missing)"""
    if 'applied' not in T or not np.isnan(T['applied']).any(): return T
    return dict(T, applied=np.where(np.isnan(T['applied']), T['required'], T['applied']))


def read_boundary(text, T):
    """the corners of the field, in the track's coordinates: a CSV with x,y in metres or lat,lon in degrees"""
    rows = list(csv.DictReader(io.StringIO(text))); head = {k.strip().lower(): k for k in (rows[0] if rows else {}) if k}
    try:
        if 'x' in head and 'y' in head and T['origin'] is None: P = np.array([(float(r[head['x']]), float(r[head['y']])) for r in rows])
        elif 'lat' in head and 'lon' in head and T['origin'] is not None: P = np.column_stack(to_metres([float(r[head['lat']]) for r in rows], [float(r[head['lon']]) for r in rows], T['origin']))
        else: raise LogError("The boundary file must use the same kind of position as the log: 'x','y' in metres, or 'lat','lon' in degrees.")
    except LogError: raise
    except ValueError: raise LogError('The boundary file holds something that is not a number.')
    if len(P) < 3: raise LogError('The boundary needs at least three corners.')
    return P


def flow_cautions(T, fc):
    """what the benchmarks of chapters 38 and 38-R say a reader of the flow findings should know about this file"""
    out = []; on = T['on'] == 1; step = float(np.median(np.diff(T['t'][on]))) if on.sum() > 2 else 0.0
    if step > 0.5: out.append(f'Flow is recorded every {step:.1f} s. At about one reading a second (measured in chapter 42): a steady loss of 10 % is listed about 8 times in 10 and one of 25 % always; a stop or a late start is sure to be listed from 2 s; a stop shorter than the interval can fall between two readings and leave no trace; unsteady flow shows about 8 times in 10, depending on where the readings fall.')
    if fc['learned_from']: out.append('The usual flow is the middle of all %d ordinary runs of this job. A fault that is on most runs would be taken as usual and not listed.' % len(fc['learned_from']))
    return out


SLOW_M_S = 20.0


def flow_only(T, why):
    """a review without the spray model (chapter 41): the flow check, the lane gaps, the replay, and the ground painted with reported over asked flow. No dose, no coverage."""
    on = np.concatenate([np.arange(a, b + 1) for a, b in T['runs']]); width = float(T['width']); reach = max(width, 4.0); w, h = np.ptp(T['x'][on]) + 2 * reach, np.ptp(T['y'][on]) + 2 * reach
    cell = next((c for c in (1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0) if 2.0 * w * h / c ** 2 <= MAX_CELLS and c >= min(width / 6.0, 3.0)), None)
    if cell is None: raise LogError('The job covers too large an area for this pilot.')
    has_flow = 'applied' in T; real = has_flow and np.nanmax(np.nan_to_num(T['applied'])) > 0; fc = FR.check(T) if has_flow else None; J = JR.Job(filled(T), cell=cell, reach=reach); dead = {e['run']: e['kind'] for e in fc['runs'] if e['kind'] in ('no flow', 'readings missing')} if fc else {}
    lanes = J.lanes(T.get('lane_tol', 6.0)); wm = [float(np.mean([J.runs[j]['w_mean'] for j in ln])) for ln in lanes]; gap = np.diff(wm); usual = float(np.median(gap)) if len(gap) else width
    lane_gaps = [dict(between_runs=[J.runs[lanes[i][0]]['k'] + 1, J.runs[lanes[i + 1][0]]['k'] + 1], spacing_m=float(g), usual_m=usual) for i, g in enumerate(gap) if g > 1.5 * usual]
    ratio = np.full((J.nw, J.nu), np.nan); blank = {e['run'] for e in fc['runs'] if e['kind'] == 'readings missing'} if fc else set()
    for j, r in enumerate(J.runs):
        mine = (J.lane_of[r['iw'], r['iu']] == j) & (np.abs(r['cross']) <= width / 2); ratio[r['iw'][mine], r['iu'][mine]] = -1.0 if not has_flow or r['k'] + 1 in blank else (0.0 if not real else r['q_cell'][mine] / np.clip(r['qr_cell'][mine], 1e-12, None))
    seen = ~np.isnan(ratio); c = (255 * plt.get_cmap('RdYlGn')(np.clip((np.nan_to_num(ratio) - 0.4) / 1.2, 0, 1))).astype(np.uint8); c[ratio < 0] = (150, 156, 164, 255) if has_flow else (236, 232, 190, 255); c[..., 3] = np.where(seen, 235, 0)
    flow = flow_summary(T, fc, lambda e: None)
    res = dict(job=J, summary=None, assessed=seen, lane_gaps=lane_gaps, usual_spacing_m=usual, sheet=dict(wing_span_m=[usual]))
    rp = replay(T, res, None, flow, maps=dict(flow=rgba_png(c))); rp['not_assessed'] = None; ext = [0, J.nu * J.cell, 0, J.nw * J.cell]
    def draw(fig, ax):
        im = ax.imshow(np.where(seen & (ratio >= 0), ratio, np.nan), origin='lower', extent=ext, cmap='RdYlGn', vmin=0.4, vmax=1.6, aspect='equal', interpolation='nearest'); ax.set_xlabel('along the lanes (m)'); ax.set_ylabel('across the lanes (m)'); fig.colorbar(im, ax=ax, shrink=0.8, label='flow reported / flow asked for (from the recorder)')
    spraying = T['on'] == 1; dt = np.diff(T['t']); rel = J.released_L() if real and not (flow or {}).get('whole_job') else None          # along each spray run, never across a gap in the file (chapter 41-R)
    return dict(flow_only=True, why=why, area_ha=float(J.treated.sum() * J.cell ** 2 / 1e4), lanes=len(lanes), runs=len(J.runs), lane_spacing_m=usual, cell_m=J.cell, draws=0, has_flow=bool(has_flow), released_L=rel, sheet=[], assumed=0, inputs=0, cut=[],
                replay=rp, read_as=T.get('read_as', []), interval_s=round(float(np.median(np.diff(T['t'][spraying]))), 2), lane_gaps=lane_gaps[:10], not_assessed_ha=0.0, boundary_given=False, field_added_ha=0.0,
                log=dict(rows=int(len(T['t'])), spray_rows=int(spraying.sum()), spray_rows_outside_speed_range=0), flow=flow, pictures=dict(flow=png(draw)) if has_flow else {})


PLUME_DROPS, PLUME_AGE_S, PLUME_N = 400, 12.0, 2000
PLUME_TIMES = np.round(np.concatenate((np.arange(0.05, 1.0001, 0.05), np.arange(1.1, 4.0001, 0.1), np.arange(4.25, PLUME_AGE_S + 0.001, 0.25))), 2)
PLUME_PASS_M, PLUME_NOZZLES, PLUME_SOLIDS = 100.0, 40, 0.01                     # as the fast model's training runs (tools/make_surrogate_runs_boom.py)


def spray_model(x, n=PLUME_N, seed=1, record=None, y_stop=-600.0):
    """one run of the spray model at the thirteen inputs of the fast model, called exactly as its training runs called it; record: keep the drops' positions every so many steps"""
    from water_release import physics_config as PC, surrogate as SG
    from water_release.spray_boom import spray
    span, mass, U, h, W, ang, dv50, spread, boom, P, defl, rh, Tc = x; head, cross = W * np.cos(np.radians(ang)), W * np.sin(np.radians(ang)); wind = (-head, -cross)
    return spray(U=U, height_m=h, n_nozzles=PLUME_NOZZLES, span_m=boom * span, P_pa=P * 1e3, deflection_deg=defl, pass_length_m=PLUME_PASS_M, wind=wind, T_a=273.15 + Tc, RH=rh / 100.0, wake=PC.make_model(span, mass, U, wind)[0], solids=PLUME_SOLIDS, y_stop=y_stop,
                 spectrum=SG.spectrum(dv50, spread), flow_m3s=30.0e-7 * (0.75 * span * 1.3) * U, n_drops=n, seed=seed, record=record, record_points=n, **PC.flight_kwargs())


def plume_paths(x, seed=1):
    """the paths of PLUME_DROPS drops of one model run, chosen in proportion to the volume they carry: for each, at each of PLUME_TIMES seconds after leaving the boom,
    metres ahead of where it left, metres downwind across the track, metres above the ground; nan once it has landed, dried out or gone"""
    W = x[4]; r = spray_model(x, seed=seed, record=5, y_stop=-(W * (PLUME_AGE_S + 2.0) + 40.0)); F = r['frames']; ft = np.array([f['t'] for f in F]); idx = F[0]['index']; w = r['w_start'][idx]
    pick = np.sort(np.random.default_rng(seed).choice(len(idx), PLUME_DROPS, replace=False, p=w / w.sum())); x0 = r['x_release_all'][idx][pick]; out = np.full((PLUME_DROPS, len(PLUME_TIMES), 3), np.nan, np.float32)
    for j, t in enumerate(PLUME_TIMES):
        f = F[int(np.argmin(np.abs(ft - t)))]; pos = f['pos'][pick]; up = f['alive'][pick] & (pos[:, 2] > 0.0)
        out[up, j, 0] = pos[up, 0] - x0[up]; out[up, j, 1] = -pos[up, 1]; out[up, j, 2] = pos[up, 2]
    return out, dict(landed=r['fate']['landed'], diameter_um=[int(round(2e6 * v)) for v in F[0]['r'][pick]], model=r)


def plume(res, J):
    """what the replay draws behind the aircraft: the spray model's own drops, for the middle of every input's range, once for runs flown each way along the lanes (chapter 43)"""
    sh = res['sheet']; mid = {k: 0.5 * (a + b) for k, (a, b, _) in sh.items()}; known = sh[JH.WIND][2] != 'assumed'
    to = np.radians(mid[JH.WIND]) if known else float(np.arctan2(J.n[1], J.n[0])); wv = np.array([np.cos(to), np.sin(to)]); side = 1.0 if wv @ J.n >= 0 else -1.0; out = dict(times=[float(t) for t in PLUME_TIMES], drops=PLUME_DROPS, side=side, ways=[], runs=[])
    made = {}
    for way in (1.0, -1.0):                                                  # runs flown along the lanes' direction, and against it
        ang = float(np.degrees(np.arccos(np.clip(-(wv @ (way * J.e)), -1.0, 1.0)))); key = round(ang, 1)
        if key not in made:
            x = [mid[n] if n != BF.INPUTS[BF.ANGLE] else ang for n in BF.INPUTS]; paths, info = plume_paths(x); q = np.where(np.isnan(paths), -32768, np.clip(np.round(100 * paths), -32000, 32000)).astype('<i2')
            made[key] = len(out['runs']); out['runs'].append(dict(angle_deg=ang, inputs=[float(v) for v in x], landed=info['landed'], diameter_um=info['diameter_um'], paths=base64.b64encode(q.tobytes()).decode()))
        out['ways'].append(made[key])
    out['lanes_along'] = [float(v) for v in J.e]; out['lanes_across'] = [float(v) for v in J.n]             # directions only, in the file's own axes (east and north where it gives latitude and longitude)
    out['drawn_for'] = dict(wind_m_s=mid['wind_speed_m_s'], wind_direction_known=bool(known), height_m=mid['release_height_m'], median_drop_um=mid['median_drop_size_um'], speed_m_s=mid['speed_over_the_ground_m_s'], boom_m=mid['boom_share_of_span'] * mid['wing_span_m'])
    return out


def flow_summary(T, fc, cost):
    """what the review says of the flow: the runs listed, and what a reader should know (chapters 37 to 41-R). cost(entry) -> the footprint of a listed run, or None"""
    if fc is None or not (fc['checked'] or fc['listed']): return None
    kinds = [e['kind'] for e in fc['runs']]; whole = None
    if kinds and all(k in ('no flow', 'readings missing') for k in kinds): whole = 'no flow' if all(k == 'no flow' for k in kinds) else ('readings missing' if all(k == 'readings missing' for k in kinds) else 'no flow or no readings')
    listed = []
    for e in fc['listed'][:12]:
        again = bool(e.get('flown_again')); listed.append(dict(run=e['run'], window=e['run'], t_start=e['t_start'], kind=e['kind'], what=e['what'], flown_again=again, flown_again_by=e.get('flown_again_by', []), footprint=None if whole else cost(dict(e, again=again, so_far=listed))))
    cautions = flow_cautions(T, fc)
    if fc.get('could_not_learn') and not whole: cautions = [f"Only {len(fc['learned_from'])} ordinary spray run{'s' if len(fc['learned_from']) != 1 else ''} in this file: too few to learn the usual flow, so only a run with no flow or no readings can be listed."] + [c for c in cautions if 'slow' in c or 'recorded every' in c]
    if whole: cautions = [c for c in cautions if 'recorded every' in c]
    return dict(checked=fc['checked'], learned_from=fc['learned_from'], usual_from=len(fc['learned_from']), listed=listed, more=max(0, len(fc['listed']) - 12), cautions=cautions, whole_job=whole, could_not_learn=bool(fc.get('could_not_learn')))


def cell_size(T):
    on = np.concatenate([np.arange(a, b + 1) for a, b in T['runs']]); w, h = np.ptp(T['x'][on]) + 2 * JH.REACH, np.ptp(T['y'][on]) + 2 * JH.REACH
    for c in (3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0):
        if 2.0 * w * h / c ** 2 <= MAX_CELLS: return c                      # the grid follows the lanes, so allow for a turned box
    raise LogError('The job covers too large an area for this pilot.')


def png(draw):
    with plt.rc_context({'figure.facecolor': '#14181e', 'axes.facecolor': '#0d1014', 'savefig.facecolor': '#14181e', 'text.color': '#e6eaf0', 'axes.labelcolor': '#9aa4b2', 'axes.edgecolor': '#323b48', 'xtick.color': '#9aa4b2', 'ytick.color': '#9aa4b2', 'font.size': 10}):   # the report's pictures, in the site's colours
        fig, ax = plt.subplots(figsize=(9.2, 4.6)); draw(fig, ax); fig.tight_layout(); b = io.BytesIO(); fig.savefig(b, format='png', dpi=95); plt.close(fig)
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


def footprint(res, run):
    """for a spray run listed for its flow: the extra under-dosed ground near that run, against the same flight with the flow asked for on it (chapter 36-R)"""
    J = res['job']; j = next((i for i, r in enumerate(J.runs) if r['k'] + 1 == run), None)
    if j is None: return None
    r = J.runs[j]; args = (J, res['angles'], res['sides'], res['pattern_of'], res['landed'], res['shift']); Ma = JH.maps(*args, only=[j]); q = r['q_cell']; r['q_cell'] = r['qr_cell']; Mr = JH.maps(*args, only=[j]); r['q_cell'] = q
    band = np.abs(r['cross']) <= 25.0; cell = np.unique(r['iw'][band] * J.nu + r['iu'][band]); iw, iu = cell // J.nu, cell % J.nu; ok = J.treated[iw, iu]; iw, iu = iw[ok], iu[ok]; tg = J.target[iw, iu]
    M = res['maps'][:, iw, iu]; extra = (np.sum(M / tg < JR.LOW, 1) - np.sum((M - Ma[:, iw, iu] + Mr[:, iw, iu]) / tg < JR.LOW, 1)) * J.cell ** 2
    return dict(run=r['k'] + 1, extra_m2=[float(x) for x in np.quantile(extra, [0.05, 0.5, 0.95])], draws_with_more=int(np.sum(extra > 0)), draws=len(extra))


def rgba_png(a):
    """an RGBA array (rows x columns x 4, bytes) as a PNG data address"""
    b = io.BytesIO(); plt.imsave(b, a, format='png')
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


def replay(T, res, agree, flow, maps=None):
    """what the 3D replay in the browser needs: the track in the frame of the lanes, three maps as pictures, and for every cell when its lane was flown.
    Stretches of more than 2 s missing from the file (a turn left out, a ferry) are played in 1.5 s."""
    J, S, ok = res['job'], res['summary'], res['assessed']; t = T['t']; dt = np.diff(t); play = np.concatenate(([0.0], np.cumsum(np.where(dt > 2.0, 1.5, dt)))); total = float(play[-1])
    on = T['on']; keep = np.zeros(len(t), bool); keep[::max(1, len(t) // 12000)] = True; keep[-1] = True; keep[1:] |= on[1:] != on[:-1]; keep[:-1] |= on[1:] != on[:-1]; keep[1:] |= dt > 2.0; keep[:-1] |= dt > 2.0; i = np.where(keep)[0]
    u = T['x'] * J.e[0] + T['y'] * J.e[1] - J.u0; w = T['x'] * J.n[0] + T['y'] * J.n[1] - J.w0; has = 'applied' in T
    when = np.full((J.nw, J.nu), 1.0)
    for j, r in enumerate(J.runs):
        mine = J.lane_of[r['iw'], r['iu']] == j; when[r['iw'][mine], r['iu'][mine]] = np.interp(r['along'][mine], r['s'] - r['s'][0], play[r['rows']]) / total
    code = np.clip(np.round(when * 65535), 0, 65535).astype(np.uint32); time_img = np.zeros((J.nw, J.nu, 4), np.uint8); time_img[..., 0] = code >> 8; time_img[..., 1] = code & 255; time_img[..., 3] = 255
    def colours(v, cmap, lo, hi):
        c = (255 * plt.get_cmap(cmap)(np.clip((np.nan_to_num(v) - lo) / (hi - lo), 0, 1))).astype(np.uint8); c[..., 3] = np.where(ok, 235, 0)
        return rgba_png(c)
    events = []
    for f in (flow or {}).get('listed', []):
        a, b = T['runs'][f['run'] - 1]; steady = (t[a:b + 1] - t[a] > 2.0) & (t[b] - t[a:b + 1] > 0.5); ratio_ = np.nan_to_num(T['applied'][a:b + 1] / np.clip(T['required'][a:b + 1], 1e-9, None), nan=0.0); lowest = a + int(np.argmin(np.where(steady, ratio_, np.inf) if steady.any() else ratio_)) if f['kind'] == 'flow fault' else (a + b) // 2   # the lowest flow in steady spraying, not the first reading after switch-on
        head = dict(**{'no flow': 'No flow', 'readings missing': 'Flow readings missing', 'flow fault': 'Flow fault'})[f['kind']]
        events.append(dict(t=float(play[a]), t_mid=float(play[lowest]), u=float(u[lowest]), w=float(w[lowest]), run=f['run'], kind=f['kind'], what=f['what'], flown_again=f['flown_again'], flown_again_by=f['flown_again_by'], footprint=f.get('footprint'), text=f"{head} on spray run {f['run']}: " + '; '.join(f['what'])))
    run_of = np.zeros(len(t), int)
    for j, r in enumerate(J.runs): run_of[r['rows']] = r['k'] + 1
    gaps = []
    for g in res['lane_gaps'][:10]:
        ra, rb = (next(r for r in J.runs if r['k'] + 1 == k) for k in g['between_runs']); ua, ub = u[ra['rows']], u[rb['rows']]
        gaps.append(dict(between_runs=g['between_runs'], spacing_m=g['spacing_m'], usual_m=g['usual_m'], w=float(0.5 * (ra['w_mean'] + rb['w_mean']) - J.w0), u0=float(max(ua.min(), ub.min())), u1=float(min(ua.max(), ub.max()))))
    r3 = lambda a: [round(float(x), 2) for x in a]
    small = has and float(np.nanmax(T['required'])) < 50.0; rf = (lambda x: round(float(x), 2)) if small else (lambda x: round(float(x)))          # a drone's few litres a minute are not rounded away
    return dict(total_s=total, cell=J.cell, nu=J.nu, nw=J.nw, track=dict(p=r3(play[i]), u=r3(u[i]), w=r3(w[i]), on=[int(x) for x in on[i]], v=[round(float(x), 1) for x in T['v'][i]], run=[int(x) for x in run_of[i]],
                                                                       asked=[rf(x) for x in T['required'][i]] if has else None, reported=[None if x != x else rf(x) for x in T['applied'][i]] if has else None),
                maps=maps or dict(dose=colours(S['median'], 'RdYlGn', 0.4, 1.6), under=colours(S['p_under'], 'Reds', 0.0, 1.0), agreement=colours(agree, 'viridis', 1 / 3, 1.0)), laid=rgba_png(time_img), events=events, gaps=gaps, usual_spacing_m=float(res['usual_spacing_m']), span=float(res['sheet']['wing_span_m'][0]))


def run(T, span, known=None, count_gaps_as_field=False, wind_from_deg=None, wind_from_pm=20.0, seed=0, boundary=None):
    """known: input of the fast model -> (low, high). wind_from_deg: compass direction the wind comes from (only where north is up: a file with lat and lon)."""
    fam, prior = family(); on = T['on'] == 1; v_lo, v_hi = fam.bounds[BF.INPUTS.index('speed_over_the_ground_m_s')]
    if not np.any((T['v'][on] >= v_lo) & (T['v'][on] <= v_hi)):                                     # nothing the spray model covers: the recorder and the track still say a good deal
        return flow_only(T, dict(speed_m_s=[float(np.percentile(T['v'][on], 5)), float(np.percentile(T['v'][on], 95))], model_covers_m_s=[float(v_lo), float(v_hi)]))
    given = dict(wing_span_m=(float(span), 'recorded'), speed_over_the_ground_m_s=(float(np.quantile(T['v'][on], 0.05)), float(np.quantile(T['v'][on], 0.95)), 'recorded'))
    for name, (lo, hi) in (known or {}).items(): given[name] = (float(lo), float(hi), 'recorded')
    if wind_from_deg is not None:
        to = 90.0 - (float(wind_from_deg) + 180.0); given[JH.WIND] = (to - wind_from_pm, to + wind_from_pm, 'recorded')
    has_flow = 'applied' in T; real = has_flow and np.nanmax(np.nan_to_num(T['applied'])) > 0; fc = FR.check(T) if has_flow else None
    res = JH.run_job(filled(T), fam, JH.sheet(fam, **given), None, shift_half=SIDEWAYS_M, cell=cell_size(T), field=boundary if boundary is not None else ('rule' if count_gaps_as_field else None), seed=seed, set_aside_speeds=True)
    J, S, R, ok = res['job'], res['summary'], res['summary']['ratio'], res['assessed']; ext = [0, J.nu * J.cell, 0, J.nw * J.cell]; rel = res['ledger'][0]['released']
    if not ok.any():
        v = T['v'][T['on'] == 1]; raise LogError(f'No part of this job was flown at a speed the spray model covers (45 to 75 m/s). The speeds read while spraying are {np.percentile(v, 5):.0f} to {np.percentile(v, 95):.0f} m/s. If that is not right, check the unit of the speed column.')
    f = np.stack([np.mean(R < JR.LOW, 0), np.mean((R >= JR.LOW) & (R <= JR.HIGH), 0), np.mean(R > JR.HIGH, 0)]); agree = np.where(ok, f.max(0), np.nan)
    uu, ww = np.where(ok.any(0))[0], np.where(ok.any(1))[0]; xl, yl = (max(uu[0] * J.cell - 60, 0), (uu[-1] + 1) * J.cell + 60), (max(ww[0] * J.cell - 60, 0), (ww[-1] + 1) * J.cell + 60)
    def picture(v, cmap, lo, hi, label):
        def draw(fig, ax):
            im = ax.imshow(np.where(ok, v, np.nan), origin='lower', extent=ext, cmap=cmap, vmin=lo, vmax=hi, aspect='equal', interpolation='nearest'); ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_xlabel('along the lanes (m)'); ax.set_ylabel('across the lanes (m)'); fig.colorbar(im, ax=ax, shrink=0.8, label=label)
        return png(draw)
    q = lambda key: [float(x) / rel for x in np.quantile([l[key] for l in res['ledger']], [0.05, 0.5, 0.95])]
    flow = flow_summary(T, fc, lambda e: footprint(res, e['run']) if len([x for x in e['so_far'] if x['footprint']]) < 3 and not e['again'] and e['kind'] != 'readings missing' else None)   # with no readings the cost is not known
    rp = replay(T, res, agree, flow); rp['plume'] = plume(res, J); rp['not_assessed'] = rgba_png(np.dstack([np.full(res['not_assessed'].shape, 150, np.uint8)] * 3 + [np.where(res['not_assessed'], 230, 0).astype(np.uint8)])) if res['not_assessed'].any() else None
    sheet = [dict(name=PLAIN.get(k, k), low=a, high=b, status=st, wind=k == JH.WIND) for k, (a, b, st) in res['sheet'].items()]
    return dict(flow_only=False, area_ha=res['area_ha'], lanes=len(J.lanes()), runs=len(J.runs), lane_spacing_m=res['usual_spacing_m'], cell_m=J.cell, draws=len(R), has_flow=bool(has_flow), released_L=rel if real and not (flow or {}).get('whole_job') else None,
                sheet=sheet, assumed=sum(s['status'] == 'assumed' for s in sheet), inputs=len(sheet), cut=res['cut'], pattern_width_m=res['widths_m'], share_under=res['share_under'], share_over=res['share_over'], mean_agreement=float(np.nanmean(agree)),
                ledger=dict(on_field=q('product_on_the_treated_area'), outside=q('within_250_m_outside_it'), not_landed=q('not_landed_within_600_m'), not_assessed=q('on_ground_not_assessed')), replay=rp, read_as=T.get('read_as', []), interval_s=round(float(np.median(np.diff(T['t'][T['on'] == 1]))), 2), lane_gaps=res['lane_gaps'][:10], not_assessed_ha=float(res['not_assessed'].sum() * J.cell ** 2 / 1e4), boundary_given=boundary is not None, field_added_ha=float(res['field_added'].sum() * J.cell ** 2 / 1e4), log=res['log'], flow=flow,
                pictures=dict(median=picture(S['median'], 'RdYlGn', 0.4, 1.6, 'dose reaching the ground / dose asked for (middle draw)'), under=picture(S['p_under'], 'Reds', 0.0, 1.0, 'share of draws with less than 70 % of the dose'),
                              agreement=picture(agree, 'viridis', 1 / 3, 1.0, 'how far the draws agree on the cell (1 = all agree)')))
