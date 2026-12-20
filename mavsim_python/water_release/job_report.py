"""Chapter 34: one pipeline from a flight log to a deposit map with its
uncertainty and a written list of discrepancies.

    sheet      every input of the chapter-33 surrogate as a range, marked
               'recorded', 'stated' or 'assumed'
    Job        the spray runs of a replay track on a grid; a deposit map for
               every draw of the sheet; per cell the median, the 90 % range
               and the probability of under- and over-dosing
    flow       later spray windows checked against a table learned from the
               first three (chapters 32, 32-R)
    cards      predictions at collector stations, sealed with a SHA-256
               before the readings are opened (the procedure of a blind test)
    report     all of it as text

The surrogate copies the spray model, faults included; nothing here is a
measurement of what reached the ground.
"""
import json, hashlib, warnings
import numpy as np
from . import surrogate as SG, flight_log as FL, flow_model as FM, flow_learning as LE, infer_inputs_r as IR

INPUTS = SG.INPUTS_WIDE
ANGLE = INPUTS.index('angle_between_flight_and_wind_deg')
CELL, DRAWS, REACH = 3.0, 40, 90.0
LOW, HIGH, SURE = 0.7, 1.3, 0.95
CUM = np.concatenate(([0.0], SG.LEVELS, [1.0]))
VOLUME_PCT, EDGE_PCT, STEADY_BAND, EDGE_S = 5.0, 25.0, (0.8, 1.2), 2.0
CARD_SCATTER = 0.55


# ---- the sheet of conditions
def sheet(bounds, **given):
    """name -> [low, high, status]. Anything not given takes the surrogate's whole range and is 'assumed'.
    given: name=(low, high, status) or name=(value, status). The wind angle may be signed (negative = from the other side)."""
    out = {}
    for name, (lo, hi) in zip(INPUTS, bounds):
        g = given.get(name)
        if g is None:
            out[name] = [-hi, hi, 'assumed'] if name == INPUTS[ANGLE] else [lo, hi, 'assumed']
        else:
            out[name] = [float(g[0]), float(g[0]), g[1]] if len(g) == 2 else [float(g[0]), float(g[1]), g[2]]
    return out


def clip(sh, bounds):
    """the sheet cut to the surrogate's training range, and what had to be cut"""
    out, cut = {}, []
    for name, (lo, hi) in zip(INPUTS, bounds):
        a, b, st = sh[name]; lo_ = -hi if name == INPUTS[ANGLE] else lo
        a2, b2 = float(np.clip(a, lo_, hi)), float(np.clip(b, lo_, hi)); out[name] = [a2, b2, st]
        if a2 != a or b2 != b: cut.append(dict(input=name, asked=[a, b], supported=[lo_, hi], status=st))
    return out, cut


def draw(sh, n, seed):
    """n draws of the sheet: the inputs (with the size of the wind angle) and the side the wind comes from (+1 or -1)"""
    rng = np.random.default_rng(seed); X = np.empty((n, len(INPUTS)))
    for j, name in enumerate(INPUTS):
        a, b, _ = sh[name]; X[:, j] = a + (b - a) * rng.random(n)
    side = np.where(X[:, ANGLE] < 0, -1.0, 1.0); X[:, ANGLE] = np.abs(X[:, ANGLE])
    return X, side


def patterns(sur, X, seed):
    """for each row of X one draw of the surrogate's quantile positions, in order, with tails (n x 21)"""
    _, d = sur.predict(X, n_samples=1, seed=seed)
    return IR.with_tails(np.sort(d[0], axis=1))


def cumulative(P, y, side):
    """share of the pattern to the left of y (ground frame); mirrored when the wind comes from the other side"""
    return np.interp(y, P, CUM) if side > 0 else 1.0 - np.interp(-y, P, CUM)


def w80(P):
    return float(np.interp(0.9, CUM, P) - np.interp(0.1, CUM, P))


