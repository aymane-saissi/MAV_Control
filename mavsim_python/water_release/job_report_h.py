"""Chapter 35: the job report of chapters 34 and 34-R for aircraft with a boom
of hydraulic nozzles, in any wind direction (water_release/boom_family.py).

What differs from 34-R: the wind's direction is drawn in the ground frame and
every run gets the pattern for its own heading, so runs flown across the
lanes are assessed like the rest; there are no head counts. The map is laid
with the liquid's pattern and scaled by the share of product that lands: the
product's own pattern, which the plan meant to use, is emulated too poorly
(chapter 35 report).
"""
import numpy as np
from . import job_report as JR, boom_family as BF

REACH = 250.0
WIND = 'wind_blows_towards_deg'
NAMES = [n for n in BF.INPUTS if n != BF.INPUTS[BF.ANGLE]]


def sheet(fam, **given):
    """name -> [low, high, status] for the twelve inputs other than the angle, and the direction the wind blows towards (degrees, anticlockwise from the track file's x axis).
    Anything not given takes the family's whole range (the wind: every direction) and is 'assumed'."""
    out = {}
    for name, (lo, hi) in zip(BF.INPUTS, fam.bounds):
        if name == BF.INPUTS[BF.ANGLE]: continue
        g = given.get(name); out[name] = [lo, hi, 'assumed'] if g is None else ([float(g[0]), float(g[0]), g[1]] if len(g) == 2 else [float(g[0]), float(g[1]), g[2]])
    g = given.get(WIND); out[WIND] = [0.0, 360.0, 'assumed'] if g is None else ([float(g[0]), float(g[0]), g[1]] if len(g) == 2 else [float(g[0]), float(g[1]), g[2]])
    return out


def clip(sh, fam):
    out, cut = {}, []
    for name, (lo, hi) in zip(BF.INPUTS, fam.bounds):
        if name == BF.INPUTS[BF.ANGLE]: continue
        a, b, st = sh[name]; a2, b2 = float(np.clip(a, lo, hi)), float(np.clip(b, lo, hi)); out[name] = [a2, b2, st]
        if a2 != a or b2 != b: cut.append(dict(input=name, asked=[a, b], supported=[lo, hi], status=st))
    out[WIND] = list(sh[WIND])
    return out, cut


def draw(sh, n, seed):
    rng = np.random.default_rng(seed)
    return {name: a + (b - a) * rng.random(n) for name, (a, b, _) in sh.items()}


def angles(J, wind_to_deg):
    """for every draw and run: the angle between flight and wind as the family knows it (whole degrees, 0 to 90) and the side the spray is carried to (+1: the run's left as the job sees it)"""
    th = np.radians(wind_to_deg); wv = np.column_stack((np.cos(th), np.sin(th))); D = np.array([r['d'] for r in J.runs]); M = np.array([r['m'] for r in J.runs])
    a = np.degrees(np.arccos(np.clip(-(wv @ D.T), -1.0, 1.0)))
    return np.round(BF.fold(a)).astype(int), np.where(wv @ M.T >= 0, 1.0, -1.0)


def patterns(J, fam, D, key, seed):
    """one draw of the pattern for every (draw, angle) that occurs; returns the angles, the sides and a function (draw, run) -> pattern"""
    A, S = angles(J, D[WIND]); rows, index = [], {}
    for d in range(len(A)):
        for a in np.unique(A[d]):
            index[(d, int(a))] = len(rows); rows.append([D[n][d] if n != BF.INPUTS[BF.ANGLE] else float(a) for n in BF.INPUTS])
    P = fam.draw_patterns(np.array(rows), key, seed)
    return A, S, (lambda d, j: P[index[(d, int(A[d, j]))]]), np.array(rows)


def maps(J, A, S, pat, scale, shift, only=None):
    out = np.zeros((len(A), J.nw, J.nu), np.float32); half = J.cell / 2
    for d in range(len(A)):
        for j, r in enumerate(J.runs):
            if only is not None and j not in only: continue
            P = pat(d, j); np.add.at(out[d], (r['iw'], r['iu']), scale[d] * r['q_cell'] * (JR.cumulative(P, r['cross'] + half - shift[d], S[d, j]) - JR.cumulative(P, r['cross'] - half - shift[d], S[d, j])) / J.cell)
    return out


