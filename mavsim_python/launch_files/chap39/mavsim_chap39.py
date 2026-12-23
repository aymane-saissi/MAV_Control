"""
mavsim_python
    - Chapter 39: three flow detectors on the same record

    A made-up spray job in continuous time, with one fault in one run,
    read by a recorder of your choosing (as in chapter 42). The
    terminal then gives the verdict of three detectors on that run:
      present   the site's check (water_release/flow_check_r.py)
      rules     hand-written rules on seven measures that keep a fault
                apart from the uncertainty of the switch time
      learned   a logistic regression on the same measures, which
                names the measures that moved it
    with their words, and whether the fault is in the record at all.

    The job is then opened in the Aeris pilot site on this machine; the
    3D replay is the workspace. The site still uses the present check,
    so what it lists is the first of the three.

    FAULT, SIZE, RUN, INTERVAL_S, READING, PHASE_DEG, JITTER, LOST_ROWS,
    NOISE, JOB: as in launch_files/chap42/mavsim_chap42.py.

    As delivered: a spray run that shuts off 1 s early, read once a
    second. It is in the record; the present check lists it about one
    time in three.

    Stop with Ctrl-C. Nothing is written to disk.
    See water_release/chap39_report.md.
"""
import io, os, sys, runpy, threading, time, webbrowser
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; PILOT = ROOT.parent / 'pilot'
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(PILOT))
from water_release import flow_check_r as FR, flow_detect as FD, recorder_bench as RB

FAULT, SIZE = 'shuts_early_s', 1
RUN = 8
INTERVAL_S = 1.0
READING = 'sampled'       # or 'averaged'
PHASE_DEG = None
JITTER, LOST_ROWS, NOISE = 0.0, 0.0, 0.015
JOB = 3
PORT = 8044
C42 = runpy.run_path(os.fspath(Path(__file__).resolve().parents[1] / 'chap42' / 'mavsim_chap42.py'), run_name='chap42')      # the job, the recorder and the CSV of chapter 42


def verdicts(T, job, run):
    """what each detector says of the run: (listed, words)"""
    m = FD.model(); M = FD.measures(T); r = job['runs'][run - 1]; out = {}
    for name, res in (('present', FR.check(T)), ('rules', FD.rules(M, m['zc'])), ('learned', FD.learned(M, m))):
        e = next((e for e in res['listed'] if e['t_start'] < r['tb'] and e['t_end'] >= r['ta']), None); out[name] = (bool(e), e['what'] if e else [])
    return out


if __name__ == '__main__':
    job, clean, T, seen, _ = C42['made'](FAULT, SIZE, RUN, INTERVAL_S, READING, PHASE_DEG, JITTER, LOST_ROWS, NOISE, JOB)
    print(f"{FAULT} = {SIZE} in run {RUN}, read every {INTERVAL_S:g} s ({READING})\n  in the record: {'yes' if seen else 'NO'}")
    for name, (listed, what) in verdicts(T, job, RUN).items(): print(f"  {name:8s} {'LISTED' if listed else 'not listed'}" + (': ' + '; '.join(what) if what else ''))
    import app as web
    where = web.app.test_client().post('/run', data=dict(span='15.9', lane_spacing='20', log=(io.BytesIO(C42['as_csv'](T).encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']
    url = f'http://127.0.0.1:{PORT}{where}'; print('Aeris pilot at', url)
    threading.Thread(target=lambda: (time.sleep(1.5), webbrowser.open(url)), daemon=True).start()
    web.app.run(port=PORT)
