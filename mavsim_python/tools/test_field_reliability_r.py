"""
test_field_reliability_r
    - chapter 36-R: the field map of chapter 36 with pooled draws until the
      numbers stop moving, the run-42 fault measured on the same ground,
      unsupported speeds set aside and a field boundary. Plan:
      water_release/chap36R_plan.json. Each batch of 40 draws is saved in
      water_release/chap36R_batches/ (or $CHAP36R_CACHE); writes
      chap36R_results.json and chap36R_field.png.

    usage: python tools/test_field_reliability_r.py     # about 35 minutes on 4 cores
"""
import os, sys, json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import job_report as JR, job_report_h as JH, boom_family as BF
from water_release.parallel import run_cases
from viewers.spray_replay_viewer import load_track
import test_field_reliability as FR
import test_job_report as T34

WR = ROOT / 'water_release'; PLAN = json.load(open(WR / 'chap36R_plan.json')); CACHE = Path(os.environ.get('CHAP36R_CACHE', WR / 'chap36R_batches')); SHIFT = 15.0; RUN = 42
# name -> (level of record, made-up wind or None, sideways allowance, batches of 40 draws)
CONFIGS = {'nothing': (0, None, SHIFT, 32), 'nothing_no_allowance': (0, None, 0.0, 16)}
for k, (name, w, ang) in enumerate(FR.TRUTHS):
    for level in (1, 2, 3): CONFIGS[f'truth{k}_level{level}'] = (level, k, SHIFT, 32 if (k, level) == (1, 2) else 16)
    CONFIGS[f'truth{k}_level3_no_allowance'] = (3, k, 0.0, 16)
_S = {}


def setup():
    if not _S:
        fam = BF.load(WR / 'chap35_surrogate.json'); T = load_track('at502b'); J0 = JR.Job(T, reach=10.0); _S.update(fam=fam, T=T, axis=float(np.degrees(np.arctan2(J0.e[1], J0.e[0]))))
    return _S['fam'], _S['T'], _S['axis']


def fault(res, run=RUN):
    """for each draw: under-dosed area (m2) within 25 m of the run, over its whole length, with the flow the recorder reports and with the flow asked for on that run"""
    J = res['job']; j = next(i for i, r in enumerate(J.runs) if r['k'] + 1 == run); r = J.runs[j]; args = (J, res['angles'], res['sides'], res['pattern_of'], res['landed'], res['shift'])
    Ma = JH.maps(*args, only=[j]); q = r['q_cell']; r['q_cell'] = r['qr_cell']; Mr = JH.maps(*args, only=[j]); r['q_cell'] = q; band = np.abs(r['cross']) <= 25.0; iw, iu = r['iw'][band], r['iu'][band]; cell = np.unique(iw * J.nu + iu); iw, iu = cell // J.nu, cell % J.nu
    ok = J.treated[iw, iu]; iw, iu = iw[ok], iu[ok]; tg = J.target[iw, iu]; M = res['maps'][:, iw, iu]; Mc = M - Ma[:, iw, iu] + Mr[:, iw, iu]
    return (np.sum(M / tg < JR.LOW, 1) * J.cell ** 2).astype(float), (np.sum(Mc / tg < JR.LOW, 1) * J.cell ** 2).astype(float)


def batch(name, b):
    f = CACHE / f'{name}_{b:02d}.npz'
    if f.exists(): return os.fspath(f)
    fam, T, axis = setup(); level, k, shift, _ = CONFIGS[name]; truth = None if k is None else FR.TRUTHS[k]
    res = JH.run_job(T, fam, FR.sheet(fam, T, axis, truth, level), shift_half=shift, seed=100000 * (list(CONFIGS).index(name) + 1) + 10 * b); R = res['summary']['ratio']; ok = res['assessed']
    out = dict(under=np.sum(R < JR.LOW, 0).astype(np.uint16), over=np.sum(R > JR.HIGH, 0).astype(np.uint16), n=np.array(len(R)), share_under=np.array([np.mean(R[d][ok] < JR.LOW) for d in range(len(R))]), share_over=np.array([np.mean(R[d][ok] > JR.HIGH) for d in range(len(R))]), assessed=ok)
    if name == 'nothing': out['fault_recorded'], out['fault_as_asked'] = fault(res)
    CACHE.mkdir(exist_ok=True); np.savez_compressed(f, **out)
    return os.fspath(f)


