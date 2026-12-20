"""Chapter 34-R: the job report of chapter 34 with six faults corrected.

    1  runs flown across the lanes, and the cells they feed, are kept apart
       as 'not assessed'; totals and lists are for the rest
    2  head counts are drawn from the whole numbers the surrogate knows
    3  the speed input is named for what it is: speed over the ground
    4  the map is the dose of product (released times the share that
       lands), with a ledger of where the rest went
    5  card ranges carry a term for the sideways shift and scatter seen in
       the field, chosen on other passes
    6  predictions are made from conditions and card positions alone

water_release/job_report.py is kept as chapter 34 left it.
"""
import csv, json
import numpy as np
from . import surrogate as SG, job_report as JR, infer_inputs_r as IR

INPUTS, ANGLE = JR.INPUTS, JR.ANGLE
HEADS = INPUTS.index('heads'); SPEED = INPUTS.index('airspeed_m_s')
REACH, SHARE_UNSUPPORTED = 130.0, 0.10
SHIFTS, SCATTERS = (5.0, 10.0, 15.0, 20.0, 25.0), (0.55, 0.8, 1.1)
MASS = {'M-18B': 4200.0, 'Thrush 510G': 3500.0}


def draw(sh, n, seed, trained_heads=(4, 6, 8, 10, 12, 14)):
    """as JR.draw, with the head count taken from the whole numbers the surrogate was trained on"""
    X, side = JR.draw(sh, n, seed); lo, hi, _ = sh['heads']; ok = [h for h in trained_heads if lo - 1e-9 <= h <= hi + 1e-9] or [min(trained_heads, key=lambda h: abs(h - 0.5 * (lo + hi)))]
    X[:, HEADS] = np.random.default_rng(seed + 7).choice(ok, n)
    return X, side


# ---- how much lands, and how much of that is left after evaporation
class Shares:
    def __init__(self, bounds, gps=None):
        self.lo, self.hi = np.array(bounds, float).T; self.gps = gps or {}

    def _z(self, X):
        return (np.atleast_2d(X) - self.lo) / (self.hi - self.lo)

    def fit(self, X, landed, left):
        self.gps = dict(landed=SG.GP(self._z(X), np.asarray(landed, float)), left=SG.GP(self._z(X), np.asarray(left, float)))
        return self

    def predict(self, X):
        """(mean, sd) of the share landed and of the liquid left"""
        return {k: g.predict(self._z(X)) for k, g in self.gps.items()}

    def draw(self, X, seed):
        rng = np.random.default_rng(seed); p = self.predict(X)
        return {k: np.clip(m + s * rng.standard_normal(len(m)), 0.0, 1.0) for k, (m, s) in p.items()}

    def to_json(self):
        return dict(bounds=np.column_stack((self.lo, self.hi)).tolist(), gps={k: dict(X=g.X.tolist(), y=(g.mu + g.sd * g.y).tolist(), theta=g.theta.tolist()) for k, g in self.gps.items()})

    @classmethod
    def from_json(cls, d):
        out = cls(d['bounds'])
        for k, v in d['gps'].items():
            g = SG.GP.__new__(SG.GP); y = np.array(v['y']); g.X = np.array(v['X']); g.mu = float(y.mean()); g.sd = float(y.std()) or 1.0; g.y = (y - g.mu) / g.sd; g.theta = np.array(v['theta']); g._fit(g.theta); out.gps[k] = g
        return out


# ---- the map
def maps(J, PS, sides, scale=None, shift=None, only=None):
    """deposit per draw (L of product per square metre): each draw's pattern, moved sideways by shift and multiplied by scale; only = run numbers to include"""
    out = np.zeros((len(PS), J.nw, J.nu), np.float32); half = J.cell / 2
    for d, (P, sd) in enumerate(zip(PS, sides)):
        s = 0.0 if shift is None else shift[d]; k = 1.0 if scale is None else scale[d]
        for j, r in enumerate(J.runs):
            if only is not None and j not in only: continue
            np.add.at(out[d], (r['iw'], r['iu']), k * r['q_cell'] * (JR.cumulative(P, r['cross'] + half - s, sd) - JR.cumulative(P, r['cross'] - half - s, sd)) / J.cell)
    return out


