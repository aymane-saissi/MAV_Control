"""The Aeris pilot: a spray-job log in, the job report of chapters 34 to 36-R out.

    read_log(text)            a CSV as text -> the track the pipeline needs
    run(T, span, known, ...)  -> numbers, lists and three pictures

Nothing is written to disk. Positions given as latitude and longitude are
turned into metres from the first point and the originals are dropped.
"""
import os, sys, io, csv, json, base64
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1] / 'mavsim_python'
sys.path.insert(0, os.fspath(ROOT))
from water_release import job_report as JR, job_report_h as JH, boom_family as BF

WR = ROOT / 'water_release'
MAX_ROWS, MAX_SPRAY_ROWS, MAX_CELLS, SIDEWAYS_M = 80000, 25000, 450000, 15.0
_FAM = {}
# what a visitor may fill in: form name -> (input of the fast model, label, unit)
KNOWN = dict(wind_speed=('wind_speed_m_s', 'wind speed', 'm/s'), height=('release_height_m', 'height of the boom above the crop', 'm'), drop_size=('median_drop_size_um', 'median drop size (Dv50)', 'µm'),
             boom_share=('boom_share_of_span', 'boom length as a share of the wing span', ''), pressure=('nozzle_pressure_kPa', 'nozzle pressure', 'kPa'), deflection=('nozzle_deflection_deg', 'nozzle deflection', 'degrees'),
             mass=('mass_kg', 'aircraft weight while spraying', 'kg'), humidity=('relative_humidity_pct', 'relative humidity', '%'), temperature=('temperature_C', 'temperature', '°C'))
PLAIN = dict(wing_span_m='wing span (m)', mass_kg='aircraft weight (kg)', speed_over_the_ground_m_s='speed over the ground (m/s)', release_height_m='height above the crop (m)', wind_speed_m_s='wind speed (m/s)', median_drop_size_um='median drop size (µm)',
             spectrum_spread='spread of drop sizes (Dv90/Dv10)', boom_share_of_span='boom length / wing span', nozzle_pressure_kPa='nozzle pressure (kPa)', nozzle_deflection_deg='nozzle deflection (degrees)', relative_humidity_pct='relative humidity (%)',
             temperature_C='temperature (°C)', wind_blows_towards_deg='wind direction')


class LogError(ValueError):
    """something about the file a visitor can put right"""


def family():
    if not _FAM: _FAM.update(fam=BF.load(WR / 'chap35_surrogate.json'), prior=json.load(open(WR / 'chap28b_results.json'))['refit_on_2018']['parameters'])
    return _FAM['fam'], _FAM['prior']


