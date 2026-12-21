"""Chapter 38: a benchmark of the per-run flow check (water_release/flow_check.py, as chapter 37 left it).

    python tools/test_flow_benchmark.py        (about 5 minutes)

Plan, fixed beforehand: water_release/chap38_plan.json. Writes chap38_results.json and chap38_benchmark.png.
"""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, os.fspath(ROOT))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from viewers.spray_replay_viewer import load_track
from water_release import flow_check as FC, flow_benchmark as FB

WR = ROOT / 'water_release'; PLAN = json.load(open(WR / 'chap38_plan.json'))
MEASURE = (('volume', 'volume'), ('start-up', 'start-up'), ('shut-off', 'shut-off'), ('2 s of steady', 'steady stretch'))


def bench(T, targets, check=FC.check):
    """every family and size put into each target run in turn. Returns the clean listing and one record per case."""
    base = check(T); was = {e['run'] for e in base['listed']}; cases = []
    for fam, sizes in FB.FAMILIES.items():
        for size in sizes:
            for k in targets:
                Tk = FB.plant(T, k, fam, size)
                if Tk is None: continue
                c = check(Tk); e = next(x for x in c['runs'] if x['run'] == k); others = sorted({x['run'] for x in c['listed']} - was - {k})
                cases.append(dict(family=fam, size=size, run=k, found=bool(e['what']), kind=e['kind'], others=others, by=[n for w, n in MEASURE if any(w in s for s in e['what'])]))
    return base, cases


def share(cases, fam, sizes, key=lambda c: c['found']):
    got = [key(c) for c in cases if c['family'] == fam and c['size'] in sizes]
    return (float(np.mean(got)) if got else None), len(got)


def curves(cases):
    return {fam: {str(s): share(cases, fam, [s])[0] for s in sizes} for fam, sizes in FB.FAMILIES.items()}


def clear_by_family(cases):
    return {fam: share(cases, fam, sizes)[0] for fam, sizes in FB.CLEAR.items()}


def smallest(curve, descending=False):
    """the smallest size found at least 90 % of the time, with every larger size also found 90 %"""
    sizes = sorted(curve, key=float, reverse=descending); ok = None
    for s in reversed(sizes):
        if curve[s] is not None and curve[s] >= 0.9: ok = float(s)
        else: break
    return ok


def learning(T, others, check=FC.check, run=2):
    """four clear faults put into one of the learning runs"""
    was = {e['run'] for e in check(T)['listed']}; out = {}
    for fam, size in (('low_throughout_pct', 10), ('opens_late_s', 1), ('dip_to_half_for_s', 2), ('no_flow', 1)):
        Tk = FB.plant(T, run, fam, size)
        if Tk is None: continue
        c = check(Tk); listed = {e['run'] for e in c['listed']}; new = [k for k in others if k in listed and k not in was and k != run]
        out[f'{fam}={size}'] = dict(listed=run in listed, learned_from=c['learned_from'], others_made_listed=len(new) / max(len([k for k in others if k != run]), 1))
    return out