def not_assessed(J, M, M_across):
    """cells of runs flown across the lanes, and cells where those runs supply more than a tenth of the median deposit"""
    across = [j for j, r in enumerate(J.runs) if r['off_axis']]
    with np.errstate(divide='ignore', invalid='ignore'):
        share = np.nan_to_num(np.median(M_across, 0) / np.median(M, 0))
    return J.treated & (np.isin(J.lane_of, across) | (share > SHARE_UNSUPPORTED))


def run_job(T, sur_vol, shares, bounds, sh, prior, shift_half=0.0, draws=JR.DRAWS, seed=0, whole_heads=True, product=True):
    """chapter 34's run with the corrections; whole_heads, product and shift_half can be switched off to see what each does"""
    sh, cut = JR.clip(sh, bounds); X, side = (draw if whole_heads else JR.draw)(sh, draws, seed); P = JR.patterns(sur_vol, X, seed + 1); J = JR.Job(T, reach=REACH)
    sd = shares.draw(X, seed + 3); landed = sd['landed'] if product else np.ones(draws); shift = shift_half * np.random.default_rng(seed + 5).uniform(-1, 1, draws)
    across = [j for j, r in enumerate(J.runs) if r['off_axis']]; M = maps(J, P, side, landed, shift); MA = maps(J, P, side, landed, shift, only=across) if across else np.zeros_like(M)
    na = not_assessed(J, M, MA); ok = J.treated & ~na; S = J.summary(M); c2 = J.cell ** 2; R = S['ratio']
    share = lambda cond: [float(x) for x in np.quantile([np.mean(cond(R[d][ok])) for d in range(draws)], [0.05, 0.5, 0.95])]
    under, over = S['p_under'] >= JR.SURE, S['p_over'] >= JR.SURE; released = J.released_L()
    ledger = [dict(released_L=released, product_on_assessed_area=float(M[d][ok].sum() * c2), on_not_assessed_area=float(M[d][na].sum() * c2), outside_the_treated_area=float(M[d][~J.treated].sum() * c2),
                   not_landed=float((1 - landed[d]) * released), water_evaporated_of_landed=float((1 - sd['left'][d]) * landed[d] * released)) for d in range(draws)]
    for l in ledger: l['unaccounted_pct'] = 100 * (l['released_L'] - l['product_on_assessed_area'] - l['on_not_assessed_area'] - l['outside_the_treated_area'] - l['not_landed']) / released
    st = lambda mask: sorted(J.stretches(mask), key=lambda s: -s['area_m2'])
    res = dict(job=J, maps=M, summary=S, sheet=sh, cut=cut, X=X, side=side, P=P, landed=landed, left=sd['left'], shift=shift, assessed=ok, not_assessed=na, runs_across=[J.runs[j]['k'] + 1 for j in across],
               area_assessed_ha=float(ok.sum() * c2 / 1e4), area_not_assessed_ha=float(na.sum() * c2 / 1e4), share_under=share(lambda r: r < JR.LOW), share_over=share(lambda r: r > JR.HIGH),
               sure_under_ha=float((ok & under).sum() * c2 / 1e4), sure_over_ha=float((ok & over).sum() * c2 / 1e4), under_stretches=st(ok & under), over_stretches=st(ok & over),
               set_aside_under=len(J.stretches(na & under)), set_aside_over=len(J.stretches(na & over)), ledger=ledger, widths_m=[float(x) for x in np.quantile([JR.w80(p) for p in P], [0.05, 0.5, 0.95])])
    # the log and flow parts are chapter 34's, unchanged
    on = T['on'] == 1; dt = np.diff(T['t']); v_lo, v_hi = bounds[SPEED]
    res['log'] = dict(rows=int(len(T['t'])), spray_rows=int(on.sum()), repeated_times=int(np.sum(dt == 0)), gaps_over_2s_while_spraying=int(np.sum((dt > 2.0) & on[1:] & on[:-1])), spray_rows_outside_speed_range=int(np.sum(on & ((T['v'] < v_lo) | (T['v'] > v_hi)))), speed_range=[v_lo, v_hi])
    lanes = J.lanes(); wm = [float(np.mean([J.runs[j]['w_mean'] for j in ln])) for ln in lanes]; gap = np.diff(wm); usual = float(np.median(gap)) if len(gap) else 0.0
    res['lane_gaps'] = [dict(between_runs=[J.runs[lanes[i][0]]['k'] + 1, J.runs[lanes[i + 1][0]]['k'] + 1], spacing_m=float(g), usual_m=usual) for i, g in enumerate(gap) if g > 1.5 * usual]
    res['flow'] = None
    if 'applied' in T and np.nanmax(T['applied']) > 0:
        lg = JR.flow_log(T); predict, ws = JR.flow_table(lg, prior); rows = []
        for i, w in enumerate(ws[3:]):
            m = JR.window_measures(lg, w, predict); m['window'] = i + 4; m['flags'] = JR.flow_flags(m); rows.append(m)
        res['flow'] = dict(windows=rows, listed=[m for m in rows if m['flags']])
    return res