def read_log(text, lane_spacing=None):
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows: raise LogError('The file has no rows.')
    if len(rows) > MAX_ROWS: raise LogError(f'The file has {len(rows)} rows; this pilot takes up to {MAX_ROWS}.')
    head = {k.strip().lower(): k for k in rows[0] if k}
    def col(name, needed=True):
        if name not in head:
            if needed: raise LogError(f"The file needs a column called '{name}'. It has: {', '.join(sorted(head))}.")
            return None
        try: return np.array([float(r[head[name]]) if r[head[name]] not in ('', None) else np.nan for r in rows])
        except ValueError: raise LogError(f"Column '{name}' holds something that is not a number.")
    t = col('t'); on = col('spray')
    if 'x' in head and 'y' in head: x, y, north_up = col('x'), col('y'), False
    elif 'lat' in head and 'lon' in head:
        lat, lon = col('lat'), col('lon'); x = 6371000.0 * np.radians(lon - lon[0]) * np.cos(np.radians(lat[0])); y = 6371000.0 * np.radians(lat - lat[0]); north_up = True
    else: raise LogError("The file needs positions: columns 'x' and 'y' in metres, or 'lat' and 'lon' in degrees.")
    if np.any(~np.isfinite(t)) or np.any(~np.isfinite(x)) or np.any(~np.isfinite(y)): raise LogError('Time and position must be filled in on every row.')
    if np.any(np.diff(t) < 0): raise LogError("Column 't' must not go backwards.")
    on = (np.nan_to_num(on) > 0.5).astype(float)
    if on.sum() < 20: raise LogError("Fewer than 20 rows have 'spray' set to 1.")
    if on.sum() > MAX_SPRAY_ROWS: raise LogError(f'{int(on.sum())} rows are spraying; this pilot takes up to {MAX_SPRAY_ROWS}.')
    v = col('speed', False)
    if v is None:
        dt = np.gradient(t); dt[dt <= 0] = np.nan; v = np.nan_to_num(np.hypot(np.gradient(x), np.gradient(y)) / dt, nan=0.0)
    T = dict(t=t, x=x, y=y, v=np.nan_to_num(v), on=on); asked, rep = col('flow_asked', False), col('flow_reported', False)
    if asked is not None and rep is not None: T['required'], T['applied'] = np.nan_to_num(asked), np.nan_to_num(rep)
    runs, s = [], None
    for i in range(len(on)):
        brk = i > 0 and t[i] - t[i - 1] > 2.0
        if on[i] and (s is None or brk):
            if s is not None and i - 1 > s: runs.append((s, i - 1))
            s = i
        elif not on[i] and s is not None:
            if i - 1 > s: runs.append((s, i - 1))
            s = None
    if s is not None and len(on) - 1 > s: runs.append((s, len(on) - 1))
    runs = [(a, b) for a, b in runs if np.hypot(x[b] - x[a], y[b] - y[a]) > 30.0]
    if len(runs) < 2: raise LogError('Fewer than two spray runs longer than 30 m were found.')
    T['runs'] = runs; T['width'] = 20.0; T['north_up'] = north_up
    if lane_spacing: T['width'] = float(lane_spacing)
    else:
        J = JR.Job(T, cell=8.0, reach=10.0); wm = sorted(float(np.mean([J.runs[j]['w_mean'] for j in ln])) for ln in J.lanes()); gaps = np.diff(wm)
        if len(gaps): T['width'] = float(np.clip(np.median(gaps), 8.0, 40.0))
    return T


def cell_size(T):
    on = np.concatenate([np.arange(a, b + 1) for a, b in T['runs']]); w, h = np.ptp(T['x'][on]) + 2 * JH.REACH, np.ptp(T['y'][on]) + 2 * JH.REACH
    for c in (3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0):
        if 2.0 * w * h / c ** 2 <= MAX_CELLS: return c                      # the grid follows the lanes, so allow for a turned box
    raise LogError('The job covers too large an area for this pilot.')


def png(draw):
    fig, ax = plt.subplots(figsize=(9.2, 4.6)); draw(fig, ax); fig.tight_layout(); b = io.BytesIO(); fig.savefig(b, format='png', dpi=95); plt.close(fig)
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


def footprint(res, t_start):
    """for a spray window listed for its flow: the extra under-dosed ground near its run, against the same flight with the flow asked for (chapter 36-R)"""
    J = res['job']; T = J.T; j = next((i for i, r in enumerate(J.runs) if T['t'][r['rows']].min() - 1.0 <= t_start <= T['t'][r['rows']].max() + 1.0), None)
    if j is None: return None
    r = J.runs[j]; args = (J, res['angles'], res['sides'], res['pattern_of'], res['landed'], res['shift']); Ma = JH.maps(*args, only=[j]); q = r['q_cell']; r['q_cell'] = r['qr_cell']; Mr = JH.maps(*args, only=[j]); r['q_cell'] = q
    band = np.abs(r['cross']) <= 25.0; cell = np.unique(r['iw'][band] * J.nu + r['iu'][band]); iw, iu = cell // J.nu, cell % J.nu; ok = J.treated[iw, iu]; iw, iu = iw[ok], iu[ok]; tg = J.target[iw, iu]
    M = res['maps'][:, iw, iu]; extra = (np.sum(M / tg < JR.LOW, 1) - np.sum((M - Ma[:, iw, iu] + Mr[:, iw, iu]) / tg < JR.LOW, 1)) * J.cell ** 2
    return dict(run=r['k'] + 1, extra_m2=[float(x) for x in np.quantile(extra, [0.05, 0.5, 0.95])], draws_with_more=int(np.sum(extra > 0)), draws=len(extra))