# ---- the job on a grid
class Job:
    def __init__(self, T, cell=CELL, reach=REACH, runs=None):
        """T: a replay track (t, x, y, v, on, runs, width; applied and required flow in L/min if the log has them)"""
        self.T, self.cell, self.reach, self.width = T, cell, reach, float(T['width'])
        runs = T['runs'] if runs is None else runs
        ang = np.array([np.arctan2(T['y'][b] - T['y'][a], T['x'][b] - T['x'][a]) for a, b in runs]); length = np.array([np.hypot(T['y'][b] - T['y'][a], T['x'][b] - T['x'][a]) for a, b in runs])
        ax = 0.5 * np.angle(np.sum(length * np.exp(2j * ang)))                 # the direction most of the spraying follows, either way along it
        self.e = np.array([np.cos(ax), np.sin(ax)]); self.n = np.array([-self.e[1], self.e[0]])
        self.off_axis = [k for k, a in enumerate(ang) if abs(np.sin(a - ax)) > np.sin(np.radians(20.0))]
        U = T['x'] * self.e[0] + T['y'] * self.e[1]; W = T['x'] * self.n[0] + T['y'] * self.n[1]
        on = np.concatenate([np.arange(a, b + 1) for a, b in runs])
        self.u0, self.w0 = U[on].min() - reach, W[on].min() - reach
        self.nu, self.nw = int(np.ceil((U[on].max() + reach - self.u0) / cell)), int(np.ceil((W[on].max() + reach - self.w0) / cell))
        has = 'applied' in T and np.nanmax(T['applied']) > 0
        self.runs = []
        for k, (a, b) in enumerate(runs):
            if b - a < 1: continue
            i = np.arange(a, b + 1); v = np.clip(T['v'][i], 1.0, None); d = np.array([np.cos(ang[k]), np.sin(ang[k])]); m = np.array([-d[1], d[0]])
            if m @ self.n < 0: m = -m                                           # the run's own left-right, turned to agree with the job's
            s = T['x'][i] * d[0] + T['y'][i] * d[1]; c = T['x'][i] * m[0] + T['y'][i] * m[1]; o = np.argsort(s); s, c, i, v = s[o], c[o], i[o], v[o]
            keep = np.concatenate(([True], np.diff(s) > 1e-6)); s, c, i, v = s[keep], c[keep], i[keep], v[keep]
            q = (T['applied'][i] if has else np.full(len(i), 1.0)) / 60.0 / v; qr = (T['required'][i] if has else np.full(len(i), 1.0)) / 60.0 / v
            self.runs.append(dict(k=k, d=d, m=m, s=s, c=c, q=q, qr=qr, rows=i, w_mean=float(np.mean(W[i])), off_axis=k in self.off_axis, **self._cells(d, m, s, c, q, qr)))
        self.target = np.zeros((self.nw, self.nu))
        for r in self.runs:
            near = np.abs(r['cross']) <= self.width / 2
            np.maximum.at(self.target, (r['iw'][near], r['iu'][near]), r['qr_cell'][near] / self.width)
        self.treated = self.target > 0
        self.lane_of = np.full((self.nw, self.nu), -1); best = np.full((self.nw, self.nu), np.inf)
        for j, r in enumerate(self.runs):
            near = np.abs(r['cross']) <= self.width / 2; cur = best[r['iw'][near], r['iu'][near]]; better = np.abs(r['cross'][near]) < cur
            self.lane_of[r['iw'][near][better], r['iu'][near][better]] = j; best[r['iw'][near][better], r['iu'][near][better]] = np.abs(r['cross'][near][better])

    def _cells(self, d, m, s, c, q, qr):
        """the grid cells a run can reach: their indices, distance along the run, signed distance across it, and the flow per metre there"""
        e, n, cell = self.e, self.n, self.cell
        pts = np.array([(s[0] * d + (c[0] + sg * self.reach) * m, s[-1] * d + (c[-1] + sg * self.reach) * m) for sg in (-1, 1)]).reshape(-1, 2)
        u, w = pts @ e, pts @ n; ju = np.arange(max(int((u.min() - self.u0) / cell) - 1, 0), min(int((u.max() - self.u0) / cell) + 2, self.nu)); jw = np.arange(max(int((w.min() - self.w0) / cell) - 1, 0), min(int((w.max() - self.w0) / cell) + 2, self.nw))
        GU, GW = np.meshgrid(self.u0 + (ju + 0.5) * cell, self.w0 + (jw + 0.5) * cell); x = GU * e[0] + GW * n[0]; y = GU * e[1] + GW * n[1]
        ss = x * d[0] + y * d[1]; cc = x * m[0] + y * m[1]; ok = (ss >= s[0]) & (ss < s[-1]); ss, cc = ss[ok], cc[ok]
        cross = cc - np.interp(ss, s, c); near = np.abs(cross) <= self.reach + cell
        IU, IW = np.meshgrid(ju, jw)
        return dict(iu=IU[ok][near], iw=IW[ok][near], along=ss[near] - s[0], cross=cross[near], q_cell=np.interp(ss[near], s, q), qr_cell=np.interp(ss[near], s, qr))

    def lay(self, r, P, side):
        """L per square metre that one run puts on each of its cells, for one pattern"""
        half = self.cell / 2
        return r['q_cell'] * (cumulative(P, r['cross'] + half, side) - cumulative(P, r['cross'] - half, side)) / self.cell

    def maps(self, PS, sides, skip=()):
        """the deposit (L per square metre) for every draw: draws x cells across x cells along"""
        out = np.zeros((len(PS), self.nw, self.nu), np.float32)
        for d, (P, sd) in enumerate(zip(PS, sides)):
            for j, r in enumerate(self.runs):
                if j not in skip: np.add.at(out[d], (r['iw'], r['iu']), self.lay(r, P, sd))
        return out

    def released_L(self):
        return float(sum(np.trapezoid(r['q'], r['s']) for r in self.runs))

    def summary(self, M):
        """per cell: the ratio of deposit to the amount asked for (median, 5 %, 95 %) and the probability of under- and over-dosing; nan outside the treated area"""
        with np.errstate(divide='ignore', invalid='ignore'):
            R = np.where(self.treated[None], M / self.target[None], np.nan)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', RuntimeWarning); q = np.nanquantile(R, [0.05, 0.5, 0.95], axis=0)       # cells outside the treated area are all nan
        return dict(p05=q[0], median=q[1], p95=q[2], p_under=np.where(self.treated, np.mean(R < LOW, axis=0), np.nan), p_over=np.where(self.treated, np.mean(R > HIGH, axis=0), np.nan), ratio=R)

    def lanes(self, tol=6.0):
        """runs flown on the same line, grouped: a list of lists of run numbers, in order across the field (runs across the lanes left out)"""
        idx = sorted((j for j, r in enumerate(self.runs) if not r['off_axis']), key=lambda j: self.runs[j]['w_mean']); out = []
        for j in idx:
            if out and self.runs[j]['w_mean'] - np.mean([self.runs[i]['w_mean'] for i in out[-1]]) < tol: out[-1].append(j)
            else: out.append([j])
        return out

    def centre_cells(self, js):
        """the cells under the track of the runs js"""
        iw = np.concatenate([self.runs[j]['iw'][np.abs(self.runs[j]['cross']) <= self.cell / 2] for j in js]); iu = np.concatenate([self.runs[j]['iu'][np.abs(self.runs[j]['cross']) <= self.cell / 2] for j in js])
        return iw, iu

    def stretches(self, mask, min_cells=3):
        """cells of a yes/no map gathered into stretches along each run: run, from and to (m along it), area (m2)"""
        out = []
        for j, r in enumerate(self.runs):
            mine = (self.lane_of[r['iw'], r['iu']] == j) & mask[r['iw'], r['iu']]
            if not mine.any(): continue
            a = np.floor(r['along'][mine] / self.cell).astype(int); n_at = np.bincount(a); hit = n_at > 0; start = None
            for i in range(len(hit) + 1):
                if i < len(hit) and hit[i]:
                    start = i if start is None else start
                elif start is not None:
                    if i - start >= min_cells: out.append(dict(run=r['k'] + 1, from_m=float(start * self.cell), to_m=float(i * self.cell), area_m2=float(n_at[start:i].sum() * self.cell ** 2)))
                    start = None
        return out