def pooled(files):
    """settled share and mean agreement from pooled batches"""
    Z = [np.load(f) for f in files]; ok = Z[0]['assessed']; n = sum(int(z['n']) for z in Z); u = sum(z['under'].astype(np.int64) for z in Z); o = sum(z['over'].astype(np.int64) for z in Z); m = n - u - o; top = np.maximum(np.maximum(u, o), m)[ok] / n
    cls = np.where(top >= 0.90, np.argmax(np.stack([u, m, o]), 0)[ok], 3)
    return dict(draws=n, settled=float(np.mean(top >= 0.90)), mean_agreement=float(np.mean(top)), settled_as=dict(under=float(np.mean(cls == 0)), as_asked=float(np.mean(cls == 1)), over=float(np.mean(cls == 2))))


def pooled_map(files):
    """each cell's class from pooled batches (0 under, 1 as asked, 2 over, 3 not settled), the treated cells and the settled share"""
    Z = [np.load(f) for f in files]; ok = Z[0]['assessed']; n = sum(int(z['n']) for z in Z); u = sum(z['under'].astype(np.int64) for z in Z); o = sum(z['over'].astype(np.int64) for z in Z); m = n - u - o; top = np.maximum(np.maximum(u, o), m) / n
    return np.where(top >= 0.90, np.argmax(np.stack([u, m, o]), 0), 3), ok, float(np.mean(top[ok] >= 0.90))


def single(files):
    return [pooled([f])['settled'] for f in files]


def boundary_checks(fam):
    """S4 and S5, and the AT-502B with its strip counted as field"""
    out = {}
    T = load_track('at802'); on = T['on'] == 1; sh = JH.sheet(fam, wing_span_m=(18.1, 'recorded'), speed_over_the_ground_m_s=(float(np.quantile(T['v'][on], 0.05)), float(np.quantile(T['v'][on], 0.95)), 'recorded'))
    res = JH.run_job(T, fam, sh, shift_half=SHIFT, cell=8.0, set_aside_speeds=True); bad = JH.outside_speed(res['job'], fam); c2 = res['job'].cell ** 2
    out['at802'] = dict(not_assessed_ha=float(res['not_assessed'].sum() * c2 / 1e4), assessed_ha=float(res['assessed'].sum() * c2 / 1e4), assessed_cells_outside_speed_range=int((res['assessed'] & bad).sum()), share_under=res['share_under'], share_over=res['share_over'], rows_outside=res['log']['spray_rows_outside_speed_range'])
    T = T34.straight_job(60.0, 20.0, lanes=8); T['runs'] = [r for k, r in enumerate(T['runs']) if k != 3]; poly = np.array([(0.0, -10.0), (1500.0, -10.0), (1500.0, 150.0), (0.0, 150.0)])
    res = JH.run_job(T, fam, JH.sheet(fam, wing_span_m=(15.9, 'recorded'), speed_over_the_ground_m_s=(60.0, 'recorded')), field=poly); J = res['job']; U, W = np.meshgrid(J.u0 + (np.arange(J.nu) + 0.5) * J.cell, J.w0 + (np.arange(J.nw) + 0.5) * J.cell)
    x, y = U * J.e[0] + W * J.n[0], U * J.e[1] + W * J.n[1]; lane = J.treated & (np.abs(y - 60.0) <= 3.0)
    out['made_up'] = dict(polygon_ha=24.0, field_ha=res['area_ha'], missing_lane_cells_under_dosed_at_the_median=float(np.mean(res['summary']['median'][lane] < JR.LOW)), added_ha=float(res['field_added'].sum() * J.cell ** 2 / 1e4))
    fam_, T, axis = setup(); sh = FR.sheet(fam, T, axis); a = JH.run_job(T, fam, sh, shift_half=SHIFT, seed=7); b = JH.run_job(T, fam, sh, shift_half=SHIFT, seed=7, field='rule')
    out['at502b_rule'] = dict(field_ha_tracks_only=a['area_ha'], field_ha_with_the_rule=b['area_ha'], added_ha=float(b['field_added'].sum() * b['job'].cell ** 2 / 1e4), share_under_tracks_only=a['share_under'], share_under_with_the_rule=b['share_under'], mask=b)
    return out