def run_job(T, fam, sh, prior=None, shift_half=0.0, draws=JR.DRAWS, seed=0, key='q_vol', cell=JR.CELL, field=None, set_aside_speeds=False):
    """field: None (within half a lane spacing of a track), 'rule' or a polygon (chapter 36-R); set_aside_speeds: leave out ground flown outside the family's speed range (36-R)"""
    sh, cut = clip(sh, fam); D = draw(sh, draws, seed); J = JR.Job(T, cell=cell, reach=REACH); added = apply_field(J, field); A, S, pat, X = patterns(J, fam, D, key, seed + 1)
    Xd = np.array([[D[n][d] if n != BF.INPUTS[BF.ANGLE] else float(np.median(A[d])) for n in BF.INPUTS] for d in range(draws)]); sd = fam.shares.draw(Xd, seed + 3); landed = sd['landed']
    shift = shift_half * np.random.default_rng(seed + 5).uniform(-1, 1, draws); M = maps(J, A, S, pat, landed, shift); na = outside_speed(J, fam) if set_aside_speeds else np.zeros_like(J.treated); ok = J.treated & ~na; Sm = J.summary(M); c2 = J.cell ** 2; R = Sm['ratio']; released = J.released_L()
    share = lambda cond: [float(x) for x in np.quantile([np.mean(cond(R[d][ok])) for d in range(draws)], [0.05, 0.5, 0.95])]; under, over = Sm['p_under'] >= JR.SURE, Sm['p_over'] >= JR.SURE
    ledger = [dict(released=released, product_on_the_treated_area=float(M[d][ok].sum() * c2), within_250_m_outside_it=float(M[d][~J.treated].sum() * c2), on_ground_not_assessed=float(M[d][J.treated & na].sum() * c2), not_landed_within_600_m=float((1 - landed[d]) * released), water_evaporated_of_landed=float((1 - sd['left'][d]) * landed[d] * released)) for d in range(draws)]
    for l in ledger: l['landed_beyond_250_m'] = l['released'] - l['product_on_the_treated_area'] - l['within_250_m_outside_it'] - l['on_ground_not_assessed'] - l['not_landed_within_600_m']
    st = lambda mask: sorted(J.stretches(mask), key=lambda s: -s['area_m2']); widths = [JR.w80(pat(d, 0)) for d in range(draws)]
    res = dict(job=J, maps=M, summary=Sm, sheet=sh, cut=cut, draws=D, angles=A, shift=shift, landed=landed, runs_across=[J.runs[j]['k'] + 1 for j in range(len(J.runs)) if J.runs[j]['off_axis']], area_ha=float(ok.sum() * c2 / 1e4), assessed=ok,
               not_assessed=na, field_added=added, pattern_of=pat, sides=S, share_under=share(lambda r: r < JR.LOW), share_over=share(lambda r: r > JR.HIGH), sure_under_ha=float((ok & under).sum() * c2 / 1e4), sure_over_ha=float((ok & over).sum() * c2 / 1e4),
               under_stretches=st(ok & under), over_stretches=st(ok & over), ledger=ledger, widths_m=[float(x) for x in np.quantile(widths, [0.05, 0.5, 0.95])], unit='L' if 'applied' in T and np.nanmax(T['applied']) > 0 else 'share')
    on = T['on'] == 1; dt = np.diff(T['t']); v_lo, v_hi = fam.bounds[BF.INPUTS.index('speed_over_the_ground_m_s')]
    res['log'] = dict(rows=int(len(T['t'])), spray_rows=int(on.sum()), repeated_times=int(np.sum(dt == 0)), gaps_over_2s_while_spraying=int(np.sum((dt > 2.0) & on[1:] & on[:-1])), spray_rows_outside_speed_range=int(np.sum(on & ((T['v'] < v_lo) | (T['v'] > v_hi)))), speed_range=[v_lo, v_hi])
    lanes = J.lanes(); wm = [float(np.mean([J.runs[j]['w_mean'] for j in ln])) for ln in lanes]; gap = np.diff(wm); usual = float(np.median(gap)) if len(gap) else 0.0
    res['lane_gaps'] = [dict(between_runs=[J.runs[lanes[i][0]]['k'] + 1, J.runs[lanes[i + 1][0]]['k'] + 1], spacing_m=float(g), usual_m=usual) for i, g in enumerate(gap) if g > 1.5 * usual]; res['usual_spacing_m'] = usual
    res['flow'] = None
    if res['unit'] == 'L' and prior is not None:
        lg = JR.flow_log(T); predict, ws = JR.flow_table(lg, prior); rows = []
        for i, w in enumerate(ws[3:]):
            m = JR.window_measures(lg, w, predict); m['window'] = i + 4; m['flags'] = JR.flow_flags(m); rows.append(m)
        res['flow'] = dict(windows=rows, listed=[m for m in rows if m['flags']])
    return res


