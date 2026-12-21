"""Chapter 38-R: the repaired flow check (water_release/flow_check_r.py) on the benchmark of chapter 38.

    python tools/test_flow_benchmark_r.py        (about 15 minutes)

Plan, fixed beforehand: water_release/chap38R_plan.json. Writes chap38R_results.json and chap38R_benchmark.png.
"""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from viewers.spray_replay_viewer import load_track
from water_release import flow_check as FC, flow_check_r as FR, flow_benchmark as FB
import test_flow_benchmark as TB

WR = ROOT / 'water_release'; PLAN = json.load(open(WR / 'chap38R_plan.json')); NEW, OLD = range(16, 32), range(16)


def several_at_once(check, seeds, counts=(2, 6, 9)):
    """10 % low on several runs of a made-up job at once: the share of them listed, and the share of good runs listed"""
    out = {}
    for n in counts:
        hit, tried, false, good = 0, 0, 0, 0
        for seed in seeds:
            J = FB.made_up_job(seed); was = {e['run'] for e in check(J)['listed']}; picks = sorted(np.random.default_rng(100 + seed).choice(np.arange(1, 21), n, replace=False).tolist()); P = J
            for k in picks: P = FB.plant(P, k, 'low_throughout_pct', 10)
            listed = {e['run'] for e in check(P)['listed']}; hit += len(listed & set(picks)); tried += n; rest = set(range(1, 21)) - set(picks) - was; false += len(listed & rest); good += len(rest)
        out[str(n)] = dict(faulty_listed=hit / tried, good_listed=false / good)
    return out


def brief(o):
    return {k: o[k] for k in ('recorded', 'made_up', 'checks', 'pass', 'without_a_mark')}


def main():
    new = TB.main(FR.check, write=False, seeds=NEW); cases = new.pop('all_cases'); seen = TB.main(FR.check, write=False, seeds=OLD); seen.pop('all_cases'); old_new = TB.main(FC.check, write=False, seeds=NEW); old_new.pop('all_cases')
    old = json.load(open(WR / 'chap38_results.json')); c = new['checks']; out = dict(plan=PLAN, new_rule_new_jobs=brief(new), new_rule_jobs_of_chapter_38=brief(seen), old_rule_new_jobs=brief(old_new))
    T = load_track('at502b'); base = FR.check(T); listed = {e['run']: e for e in base['listed']}; T8 = load_track('at502b_2018'); base8 = FR.check(T8)
    zero = {dt: [0, 0] for dt in FB.INTERVALS}
    for seed in NEW:
        Z = FB.made_up_job(seed, asked_when_off=False); cz = FR.check(Z); zero[Z['dt']][0] += len(cz['listed']); zero[Z['dt']][1] += len(cz['runs'])
    z_all = sum(a for a, b in zero.values()) / sum(b for a, b in zero.values()); others = sorted(k for k in listed if k not in (42, 43, 44, 45))
    r9 = bool(listed.get(42, {}).get('kind') == 'flow fault' and all(listed.get(k, {}).get('kind') == 'no flow' and listed[k].get('flown_again') for k in (43, 44, 45)) and len(others) <= 2)
    b7 = c['B7_by_fault']
    out['recorded_as_it_is'] = dict(at502b_2024=[dict(run=e['run'], kind=e['kind'], what=e['what'], flown_again_by=e.get('flown_again_by')) for e in base['listed']], at502b_2018=[dict(run=e['run'], kind=e['kind'], what=e['what']) for e in base8['listed']], usual_spread=float(FR.Table(T, [p for p in FC.pieces(T) if FR.kind_of(FC.plain(T, p)) is None]).spread))
    out['checks'] = dict(R1_listed_overall=c['B1_listed_overall'], R1_listed_by_interval=c['B1_listed_by_interval'], R2_clear_found_by_family=c['B2_clear_found_by_family'], R3_clear_found_by_family_and_interval=c['B3_clear_found_by_family_and_interval'], R4_cases=c['B4_cases'], R4_another_run_listed=c['B4_another_run_listed'],
                         R5_right_kind=c['B5_right_kind'], R5_other_faults_called_no_flow_or_missing=c['B5_other_faults_called_no_flow_or_missing'], R6_negligible_listed=c['B6_negligible_listed'], R7_by_fault=b7,
                         R8_asked_zero_listed=dict(overall=z_all, by_interval={str(dt): a / b for dt, (a, b) in zero.items()}), R9_other_runs_listed=others)
    P = new['pass']
    out['pass'] = dict(R1_false_alarms=P['B1_false_alarms_on_unseen_jobs'], R2_clear_faults_recorded_job=P['B2_clear_faults_recorded_job'], R3_clear_faults_made_up_jobs=P['B3_clear_faults_made_up_jobs'], R4_the_right_run_only=P['B4_the_right_run_only'], R5_the_right_kind=P['B5_the_right_kind'],
                       R6_not_over_sensitive=P['B6_not_over_sensitive'], R7_a_fault_in_an_early_run=bool(min(v['listed'] for v in b7.values()) >= 0.9 and max(v['others_made_listed_worst'] for v in b7.values()) <= 0.10), R8_asked_flow_zero_between_runs=bool(z_all <= 0.05), R9_the_recorded_job_as_before=r9)
    out['without_a_mark'] = dict(several_runs_10pct_low_at_once=dict(new_rule=several_at_once(FR.check, NEW), old_rule=several_at_once(FC.check, NEW)), old_rule_chapter_38_pass=old['pass'],
                                 smallest_steady_loss_found_90pct_at_1s=dict(new_rule=new['without_a_mark']['smallest_found_90pct_made_up']['1.0']['low_throughout_pct'], old_rule=old_new['without_a_mark']['smallest_found_90pct_made_up']['1.0']['low_throughout_pct']))
    json.dump(out, open(WR / 'chap38R_results.json', 'w'), indent=1); figure(out, old)
    for kk, v in out['pass'].items(): print(('met     ' if v else 'NOT MET ') + kk)


