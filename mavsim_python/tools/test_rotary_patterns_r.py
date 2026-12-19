"""
test_rotary_patterns_r
    - chapter 28c-R: the eight rotary-atomizer passes of Zhang et al. (2015)
      again, with the card stain worked out from the drops as they land
      (water_release/wsp_cards.py) and the drop sizes taken from the USDA
      wind-tunnel tests of the atomizer (water_release/agri/au5000/).
      Plan: water_release/chap28cR_plan.json. Writes
      water_release/chap28cR_results.json and chap28cR_patterns.png.

    usage: python tools/test_rotary_patterns_r.py
"""
import os, sys, json, csv
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import physics_config as PC, wsp_cards as CARD
from water_release.spray_boom import spray, tabulated, rosin_rammler
from water_release.parallel import run_cases
import test_rotary_patterns as TR

WR = ROOT / 'water_release'
PLAN = json.load(open(WR / 'chap28cR_plan.json'))
N, LEN, BAND = 80000, 100.0, (30.0, 70.0)
CACHE = Path(os.environ.get('CHAP28CR_CACHE', WR / 'chap28cR_runs'))
CDF = {}
for r in csv.DictReader(open(WR / 'agri' / 'au5000' / 'AU5000_water_volume_cdf.csv')):
    CDF.setdefault(r['case_id'], []).append((float(r['upper_um']), float(r['cumulative_volume_pct'])))
SPECTRA = {'M-18B': dict(primary='W72', finer='W73', finest='W74'), 'Thrush 510G': dict(primary='W78', finer='W76', coarser='W72')}
KING = np.array([-5.0, -4.0, -3.0, -2.0, -1.0, 1.0, 2.0, 3.0, 4.0, 5.0])      # King et al. (2022): ten cages on a Thrush
FINEST = {'M-18B': 'finest', 'Thrush 510G': 'finer'}
# (spectrum, angle, atomizers, seed)
VARIANTS = {'M-18B': [('primary', 7.5, 10, 1), ('primary', 7.5, 10, 2), ('primary', 0.0, 10, 1), ('primary', 15.0, 10, 1), ('finer', 7.5, 10, 1), ('finest', 7.5, 10, 1), ('finest', 15.0, 10, 1),
                      ('primary', 7.5, 8, 1), ('primary', 7.5, 14, 1), ('rr28c', 7.5, 10, 1), ('rr28c', 7.5, 10, 2)],
            'Thrush 510G': [('primary', 7.5, 10, 1), ('primary', 7.5, 10, 2), ('primary', 0.0, 10, 1), ('primary', 15.0, 10, 1), ('finer', 7.5, 10, 1), ('coarser', 7.5, 10, 1), ('finer', 15.0, 10, 1),
                            ('primary', 7.5, 8, 1), ('primary', 7.5, 14, 1), ('rr28c', 7.5, 10, 1), ('rr28c', 7.5, 10, 2), ('primary', 7.5, 'king', 1), ('rr28c', 7.5, 'king', 1)]}
PRIMARY = 'primary|7.5|10|1'
KINDS = ('cov_usda', 'cov_hill', 'vol_remaining', 'vol_tracer', 'cov_legacy')


def spectrum(case):
    if case == 'rr28c':                                         # the assumed spectrum of chapter 28c
        return rosin_rammler(100e-6, 320e-6)
    e = CDF[case]
    return tabulated([a for a, _ in e], [b for _, b in e])


