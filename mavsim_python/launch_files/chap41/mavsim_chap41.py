"""
mavsim_python
    - Chapter 41: a review without the spray model

    Starts the Aeris pilot site on this machine, uploads a job the
    spray model does not cover, and opens its workspace in the browser.
    The interactive 3D replay is the workspace.

    JOB chooses the job:
      'small_slow'   a made-up job at the scale of a drone: 14 lanes 5 m
                     apart, flown at 5 m/s, one lane left out and one
                     run with 3 s at half flow
      'slowed'       the sample job with time stretched: about 30 m/s,
                     as a helicopter might fly it
      'sample'       the sample job at its own speed, for comparison:
                     the full review, with the coverage map

    In a flow-only review the badge reads RECORDER ONLY, the ground is
    coloured by flow reported over flow asked for, and the right-hand
    panel says why there is no coverage map. Flow faults and lane gaps
    are found as before.

    Stop with Ctrl-C. Nothing is written to disk.
    See water_release/chap41_report.md.
"""
import io, os, sys, threading, time, webbrowser
from pathlib import Path
PILOT = Path(__file__).resolve().parents[3] / 'pilot'
sys.path.insert(0, os.fspath(PILOT))

JOB = 'small_slow'        # 'small_slow', 'slowed' or 'sample'
PORT = 8041


def job_text(job='small_slow'):
    """the file that is uploaded"""
    import check_flow_only as CF
    return dict(small_slow=CF.small_slow_job, slowed=CF.slowed, sample=lambda: CF.SAMPLE)[job]()


if __name__ == '__main__':
    import app as web
    where = web.app.test_client().post('/run', data=dict(span='15.9', log=(io.BytesIO(job_text(JOB).encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']
    url = f'http://127.0.0.1:{PORT}{where}'; print('Aeris pilot at', url)
    threading.Thread(target=lambda: (time.sleep(1.5), webbrowser.open(url)), daemon=True).start()
    web.app.run(port=PORT)
