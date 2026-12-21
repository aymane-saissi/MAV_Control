"""
test_flow_check
    - chapter 37: the flow check made per spray run. Plan:
      water_release/chap37_plan.json. Writes the scientific half of
      chap37_results.json and chap37_flow_check.png. (The pilot's half,
      mark K6, is written by pilot/check_site.py.)

    usage: python tools/test_flow_check.py
"""
import os, sys, json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT.parent / 'pilot'))
from water_release import flow_check as FC, job_report as JR, job_report_h as JH, boom_family as BF
from viewers.spray_replay_viewer import load_track

WR = ROOT / 'water_release'; PLAN = json.load(open(WR / 'chap37_plan.json')); R36 = json.load(open(WR / 'chap36R_results.json'))


def sample_track():
    import engine
    return engine.read_log((ROOT.parent / 'pilot' / 'sample_job.csv').read_text())


def footprint(T, run, seed=0):
    """36-R's measure with the pilot's settings: 40 draws, the run named"""
    fam = BF.load(WR / 'chap35_surrogate.json'); on = T['on'] == 1; sh = JH.sheet(fam, wing_span_m=(15.9, 'recorded'), speed_over_the_ground_m_s=(float(np.quantile(T['v'][on], 0.05)), float(np.quantile(T['v'][on], 0.95)), 'recorded'))
    res = JH.run_job(T, fam, sh, shift_half=15.0, seed=seed); J = res['job']; j = next(i for i, r in enumerate(J.runs) if r['k'] + 1 == run); r = J.runs[j]; args = (J, res['angles'], res['sides'], res['pattern_of'], res['landed'], res['shift'])
    Ma = JH.maps(*args, only=[j]); q = r['q_cell']; r['q_cell'] = r['qr_cell']; Mr = JH.maps(*args, only=[j]); r['q_cell'] = q; band = np.abs(r['cross']) <= 25.0; cell = np.unique(r['iw'][band] * J.nu + r['iu'][band]); iw, iu = cell // J.nu, cell % J.nu
    ok = J.treated[iw, iu]; iw, iu = iw[ok], iu[ok]; tg = J.target[iw, iu]; M = res['maps'][:, iw, iu]; extra = (np.sum(M / tg < JR.LOW, 1) - np.sum((M - Ma[:, iw, iu] + Mr[:, iw, iu]) / tg < JR.LOW, 1)) * J.cell ** 2
    return [float(x) for x in np.quantile(extra, [0.05, 0.5, 0.95])]


def sweep(T, kinds, as_planned=True):
    """each kind of fault put into each later run in turn: how often the run is listed, and as what"""
    base = FC.check(T, as_planned); later = [e['run'] for e in base['runs'] if not e['learned']]; out = {}
    for kind in kinds:
        n = found = right = 0; wrong_kind = []
        for k in later:
            Tk = FC.inject(T, k, kind)
            if Tk is None: continue
            e = next(x for x in FC.check(Tk, as_planned)['runs'] if x['run'] == k); n += 1; found += bool(e['what']); want = dict(no_flow='no flow', readings_missing='readings missing').get(kind); right += bool(e['what']) and (want is None or e['kind'] == want)
            if want and e['kind'] != want: wrong_kind.append((k, e['kind']))
        out[kind] = dict(tried=n, found=found, as_the_right_kind=right, wrong_kind=wrong_kind[:5])
    return out