def one(span, mass, U, height, wind_speed, angle_deg, case, n_units, temp_C, rh, flow_L_min, seed, key):
    """one pass: what lands in the middle of the pass, binned across the track five ways. The crosswind carries towards +y."""
    f = CACHE / (key.replace('|', '_') + f'_{N}.json')
    if f.exists():
        return json.load(open(f))
    head, cross = wind_speed * np.cos(np.radians(angle_deg)), wind_speed * np.sin(np.radians(angle_deg)); wind = (-head, -cross)
    r = spray(U=U, height_m=height, P_pa=1.0, deflection_deg=0.0, pass_length_m=LEN, wind=wind, T_a=273.15 + temp_C, RH=rh / 100.0, wake=PC.make_model(span, mass, U, wind)[0], solids=0.03,
              y_stop=-300.0, nozzle_y=KING if n_units == 'king' else TR.atomizers(span, n_units), span_m=0.78 * span, spectrum=spectrum(case), flow_m3s=flow_L_min / 6e4, n_drops=N, seed=seed, **PC.flight_kwargs())
    m = (r['x_release'] >= BAND[0]) & (r['x_release'] <= BAND[1]); d = r['d_land'][m].clip(5e-6); wr, wt = r['w'][m], r['w_tracer'][m]
    edges = np.arange(-150.25, 150.3, 0.5); released = r['applied_m3'] * (BAND[1] - BAND[0]) / LEN
    W = dict(cov_usda=CARD.coverage_weight(wr, d, 'usda'), cov_hill=CARD.coverage_weight(wr, d, 'hill'), vol_remaining=wr, vol_tracer=wt, cov_legacy=wt / d)
    out = dict(y=(0.5 * (edges[1:] + edges[:-1])).tolist(), landed_tracer_share=float(wt.sum() / released), liquid_left_share=float(wr.sum() / max(wt.sum(), 1e-30)), fate=r['fate'])
    for k, w in W.items():
        h, _ = np.histogram(-r['y'][m], bins=edges, weights=w)
        out[k] = (h / h.sum()).tolist() if h.sum() > 0 else h.tolist()
    CACHE.mkdir(exist_ok=True); json.dump(out, open(f, 'w'))
    return out


def stats(run, kind, y, cov, dep, a, b, flip):
    """one run against one pass's cards: unaligned (as simulated, towards the side the cards shifted) and aligned (moved to the cards' centre)"""
    yy = np.array(run['y']) * (-1.0 if flip else 1.0); cc = np.array(run[kind]); vv = np.array(run['vol_remaining'])
    o = np.argsort(yy); yy, cc, vv = yy[o], cc[o], vv[o]
    at = lambda v, shift=0.0: np.array([v[(yy + shift >= s - 1.5) & (yy + shift < s + 1.5)].sum() for s in y])
    c0 = TR.centroid(yy, cc); un = at(cc)
    shift = TR.centroid(y, cov) - (TR.centroid(y, un) if un.sum() > 0 else c0)
    al, alv = at(cc, shift), at(vv, shift); ins = (y >= a) & (y <= b); has = ~np.isnan(dep)
    return dict(centroid_m=c0, w80_m=TR.w80(yy, cc, 0.5), unaligned=dict(r=float(np.corrcoef(un, cov)[0, 1]) if un.std() > 0 else None, w80_at_stations_m=TR.w80(y, un, 3.0) if un.sum() > 0 else None,
                                                                       centre_error_m=c0 - TR.centroid(y, cov), at_stations=(un / max(un.sum(), 1e-30) * cov.sum()).tolist()),
                aligned=dict(r=float(np.corrcoef(al, cov)[0, 1]), w80_at_stations_m=TR.w80(y, al, 3.0), cv_volume_in_swath_pct=float(100 * alv[ins].std(ddof=1) / alv[ins].mean()),
                             deposition_r=float(np.corrcoef(alv[has], dep[has])[0, 1]), half_peak_width_m=TR.half_peak_width(y, alv), at_stations=(al / al.sum() * cov.sum()).tolist()))