# ---- flow
def flow_log(T):
    return dict(t=T['t'], on=T['on'].copy(), required_L_min=T['required'], applied_L_min=T['applied'].copy())


def flow_table(log, prior, cal=3):
    ws = LE.usable(log); m1 = LE.fit_gain(log, ws[:cal], prior)
    return LE.Table(log, ws[:cal], m1).predict, ws


def window_measures(log, w, predict):
    """how one window differs from the table: volume (%), the 2 s after switch-on and after switch-off (% of steady flow), and the lowest and highest 2 s average of reported over predicted in steady spraying"""
    t = log['t'][w['rows']]; a = log['applied_L_min'][w['rows']]; p = predict(log, w); s_on, s_off = LE.phases(log, w)
    steady_flow = float(np.median(log['required_L_min'][w['rows']][s_on == s_on])) if np.any(s_on == s_on) else np.nan
    va, vp = FL.integrate(t, a), FL.integrate(t, p); st = (s_on == s_on) & (s_on <= EDGE_S); sh = (s_off == s_off) & (s_off <= EDGE_S)
    lo, hi = 1.0, 1.0
    for t_on, t_off in w['events']:
        m = (t > t_on + EDGE_S) & (t < t_off - 0.5)
        if m.sum() < 3: continue
        tt, ra, rp = t[m], a[m], p[m]; n = max(int(round(EDGE_S / max(np.median(np.diff(tt)), 1e-3))), 2)
        if len(tt) < n: continue
        k = np.ones(n); r = np.convolve(ra, k, 'valid') / np.clip(np.convolve(rp, k, 'valid'), 1e-9, None); lo, hi = min(lo, float(r.min())), max(hi, float(r.max()))
    return dict(t_start=float(w['events'][0][0]), volume_pct=100 * (va / max(vp, 1e-9) - 1), startup_pct=100 * float(np.mean(a[st] - p[st])) / steady_flow if st.any() else 0.0,
                shutoff_pct=100 * float(np.mean(a[sh] - p[sh])) / steady_flow if sh.any() else 0.0, steady_low=lo, steady_high=hi, on_s=float(sum(b - a_ for a_, b in w['events'])))


