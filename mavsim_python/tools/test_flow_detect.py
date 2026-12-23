"""Chapter 39: three flow detectors on the benchmark of chapter 42 (present check; rules on better measures; a learned one).

    python tools/test_flow_detect.py        (about 15 minutes on 4 cores)

Plan, fixed beforehand: water_release/chap39_plan.json. Writes chap39_model.json, chap39_results.json and chap39_detectors.png.
"""
import json, os, sys
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from viewers.spray_replay_viewer import load_track
from water_release import flow_check_r as FR, flow_detect as FD, recorder_bench as RB, flow_benchmark as FB
from test_recorder_bench import wilson, JOBS, RUNS_EACH, CLEAN_JOBS

WR = ROOT / 'water_release'; B = RB.BASE; TARGET = 0.015
TRAIN_RECORDERS = [(dt, rd, B['jitter'], B['missing']) for dt in RB.INTERVALS for rd in RB.READINGS] + [(0.4, 'sampled', 0.3, 0.0), (0.4, 'sampled', 0.0, 0.05), (1.0, 'sampled', 0.3, 0.0), (1.0, 'sampled', 0.0, 0.05)]
DRAW = dict(steady_loss_pct=(5, 25), opens_late_s=(0.5, 2), shuts_early_s=(0.5, 2), stop_for_s=(0.25, 2), half_flow_for_s=(0.5, 2), swing_pct_period_2s=(10, 40), swing_40pct_period_s=(1, 4), ramp_down_to_pct=(50, 90))
EXPECT = dict(steady_loss_pct=('level',), opens_late_s=('start',), shuts_early_s=('end',), stop_for_s=('dip', 'low2'), half_flow_for_s=('dip', 'low2'), swing_pct_period_2s=('spread',), swing_40pct_period_s=('spread',), ramp_down_to_pct=('slope', 'level'))


def train_cell(args):
    """one recorder: clean and faulty runs of the training jobs as rows of one-sided z-scores"""
    dt, rd, jitter, missing = args; X, y = [], []
    for s in range(300, 312):
        job = RB.truth_job(s); rec = dict(jitter=jitter, missing=missing, noise=B['noise']); clean = RB.record(job, dt, rd, seed=s, **rec); g = np.random.default_rng(39 * s + int(1000 * dt) + len(rd) + int(100 * jitter) + int(1000 * missing))
        M = FD.measures(clean); t_of = {k: (r['ta'], r['tb']) for k, r in enumerate(job['runs'])}
        def rows(Mx): return {next(k for k, (a, b) in t_of.items() if e['t_start'] < b and e['t_end'] >= a): e for e in Mx['runs'] if e.get('z')}
        for e in rows(M).values(): X.append(FD.one_sided(e['z'])); y.append(0)
        for _ in range(6):
            ks = g.choice(20, 4, replace=False); faults = []
            for k in ks:
                kind = str(g.choice(list(DRAW))); lo, hi = DRAW[kind]; f = RB.plant(job, int(k), kind, float(g.uniform(lo, hi)), g)
                if f.get('at', 0) is not None: faults.append(f)
            T = RB.record(job, dt, rd, seed=s, fault=faults, **rec); got = rows(FD.measures(T))
            for f in faults:
                if f['k'] in got and RB.in_the_record(job, clean, T, f['k'], B['noise']): X.append(FD.one_sided(got[f['k']]['z'])); y.append(1)
            for k, e in got.items():
                if k not in [f['k'] for f in faults]: X.append(FD.one_sided(e['z'])); y.append(0)
    return np.array(X), np.array(y)


def train():
    with Pool(4) as pool: parts = pool.map(train_cell, TRAIN_RECORDERS, chunksize=1)
    X = np.vstack([p[0] for p in parts]); y = np.concatenate([p[1] for p in parts]); clean = X[y == 0]
    # the rules: one critical z, the smallest that lists no more than the target share of clean runs (the sizes that matter are not known here: z alone, so this is on the safe side)
    zc = next(z for z in np.arange(2.0, 20.01, 0.25) if np.mean(np.max(clean, axis=1) > z) <= TARGET)
    w, b = FD.fit(X, y); score = X @ w + b; cut = float(np.quantile(score[y == 0], 1 - TARGET))
    m = dict(names=list(FD.NAMES), zc=float(zc), weights=[float(v) for v in w], bias=b, cut=cut, trained_on=dict(runs=int(len(y)), faulty=int(y.sum()), clean=int((y == 0).sum()), recorders=len(TRAIN_RECORDERS), jobs='recorder_bench seeds 300 to 311'), target_false_alarms=TARGET,
             on_training=dict(rules_clean_listed=float(np.mean(np.max(clean, axis=1) > zc)), learned_clean_listed=float(np.mean(score[y == 0] > cut)), rules_faulty_listed_by_z_alone=float(np.mean(np.max(X[y == 1], axis=1) > zc)), learned_faulty_listed=float(np.mean(score[y == 1] > cut))))
    json.dump(m, open(WR / 'chap39_model.json', 'w'), indent=1)
    return m