def longest_on_run(res, run):
    s = [x for x in res['under_stretches'] if x['run'] == run]
    return max((x['to_m'] - x['from_m'] for x in s), default=0.0)


def write_report(res, title, path, return_lanes_supported, footprint=None):
    q = lambda key: [float(x) for x in np.quantile([l[key] for l in res['ledger']], [0.05, 0.5, 0.95])]; rel = res['ledger'][0]['released_L']
    L = [f'# {title}', '', 'Written by `water_release/job_report_r.py` (chapter 34-R) from the flight log and the sheet of conditions below. Nothing here was measured on the ground: the map is the spray model, through its surrogate, laid along the recorded track.', '']
    L += ['## Conditions used', '', '| input | from | to | status |', '|---|---|---|---|'] + [f'| {"speed_over_the_ground_m_s" if k == "airspeed_m_s" else k} | {a:g} | {b:g} | {st} |' for k, (a, b, st) in res['sheet'].items()]
    assumed = [k for k, v in res['sheet'].items() if v[2] == 'assumed']
    L += ['', f'**{len(assumed)} of {len(res["sheet"])} inputs were not recorded** and take the whole range the surrogate supports. Head counts are drawn from the whole numbers it was trained on. A sideways shift of the whole pattern of up to {np.abs(res["shift"]).max():.0f} m either way is drawn as well, the size found necessary on field cards.', '']
    L += ['## Not supported, and kept out of the totals', '']
    L += [f'- {c["input"]} asked for {c["asked"][0]:g} to {c["asked"][1]:g}, the surrogate covers {c["supported"][0]:g} to {c["supported"][1]:g}; cut to that.' for c in res['cut']]
    if res['runs_across']: L += [f'- Runs {", ".join(map(str, res["runs_across"]))} are flown across the other lanes, with the wind across the track. Their cells, and cells where they supply more than a tenth of the deposit, are **not assessed**: {res["area_not_assessed_ha"]:.1f} ha. '
                                 f'{res["set_aside_under"]} stretches there would have been listed as under-dosed and {res["set_aside_over"]} as over-dosed; they are not counted.']
    L += ['- Return lanes are flown with the wind from behind, which the surrogate was never trained on. ' + ('The spray model itself gives the same pattern either way (chapter 34-R, check R3), so they are assessed.' if return_lanes_supported else 'The spray model does not give the same pattern either way (chapter 34-R, check R3): **every second lane is not supported**, and the map should not be relied on.'), '']
    L += ['## Where the liquid went', '', f'Released, from the recorder: {rel:.0f} L. Across the draws (5 %, median, 95 %):', '', '| | L | | |', '|---|---|---|---|'] + \
         [f'| {name} | {q(key)[0]:.0f} | {q(key)[1]:.0f} | {q(key)[2]:.0f} |' for name, key in (('product landed on the assessed area', 'product_on_assessed_area'), ('on the not-assessed area', 'on_not_assessed_area'), ('landed outside the treated area', 'outside_the_treated_area'), ('not landed (still airborne where the model stops)', 'not_landed'))]
    L += ['', f'Of the liquid that lands, {q("water_evaporated_of_landed")[0]:.0f} to {q("water_evaporated_of_landed")[2]:.0f} L of water evaporates on the way down; the product it carried still lands and is counted above.', '']
    lg = res['log']; L += ['## Discrepancies', '', '### Log', '', f'- {lg["rows"]} rows, {lg["spray_rows"]} spraying; {lg["repeated_times"]} repeated times; {lg["gaps_over_2s_while_spraying"]} gaps of more than 2 s while spraying; {lg["spray_rows_outside_speed_range"]} spraying rows outside the surrogate\'s speed range.']
    if res['flow']:
        f = res['flow']; L += ['', '### Flow (from the recorder alone; no model of the spray is involved)', '', f'{len(f["windows"])} later windows checked against a table learned from the first three, {len(f["listed"])} listed.', '']
        if f['listed']: L += ['| window | starts at (s) | what |', '|---|---|---|'] + [f'| {m["window"]} | {m["t_start"]:.0f} | {"; ".join(m["flags"])} |' for m in f['listed']]
    L += ['', '### Ground (assessed area only; model output, not measurement)', '', f'Assessed area {res["area_assessed_ha"]:.1f} ha. Pattern width (W80) across the draws: {res["widths_m"][0]:.0f} to {res["widths_m"][2]:.0f} m.', '',
          f'- Below {100 * JR.LOW:.0f} % of the dose asked for: {100 * res["share_under"][1]:.1f} % of the area (90 % range {100 * res["share_under"][0]:.1f} to {100 * res["share_under"][2]:.1f} %).',
          f'- Above {100 * JR.HIGH:.0f} %: {100 * res["share_over"][1]:.1f} % (90 % range {100 * res["share_over"][0]:.1f} to {100 * res["share_over"][2]:.1f} %).',
          f'- Under-dosed whatever the unrecorded conditions (probability at least {JR.SURE}): {res["sure_under_ha"]:.2f} ha in {len(res["under_stretches"])} stretches. Over-dosed likewise: {res["sure_over_ha"]:.2f} ha in {len(res["over_stretches"])} stretches.']
    L += [f'- Between the lanes of runs {g["between_runs"][0]} and {g["between_runs"][1]}: {g["spacing_m"]:.0f} m, where the usual spacing is {g["usual_m"]:.0f} m. Not flown, or not part of the field.' for g in res['lane_gaps']] + ['']
    if footprint: L += [footprint, '']
    for name, st in (('under-dosed', res['under_stretches']), ('over-dosed', res['over_stretches'])):
        if st: L += [f'Largest stretches {name}:', '', '| run | from (m along it) | to (m) | area (m2) |', '|---|---|---|---|'] + [f'| {s["run"]} | {s["from_m"]:.0f} | {s["to_m"]:.0f} | {s["area_m2"]:.0f} |' for s in st[:10]] + ['']
    L += ['## What this report cannot say', '', '- Whether the spray model is right. On field cards its widths were within 30 % on five to seven passes of eight, and its sideways shift was too small (28c-R); the shift drawn here is an allowance for that, not a repair.',
          '- Anything about hydraulic nozzles, a crossing wind of more than 15 degrees, or temperatures outside 5 to 16 C.', '- Where the spray landed at the start and end of a lane: it is placed where the aircraft was.',
          '- The spray model builds the wake from ground speed, ignoring that the airspeed differs by the wind along the track.', '']
    open(path, 'w').write('\n'.join(L))