if __name__ == '__main__':
    jobs = [dict(name=n, b=b) for n, c in CONFIGS.items() for b in range(c[3])]; print(len(jobs), 'batches of 40 draws', flush=True)
    files = run_cases(batch, jobs, progress=lambda k, n: print(f'  {k}/{n}', flush=True) if k % 16 == 0 else None); F = {n: [f for j, f in zip(jobs, files) if j['name'] == n] for n in CONFIGS}
    out = dict(plan=PLAN); conv = {}
    for n in ('nothing', 'truth1_level2'): conv[n] = {str(40 * k): pooled(F[n][:k]) for k in (1, 2, 4, 8, 16, 32)}; print(n, {k: round(100 * v['settled'], 2) for k, v in conv[n].items()}, flush=True)
    out['convergence'] = conv; table = {}
    for n in CONFIGS:
        p = pooled(F[n][:16]); s = single(F[n][:16]); Z = [np.load(f) for f in F[n][:16]]; su = np.concatenate([z['share_under'] for z in Z]); so = np.concatenate([z['share_over'] for z in Z])
        table[n] = dict(p, single_batches=dict(lowest=float(min(s)), median=float(np.median(s)), highest=float(max(s))), share_under=[float(x) for x in np.quantile(su, [0.05, 0.5, 0.95])], share_over=[float(x) for x in np.quantile(so, [0.05, 0.5, 0.95])])
        print('%-28s settled %5.1f %% (single batches %4.1f to %4.1f)  agreement %.3f  under %s' % (n, 100 * p['settled'], 100 * min(s), 100 * max(s), p['mean_agreement'], np.round(table[n]['share_under'], 3)), flush=True)
    out['at_640_draws'] = table; mean = lambda key: float(np.mean([table[f'truth{k}_{key}']['settled'] for k in range(3)])); ladder = dict(nothing=table['nothing']['settled'], wind=mean('level1'), wind_and_nozzles=mean('level2'), everything=mean('level3'), everything_no_allowance=mean('level3_no_allowance')); out['ladder_mean_of_three_winds'] = ladder
    Z = [np.load(f) for f in F['nothing']]; fr = np.concatenate([z['fault_recorded'] for z in Z]); fa = np.concatenate([z['fault_as_asked'] for z in Z]); ex = fr - fa
    out['run_42'] = dict(draws=len(ex), share_of_draws_with_more_under_dosed=float(np.mean(ex > 0)), extra_m2=[float(x) for x in np.quantile(ex, [0.05, 0.5, 0.95])], with_the_recorded_flow_m2=[float(x) for x in np.quantile(fr, [0.05, 0.5, 0.95])], with_the_flow_asked_for_m2=[float(x) for x in np.quantile(fa, [0.05, 0.5, 0.95])])
    print('run 42', out['run_42'], flush=True); fam, T, axis = setup(); bc = boundary_checks(fam); mask = bc['at502b_rule'].pop('mask'); out['boundary'] = bc; print({k: {a: (np.round(b, 3).tolist() if isinstance(b, list) else round(b, 3)) for a, b in v.items()} for k, v in bc.items()}, flush=True)
    d_f1 = 100 * abs(table['nothing']['share_under'][1] - table['nothing_no_allowance']['share_under'][1]); c0, c2 = conv['nothing'], conv['truth1_level2']
    out['checks'] = dict(S1_nothing_640_and_1280=[c0['640']['settled'], c0['1280']['settled']], S1_wind_and_nozzles_640_and_1280=[c2['640']['settled'], c2['1280']['settled']], S2_ratio=ladder['wind_and_nozzles'] / max(ladder['nothing'], 1e-9), S2_difference_points=100 * (ladder['wind_and_nozzles'] - ladder['nothing']),
                         S3_share=out['run_42']['share_of_draws_with_more_under_dosed'], S4_cells=bc['at802']['assessed_cells_outside_speed_range'], S5_area_ratio=bc['made_up']['field_ha'] / bc['made_up']['polygon_ha'], S5_missing_lane=bc['made_up']['missing_lane_cells_under_dosed_at_the_median'], S5_strip_added_ha=bc['at502b_rule']['added_ha'], F1_again_points=d_f1)
    c = out['checks']
    out['pass'] = dict(S1_converged=bool(100 * abs(c0['640']['settled'] - c0['1280']['settled']) < 1.0 and 100 * abs(c2['640']['settled'] - c2['1280']['settled']) < 1.0), S2_recording_wind_and_nozzles_doubles_what_is_settled=bool(c['S2_ratio'] >= 2.0),
                       S3_run_42_on_the_same_ground=bool(c['S3_share'] >= 0.95), S4_unsupported_speeds_set_aside=bool(c['S4_cells'] == 0 and bc['at802']['not_assessed_ha'] > 0), S5_boundary=bool(abs(c['S5_area_ratio'] - 1) <= 0.02 and c['S5_missing_lane'] >= 0.9 and c['S5_strip_added_ha'] > 1.0))
    out['chapter_36'] = dict(json.load(open(WR / 'chap36_results.json'))['pass']); json.dump(out, open(WR / 'chap36R_results.json', 'w'), indent=1); print(json.dumps(c, indent=1)); print('ladder', {k: round(100 * v, 1) for k, v in ladder.items()}); print('pass', out['pass'])

    R36 = json.load(open(WR / 'chap36_results.json'))['part_B']; old = [R36['settled_share']['mean'][L] for L in FR.LEVELS] + [R36['added_afterwards_everything_recorded_and_no_sideways_allowance']['mean']]; fig, ax = plt.subplots(1, 4, figsize=(24, 5.6)); a = ax[0]
    for n, lab, col in (('nothing', 'nothing recorded', 'tab:red'), ('truth1_level2', 'wind and nozzle setup recorded (3 m/s at 45 degrees)', 'tab:blue')):
        a.plot([int(k) for k in conv[n]], [100 * v['settled'] for v in conv[n].values()], 'o-', color=col, label=lab); s = single(F[n]); a.plot([40] * len(s), [100 * v for v in s], '.', color=col, alpha=.35)
    a.set_xscale('log'); a.set_xticks([40, 80, 160, 320, 640, 1280]); a.set_xticklabels(['40', '80', '160', '320', '640', '1280']); a.set_xlabel('draws pooled (small dots: single batches of 40)'); a.set_ylabel('settled share of the field, %'); a.set_title('the settled share as draws are pooled', fontsize=10); a.legend(fontsize=8); a.grid(alpha=.3)
    a = ax[1]; x = np.arange(5); new = [ladder[k] for k in ('nothing', 'wind', 'wind_and_nozzles', 'everything', 'everything_no_allowance')]; a.bar(x - 0.2, [100 * v for v in old], 0.4, color='0.7', label='chapter 36: one run of 40 draws'); a.bar(x + 0.2, [100 * v for v in new], 0.4, color='tab:blue', label='36-R: 640 draws pooled')
    a.set_xticks(x); a.set_xticklabels(['track and flow\nonly', '+ wind', '+ nozzle setup', '+ height, weight,\nweather', 'the same, no\nsideways allowance'], fontsize=8); a.set_ylabel('settled share of the field, % (mean of three made-up winds)'); a.set_title('what recording more would buy', fontsize=10); a.legend(fontsize=8); a.grid(alpha=.3, axis='y')
    a = ax[2]; a.hist(ex, bins=40, color='tab:purple'); a.axvline(0, color='k', lw=1); a.axvline(np.median(ex), color='k', ls='--', lw=1); a.set_xlabel('extra under-dosed area near run 42: recorded flow minus flow asked for, same draw (m2)'); a.set_ylabel('draws'); a.set_title(f"run 42 on the same ground, {len(ex)} draws: more in {100 * np.mean(ex > 0):.1f} %; median {np.median(ex):.0f} m2", fontsize=10); a.grid(alpha=.3)
    a = ax[3]; J = mask['job']; ext = [0, J.nu * J.cell, 0, J.nw * J.cell]; a.imshow(np.where(mask['field_added'], 2.0, np.where(J.treated, 1.0, np.nan)), origin='lower', extent=ext, cmap='viridis', vmin=0.5, vmax=2.2, aspect='equal', interpolation='nearest'); a.set_xlim(450, ext[1] - 450); a.set_ylim(350, ext[3] - 350)
    a.set_title(f"AT-502B: the field by the rule; {bc['at502b_rule']['added_ha']:.1f} ha between lanes added (bright)", fontsize=10); a.set_xlabel('along the lanes (m)'); a.set_ylabel('across the lanes (m)')
    fig.suptitle('Chapter 36-R: the field map with pooled draws, the same ground for run 42, and a field boundary', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap36R_field.png', dpi=95)