def detectors(T, m):
    M = FD.measures(T); return dict(present=FR.check(T), rules=FD.rules(M, m['zc']), learned=FD.learned(M, m))


def hit(job, out, k):
    r = job['runs'][k]; e = next((e for e in out['listed'] if e['t_start'] < r['tb'] and e['t_end'] >= r['ta']), None)
    return e


def test_cell(args):
    """chapter 42's benchmark, trial for trial, for one recorder"""
    dt, rd, m = args; rec = dict(B); D = ('present', 'rules', 'learned'); out = dict(interval_s=dt, reading=rd); fa = {d: 0 for d in D}; runs = 0
    for s in range(CLEAN_JOBS):
        job = RB.truth_job(100 + s); o = detectors(RB.record(job, dt, rd, seed=s, **rec), m); runs += len(job['runs'])
        for d in D: fa[d] += len({k for k in range(20) if hit(job, o[d], k)})
    out['false_alarms'] = {d: dict(listed=fa[d], runs=runs, share=fa[d] / runs) for d in D}; res = {}
    for kind, sizes in RB.FAULTS.items():
        for size in sizes:
            n = seen = 0; found = {d: 0 for d in D}; both = {d: 0 for d in D}; named = {d: 0 for d in ('rules', 'learned')}
            for s in range(JOBS):
                job = RB.truth_job(s); clean = RB.record(job, dt, rd, seed=s, **rec); g = np.random.default_rng(7 * s + int(100 * size) + len(kind))
                for k in g.choice(20, RUNS_EACH, replace=False):
                    k = int(k); f = RB.plant(job, k, kind, size, g, None)
                    if f.get('at', 0) is None: continue
                    T = RB.record(job, dt, rd, seed=s, fault=f, **rec); v = RB.in_the_record(job, clean, T, k, B['noise']); o = detectors(T, m); n += 1; seen += v
                    for d in D:
                        e = hit(job, o[d], k); found[d] += bool(e); both[d] += bool(e) and v
                        if e and d != 'present': named[d] += e['first'] in EXPECT[kind]
            res[f'{kind}={size:g}'] = dict(trials=n, in_the_record=seen / n, seen=seen, found={d: found[d] / n for d in D}, found_in_the_record={d: both[d] for d in D}, found_n={d: found[d] for d in D}, named_right={d: named[d] for d in named})
    out['faults'] = res
    return out


def pooled(grid, names, det, families=RB.CLEAR):
    seen = got = 0
    for nme in names:
        for fam, sizes in families.items():
            for s in sizes: c = grid[nme]['faults'][f'{fam}={s:g}']; seen += c['seen']; got += c['found_in_the_record'][det]
    return got / max(seen, 1), seen


