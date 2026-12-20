"""
test_lateral_shift
    - chapter 36, part A: the sideways error on the eight field passes.
      Plan: water_release/chap36_plan.json. Each spray-model run is saved
      in water_release/chap36_runs/ (or $CHAP36_CACHE); writes
      chap36_runs.json and the part-A half of chap36_results.json and
      chap36_shift.png.

    usage: python tools/test_lateral_shift.py
"""
import os, sys, json, csv, time
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import job_report as JR, job_report_r as JRR, infer_inputs_r as IR
from water_release.parallel import run_cases

WR = ROOT / 'water_release'; Z = WR / 'agri' / 'zhang2015'; PLAN = json.load(open(WR / 'chap36_plan.json')); CACHE = Path(os.environ.get('CHAP36_CACHE', WR / 'chap36_runs'))
ANGLES = (0.0, 7.5, 15.0, 30.0, 45.0, 60.0, 90.0); SPEEDS = (1.0, 2.0, 3.0, 5.0); MEDIANS = (200.0, 150.0, 250.0); SPREAD, HEADS, OUTER = 3.2, 10.0, 0.78
ROWS = list(csv.DictReader(open(Z / 'Zhang2015_passes.csv'))); IDS = [r['pass_id'] for r in ROWS]; AIRCRAFT = {'M-18B': IDS[:4], 'Thrush 510G': IDS[4:]}
POS = JRR.card_positions(Z / 'Zhang2015_stations.csv'); READ = JRR.card_readings(Z / 'Zhang2015_stations.csv')


def inputs(row, angle, k, median):
    return [float(row['wingspan_m']), JRR.MASS[row['aircraft']], float(row['speed_km_h']) / 3.6, float(row['flight_height_m']) - 0.6, k * float(row['weather_wind_m_s']), angle, median, float(row['weather_rh_pct']), float(row['weather_temp_C']), SPREAD, HEADS, OUTER]


def one(key, x):
    f = CACHE / f'{key}.json'
    if f.exists(): return json.load(open(f))
    import make_surrogate_runs_wide as MR
    t = time.time(); out = MR.physics(x, seed=1); out.update(x=x, seconds=time.time() - t); CACHE.mkdir(exist_ok=True); json.dump(out, open(f, 'w'))
    return out


def design():
    jobs = []
    for row in ROWS:
        for m in MEDIANS:
            for a in ANGLES: jobs.append(dict(key=f"{row['pass_id']}_a{a:g}_k1_d{m:g}", x=inputs(row, a, 1.0, m)))
        for k in SPEEDS[1:]: jobs.append(dict(key=f"{row['pass_id']}_a15_k{k:g}_d200", x=inputs(row, 15.0, k, 200.0)))
    return jobs


def edges(st):
    mid = 0.5 * (st[1:] + st[:-1])
    return np.concatenate(([st[0] - (mid[0] - st[0])], mid, [st[-1] + (st[-1] - mid[-1])]))


def centre(share, st):
    return float(np.interp(0.5, np.concatenate(([0.0], np.cumsum(share) / share.sum())), edges(st)))


def model_shares(q_cov, st, side=1.0, offset=0.0):
    """the model's share of the line's coverage on each card: the pattern mirrored if side < 0 and moved by offset"""
    P = IR.with_tails(np.array(q_cov)); e = edges(st); c = JR.cumulative(P, e - offset, side); s = np.diff(c)
    return s / max(s.sum(), 1e-12)


class Pass:
    """one pass: its measured card shares and centre, and the model's shares as a function of angle or of wind-speed multiplier (interpolated between runs)"""
    def __init__(self, pid, runs, median=200.0):
        self.pid, self.st = pid, POS[pid]; self.share = READ[pid] / READ[pid].sum(); self.centre = centre(self.share, self.st)
        self.by_angle = [runs[f'{pid}_a{a:g}_k1_d{median:g}']['q_cov'] for a in ANGLES]; self.by_speed = [runs[f'{pid}_a15_k1_d{median:g}']['q_cov']] + [runs[f'{pid}_a15_k{k:g}_d200']['q_cov'] for k in SPEEDS[1:]] if median == 200.0 else None

    def _between(self, grid, table, v, side, offset):
        v = float(np.clip(v, grid[0], grid[-1])); j = int(np.clip(np.searchsorted(grid, v) - 1, 0, len(grid) - 2)); w = (v - grid[j]) / (grid[j + 1] - grid[j])
        return (1 - w) * model_shares(table[j], self.st, side, offset) + w * model_shares(table[j + 1], self.st, side, offset)

    def shares(self, kind, value, side=1.0):
        if kind == 'N': return self._between(ANGLES, self.by_angle, 7.5, 1.0, 0.0)
        if kind == 'W': return self._between(ANGLES, self.by_angle, value, side, 0.0)
        if kind == 'O': return self._between(ANGLES, self.by_angle, 7.5, 1.0, value)
        if kind == 'S': return self._between(SPEEDS, self.by_speed, value, side, 0.0)

    def predicted_centre(self, kind, value, side=1.0):
        return centre(self.shares(kind, value, side), self.st)


GRID = dict(W=[(a, s) for a in np.arange(0.0, 90.01, 1.0) for s in (1.0, -1.0)], O=[(o, 1.0) for o in np.arange(-30.0, 30.01, 0.25)], S=[(k, s) for k in np.arange(1.0, 5.001, 0.05) for s in (1.0, -1.0)], N=[(0.0, 1.0)])


def fit(passes, kind):
    """the value (and side) that best gives the centres of these passes"""
    err = [sum((p.predicted_centre(kind, v, s) - p.centre) ** 2 for p in passes) for v, s in GRID[kind]]
    return GRID[kind][int(np.argmin(err))]