def main(check=FC.check, write=True, seeds=range(16)):
    out = dict(plan=PLAN); rec = {}
    # ---- the recorded jobs
    T = load_track('at502b'); c0 = check(T); ordinary = [e['run'] for e in c0['runs'] if not e['learned'] and e['run'] not in (42, 43, 44, 45)]
    base, cases = bench(T, ordinary, check); rec['at502b_2024'] = dict(runs_used=len(ordinary), cases=len(cases), listed_without_a_fault=[e['run'] for e in base['listed']], curves=curves(cases), clear=clear_by_family(cases)); all_cases = [dict(c, job='at502b_2024', dt=0.4) for c in cases]
    B7 = {'at502b_2024': learning(T, ordinary, check, run=1)}                  # deviation from the plan: run 2 of this job lasts 5.8 s, too short to hold the faults; run 1 (26.5 s) is used
    T8 = load_track('at502b_2018'); c8 = check(T8); later8 = [e['run'] for e in c8['runs'] if not e['learned']]; base8, cases8 = bench(T8, later8, check)
    rec['at502b_2018'] = dict(runs_used=len(later8), cases=len(cases8), listed_without_a_fault=[e['run'] for e in base8['listed']], curves=curves(cases8), clear=clear_by_family(cases8))
    out['recorded'] = rec
    # ---- the made-up jobs
    made = {}; clean = {dt: [0, 0] for dt in FB.INTERVALS}; clean_zero = {dt: [0, 0] for dt in FB.INTERVALS}; by_dt = {dt: [] for dt in FB.INTERVALS}
    for seed in seeds:
        J = FB.made_up_job(seed); dt = J['dt']; cj = check(J); later = [e['run'] for e in cj['runs'] if not e['learned']]; listed = [e['run'] for e in cj['listed']]
        clean[dt][0] += len(listed); clean[dt][1] += len(later); targets = sorted(np.random.default_rng(seed).choice(later, 6, replace=False).tolist()); base_j, cs = bench(J, targets, check)
        by_dt[dt] += cs; all_cases += [dict(c, job=f'made_up_{seed}', dt=dt) for c in cs]; made[str(seed)] = dict(interval_s=dt, later_runs=len(later), listed_without_a_fault=[(e['run'], e['what']) for e in cj['listed']], targets=targets)
        B7[f'made_up_{seed}'] = learning(J, [k for k in later if k not in listed], check)
        Z = FB.made_up_job(seed, asked_when_off=False); cz = check(Z); clean_zero[dt][0] += len(cz['listed']); clean_zero[dt][1] += sum(not e['learned'] for e in cz['runs'])
    out['made_up'] = dict(jobs=made, listed_without_a_fault={str(dt): dict(listed=a, runs=b, share=a / b) for dt, (a, b) in clean.items()}, curves={str(dt): curves(cs) for dt, cs in by_dt.items()}, clear={str(dt): clear_by_family(cs) for dt, cs in by_dt.items()},
                         cases=sum(len(v) for v in by_dt.values()), asked_zero_between_runs_listed_without_a_fault={str(dt): dict(listed=a, runs=b, share=a / b) for dt, (a, b) in clean_zero.items()})
    # ---- the marks
    fa_all = sum(a for a, b in clean.values()) / sum(b for a, b in clean.values()); fa_dt = {str(dt): a / b for dt, (a, b) in clean.items()}
    B2 = rec['at502b_2024']['clear']; B3 = out['made_up']['clear']
    spill = float(np.mean([bool(c['others']) for c in all_cases])); is_clear = lambda c: c['size'] in FB.CLEAR.get(c['family'], []); is_neg = lambda c: c['size'] in FB.NEGLIGIBLE.get(c['family'], [])
    want = lambda c: FB.KIND.get(c['family'], 'flow fault'); named = [c for c in all_cases if is_clear(c) and c['family'] in FB.KIND]; rest = [c for c in all_cases if is_clear(c) and c['family'] not in FB.KIND]
    kind_right = {fam: float(np.mean([c['kind'] == want(c) for c in named if c['family'] == fam])) for fam in FB.KIND}; kind_wrong = float(np.mean([c['kind'] in ('no flow', 'readings missing') for c in rest]))
    neg_rec = float(np.mean([c['found'] for c in all_cases if is_neg(c) and c['job'] == 'at502b_2024'])); neg_made = float(np.mean([c['found'] for c in all_cases if is_neg(c) and c['job'].startswith('made')]))
    b7_listed = float(np.mean([v['listed'] for j in B7.values() for v in j.values()])); b7_others = float(max(v['others_made_listed'] for j in B7.values() for v in j.values()))
    b7_by = {f: dict(listed=float(np.mean([j[f]['listed'] for j in B7.values() if f in j])), others_made_listed_mean=float(np.mean([j[f]['others_made_listed'] for j in B7.values() if f in j])), others_made_listed_worst=float(max(j[f]['others_made_listed'] for j in B7.values() if f in j))) for f in B7[f'made_up_{list(seeds)[0]}']}
    out['checks'] = dict(B1_listed_overall=fa_all, B1_listed_by_interval=fa_dt, B2_clear_found_by_family=B2, B3_clear_found_by_family_and_interval=B3, B4_cases=len(all_cases), B4_another_run_listed=spill, B5_right_kind=kind_right, B5_other_faults_called_no_flow_or_missing=kind_wrong,
                         B6_negligible_listed=dict(recorded=neg_rec, made_up=neg_made), B7_by_fault=b7_by, B7_listed=b7_listed, B7_others_worst=b7_others)
    out['deviations'] = ['B7 on the 2024 job: the faults are put into run 1, not run 2. Run 2 lasts 5.8 s and the faults need 6 s. Found when the test was first run; it stopped before printing any result.']
    out['pass'] = dict(B1_false_alarms_on_unseen_jobs=bool(fa_all <= 0.05 and max(fa_dt.values()) <= 0.10), B2_clear_faults_recorded_job=bool(min(B2.values()) >= 0.9), B3_clear_faults_made_up_jobs=bool(min(v for d in B3.values() for v in d.values()) >= 0.9),
                       B4_the_right_run_only=bool(spill <= 0.01), B5_the_right_kind=bool(min(kind_right.values()) >= 0.95 and kind_wrong <= 0.01), B6_not_over_sensitive=bool(neg_rec <= 0.10 and neg_made <= 0.10),
                       B7_a_fault_in_a_learning_run=bool(min(v['listed'] for v in b7_by.values()) >= 0.9 and b7_others <= 0.10))
    # ---- without a mark
    desc = ('ramp_down_to_pct_at_the_end',); cur = rec['at502b_2024']['curves']
    did = {}
    for c in all_cases:
        if c['found'] and c['job'] == 'at502b_2024' and c['family'] not in FB.KIND:
            for n in c['by']: did.setdefault(c['family'], {}).setdefault(n, 0); did[c['family']][n] += 1
    recall_rec = float(np.mean(list(B2.values()))); recall_made = float(np.mean([v for d in B3.values() for v in d.values()])); fa_rec = float(np.mean([e['run'] in rec['at502b_2024']['listed_without_a_fault'] for e in c0['runs'] if e['run'] in ordinary]))
    prec = lambda p, r, f: p * r / max(p * r + (1 - p) * f, 1e-12)
    out['without_a_mark'] = dict(smallest_found_90pct_recorded={fam: smallest(cur[fam], fam in desc) for fam in cur}, smallest_found_90pct_made_up={str(dt): {fam: smallest(out['made_up']['curves'][str(dt)][fam], fam in desc) for fam in cur} for dt in FB.INTERVALS},
                                 which_measure_found_it_recorded=did, recall_clear=dict(recorded=recall_rec, made_up=recall_made), false_alarm=dict(recorded=fa_rec, made_up=fa_all),
                                 precision=dict(recorded={'1_in_20': prec(0.05, recall_rec, fa_rec), '1_in_5': prec(0.2, recall_rec, fa_rec)}, made_up={'1_in_20': prec(0.05, recall_made, fa_all), '1_in_5': prec(0.2, recall_made, fa_all)}))
    out['all_cases'] = all_cases if not write else None
    if not write: return out
    del out['all_cases']
    json.dump(out, open(WR / 'chap38_results.json', 'w'), indent=1); figure(out)
    for kk, v in out['pass'].items(): print(('met     ' if v else 'NOT MET ') + kk)
    return out