if __name__ == '__main__':
    P, S = TR.load()
    jobs, keys = [], []
    for pid, p in P.items():
        ac = p['aircraft']
        for spec, ang, n, seed in VARIANTS[ac]:
            keys.append(f'{pid}|{spec}|{ang:g}|{n}|{seed}')
            jobs.append(dict(span=float(p['wingspan_m']), mass=TR.MASS[ac], U=float(p['speed_km_h']) / 3.6, height=float(p['flight_height_m']) - 0.6, wind_speed=float(p['weather_wind_m_s']), angle_deg=ang,
                             case=SPECTRA[ac].get(spec, spec), n_units=n, temp_C=float(p['weather_temp_C']), rh=float(p['weather_rh_pct']), flow_L_min=float(p['flow_L_min']), seed=seed, key=keys[-1]))
    print(len(jobs), 'runs', flush=True)
    runs = dict(zip(keys, run_cases(one, jobs, progress=lambda k, n: print(f'  {k}/{n}', flush=True) if k % 4 == 0 else None)))
    out = dict(plan=PLAN, model=PC.describe(), spectra={c: {k: v for k, v in spectrum(c).items() if k.startswith('Dv')} for c in ('W72', 'W73', 'W74', 'W76', 'W78')}, passes={}, runs=runs)
    for pid, p in P.items():
        st = S[pid]; y, cov, dep = st[:, 0], st[:, 1], st[:, 2]; ac = p['aircraft']
        a, b = float(p['deposition_swath_start_m']), float(p['deposition_swath_end_m'])
        meas = dict(centroid_m=TR.centroid(y, cov), w80_m=TR.w80(y, cov, 3.0), swath_interval_m=[a, b], deposition_cv_pct=float(p['recomputed_deposition_cv_pct']), half_peak_width_paper_m=float(p['deposition_swath_width_m']))
        flip = meas['centroid_m'] < 0
        R = dict(aircraft=ac, wind_m_s=float(p['weather_wind_m_s']), stations=y.tolist(), coverage=cov.tolist(), deposition=[None if np.isnan(d) else float(d) for d in dep], measured=meas,
                 spectra=SPECTRA[ac], model={})
        for spec, ang, n, seed in VARIANTS[ac]:
            k = f'{spec}|{ang:g}|{n}|{seed}'; run = runs[f'{pid}|{k}']
            R['model'][k] = dict({kind: stats(run, kind, y, cov, dep, a, b, flip) for kind in ('cov_usda', 'cov_hill', 'vol_remaining', 'cov_legacy')},
                                 landed_tracer_share=run['landed_tracer_share'], liquid_left_share=run['liquid_left_share'], fate_sum=float(sum(run['fate'].values())))
        out['passes'][pid] = R
    ids = list(P); meas = {i: out['passes'][i]['measured'] for i in ids}
    five = ['M18B_1', 'M18B_2', 'M18B_3', 'M18B_4', 'T510G_1']
    reach = {i: abs(out['passes'][i]['model'][f"{FINEST[P[i]['aircraft']]}|15|10|1"]['cov_usda']['centroid_m']) for i in five}

    def marks(case, kind='cov_usda'):
        """the five marks of chapter 28c for one case (spectrum|angle|heads|seed) and one stain rule"""
        q = {i: out['passes'][i]['model'][case][kind] for i in ids}
        s1 = [abs(q[i]['w80_m'] / meas[i]['w80_m'] - 1) <= 0.30 for i in ids]
        s1s = [abs(q[i]['unaligned']['w80_at_stations_m'] / meas[i]['w80_m'] - 1) <= 0.30 for i in ids]
        ratio = lambda f: np.mean([f(i) for i in ids if i.startswith('T510G')]) / np.mean([f(i) for i in ids if i.startswith('M18B')])
        rm, rc = float(ratio(lambda i: q[i]['w80_m'])), float(ratio(lambda i: meas[i]['w80_m']))
        s3 = [abs(meas[i]['centroid_m']) <= reach[i] for i in five]
        s5 = [0.5 <= q[i]['aligned']['cv_volume_in_swath_pct'] / meas[i]['deposition_cv_pct'] <= 2.0 for i in ids]
        r_al, r_un = float(np.median([q[i]['aligned']['r'] for i in ids])), float(np.median([q[i]['unaligned']['r'] for i in ids]))
        return dict(S1_width_full_profile=int(sum(s1)), S1_width_at_stations=int(sum(s1s)), S1_by_pass=dict(zip(ids, map(bool, s1))), S2_ratio_model=rm, S2_ratio_cards=rc, S3_within_reach=int(sum(s3)),
                    S4_aligned_r_median=r_al, unaligned_r_median=r_un, S5_within_factor_two=int(sum(s5)), median_w80_m=float(np.median([q[i]['w80_m'] for i in ids])),
                    met=dict(S1_width=bool(sum(s1) >= 6), S2_two_aircraft=bool(abs(rm / rc - 1) <= 0.25), S3_displacement=bool(sum(s3) >= 4), S4_shape=bool(r_al >= 0.6), S5_uniformity=bool(sum(s5) >= 5)))

    common = [k for k in out['passes'][ids[0]]['model'] if all(k in out['passes'][i]['model'] for i in ids)]
    out['cases'] = {k: {kind: marks(k, kind) for kind in ('cov_usda', 'cov_hill', 'vol_remaining', 'cov_legacy')} for k in common}
    out['S3_reach_m'] = reach; out['cards_median_w80_m'] = float(np.median([meas[i]['w80_m'] for i in ids]))
    out['thrush_layout'] = {i: {k: out['passes'][i]['model'][k]['cov_usda']['w80_m'] for k in out['passes'][i]['model'] if 'king' in k or k in ('primary|7.5|10|1', 'rr28c|7.5|10|1')} for i in ids if i.startswith('T510G')}
    json.dump(out, open(WR / 'chap28cR_results.json', 'w'))
    print('cards: median W80 %.1f m' % out['cards_median_w80_m'])
    print('%-22s %-14s  S1 full  at stations  median W80   S2 model/cards   S3   S4 r aligned  r as simulated  S5' % ('case', 'stain rule'))
    for k in common:
        for kind in ('cov_usda', 'cov_hill', 'vol_remaining', 'cov_legacy'):
            m = out['cases'][k][kind]
            print('%-22s %-14s  %d/8      %d/8          %6.1f       %.2f / %.2f      %d/5  %.2f          %.2f            %d/8' % (k, kind, m['S1_width_full_profile'], m['S1_width_at_stations'], m['median_w80_m'], m['S2_ratio_model'],
                                                                                                                        m['S2_ratio_cards'], m['S3_within_reach'], m['S4_aligned_r_median'], m['unaligned_r_median'], m['S5_within_factor_two']))
    for i in ids:
        M = out['passes'][i]['model']
        print(i, 'cards W80 %.1f c %+.1f |' % (meas[i]['w80_m'], meas[i]['centroid_m']), {k: round(v['cov_usda']['w80_m'], 1) for k, v in M.items()}, '| liquid left', round(M[PRIMARY]['liquid_left_share'], 2), 'fate sum', round(M[PRIMARY]['fate_sum'], 4))
    PRIM = 'rr28c|7.5|10|1'

    fig, ax = plt.subplots(2, 4, figsize=(19, 8.5))
    for a_, i in zip(ax.ravel(), ids):
        R = out['passes'][i]; y = np.array(R['stations']); q = R['model'][PRIM]['cov_usda']; q2 = R['model'][PRIMARY]['cov_usda']
        a_.bar(y, R['coverage'], width=2.2, color='0.75', label='cards: coverage (%)')
        a_.plot(y, q['aligned']['at_stations'], 'o-', ms=3, lw=1.5, color='tab:blue', label='stain rule repaired, inputs of 28c (moved to the cards\' centre)')
        a_.plot(y, q['unaligned']['at_stations'], ':', lw=1.3, color='tab:blue', label='the same, as simulated')
        a_.plot(y, q2['aligned']['at_stations'], '-', lw=1.1, color='tab:green', label=f"measured spectrum {R['spectra']['primary']}")
        a_.plot(y, R['model'][PRIM]['cov_legacy']['aligned']['at_stations'], '-', lw=0.9, color='tab:red', label='the stand-in of chapter 28c')
        a_.set_title(f"{i.replace('_', ' pass ')}: wind {R['wind_m_s']} m/s · W80 {R['measured']['w80_m']:.0f} m cards, {q['w80_m']:.0f} m model · r {q['aligned']['r']:.2f} aligned, {q['unaligned']['r']:.2f} as simulated", fontsize=8.5)
        a_.grid(alpha=.3); a_.set_xlabel('across the flight line (m)')
        if i == ids[0]: a_.legend(fontsize=6.5)
    fig.suptitle('Chapter 28c-R: card coverage across the flight line, eight passes (Zhang et al. 2015); stains from the drops as they land, drop sizes from the USDA atomizer tests', fontsize=11)
    fig.tight_layout(); fig.savefig(WR / 'chap28cR_patterns.png', dpi=110)