def main():
    plan = json.load(open(WR / 'chap39_plan.json')); m = train()
    with Pool(4) as pool: R = pool.map(test_cell, [(dt, rd, m) for dt in RB.INTERVALS for rd in RB.READINGS], chunksize=1)
    grid = {f"{r['interval_s']:g}|{r['reading']}": r for r in R}; slow = ['1|sampled', '1|averaged']; fast = [n for n in grid if not n.startswith('1|')]; out = dict(plan=plan, model=m, grid=grid)
    at_1s = {d: pooled(grid, slow, d)[0] for d in ('present', 'rules', 'learned')}; best = max(('rules', 'learned'), key=lambda d: at_1s[d])
    fa = {d: {n: grid[n]['false_alarms'][d]['share'] for n in grid} for d in ('present', 'rules', 'learned')}; fa_all = {d: sum(grid[n]['false_alarms'][d]['listed'] for n in grid) / sum(grid[n]['false_alarms'][d]['runs'] for n in grid) for d in fa}
    d3 = {f'{n}|{fam}': pooled(grid, [n], best, {fam: sizes})[0] - pooled(grid, [n], 'present', {fam: sizes})[0] for n in fast for fam, sizes in RB.CLEAR.items()}; early = grid['0.4|sampled']['faults']['shuts_early_s=1']
    # the recorded jobs, and jobs from another generator
    rec = {}
    for name in ('at502b', 'at502b_2018'):
        o = detectors(load_track(name), m); rec[name] = {d: [(e['run'], e['kind'], e['what'][:2]) for e in o[d]['listed']] for d in o}
    def d4(d): a = {r for r, _, _ in rec['at502b'][d]}; kinds = {r: k for r, k, _ in rec['at502b'][d]}; return bool({42, 43, 44, 45} <= a and all(kinds[k] == 'no flow' for k in (43, 44, 45)) and len(a - {42, 43, 44, 45}) <= 2 and len(rec['at502b_2018'][d]) <= 1)
    other = {d: {dt: [0, 0] for dt in FB.INTERVALS} for d in ('present', 'rules', 'learned')}
    for seed in range(16, 32):
        J = FB.made_up_job(seed); o = detectors(J, m)
        for d in other: other[d][J['dt']][0] += len(o[d]['listed']); other[d][J['dt']][1] += len(J['runs'])
    d5 = {d: dict(overall=sum(a for a, b in v.values()) / sum(b for a, b in v.values()), by_interval={f'{dt:g}': a / b for dt, (a, b) in v.items()}) for d, v in other.items()}
    named = {d: sum(grid[n]['faults'][f'{fam}={s:g}']['named_right'][d] for n in grid for fam, sizes in RB.CLEAR.items() for s in sizes) / max(sum(grid[n]['faults'][f'{fam}={s:g}']['found_n'][d] for n in grid for fam, sizes in RB.CLEAR.items() for s in sizes), 1) for d in ('rules', 'learned')}
    excess = max(grid[n]['faults'][k]['found'][d] - grid[n]['faults'][k]['in_the_record'] - grid[n]['false_alarms'][d]['share'] for n in grid for k in grid[n]['faults'] for d in ('rules', 'learned'))
    out['recorded_jobs'] = rec
    out['checks'] = dict(D1_found_of_those_in_the_record_at_1s=at_1s, D1_better=best, D1_gain_points=100 * (at_1s[best] - at_1s['present']), D2_false_alarms=fa, D2_overall=fa_all, D3_change_against_present=d3, D3_largest_loss=min(d3.values()), D3_early_shut_off_1s_at_0p4=early['found'],
                         D4={d: d4(d) for d in ('rules', 'learned')}, D5=d5, D6_first_measure_matches=named, D7_learned_minus_rules_points=100 * (at_1s['learned'] - at_1s['rules']), largest_excess_over_the_record=excess, remaining_gap_at_1s={d: 1 - at_1s[d] for d in at_1s},
                         all_intervals={d: pooled(grid, list(grid), d)[0] for d in at_1s})
    out['pass'] = dict(D1_the_gap_at_one_reading_a_second=bool(at_1s[best] - at_1s['present'] >= 0.15), D2_no_more_false_alarms=bool(max(fa[best].values()) <= 0.05 and fa_all[best] <= fa_all['present'] + 0.01), D3_nothing_lost_at_fast_recorders=bool(min(d3.values()) >= -0.03 and early['found'][best] >= 0.9),
                       D4_the_recorded_jobs=bool(d4('rules') and d4('learned')), D5_outside_its_training=bool(all(v['overall'] <= 0.05 and max(v['by_interval'].values()) <= 0.10 for d, v in d5.items() if d != 'present')), D6_it_says_why=bool(min(named.values()) >= 0.8), D7_learned_beats_rules=bool(at_1s['learned'] - at_1s['rules'] >= 0.05))
    json.dump(out, open(WR / 'chap39_results.json', 'w'), indent=1); figure(out)
    for k, v in out['pass'].items(): print(('met     ' if v else 'NOT MET ') + k)


def figure(out):
    G = out['grid']; fams = list(RB.FAULTS); fig, ax = plt.subplots(2, 5, figsize=(22, 9)); ax = ax.ravel(); col = dict(present='#888', rules='#1f77b4', learned='#d62728')
    for a, fam in zip(ax, fams):
        s = [f'{v:g}' for v in RB.FAULTS[fam]]; x = np.arange(len(s))
        for d, c in col.items():
            a.plot(x, [100 * np.mean([G[n]['faults'][f'{fam}={k}']['found'][d] for n in ('1|sampled', '1|averaged')]) for k in s], '-o', color=c, lw=2, label=f'{d}, every 1 s'); a.plot(x, [100 * G['0.4|sampled']['faults'][f'{fam}={k}']['found'][d] for k in s], ':', color=c, lw=1.2, label=f'{d}, every 0.4 s')
        a.plot(x, [100 * np.mean([G[n]['faults'][f'{fam}={k}']['in_the_record'] for n in ('1|sampled', '1|averaged')]) for k in s], 'k--', lw=1, label='in the record, every 1 s'); a.set_xticks(x); a.set_xticklabels(s); a.set_ylim(-4, 104); a.set_title(fam.replace('_', ' '), fontsize=10); a.grid(alpha=.3)
    ax[0].legend(fontsize=7); ax[0].set_ylabel('listed, % of trials')
    a = ax[8]; names = list(G); x = np.arange(len(names))
    for i, (d, c) in enumerate(col.items()): a.bar(x + 0.27 * (i - 1), [100 * G[n]['false_alarms'][d]['share'] for n in names], 0.27, color=c, label=d)
    a.set_xticks(x); a.set_xticklabels([n.replace('|', ' s\n') for n in names], fontsize=7); a.axhline(5, color='r', lw=.8, ls=':'); a.set_title('nothing planted: runs listed, %', fontsize=10); a.legend(fontsize=7); a.grid(alpha=.3)
    a = ax[9]; w = out['model']['weights']; a.barh(range(len(w)), w, color='#d62728'); a.set_yticks(range(len(w))); a.set_yticklabels(out['model']['names']); a.set_title('the learned detector: weight on each measure', fontsize=10); a.grid(alpha=.3)
    fig.suptitle('Chapter 39: three detectors on the benchmark of chapter 42 (solid: one reading a second; dotted: every 0.4 s; dashed black: in the record at all)', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap39_detectors.png', dpi=80)


if __name__ == '__main__': main()