def figure(out):
    fams = [f for f in FB.FAMILIES if f != 'no_flow' and len(FB.FAMILIES[f]) > 1]; fig, ax = plt.subplots(3, 4, figsize=(19, 11)); ax = ax.ravel(); col = {'0.1': '#1f77b4', '0.2': '#2ca02c', '0.4': '#9467bd', '1.0': '#d62728'}
    for a, fam in zip(ax, fams):
        s = [str(v) for v in FB.FAMILIES[fam]]; x = range(len(s)); a.plot(x, [100 * (out['recorded']['at502b_2024']['curves'][fam][k] or 0) for k in s], 'k-o', lw=2.5, label='recorded 2024 job')
        for dt, c in col.items(): a.plot(x, [100 * (out['made_up']['curves'][dt][fam][k] if out['made_up']['curves'][dt][fam][k] is not None else np.nan) for k in s], '--s', color=c, ms=4, lw=1.2, label=f'made-up, every {dt} s')
        for i, k in enumerate(s):
            if float(k) in FB.CLEAR.get(fam, []): a.axvspan(i - .4, i + .4, color='#2ca02c', alpha=.08)
            if float(k) in FB.NEGLIGIBLE.get(fam, []): a.axvspan(i - .4, i + .4, color='#888', alpha=.12)
        a.axhline(90, color='k', lw=.6, ls=':'); a.set_xticks(list(x)); a.set_xticklabels(s); a.set_ylim(-4, 104); a.set_title(fam.replace('_', ' '), fontsize=10); a.grid(alpha=.3)
    ax[0].legend(fontsize=7.5); ax[0].set_ylabel('listed, % of runs it was put into')
    a = ax[len(fams)]; fa = out['made_up']['listed_without_a_fault']; fz = out['made_up']['asked_zero_between_runs_listed_without_a_fault']; x = np.arange(4)
    a.bar(x - .2, [100 * fa[d]['share'] for d in col], .4, color='#444', label='asked flow recorded between runs'); a.bar(x + .2, [100 * fz[d]['share'] for d in col], .4, color='#bbb', label='asked flow zero between runs (no mark)')
    a.axhline(10, color='r', lw=.8, ls=':'); a.set_xticks(x); a.set_xticklabels([f'every {d} s' for d in col]); a.set_title('made-up jobs with no fault: runs listed, %', fontsize=10); a.legend(fontsize=7.5); a.grid(alpha=.3)
    for a in ax[len(fams) + 1:]: a.axis('off')
    fig.suptitle('Chapter 38: share of planted faults the flow check lists, against size (green: sizes the marks call clear; grey: negligible)', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap38_benchmark.png', dpi=80)


if __name__ == '__main__': main()
