"""The measures of the pilot, from the records operators send in (chapter 40; protocol in mavsim_python/water_release/chap40_plan.json).

    python pilot/summarise_records.py records/

records/ holds one folder per operator, each with that operator's aeris-pilot-record*.json files. Records of the sample job are not counted.
A verdict on the pilot's marks is given only with at least 5 operators and 30 jobs.
"""
import json, sys
from pathlib import Path
import numpy as np

MIN_OPERATORS, MIN_JOBS = 5, 30
MIN_TIMED, MIN_TIMED_SHARE = 20, 2 / 3              # the time mark is judged only if this many jobs, and this share of all jobs, state both times (chapter 41-R, before any record existed)
REAL, JUDGED = ('act', 'minor'), ('act', 'minor', 'not_real')


def summarise(by_operator):
    """by_operator: {name: [record, ...]}"""
    jobs = [(op, r) for op, rs in by_operator.items() for r in rs if r.get('aeris_pilot_record') == 1 and not r['job'].get('sample')]; operators = sorted({op for op, _ in jobs})
    ratios = [r['minutes_with_aeris'] / r['minutes_without_stated'] for _, r in jobs if r.get('minutes_without_stated') and r.get('minutes_with_aeris') is not None]
    verdicts = [f.get('verdict') for _, r in jobs for f in r['findings']]; n = len(verdicts); judged = [v for v in verdicts if v in JUDGED]; said = [v for v in verdicts if v]
    share = lambda a, b: (a / b) if b else None
    out = dict(operators=len(operators), jobs=len(jobs), jobs_with_both_times=len(ratios), findings=n, findings_per_job=share(n, len(jobs)),
               time_ratio_median=float(np.median(ratios)) if ratios else None, real_share=share(sum(v in REAL for v in judged), len(judged)), actionable_share=share(sum(v == 'act' for v in said), len(said)),
               actionable_per_10_jobs=share(10 * sum(v == 'act' for v in verdicts), len(jobs)), not_real_share=share(sum(v == 'not_real' for v in judged), len(judged)), judged_share=share(len(judged), n),
               by_kind={k: dict(findings=sum(1 for _, r in jobs for f in r['findings'] if (f.get('kind') or f['type']) == k), real=sum(1 for _, r in jobs for f in r['findings'] if (f.get('kind') or f['type']) == k and f.get('verdict') in REAL),
                                not_real=sum(1 for _, r in jobs for f in r['findings'] if (f.get('kind') or f['type']) == k and f.get('verdict') == 'not_real')) for k in sorted({(f.get('kind') or f['type']) for _, r in jobs for f in r['findings']})})
    enough = out['operators'] >= MIN_OPERATORS and out['jobs'] >= MIN_JOBS; ok = lambda v, test: bool(v is not None and test(v)) if enough else None
    out['enough_for_a_verdict'] = enough
    timed = len(ratios) >= MIN_TIMED and len(ratios) >= MIN_TIMED_SHARE * max(len(jobs), 1); out['enough_timings_for_P1'] = bool(timed)
    out['why_P1_is_not_judged'] = None if timed or not enough else f"{len(ratios)} of {len(jobs)} jobs state both times; at least {MIN_TIMED} and two thirds of the jobs are needed"
    out['marks'] = dict(P1_time=ok(out['time_ratio_median'], lambda v: v <= 0.5) if timed else None, P2_real=ok(out['real_share'], lambda v: v >= 0.70), P3_actionable=ok(out['actionable_per_10_jobs'], lambda v: v >= 3.0),
                        P4_not_real=ok(out['not_real_share'], lambda v: v <= 0.20), P5_judged=ok(out['judged_share'], lambda v: v >= 0.80))
    return out


def read(folder):
    out = {}
    for d in sorted(Path(folder).iterdir()):
        if d.is_dir(): out[d.name] = [json.loads(f.read_text()) for f in sorted(d.glob('*.json'))]
    return out


if __name__ == '__main__':
    s = summarise(read(sys.argv[1])); print(json.dumps(s, indent=1))
    if not s['enough_for_a_verdict']: print(f"\n{s['operators']} operators and {s['jobs']} jobs: fewer than {MIN_OPERATORS} and {MIN_JOBS}, so no verdict is given.")