# ---- cards: conditions and positions in, sealed predictions out; no readings
def card_sheet(row, bounds):
    """the sheet for one field pass from its row of the passes table (drop size, wind side, mass within 13 %, spectrum spread and outer head position left as ranges)"""
    m = MASS[row['aircraft']]
    return JR.clip(JR.sheet(bounds, wing_span_m=(float(row['wingspan_m']), 'stated'), mass_kg=(0.87 * m, 1.13 * m, 'assumed'), airspeed_m_s=(float(row['speed_km_h']) / 3.6, 'stated'), release_height_above_cards_m=(float(row['flight_height_m']) - 0.6, 'stated'),
                            wind_speed_m_s=(float(row['weather_wind_m_s']), 'stated'), relative_humidity_pct=(float(row['weather_rh_pct']), 'stated'), temperature_C=(float(row['weather_temp_C']), 'stated'),
                            spectrum_spread=(2.2, 4.2, 'assumed'), heads=(10, 'stated'), outer_head_position=(0.65, 0.90, 'assumed')), bounds)


def card_positions(stations_csv):
    """pass -> card positions (m). Reads the pass and position columns only."""
    out = {}
    for r in csv.DictReader(open(stations_csv)): out.setdefault(r['pass_id'], []).append(float(r['offset_m']))
    return {k: np.array(v) for k, v in out.items()}