def figure(out, old):
    new = out['new_rule_new_jobs']; fams = [f for f in FB.FAMILIES if f != 'no_flow' and len(FB.FAMILIES[f]) > 1]; fig, ax = plt.subplots(3, 4, figsize=(19, 11)); ax = ax.ravel(); col = {'0.1': '#1f77b4', '0.2': '#2ca02c', '0.4': '#9467bd', '1.0': '#d62728'}
    for a, fam in zip(ax, fams):
        s = [str(v) for v in FB.FAMILIES[fam]]; x = range(len(s)); val = lambda d: [100 * (d[k] if d[k] is not None else np.nan) for k in s]
        a.plot(x, val(old['recorded']['at502b_2024']['curves'][fam]), color='#999', ls='-', marker='o', lw=2, label='recorded job, rule of chapter 37'); a.plot(x, val(new['recorded']['at502b_2024']['curves'][fam]), 'k-o', lw=2.5, label='recorded job, repaired rule')
        for dt, c in col.items(): a.plot(x, val(new['made_up']['curves'][dt][fam]), '--s', color=c, ms=4, lw=1.2, label=f'new made-up jobs, every {dt} s, repaired rule')
        for i, k in enumerate(s):
            if float(k) in FB.CLEAR.get(fam, []): a.axvspan(i - .4, i + .4, color='#2ca02c', alpha=.08)
            if float(k) in FB.NEGLIGIBLE.get(fam, []): a.axvspan(i - .4, i + .4, color='#888', alpha=.12)
        a.axhline(90, color='k', lw=.6, ls=':'); a.set_xticks(list(x)); a.set_xticklabels(s); a.set_ylim(-4, 104); a.set_title(fam.replace('_', ' '), fontsize=10); a.grid(alpha=.3)
    ax[0].legend(fontsize=7); ax[0].set_ylabel('listed, % of runs it was put into')
    a = ax[len(fams)]; x = np.arange(4); o = out['old_rule_new_jobs']['made_up']['listed_without_a_fault']; n = new['made_up']['listed_without_a_fault']; z = out['checks']['R8_asked_zero_listed']['by_interval']; oz = out['old_rule_new_jobs']['made_up']['asked_zero_between_runs_listed_without_a_fault']
    a.bar(x - .3, [100 * o[d]['share'] for d in col], .2, color='#bbb', label='rule of chapter 37'); a.bar(x - .1, [100 * n[d]['share'] for d in col], .2, color='#222', label='repaired rule'); a.bar(x + .1, [100 * oz[d]['share'] for d in col], .2, color='#f3c9a0', label='chapter 37, asked flow zero between runs'); a.bar(x + .3, [100 * z[d] for d in col], .2, color='#d9741a', label='repaired, asked flow zero between runs')
    a.axhline(10, color='r', lw=.8, ls=':'); a.set_xticks(x); a.set_xticklabels([f'every {d} s' for d in col]); a.set_title('new made-up jobs with no fault: runs listed, %', fontsize=10); a.legend(fontsize=7); a.grid(alpha=.3)
    for a in ax[len(fams) + 1:]: a.axis('off')
    fig.suptitle('Chapter 38-R: share of planted faults listed, against size, with the repaired rule (green: clear sizes; grey: negligible)', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap38R_benchmark.png', dpi=80)


if __name__ == '__main__': main()
