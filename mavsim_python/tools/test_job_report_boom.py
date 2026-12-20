"""
test_job_report_boom
    - chapter 35: the three recorded jobs through the job report with the
      boom family. Needs water_release/chap35_surrogate.json
      (tools/test_surrogate_boom.py). Adds 'job' and 'pass_job' to
      chap35_results.json; writes chap35_report_at502b.md,
      chap35_report_at402b.md, chap35_report_at802.md and
      chap35_job_report.png.

    usage: python tools/test_job_report_boom.py
"""
import os, sys, json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import job_report as JR, job_report_h as JH, boom_family as BF
from viewers.spray_replay_viewer import load_track

WR = ROOT / 'water_release'; PRIOR = json.load(open(WR / 'chap28b_results.json'))['refit_on_2018']['parameters']; R34 = json.load(open(WR / 'chap34R_results.json'))
SHIFT = R34['cards']['chosen_on_all_eight']['shift_half_m']
JOBS = dict(at502b=('Air Tractor 502B (2024)', 15.9, 3.0), at402b=('Air Tractor 402B', 15.5, 3.0), at802=('Air Tractor 802', 18.1, 8.0))        # name, span, cell size (the AT-802 job is spread over kilometres)


def job(fam, name):
    label, span, cell = JOBS[name]; T = load_track(name); on = T['on'] == 1
    sh = JH.sheet(fam, wing_span_m=(span, 'recorded'), speed_over_the_ground_m_s=(float(np.quantile(T['v'][on], 0.05)), float(np.quantile(T['v'][on], 0.95)), 'recorded'))
    return T, JH.run_job(T, fam, sh, PRIOR, shift_half=SHIFT, cell=cell)


def fault_draw_by_draw(res, run=42):
    J = res['job']; r = next(r for r in J.runs if r['k'] + 1 == run); band = np.abs(r['cross']) <= 25.0; zone = band & (r['along'] >= 480) & (r['along'] < 720); before = band & (r['along'] >= 240) & (r['along'] < 480)
    area = lambda m: np.array([float(np.sum(res['summary']['ratio'][d][r['iw'][m], r['iu'][m]] < JR.LOW) * J.cell ** 2) for d in range(len(res['maps']))]); az, ab = area(zone), area(before); q3 = lambda v: [float(x) for x in np.quantile(v, [0.05, 0.5, 0.95])]
    return dict(under_dosed_m2_at_the_fault=q3(az), under_dosed_m2_on_the_240_m_before=q3(ab), extra_m2=q3(az - ab), draws_with_more_at_the_fault=int(np.sum(az > ab)), draws=len(az))