def card_readings(stations_csv):
    out = {}
    for r in csv.DictReader(open(stations_csv)): out.setdefault(r['pass_id'], []).append(float(r['wsp_coverage_pct']))
    return {k: np.array(v) for k, v in out.items()}


def predict_cards(sur_cov, sh, stations, shift_half, scatter, n=400, seed=0):
    """each card's share of the line's coverage with its 90 % range, the centre and the W80; the pattern may sit up to shift_half m to either side"""
    X, side = draw(sh, n, seed); P = JR.patterns(sur_cov, X, seed + 1); rng = np.random.default_rng(seed + 2); off = shift_half * rng.uniform(-1, 1, n); half = IR.CELL / 2
    S = np.array([JR.cumulative(P[i], stations + half - off[i], side[i]) - JR.cumulative(P[i], stations - half - off[i], side[i]) for i in range(n)])
    noisy = S * np.exp(scatter * rng.standard_normal(S.shape) - 0.5 * scatter ** 2); noisy /= np.clip(noisy.sum(1, keepdims=True), 1e-12, None)
    centre = np.array([side[i] * np.interp(0.5, JR.CUM, P[i]) + off[i] for i in range(n)]); width = np.array([JR.w80(P[i]) for i in range(n)]); q = lambda v: [float(x) for x in np.quantile(v, [0.05, 0.5, 0.95])]
    return dict(stations=[float(s) for s in stations], share_p05=np.quantile(noisy, 0.05, 0).tolist(), share_median=np.quantile(noisy, 0.5, 0).tolist(), share_p95=np.quantile(noisy, 0.95, 0).tolist(), centre_m=q(centre), w80_m=q(width),
                shift_half_m=float(shift_half), scatter=float(scatter), heads_drawn=sorted(set(float(h) for h in X[:, HEADS])))


def predict_and_seal(passes_csv, stations_csv, surrogate_json, out_dir, shift_half, scatter):
    """the first program of a blind test: conditions and card positions in, sealed predictions out. Returns pass -> seal."""
    import os
    D = json.load(open(surrogate_json)); cov = SG.Surrogate.from_json(D['coverage']); pos = card_positions(stations_csv); seals = {}; os.makedirs(out_dir, exist_ok=True)
    for k, row in enumerate(csv.DictReader(open(passes_csv))):
        pid = row['pass_id']; sh, cut = card_sheet(row, D['bounds']); pred = predict_cards(cov, sh, pos[pid], shift_half, scatter, seed=k)
        seals[pid] = JR.seal(dict(pass_id=pid, sheet=sh, unsupported=cut, **pred), os.path.join(out_dir, f'{pid}.json'))
    return seals