def run(T, span, known=None, count_gaps_as_field=False, wind_from_deg=None, wind_from_pm=20.0, seed=0):
    """known: input of the fast model -> (low, high). wind_from_deg: compass direction the wind comes from (only where north is up: a file with lat and lon)."""
    fam, prior = family(); on = T['on'] == 1; given = dict(wing_span_m=(float(span), 'recorded'), speed_over_the_ground_m_s=(float(np.quantile(T['v'][on], 0.05)), float(np.quantile(T['v'][on], 0.95)), 'recorded'))
    for name, (lo, hi) in (known or {}).items(): given[name] = (float(lo), float(hi), 'recorded')
    if wind_from_deg is not None:
        to = 90.0 - (float(wind_from_deg) + 180.0); given[JH.WIND] = (to - wind_from_pm, to + wind_from_pm, 'recorded')
    res = JH.run_job(T, fam, JH.sheet(fam, **given), prior, shift_half=SIDEWAYS_M, cell=cell_size(T), field='rule' if count_gaps_as_field else None, seed=seed)
    J, S, R, ok = res['job'], res['summary'], res['summary']['ratio'], res['assessed']; ext = [0, J.nu * J.cell, 0, J.nw * J.cell]; rel = res['ledger'][0]['released']
    f = np.stack([np.mean(R < JR.LOW, 0), np.mean((R >= JR.LOW) & (R <= JR.HIGH), 0), np.mean(R > JR.HIGH, 0)]); agree = np.where(ok, f.max(0), np.nan)
    uu, ww = np.where(ok.any(0))[0], np.where(ok.any(1))[0]; xl, yl = (max(uu[0] * J.cell - 60, 0), (uu[-1] + 1) * J.cell + 60), (max(ww[0] * J.cell - 60, 0), (ww[-1] + 1) * J.cell + 60)
    def picture(v, cmap, lo, hi, label):
        def draw(fig, ax):
            im = ax.imshow(np.where(ok, v, np.nan), origin='lower', extent=ext, cmap=cmap, vmin=lo, vmax=hi, aspect='equal', interpolation='nearest'); ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_xlabel('along the lanes (m)'); ax.set_ylabel('across the lanes (m)'); fig.colorbar(im, ax=ax, shrink=0.8, label=label)
        return png(draw)
    q = lambda key: [float(x) / rel for x in np.quantile([l[key] for l in res['ledger']], [0.05, 0.5, 0.95])]
    flow = None
    if res['flow']:
        flow = dict(checked=len(res['flow']['windows']), listed=[dict(window=m['window'], t_start=m['t_start'], what=m['flags'], footprint=footprint(res, m['t_start']) if k < 3 else None) for k, m in enumerate(res['flow']['listed'][:8])])
    sheet = [dict(name=PLAIN.get(k, k), low=a, high=b, status=st, wind=k == JH.WIND) for k, (a, b, st) in res['sheet'].items()]
    return dict(area_ha=res['area_ha'], lanes=len(J.lanes()), runs=len(J.runs), lane_spacing_m=res['usual_spacing_m'], cell_m=J.cell, draws=len(R), has_flow=res['unit'] == 'L', released_L=rel if res['unit'] == 'L' else None,
                sheet=sheet, assumed=sum(s['status'] == 'assumed' for s in sheet), inputs=len(sheet), cut=res['cut'], pattern_width_m=res['widths_m'], share_under=res['share_under'], share_over=res['share_over'], mean_agreement=float(np.nanmean(agree)),
                ledger=dict(on_field=q('product_on_the_treated_area'), outside=q('within_250_m_outside_it'), not_landed=q('not_landed_within_600_m')), lane_gaps=res['lane_gaps'][:10], field_added_ha=float(res['field_added'].sum() * J.cell ** 2 / 1e4), log=res['log'], flow=flow,
                pictures=dict(median=picture(S['median'], 'RdYlGn', 0.4, 1.6, 'dose reaching the ground / dose asked for (middle draw)'), under=picture(S['p_under'], 'Reds', 0.0, 1.0, 'share of draws with less than 70 % of the dose'),
                              agreement=picture(agree, 'viridis', 1 / 3, 1.0, 'how far the draws agree on the cell (1 = all agree)')))