def flow_flags(m):
    f = []
    if abs(m['volume_pct']) > VOLUME_PCT: f.append('volume %+.1f %%' % m['volume_pct'])
    if abs(m['startup_pct']) > EDGE_PCT: f.append('start-up %+.0f %% of steady flow' % m['startup_pct'])
    if abs(m['shutoff_pct']) > EDGE_PCT: f.append('shut-off %+.0f %% of steady flow' % m['shutoff_pct'])
    if m['steady_low'] < STEADY_BAND[0]: f.append('2 s of steady spraying at %.0f %% of expected' % (100 * m['steady_low']))
    if m['steady_high'] > STEADY_BAND[1]: f.append('2 s of steady spraying at %.0f %% of expected' % (100 * m['steady_high']))
    return f


def inject(log, w, kind):
    """a copy of the log with a fault put into one window's reported flow; None if the window is too short for it"""
    t_on, t_off = w['events'][0]
    if t_off - t_on < 6.0: return None
    out = dict(log, applied_L_min=log['applied_L_min'].copy()); rows = w['rows']; t = log['t'][rows]; a = log['applied_L_min'][rows]; mid = 0.5 * (t_on + t_off)
    if kind == 'low_10pct': new = 0.9 * a
    elif kind == 'opens_1s_late': new = np.where(t < mid, np.interp(t - 1.0, t, a, left=0.0), a)
    elif kind == 'shuts_1s_late': new = np.where(t >= mid, np.interp(t - 1.0, t, a), a)
    elif kind == 'half_flow_3s': new = np.where(np.abs(t - mid) <= 1.5, 0.5 * a, a)
    else: raise ValueError(kind)
    out['applied_L_min'][rows] = new
    return out


