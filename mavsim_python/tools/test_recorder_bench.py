"""Chapter 42: what a recorder can show (water_release/recorder_bench.py against flow_check_r.check).

    python tools/test_recorder_bench.py        (about 15 minutes on 4 cores)

Plan, fixed beforehand: water_release/chap42_plan.json. Writes chap42_results.json and chap42_recorder.png.
"""
import json, os, sys
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, os.fspath(ROOT))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from water_release import flow_check_r as FR, recorder_bench as RB

WR = ROOT / 'water_release'; JOBS, RUNS_EACH, CLEAN_JOBS = 8, 12, 16


def wilson(k, n):
    if not n: return [None, None]
    p = k / n; z = 1.96; c = (p + z * z / (2 * n)) / (1 + z * z / n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [float(max(0.0, c - h)), float(min(1.0, c + h))]


def cell(args):
    """one recorder (interval, reading, jitter, lost rows, noise): false alarms, and every fault asked for"""
    dt, reading, jitter, missing, noise, faults, phases = args; rec = dict(jitter=jitter, missing=missing, noise=noise); out = dict(interval_s=dt, reading=reading, **rec)
    listed = runs = 0
    for s in range(CLEAN_JOBS):
        job = RB.truth_job(100 + s); listed += len(RB.listed_runs(job, RB.record(job, dt, reading, seed=s, **rec), FR.check)); runs += len(job['runs'])
    out['false_alarms'] = dict(listed=listed, runs=runs, share=listed / runs, interval=wilson(listed, runs)); res = {}
    for kind, sizes in faults.items():
        for size in sizes:
            for ph in (phases if phases and kind.startswith('swing') else [None]):
                n = seen = found = both = already = 0
                for s in range(JOBS):
                    job = RB.truth_job(s); clean = RB.record(job, dt, reading, seed=s, **rec); was = RB.listed_runs(job, clean, FR.check); g = np.random.default_rng(7 * s + int(100 * size) + len(kind))
                    for k in g.choice(20, RUNS_EACH, replace=False):
                        k = int(k); t0 = clean['t'][clean['k'] == k]; first = t0[clean['on'][clean['k'] == k] == 1][0] if (clean['on'][clean['k'] == k] == 1).any() else job['runs'][k]['ta']
                        phase = None if ph is None else ph - 2 * np.pi * (first - job['runs'][k]['ta']) / 2.0                # ph: the phase of the swing at the first spraying reading
                        f = RB.plant(job, k, kind, size, g, phase)
                        if f.get('at', 0) is None: continue
                        T = RB.record(job, dt, reading, seed=s, fault=f, **rec); v = RB.in_the_record(job, clean, T, k, noise); h = k in RB.listed_runs(job, T, FR.check)
                        n += 1; seen += v; found += h; both += v and h; already += k in was
                key = f'{kind}={size:g}' + ('' if ph is None else f'@{ph:.3f}')
                res[key] = dict(trials=n, in_the_record=seen / n, found=found / n, found_of_those_in_the_record=(both / seen) if seen else None, in_the_record_interval=wilson(seen, n), found_interval=wilson(found, n), listed_without_the_fault=already / n,
                                not_in_the_record=1 - seen / n, in_the_record_not_listed=(seen - both) / n, listed=found / n)
    out['faults'] = res
    return out


def main(write=True):
    plan = json.load(open(WR / 'chap42_plan.json')); B = RB.BASE; clear1 = dict(steady_loss_pct=[10], opens_late_s=[1], shuts_early_s=[1], stop_for_s=[1], half_flow_for_s=[2], swing_pct_period_2s=[40], ramp_down_to_pct=[70])
    jobs = [(dt, rd, B['jitter'], B['missing'], B['noise'], RB.FAULTS, None) for dt in RB.INTERVALS for rd in RB.READINGS]
    sweeps = [('jitter', 0.1), ('jitter', 0.3), ('missing', 0.05), ('missing', 0.2), ('noise', 0.005), ('noise', 0.05)]
    jobs += [(dt, 'sampled', *(dict(B, **{name: v})[x] for x in ('jitter', 'missing', 'noise')), clear1, None) for dt in (0.4, 1.0) for name, v in sweeps]
    PH = [float(x) for x in np.arange(12) * np.pi / 6]; jobs += [(1.0, rd, B['jitter'], B['missing'], B['noise'], dict(swing_pct_period_2s=[40]), PH) for rd in RB.READINGS]
    with Pool(4) as pool: R = pool.map(cell, jobs, chunksize=1)
    base, sw, ph = R[:8], R[8:20], R[20:]; grid = {f"{r['interval_s']:g}|{r['reading']}": r for r in base}; F = lambda dt, rd, key: grid[f'{dt:g}|{rd}']['faults'][key]
    out = dict(plan=plan, base_grid=grid, sweeps=[dict(r, changed=name, to=v) for r, (dt, name, v) in zip(sw, [(dt, n, v) for dt in (0.4, 1.0) for n, v in sweeps])], swing_by_phase_at_1s={r['reading']: {k.split('@')[1]: v for k, v in r['faults'].items()} for r in ph})
    # ---- marks
    w1 = F(1.0, 'sampled', 'swing_pct_period_2s=40')
    w2 = {f'{d:g} s every {dt:g} s': dict(in_the_record=F(dt, 'sampled', f'stop_for_s={d:g}')['in_the_record'], law=min(1.0, d / dt)) for d in RB.FAULTS['stop_for_s'] for dt in RB.INTERVALS}
    w3 = {f'{d:g} s every {dt:g} s': F(dt, 'averaged', f'stop_for_s={d:g}')['in_the_record'] for d in RB.FAULTS['stop_for_s'] for dt in RB.INTERVALS}
    w4 = max((v['found'] - v['in_the_record'] - r['false_alarms']['share'], key, name) for name, r in grid.items() for key, v in r['faults'].items())
    w5 = {}
    for dt in (0.1, 0.2, 0.4):
        for rd in RB.READINGS:
            for fam, sizes in RB.CLEAR.items():
                seen = sum(F(dt, rd, f'{fam}={s:g}')['in_the_record'] * F(dt, rd, f'{fam}={s:g}')['trials'] for s in sizes); got = sum((F(dt, rd, f'{fam}={s:g}')['found_of_those_in_the_record'] or 0) * F(dt, rd, f'{fam}={s:g}')['in_the_record'] * F(dt, rd, f'{fam}={s:g}')['trials'] for s in sizes)
                w5[f'{dt:g}|{rd}|{fam}'] = (got / seen) if seen else None
    w6 = {name: r['false_alarms']['share'] for name, r in grid.items()}
    w7 = {}
    for r in out['sweeps']:
        if (r['changed'], r['to']) not in (('jitter', 0.3), ('missing', 0.05)): continue
        b = grid[f"{r['interval_s']:g}|sampled"]; drop = max(b['faults'][k]['found'] - v['found'] for k, v in r['faults'].items()); w7[f"{r['interval_s']:g} s, {r['changed']} {r['to']:g}"] = dict(false_alarms=r['false_alarms']['share'], largest_fall_in_found=drop, worst=max(r['faults'], key=lambda k: b['faults'][k]['found'] - r['faults'][k]['found']))
    out['checks'] = dict(W1_found=w1['found'], W1_interval=w1['found_interval'], W1_in_the_record=w1['in_the_record'], W2=w2, W2_largest_gap=max(abs(v['in_the_record'] - v['law']) for v in w2.values()), W3=w3, W3_lowest=min(w3.values()), W4_largest_excess=dict(points=w4[0], fault=w4[1], recorder=w4[2]),
                         W5=w5, W5_lowest=min((v, k) for k, v in w5.items() if v is not None), W6=w6, W7=w7)
    out['pass'] = dict(W1_the_swing_at_one_reading_a_second=bool(0.6 <= w1['found'] <= 0.9), W2_a_short_stop_sampled=bool(out['checks']['W2_largest_gap'] <= 0.08), W3_a_short_stop_averaged=bool(min(w3.values()) >= 0.95), W4_never_more_than_is_there=bool(w4[0] <= 0.05),
                       W5_little_lost_at_fast_recorders=bool(min(v for v in w5.values() if v is not None) >= 0.9), W6_false_alarms=bool(max(w6.values()) <= 0.05), W7_jitter_and_lost_rows=bool(all(v['false_alarms'] <= 0.10 and v['largest_fall_in_found'] <= 0.10 for v in w7.values())))
    if not write: return out
    json.dump(out, open(WR / 'chap42_results.json', 'w'), indent=1); figure(out)
    for k, v in out['pass'].items(): print(('met     ' if v else 'NOT MET ') + k)
    return out


def figure(out):
    G = out['base_grid']; fams = list(RB.FAULTS); fig, ax = plt.subplots(3, 4, figsize=(20, 12)); ax = ax.ravel(); col = {'0.1': '#1f77b4', '0.2': '#2ca02c', '0.4': '#9467bd', '1': '#d62728'}
    for a, fam in zip(ax, fams):
        s = [f'{v:g}' for v in RB.FAULTS[fam]]; x = np.arange(len(s))
        for dt, c in col.items():
            for rd, ls, mk in (('sampled', '-', 'o'), ('averaged', '--', 's')):
                r = G[f'{dt}|{rd}']['faults']; a.plot(x, [100 * r[f'{fam}={k}']['found'] for k in s], ls=ls, marker=mk, color=c, lw=1.6, ms=4, label=f'every {dt} s, {rd}' if fam == fams[0] else None)
                if rd == 'sampled': a.plot(x, [100 * r[f'{fam}={k}']['in_the_record'] for k in s], ls=':', color=c, lw=1.0)
        a.axhline(90, color='k', lw=.5, ls=':'); a.set_xticks(x); a.set_xticklabels(s); a.set_ylim(-4, 104); a.set_title(fam.replace('_', ' '), fontsize=10); a.grid(alpha=.3)
    ax[0].legend(fontsize=7, ncol=2); ax[0].set_ylabel('listed, % of trials (dotted: in the record, sampled)')
    a = ax[8]; P = out['swing_by_phase_at_1s']; ph = sorted(P['sampled'], key=float)
    for rd, c in (('sampled', '#d62728'), ('averaged', '#ff9896')): a.plot([np.degrees(float(p)) for p in ph], [100 * P[rd][p]['found'] for p in ph], '-o', color=c, label=f'{rd}: listed'); a.plot([np.degrees(float(p)) for p in ph], [100 * P[rd][p]['in_the_record'] for p in ph], ':', color=c, label=f'{rd}: in the record')
    a.set_title('40 % swing, 2 s period, read once a second: by phase at the first reading (degrees)', fontsize=9); a.set_ylim(-4, 104); a.legend(fontsize=7); a.grid(alpha=.3); a.set_xticks(range(0, 360, 60))
    a = ax[9]; d = [0.25, 0.5, 1, 2]
    for dt, c in col.items(): a.plot(range(4), [100 * G[f'{dt}|sampled']['faults'][f'stop_for_s={k:g}']['in_the_record'] for k in d], 'o', color=c, label=f'every {dt} s'); a.plot(range(4), [100 * min(1, k / float(dt)) for k in d], '-', color=c, lw=.8)
    a.set_xticks(range(4)); a.set_xticklabels([f'{k:g}' for k in d]); a.set_title('a stop of d seconds, sampled: in the record (dots) against min(1, d / interval) (lines)', fontsize=9); a.legend(fontsize=7); a.grid(alpha=.3); a.set_ylim(-4, 104)
    a = ax[10]; names = list(G); a.bar(range(len(names)), [100 * G[n]['false_alarms']['share'] for n in names], color=['#444' if 'sampled' in n else '#aaa' for n in names]); a.set_xticks(range(len(names))); a.set_xticklabels([n.replace('|', ' s\n') for n in names], fontsize=7); a.axhline(5, color='r', lw=.8, ls=':'); a.set_title('nothing planted: runs listed, %', fontsize=9); a.grid(alpha=.3)
    a = ax[11]; S = out['sweeps']; labs = [f"{r['interval_s']:g} s\n{r['changed']}\n{r['to']:g}" for r in S]; a.bar(range(len(S)), [100 * r['false_alarms']['share'] for r in S], color=['#9467bd' if r['interval_s'] == 0.4 else '#d62728' for r in S]); a.set_xticks(range(len(S))); a.set_xticklabels(labs, fontsize=6); a.axhline(10, color='r', lw=.8, ls=':'); a.set_title('jitter, lost rows, noise (sampled): runs listed with nothing planted, %', fontsize=9); a.grid(alpha=.3)
    fig.suptitle('Chapter 42: what a recorder can show. Faults planted in continuous time at random moments, read by a recorder model', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap42_recorder.png', dpi=80)


if __name__ == '__main__': main()