if __name__ == '__main__':
    out = dict(plan=PLAN); T = load_track('at502b'); c = FC.check(T, as_planned=True); listed = c['listed']                 # the marks are judged on the check as the plan had it
    for e in listed: print('run %2d  %-17s %s%s' % (e['run'], e['kind'], '; '.join(e['what']), '  [flown again by %s]' % e['flown_again_by'] if e.get('flown_again') else ''), flush=True)
    inside = all(T['t'][T['runs'][e['run'] - 1][0]] == e['t_start'] and T['t'][T['runs'][e['run'] - 1][1]] == e['t_end'] for e in listed)       # the run named is the run in the track at that time
    worst = {e['run']: int(np.argmin(np.nan_to_num(T['applied'][T['runs'][e['run'] - 1][0]:T['runs'][e['run'] - 1][1] + 1] / T['required'][T['runs'][e['run'] - 1][0]:T['runs'][e['run'] - 1][1] + 1], nan=9.0))) for e in listed}
    fp = footprint(T, 42); print('run 42 footprint', np.round(fp), '(36-R:', np.round(R36['run_42']['extra_m2']), ')', flush=True)
    out['at502b'] = dict(runs=len(T['runs']), checked=c['checked'], learned_from=c['learned_from'], listed=[{k: v for k, v in e.items() if k != 'learned'} for e in listed], run_42_footprint_m2=fp, run_42_in_36R_m2=R36['run_42']['extra_m2'],
                         before_by_window=json.load(open(WR / 'chap34R_results.json'))['at502b']['flow_listed'])
    S = sample_track(); cs = FC.check(S, as_planned=True); out['sample'] = dict(runs=len(S['runs']), listed=[dict(run=e['run'], kind=e['kind'], what=e['what']) for e in cs['listed']])
    sw_a = sweep(T, FC.FAULTS); sw_s = sweep(S, ('no_flow', 'readings_missing')); out['faults_put_in'] = dict(at502b=sw_a, sample=sw_s)
    for name, sw in (('AT-502B', sw_a), ('sample', sw_s)): print(name, {k: '%d/%d (kind right %d)' % (v['found'], v['tried'], v['as_the_right_kind']) for k, v in sw.items()}, flush=True)
    ordinary = [e for e in c['runs'] if not e['learned'] and e['kind'] not in ('no flow', 'readings missing')]; clean = sum(bool(e['what']) for e in ordinary) / len(ordinary)
    loss = {e['run']: e for e in listed if e['kind'] == 'no flow'}; rate = lambda sw, k: sw[k]['found'] / max(sw[k]['tried'], 1)
    out['checks'] = dict(K1_named_run_is_the_run_in_the_track=bool(inside), K1_run_42_listed=bool(any(e['run'] == 42 for e in listed)), K1_footprint_median_m2=fp[1], K2_no_flow=dict(at502b=rate(sw_a, 'no_flow'), sample=rate(sw_s, 'no_flow'), kind_right=sw_a['no_flow']['as_the_right_kind'] == sw_a['no_flow']['tried'] and sw_s['no_flow']['as_the_right_kind'] == sw_s['no_flow']['tried']),
                         K3_missing=dict(at502b=rate(sw_a, 'readings_missing'), sample=rate(sw_s, 'readings_missing'), kind_right=sw_a['readings_missing']['as_the_right_kind'] == sw_a['readings_missing']['tried'] and sw_s['readings_missing']['as_the_right_kind'] == sw_s['readings_missing']['tried']),
                         K4_found={k: rate(sw_a, k) for k in FC.FAULTS[:4]}, K4_ordinary_runs_listed=clean, K4_ordinary_runs=len(ordinary), K5_no_flow_runs=sorted(loss), K5_flown_again={k: bool(v.get('flown_again')) for k, v in loss.items()})
    k = out['checks']; lo, hi = R36['run_42']['extra_m2'][0], R36['run_42']['extra_m2'][2]
    out['pass'] = dict(K1_the_right_run=bool(k['K1_named_run_is_the_run_in_the_track'] and k['K1_run_42_listed'] and lo <= fp[1] <= hi), K2_total_loss=bool(k['K2_no_flow']['at502b'] == 1 and k['K2_no_flow']['sample'] == 1 and k['K2_no_flow']['kind_right']),
                       K3_missing_readings=bool(k['K3_missing']['at502b'] == 1 and k['K3_missing']['sample'] == 1 and k['K3_missing']['kind_right']), K4_nothing_lost=bool(min(k['K4_found'].values()) >= 0.9 and clean <= 0.10),
                       K5_the_recorded_loss=bool(k['K5_no_flow_runs'] == [43, 44, 45] and all(k['K5_flown_again'].values())))
    # the repair made after seeing K4 (empty bins after switch-off; averages over time): no mark attached
    c2 = FC.check(T); sw2 = sweep(T, FC.FAULTS, as_planned=False); ord2 = [e for e in c2['runs'] if not e['learned'] and e['kind'] not in ('no flow', 'readings missing')]
    out['repaired_after_the_result'] = dict(listed=[dict(run=e['run'], kind=e['kind'], what=e['what'], flown_again=e.get('flown_again')) for e in c2['listed']], ordinary_runs_listed=sum(bool(e['what']) for e in ord2) / len(ord2), found={kk: rate(sw2, kk) for kk in FC.FAULTS},
                                            sample_listed=[dict(run=e['run'], kind=e['kind'], what=e['what']) for e in FC.check(S)['listed']])
    print('repaired:', [(e['run'], e['kind'], e['what']) for e in c2['listed']], 'ordinary listed %.3f' % out['repaired_after_the_result']['ordinary_runs_listed'], out['repaired_after_the_result']['found'], flush=True)
    f = WR / 'chap37_results.json'; old = json.load(open(f)) if f.exists() else {}
    if 'site' in old: out['site'] = old['site']; out['pass'].update({kk: v for kk, v in old.get('pass', {}).items() if kk.startswith('K6')})
    json.dump(out, open(f, 'w'), indent=1); print(json.dumps(k, indent=1)); print('pass', out['pass'])

    fig, ax = plt.subplots(1, 3, figsize=(22, 5.6)); a = ax[0]; t = T['t']
    for kk, (i, j) in enumerate(T['runs']):
        e = c2['runs'][kk]; col = dict(**{'no flow': 'tab:red', 'readings missing': 'tab:purple', 'flow fault': 'tab:orange'}).get(e['kind'], '0.75') if e['what'] else ('tab:green' if e['learned'] else '0.75'); a.plot(t[i:j + 1], T['applied'][i:j + 1], '-', color=col, lw=1.2)
        if e['what']: a.text(t[i], 430 if kk % 2 else 455, str(e['run']), fontsize=8, color=col)
    a.set_xlabel('time in the record (s)'); a.set_ylabel('reported flow (L/min)'); a.set_ylim(-10, 480); a.set_title(f"AT-502B, {len(T['runs'])} spray runs: green learned from, orange flow fault, red no flow (numbers: run)", fontsize=10); a.grid(alpha=.3)
    a = ax[1]; i, j = T['runs'][41]; m = (t >= t[i] - 14) & (t <= t[j] + 4); a.plot(t[m], T['required'][m], '-', color='0.5', label='asked for'); a.plot(t[m], T['applied'][m], 'o-', color='tab:orange', ms=3, label='reported')
    for kk in (40, 41): a.axvspan(t[T['runs'][kk][0]], t[T['runs'][kk][1]], color='tab:green' if kk == 40 else 'tab:orange', alpha=.1); a.text(t[T['runs'][kk][0]] + 0.3, 20, f'run {kk + 1}', fontsize=9)
    a.set_xlabel('time (s)'); a.set_ylabel('L/min'); a.set_title('the fault of 36-R: on run 42. The old check put runs 41 and 42 in one window and called it "30"', fontsize=10); a.legend(fontsize=8); a.grid(alpha=.3)
    a = ax[2]; kinds = list(FC.FAULTS); x = np.arange(len(kinds)); a.bar(x, [100 * rate(sw2, kk) for kk in kinds], color=['tab:blue'] * 4 + ['tab:red', 'tab:purple']); a.axhline(90, color='k', ls='--', lw=.8)
    a.set_xticks(x); a.set_xticklabels(['10 % low', 'opens 1 s late', 'shuts 1 s late', '3 s at half flow', 'no flow', 'readings missing'], fontsize=9); a.set_ylabel('found, % of later runs it was put into'); a.set_ylim(0, 105); a.set_title(f"faults put into each of {sw_a['no_flow']['tried']} later runs of the AT-502B job in turn", fontsize=10); a.grid(alpha=.3, axis='y')
    fig.suptitle('Chapter 37: the flow check per spray run', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap37_flow_check.png', dpi=95)