FAULTS = ('low_10pct', 'opens_1s_late', 'shuts_1s_late', 'half_flow_3s')


# ---- collectors: predict, seal, then compare
def predict_cards(sur_cov, sh, stations, offset_m=(-5.0, 5.0), n=200, seed=0):
    """for a line of cards: each card's share of the line's coverage, per draw, with card-to-card scatter; and the pattern's centre and W80 per draw"""
    X, side = draw(sh, n, seed); P = patterns(sur_cov, X, seed + 1); rng = np.random.default_rng(seed + 2); off = offset_m[0] + (offset_m[1] - offset_m[0]) * rng.random(n)
    half = IR.CELL / 2; S = np.array([cumulative(P[i], stations + half - off[i], side[i]) - cumulative(P[i], stations - half - off[i], side[i]) for i in range(n)])
    noisy = S * np.exp(CARD_SCATTER * rng.standard_normal(S.shape) - 0.5 * CARD_SCATTER ** 2); noisy /= noisy.sum(1, keepdims=True)
    centre = np.array([side[i] * np.interp(0.5, CUM, P[i]) + off[i] for i in range(n)]); width = np.array([w80(P[i]) for i in range(n)])
    q = lambda v: [float(x) for x in np.quantile(v, [0.05, 0.5, 0.95])]
    return dict(stations=[float(s) for s in stations], share_p05=np.quantile(noisy, 0.05, 0).tolist(), share_median=np.quantile(noisy, 0.5, 0).tolist(), share_p95=np.quantile(noisy, 0.95, 0).tolist(), centre_m=q(centre), w80_m=q(width))


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def seal(pred, path):
    """write the predictions with their SHA-256; returns the seal"""
    h = digest(pred); json.dump(dict(sealed=h, predictions=pred), open(path, 'w'), indent=1)
    return h


def open_and_compare(path, readings, seal_given):
    """compare card readings with sealed predictions. Refuses if the file is missing, or does not match its own seal or the seal noted when it was written."""
    d = json.load(open(path)); pred = d['predictions']
    if digest(pred) != d['sealed'] or d['sealed'] != seal_given: raise ValueError('the sealed predictions have been changed since they were sealed')
    r = np.asarray(readings, float); share = r / r.sum(); st = np.asarray(pred['stations']); mid = 0.5 * (st[1:] + st[:-1])
    edges = np.concatenate(([st[0] - (mid[0] - st[0])], mid, [st[-1] + (st[-1] - mid[-1])])); cum = np.concatenate(([0.0], np.cumsum(share)))      # running total at the edges between cards
    centre = float(np.interp(0.5, cum, edges)); inside = (share >= np.array(pred['share_p05'])) & (share <= np.array(pred['share_p95']))
    return dict(cards_inside=int(inside.sum()), cards=len(r), measured_centre_m=centre, centre_inside=bool(pred['centre_m'][0] <= centre <= pred['centre_m'][2]), outside_stations=[float(s) for s in st[~inside]])