if __name__ == '__main__':
    fam = BF.load(WR / 'chap35_surrogate.json'); out = {}; keep = None
    for name in JOBS:
        T, res = job(fam, name); q = lambda key: [float(x) for x in np.quantile([l[key] for l in res['ledger']], [0.05, 0.5, 0.95])]
        o = {k: res[k] for k in ('sheet', 'cut', 'runs_across', 'area_ha', 'share_under', 'share_over', 'sure_under_ha', 'sure_over_ha', 'widths_m', 'log', 'lane_gaps', 'usual_spacing_m', 'unit')}; o['under_stretches'] = res['under_stretches'][:20]; o['over_stretches'] = res['over_stretches'][:20]
        o['n_under_stretches'] = len(res['under_stretches']); o['n_over_stretches'] = len(res['over_stretches']); o['not_assessed_ha'] = float(res['not_assessed'].sum() * res['job'].cell ** 2 / 1e4); o['assumed'] = sum(v[2] == 'assumed' for v in res['sheet'].values())
        o['ledger_share_of_released'] = {key: [v / res['ledger'][0]['released'] for v in q(key)] for key in ('product_on_the_treated_area', 'within_250_m_outside_it', 'landed_beyond_250_m', 'not_landed_within_600_m', 'water_evaporated_of_landed')}; o['released'] = res['ledger'][0]['released']
        o['flow_listed'] = [dict(window=m['window'], flags=m['flags']) for m in res['flow']['listed']] if res['flow'] else None; extra = None
        if name == 'at502b':
            o['run_42_draw_by_draw'] = f = fault_draw_by_draw(res); keep = res
            extra = (f"The flow failure on run 42 is in the recorder (window 30 above). Its footprint on the ground is model output: in {f['draws_with_more_at_the_fault']} of {f['draws']} draws the 240 m around the fault hold more under-dosed ground than the 240 m before it, "
                     f"by {f['extra_m2'][1]:.0f} m2 ({f['extra_m2'][0]:.0f} to {f['extra_m2'][2]:.0f}).")
        JH.write_report(res, f'Automatic report: {JOBS[name][0]}, one recorded job', WR / f'chap35_report_{name}.md', extra); out[name] = o
        print(name, 'area %.1f ha; cut %s; under %s over %s; sure under %.2f ha (%d) over %.2f ha (%d); widths %s; on treated %s; flow %s' % (o['area_ha'], [c['input'] for c in o['cut']], np.round(o['share_under'], 3), np.round(o['share_over'], 3), o['sure_under_ha'], o['n_under_stretches'], o['sure_over_ha'], o['n_over_stretches'],
              np.round(o['widths_m'], 1), np.round(o['ledger_share_of_released']['product_on_the_treated_area'], 3), o['flow_listed']), flush=True)
    a = out['at502b']; print('run 42', a['run_42_draw_by_draw'])
    R = json.load(open(WR / 'chap35_results.json')); R['job'] = out; R['pass_job'] = dict(P6_the_recorded_job_is_inside_the_family=bool(not a['cut'] and a['not_assessed_ha'] == 0.0)); R['pass'].update(R['pass_job'])
    json.dump(R, open(WR / 'chap35_results.json', 'w'), indent=1); print('pass', R['pass'])

    J, S = keep['job'], keep['summary']; ext = [0, J.nu * J.cell, 0, J.nw * J.cell]; fig, ax = plt.subplots(1, 3, figsize=(22, 6.2))
    for a_, v, ttl, cm, vm in ((ax[0], S['median'], 'AT-502B: dose over dose asked for, median (boom family, any wind direction)', 'RdYlGn', (0.4, 1.6)), (ax[1], S['p_under'], 'probability of less than 70 % of the dose asked for', 'Reds', (0, 1))):
        im = a_.imshow(v, origin='lower', extent=ext, cmap=cm, vmin=vm[0], vmax=vm[1], aspect='equal'); a_.set_title(ttl, fontsize=10); a_.set_xlabel('along the lanes (m)'); a_.set_ylabel('across the lanes (m)'); a_.set_xlim(200, ext[1] - 200); a_.set_ylim(200, ext[3] - 200); fig.colorbar(im, ax=a_, shrink=0.6)
    a_ = ax[2]; r34 = R34['at502b']; lab = ['below 70 %', 'above 130 %']; x = np.arange(2); old = [r34['share_under'], r34['share_over']]; new = [a['share_under'], a['share_over']]
    for k, (vals, col, name) in enumerate(((old, 'tab:red', '34-R: rotary atomizers, wind within 15 degrees of the lanes'), (new, 'tab:blue', '35: boom of nozzles, any wind direction'))):
        a_.bar(x + 0.4 * k - 0.2, [100 * v[1] for v in vals], 0.4, yerr=[[100 * (v[1] - v[0]) for v in vals], [100 * (v[2] - v[1]) for v in vals]], color=col, capsize=4, label=name)
    a_.set_xticks(x); a_.set_xticklabels(lab); a_.set_ylabel('% of the treated area (bars: 90 % range over the unrecorded conditions)'); a_.set_title('the same job under the two fast models', fontsize=10); a_.legend(fontsize=8); a_.grid(alpha=.3, axis='y')
    fig.suptitle('Chapter 35: the recorded AT-502B job with the family for booms of hydraulic nozzles', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap35_job_report.png', dpi=95)