def analyse(runs, median=200.0):
    P = {pid: Pass(pid, runs, median) for pid in IDS}; kinds = ('N', 'W', 'O', 'S') if median == 200.0 else ('N', 'W', 'O'); out = dict(passes={}, fitted_on_all_four={})
    for ac, ids in AIRCRAFT.items():
        out['fitted_on_all_four'][ac] = {k: list(map(float, fit([P[i] for i in ids], k))) for k in kinds if k != 'N'}
        for pid in ids:
            others = [P[i] for i in ids if i != pid]; row = dict(measured_centre=P[pid].centre)
            for k in kinds:
                v, s = fit(others, k); sh = P[pid].shares(k, v, s); row[k] = dict(value=float(v), side=float(s), centre=centre(sh, P[pid].st), error=abs(centre(sh, P[pid].st) - P[pid].centre), shape_r=float(np.corrcoef(sh, P[pid].share)[0, 1]))
            out['passes'][pid] = row
    out['median_error'] = {k: float(np.median([out['passes'][p][k]['error'] for p in IDS])) for k in kinds}; out['median_shape_r'] = {k: float(np.median([out['passes'][p][k]['shape_r'] for p in IDS])) for k in kinds}
    out['largest_error'] = {k: float(np.max([out['passes'][p][k]['error'] for p in IDS])) for k in kinds}
    return out, P


if __name__ == '__main__':
    jobs = design(); print(len(jobs), 'runs', flush=True); res = run_cases(one, jobs, progress=lambda k, n: print(f'  {k}/{n}', flush=True) if k % 20 == 0 else None); runs = {j['key']: r for j, r in zip(jobs, res)}
    json.dump(runs, open(WR / 'chap36_runs.json', 'w')); A, P = analyse(runs); A['other_medians'] = {f'{m:g}': {k: v for k, v in analyse(runs, m)[0].items() if k != 'passes'} for m in MEDIANS[1:]}
    for pid in IDS: print(pid, 'measured %+.1f' % A['passes'][pid]['measured_centre'], {k: ('%+.1f' % v['centre'], round(v['value'], 2), int(v['side']), round(v['shape_r'], 2)) for k, v in A['passes'][pid].items() if isinstance(v, dict)})
    print('median error', A['median_error'], 'largest', A['largest_error'], 'shape r', A['median_shape_r']); print('fitted on all four', A['fitted_on_all_four']); print('other medians', {m: (v['median_error'], v['fitted_on_all_four']) for m, v in A['other_medians'].items()})
    best = min(('W', 'O', 'S'), key=lambda k: A['median_error'][k]); w_wins = sum(A['passes'][p]['W']['shape_r'] > A['passes'][p]['O']['shape_r'] for p in IDS); angles = {ac: v['W'][0] for ac, v in A['fitted_on_all_four'].items()}
    res_best = [A['passes'][p][best]['centre'] - A['passes'][p]['measured_centre'] for p in IDS]
    A['checks'] = dict(best=best, best_median_error_m=A['median_error'][best], nothing_median_error_m=A['median_error']['N'], passes_where_W_has_the_better_shape=int(w_wins), angle_needed_deg=angles, allowance_left_m=float(np.quantile(np.abs(res_best), 0.9)))
    A['pass'] = dict(L1_one_cause_predicts_a_pass_from_the_others=bool(A['median_error'][best] <= 4.0 and A['median_error'][best] <= 0.5 * A['median_error']['N']), L2_wind_and_track_offset_can_be_told_apart=bool(w_wins >= 6 or w_wins <= 2), L3_the_wind_explanation_is_within_the_record=bool(max(angles.values()) <= 45.0))
    f = WR / 'chap36_results.json'; R = json.load(open(f)) if f.exists() else dict(plan=PLAN); R['part_A'] = A; R.setdefault('pass', {}).update(A['pass']); json.dump(R, open(f, 'w'), indent=1); print(A['checks']); print('pass', A['pass'])

    fig, ax = plt.subplots(2, 4, figsize=(22, 9)); col = dict(N='0.5', W='tab:blue', O='tab:orange', S='tab:green'); lab = dict(N='as stated', W='crossing angle fitted on the other three', O='track offset fitted on the other three', S='wind speed multiplied')
    for a, pid in zip(ax.ravel(), IDS):
        p = P[pid]; a.bar(p.st, 100 * p.share, 2.4, color='0.85', label='cards'); r = A['passes'][pid]
        for k in ('N', 'W', 'O'): a.plot(p.st, 100 * p.shares(k, r[k]['value'], r[k]['side']), '-', color=col[k], lw=1.6, label=f"{lab[k]} ({r[k]['centre']:+.0f} m)")
        a.axvline(p.centre, color='k', lw=1, ls='--'); a.set_title(f"{pid}: wind {ROWS[IDS.index(pid)]['weather_wind_m_s']} m/s from {ROWS[IDS.index(pid)]['weather_wind_from']}; cards' centre {p.centre:+.0f} m (dashed)", fontsize=9); a.set_xlabel('card position (m)'); a.set_ylabel('share of the line\'s coverage (%)'); a.legend(fontsize=7); a.grid(alpha=.3)
    fig.suptitle(f"Chapter 36: each pass predicted from the aircraft's other three. Median error of the centre: as stated {A['median_error']['N']:.1f} m, crossing angle {A['median_error']['W']:.1f} m, track offset {A['median_error']['O']:.1f} m, wind speed {A['median_error']['S']:.1f} m", fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap36_shift.png', dpi=95)