# ---- the whole run on one flight, and the written report
def run_job(T, sur_vol, bounds, sh, prior, draws=DRAWS, seed=0):
    """everything for one flight: the map summary, the flow check and the list of discrepancies"""
    sh, cut = clip(sh, bounds); X, side = draw(sh, draws, seed); P = patterns(sur_vol, X, seed + 1); J = Job(T); M = J.maps(P, side); S = J.summary(M)
    area = J.treated.sum() * J.cell ** 2; R = S['ratio']; tr = J.treated
    share = lambda cond: [float(x) for x in np.quantile([np.mean(cond(R[d][tr])) for d in range(len(R))], [0.05, 0.5, 0.95])]
    sure_under = tr & (S['p_under'] >= SURE); sure_over = tr & (S['p_over'] >= SURE)
    on = T['on'] == 1; dt = np.diff(T['t']); v_lo, v_hi = bounds[INPUTS.index('airspeed_m_s')]
    log_notes = dict(rows=int(len(T['t'])), spray_rows=int(on.sum()), repeated_times=int(np.sum(dt == 0)), gaps_over_2s_while_spraying=int(np.sum((dt > 2.0) & on[1:] & on[:-1])),
                     spray_rows_outside_speed_range=int(np.sum(on & ((T['v'] < v_lo) | (T['v'] > v_hi)))), speed_range=[v_lo, v_hi])
    lanes = J.lanes(); wm = [float(np.mean([J.runs[j]['w_mean'] for j in ln])) for ln in lanes]; gap = np.diff(wm); usual = float(np.median(gap)) if len(gap) else 0.0
    lane_gaps = [dict(between_runs=[J.runs[lanes[i][0]]['k'] + 1, J.runs[lanes[i + 1][0]]['k'] + 1], spacing_m=float(g), usual_m=usual) for i, g in enumerate(gap) if g > 1.5 * usual]
    flow = None
    if 'applied' in T and np.nanmax(T['applied']) > 0:
        lg = flow_log(T); predict, ws = flow_table(lg, prior); rows = []
        for i, w in enumerate(ws[3:]):
            m = window_measures(lg, w, predict); m['window'] = i + 4; m['flags'] = flow_flags(m); rows.append(m)
        flow = dict(windows=rows, listed=[m for m in rows if m['flags']])
    return dict(job=J, maps=M, summary=S, sheet=sh, cut=cut, widths_m=[float(x) for x in np.quantile([w80(p) for p in P], [0.05, 0.5, 0.95])], released_L=J.released_L(), on_map_L=[float(m.sum() * J.cell ** 2) for m in M], area_ha=float(area / 1e4),
                share_under=share(lambda r: r < LOW), share_over=share(lambda r: r > HIGH), sure_under_ha=float(sure_under.sum() * J.cell ** 2 / 1e4), sure_over_ha=float(sure_over.sum() * J.cell ** 2 / 1e4),
                under_stretches=sorted(J.stretches(sure_under), key=lambda s: -s['area_m2']), over_stretches=sorted(J.stretches(sure_over), key=lambda s: -s['area_m2']), log=log_notes, flow=flow, lane_gaps=lane_gaps, lanes=len(lanes),
                runs_across=[J.runs[j]['k'] + 1 for j in range(len(J.runs)) if J.runs[j]['off_axis']])


