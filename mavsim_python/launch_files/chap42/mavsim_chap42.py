"""
mavsim_python
    - Chapter 42: what a recorder can show

    A made-up spray job in continuous time, with one fault in one run,
    read by a recorder of your choosing and opened in the Aeris pilot
    site on this machine. The interactive 3D replay is the workspace;
    the timeline under it shows the readings the recorder kept.

    The terminal says two things, which are not the same:
      in the record   could a detector that knew the fault-free
                      readings see the fault at all?
      listed          did the flow check list the run?

    FAULT, SIZE      the fault (water_release/recorder_bench.py):
                     'swing_pct_period_2s' 10 20 40, 'stop_for_s' 0.25 to 2,
                     'steady_loss_pct' 5 to 25, 'opens_late_s',
                     'shuts_early_s', 'half_flow_for_s', 'ramp_down_to_pct',
                     'swing_40pct_period_s' 1 or 4
    INTERVAL_S       0.1, 0.2, 0.4 or 1.0 seconds between readings
    READING          'sampled' (the flow at that instant) or 'averaged'
                     (its mean since the last reading)
    PHASE_DEG        for swings: the phase of the swing at the first
                     spraying reading; None for a random one. At one
                     reading a second, 0 hides a 2 s swing completely
                     and 90 shows it in full.
    JITTER, LOST_ROWS, NOISE   the recorder's faults of its own

    As delivered: a 40 % swing read once a second at phase 0, which is
    how chapter 38 planted it. It is not in the record. Set PHASE_DEG
    to 90 and it is listed.

    Stop with Ctrl-C. Nothing is written to disk.
    See water_release/chap42_report.md.
"""
import io, os, sys, threading, time, webbrowser
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; PILOT = ROOT.parent / 'pilot'
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(PILOT))
import numpy as np
from water_release import flow_check_r as FR, recorder_bench as RB

FAULT, SIZE = 'swing_pct_period_2s', 40
RUN = 8                   # the spray run the fault goes into (1 to 20)
INTERVAL_S = 1.0
READING = 'sampled'       # or 'averaged'
PHASE_DEG = 0.0           # None for random
JITTER, LOST_ROWS, NOISE = 0.0, 0.0, 0.015
JOB = 3                   # which made-up job
PORT = 8043


def made(fault=FAULT, size=SIZE, run=RUN, dt=INTERVAL_S, reading=READING, phase_deg=PHASE_DEG, jitter=JITTER, lost=LOST_ROWS, noise=NOISE, job_seed=JOB):
    """the job, the record without and with the fault, and the two answers"""
    job = RB.truth_job(job_seed); k = run - 1; rec = dict(jitter=jitter, missing=lost, noise=noise); clean = RB.record(job, dt, reading, seed=job_seed, **rec)
    m = (clean['k'] == k) & (clean['on'] == 1); first = clean['t'][m][0]; g = np.random.default_rng(42)
    phase = None if phase_deg is None else np.radians(phase_deg) - 2 * np.pi * (first - job['runs'][k]['ta']) / (2.0 if fault == 'swing_pct_period_2s' else float(size))
    f = RB.plant(job, k, fault, size, g, phase); T = RB.record(job, dt, reading, seed=job_seed, fault=f, **rec)
    return job, clean, T, RB.in_the_record(job, clean, T, k, noise), k in RB.listed_runs(job, T, FR.check)


def as_csv(T):
    rows = ['t,x,y,speed,spray,flow_asked,flow_reported']
    for t, x, y, on, a, r in zip(T['t'], T['x'], T['y'], T['on'], T['required'], T['applied']): rows.append(f'{t:.3f},{x:.2f},{y:.2f},{60.0 if on else 20.0:.1f},{int(on)},{a:.2f},{r:.2f}')
    return '\n'.join(rows) + '\n'


if __name__ == '__main__':
    job, clean, T, seen, listed = made()
    print(f"{FAULT} = {SIZE} in run {RUN}, read every {INTERVAL_S:g} s ({READING})" + ('' if PHASE_DEG is None or not FAULT.startswith('swing') else f', phase {PHASE_DEG:g} degrees at the first reading'))
    print(f"  in the record: {'yes' if seen else 'NO'}\n  listed by the flow check: {'yes' if listed else 'NO'}")
    import app as web
    where = web.app.test_client().post('/run', data=dict(span='15.9', lane_spacing='20', log=(io.BytesIO(as_csv(T).encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']
    url = f'http://127.0.0.1:{PORT}{where}'; print('Aeris pilot at', url)
    threading.Thread(target=lambda: (time.sleep(1.5), webbrowser.open(url)), daemon=True).start()
    web.app.run(port=PORT)