def outside_speed(J, fam):
    """cells whose own lane was flown, at that point, outside the family's speed range (chapter 36-R)"""
    lo, hi = fam.bounds[BF.INPUTS.index('speed_over_the_ground_m_s')]; T = J.T; out = np.zeros_like(J.treated)
    for j, r in enumerate(J.runs):
        mine = J.lane_of[r['iw'], r['iu']] == j; v = np.interp(r['along'][mine], r['s'] - r['s'][0], T['v'][r['rows']]); bad = (v < lo) | (v > hi)
        out[r['iw'][mine][bad], r['iu'][mine][bad]] = True
    return out


def apply_field(J, field):
    """say what the field is (chapter 36-R). None: as before. 'rule': ground between neighbouring lanes no more than three usual spacings apart is field.
    Otherwise a polygon (n x 2, in the track's coordinates). Ground inside that no lane covers is asked the job's usual dose. Returns the cells added."""
    if field is None: return np.zeros_like(J.treated)
    before = J.treated.copy()
    if isinstance(field, str):
        lanes = J.lanes(); wm = [float(np.mean([J.runs[j]['w_mean'] for j in ln])) for ln in lanes]; usual = float(np.median(np.diff(wm))) if len(wm) > 1 else J.width; limit = int(round(3 * usual / J.cell)); inside = before.copy()
        for u in range(J.nu):
            w = np.where(before[:, u])[0]
            if len(w) < 2: continue
            for a, b in zip(w[:-1], w[1:]):
                if 1 < b - a <= limit: inside[a:b, u] = True
    else:
        from matplotlib.path import Path as _Path
        poly = np.asarray(field, float); pu, pw = poly @ J.e, poly @ J.n; U, W = np.meshgrid(J.u0 + (np.arange(J.nu) + 0.5) * J.cell, J.w0 + (np.arange(J.nw) + 0.5) * J.cell)
        inside = _Path(np.column_stack((pu, pw))).contains_points(np.column_stack((U.ravel(), W.ravel()))).reshape(J.nw, J.nu)
    usual_dose = float(np.median(J.target[before])); J.target = np.where(inside & ~before, usual_dose, np.where(inside, J.target, 0.0)); J.treated = inside
    return inside & ~before