def write_report(res, title, path):
    """the automatic report of one flight, as text"""
    L = [f'# {title}', '', 'Written by `water_release/job_report.py` (chapter 34) from the flight log and the sheet of conditions below. Nothing here was measured on the ground: the map is the spray model, through its surrogate, laid along the recorded track.', '']
    L += ['## Conditions used', '', '| input | from | to | status |', '|---|---|---|---|'] + [f'| {k} | {a:g} | {b:g} | {st} |' for k, (a, b, st) in res['sheet'].items()]
    assumed = [k for k, v in res['sheet'].items() if v[2] == 'assumed']
    L += ['', f'**{len(assumed)} of {len(res["sheet"])} inputs were not recorded** and take the whole range the surrogate supports: ' + ', '.join(assumed) + '. The map below is therefore "whatever the surrogate supports", not a statement about this flight.', '']
    L += ['## Discrepancies', '', '### Conditions', '']
    L += [f'- NOT SUPPORTED: {c["input"]} asked for {c["asked"][0]:g} to {c["asked"][1]:g}, the surrogate covers {c["supported"][0]:g} to {c["supported"][1]:g}; cut to that.' for c in res['cut']] or ['- No range had to be cut to the surrogate\'s limits.']
    if res['runs_across']: L += [f'- Runs {", ".join(map(str, res["runs_across"]))} are flown across the other lanes. For them the wind is across the track, which the surrogate does not cover; they are drawn with the same pattern as the rest.']
    lg = res['log']; L += ['', '### Log', '', f'- {lg["rows"]} rows, {lg["spray_rows"]} spraying; {lg["repeated_times"]} repeated times; {lg["gaps_over_2s_while_spraying"]} gaps of more than 2 s while spraying.',
                           f'- {lg["spray_rows_outside_speed_range"]} spraying rows at a speed outside {lg["speed_range"][0]:g} to {lg["speed_range"][1]:g} m/s, the surrogate\'s range.']
    if res['flow']:
        f = res['flow']; L += ['', '### Flow', '', f'A table learned from the first three spray windows; {len(f["windows"])} later windows checked, {len(f["listed"])} listed.', '']
        if f['listed']: L += ['| window | starts at (s) | what |', '|---|---|---|'] + [f'| {m["window"]} | {m["t_start"]:.0f} | {"; ".join(m["flags"])} |' for m in f['listed']]
    L += ['', '### Ground', '', f'Treated area {res["area_ha"]:.1f} ha (within half a lane spacing of a spray track). Pattern width (W80) across the draws: {res["widths_m"][0]:.0f} to {res["widths_m"][2]:.0f} m.', '',
          f'- Below {100 * LOW:.0f} % of the amount asked for: {100 * res["share_under"][1]:.1f} % of the area (90 % range {100 * res["share_under"][0]:.1f} to {100 * res["share_under"][2]:.1f} %).',
          f'- Above {100 * HIGH:.0f} %: {100 * res["share_over"][1]:.1f} % of the area (90 % range {100 * res["share_over"][0]:.1f} to {100 * res["share_over"][2]:.1f} %).',
          f'- Under-dosed whatever the unrecorded conditions (probability at least {SURE}): {res["sure_under_ha"]:.2f} ha in {len(res["under_stretches"])} stretches. Over-dosed likewise: {res["sure_over_ha"]:.2f} ha in {len(res["over_stretches"])} stretches.', '']
    L += [f'- Between the lanes of runs {g["between_runs"][0]} and {g["between_runs"][1]}: {g["spacing_m"]:.0f} m, where the usual spacing is {g["usual_m"]:.0f} m. A strip was not flown, or is not part of the field; it is outside the treated area above and so is not counted as under-dosed.' for g in res['lane_gaps']] + ['']
    for name, st in (('under-dosed', res['under_stretches']), ('over-dosed', res['over_stretches'])):
        if st: L += [f'Largest stretches {name}:', '', '| run | from (m along it) | to (m) | area (m2) |', '|---|---|---|---|'] + [f'| {s["run"]} | {s["from_m"]:.0f} | {s["to_m"]:.0f} | {s["area_m2"]:.0f} |' for s in st[:12]] + ['']
    L += ['## What this report cannot say', '', '- Whether the spray model is right: on eight field passes its widths were within 30 % on five to seven (chapter 28c-R), and its sideways shift was too small.',
          '- Anything about a crossing wind of more than 15 degrees from the flight line, hydraulic nozzles, or temperatures outside 5 to 16 C.',
          '- Where the spray landed at the start and end of a lane: it is placed where the aircraft was.', '- The airborne share: all liquid released is placed on the ground.', '']
    open(path, 'w').write('\n'.join(L))