def write_report(res, title, path, extra=None):
    q = lambda key: [float(x) for x in np.quantile([l[key] for l in res['ledger']], [0.05, 0.5, 0.95])]; rel = res['ledger'][0]['released']; L_ = res['unit'] == 'L'
    L = [f'# {title}', '', 'Written by `water_release/job_report_h.py` (chapter 35) from the flight log and the sheet of conditions below, with the fast copy of the spray model for booms of hydraulic nozzles. Nothing here was measured on the ground.', '']
    L += ['## Conditions used', '', '| input | from | to | status |', '|---|---|---|---|'] + [f'| {k} | {a:g} | {b:g} | {st} |' for k, (a, b, st) in res['sheet'].items()]
    assumed = [k for k, v in res['sheet'].items() if v[2] == 'assumed']
    L += ['', f'**{len(assumed)} of {len(res["sheet"])} inputs were not recorded** and take the whole range the fast model supports' + (', the wind every direction' if JR_any(res) else '') + f'. A sideways shift of up to {np.abs(res["shift"]).max():.0f} m either way is drawn as well; that size was found on cards under rotary atomizers and is borrowed here.', '']
    L += ['## Not supported', ''] + ([f'- {c["input"]} asked for {c["asked"][0]:g} to {c["asked"][1]:g}, the fast model covers {c["supported"][0]:g} to {c["supported"][1]:g}; cut to that. **The map does not cover the part cut off.**' for c in res['cut']] or ['- Nothing: every range is inside the family, and every run, whatever its heading, gets the pattern for its own angle to the wind.'])
    if res['runs_across']: L += [f'- Runs {", ".join(map(str, res["runs_across"]))} are flown across the other lanes. They are assessed like the rest.']
    unit = 'L' if L_ else '% of what was released'; f = (lambda v: f'{max(v, 0):.0f}') if L_ else (lambda v: f'{100 * max(v, 0) / rel:.1f}')
    L += ['', '## Where the product went', '', (f'Released, from the recorder: {rel:.0f} L. ' if L_ else 'This log has a spray flag but no flow; amounts are shares of what was released. ') + 'Across the draws (5 %, median, 95 %):', '', f'| | {unit} | | |', '|---|---|---|---|'] + \
         [f'| {name} | {f(q(key)[0])} | {f(q(key)[1])} | {f(q(key)[2])} |' for name, key in (('landed on the treated area', 'product_on_the_treated_area'), ('landed within 250 m outside it', 'within_250_m_outside_it'), ('landed further than 250 m from the track', 'landed_beyond_250_m'), ('not landed within 600 m', 'not_landed_within_600_m'))]
    lg = res['log']; L += ['', '## Discrepancies', '', '### Log', '', f'- {lg["rows"]} rows, {lg["spray_rows"]} spraying; {lg["repeated_times"]} repeated times; {lg["gaps_over_2s_while_spraying"]} gaps of more than 2 s while spraying; {lg["spray_rows_outside_speed_range"]} spraying rows outside the fast model\'s speed range ({lg["speed_range"][0]:g} to {lg["speed_range"][1]:g} m/s).']
    if res['flow']:
        fl = res['flow']; L += ['', '### Flow (from the recorder alone)', '', f'{len(fl["windows"])} later windows checked against a table learned from the first three, {len(fl["listed"])} listed.', '']
        if fl['listed']: L += ['| window | starts at (s) | what |', '|---|---|---|'] + [f'| {m["window"]} | {m["t_start"]:.0f} | {"; ".join(m["flags"])} |' for m in fl['listed']]
    L += ['', '### Ground (model output, not measurement)', '', f'Treated area {res["area_ha"]:.1f} ha. Pattern width (W80) across the draws: {res["widths_m"][0]:.0f} to {res["widths_m"][2]:.0f} m; usual lane spacing {res["usual_spacing_m"]:.0f} m.', '',
          f'- Below {100 * JR.LOW:.0f} % of the dose asked for: {100 * res["share_under"][1]:.1f} % of the area (90 % range {100 * res["share_under"][0]:.1f} to {100 * res["share_under"][2]:.1f} %).',
          f'- Above {100 * JR.HIGH:.0f} %: {100 * res["share_over"][1]:.1f} % (90 % range {100 * res["share_over"][0]:.1f} to {100 * res["share_over"][2]:.1f} %).',
          f'- Under-dosed whatever the unrecorded conditions (probability at least {JR.SURE}): {res["sure_under_ha"]:.2f} ha in {len(res["under_stretches"])} stretches. Over-dosed likewise: {res["sure_over_ha"]:.2f} ha in {len(res["over_stretches"])} stretches.']
    L += [f'- Between the lanes of runs {g["between_runs"][0]} and {g["between_runs"][1]}: {g["spacing_m"]:.0f} m, where the usual spacing is {g["usual_m"]:.0f} m. Not flown, or not part of the field.' for g in res['lane_gaps'][:8]] + ['']
    if extra: L += [extra, '']
    for name, st in (('under-dosed', res['under_stretches']), ('over-dosed', res['over_stretches'])):
        if st: L += [f'Largest stretches {name}:', '', '| run | from (m along it) | to (m) | area (m2) |', '|---|---|---|---|'] + [f'| {s["run"]} | {s["from_m"]:.0f} | {s["to_m"]:.0f} | {s["area_m2"]:.0f} |' for s in st[:8]] + ['']
    L += ['## What this report cannot say', '', '- Whether the spray model is right. With hydraulic nozzles it was compared with field data in chapters 24f to 26, with mixed results; the fast model copies it, faults included.',
          '- Which nozzles were fitted. The drop size, pressure and boom length are ranges, not facts about this aircraft.', '- Where the spray landed at the start and end of a lane: it is placed where the aircraft was.',
          '- One wind is drawn for the whole job.', '']
    open(path, 'w').write('\n'.join(L))


def JR_any(res):
    a, b, _ = res['sheet'][WIND]
    return b - a >= 359.0
