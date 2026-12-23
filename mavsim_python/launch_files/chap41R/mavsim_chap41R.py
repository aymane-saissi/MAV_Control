"""
mavsim_python
    - Chapter 41-R: six failures found by review, and the review without 3D

    Starts the Aeris pilot site on this machine, uploads one of the
    cases the review found wrong, and opens it in the browser. The
    interactive 3D replay is the workspace.

    CASE chooses the file:
      'all_zero'     the sample job with every reported flow zero: the
                     review opens by saying that no run reports flow
      'all_blank'    the same with every reading blank
      'three_runs'   three runs, the second with no flow: listed, and
                     the review says the usual flow could not be learned
      'two_fast'     two runs flown too fast for the spray model: in
                     "Where the product went" the product landing there
                     is its own part, not "outside the field"
      'only_spraying' the file with every row between passes removed,
                     at 30 m/s: the litres released are right
    WITHOUT_3D = True opens the upload page for browsers without 3D
    graphics instead; choose a file there and the written report opens,
    with the verdict buttons and the pilot record at its foot.

    Stop with Ctrl-C. Nothing is written to disk.
    See water_release/chap41R_report.md.
"""
import io, os, sys, threading, time, webbrowser
from pathlib import Path
PILOT = Path(__file__).resolve().parents[3] / 'pilot'
sys.path.insert(0, os.fspath(PILOT))

CASE = 'all_zero'         # see above
WITHOUT_3D = False
PORT = 8042


def case_text(case='all_zero'):
    """the file that is uploaded"""
    import check_41r as Q, engine
    B = Q.BODY; R = engine.read_log(Q.SAMPLE)['runs']
    if case == 'all_zero': return Q.text([r[:6] + ['0'] for r in B])
    if case == 'all_blank': return Q.text([r[:6] + [''] for r in B])
    if case == 'three_runs': return Q.text([(r[:6] + ['0']) if R[1][0] <= i <= R[1][1] else r for i, r in enumerate(B) if i <= R[2][1] + 10])
    if case == 'two_fast': return Q.CF.partly_fast()
    if case == 'only_spraying': return Q.text(Q.slow([r for r in B if r[4] == '1']))
    raise SystemExit(f'no such case: {case}')


if __name__ == '__main__':
    import app as web
    where = '/upload' if WITHOUT_3D else web.app.test_client().post('/run', data=dict(span='15.9', log=(io.BytesIO(case_text(CASE).encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']
    url = f'http://127.0.0.1:{PORT}{where}'; print('Aeris pilot at', url)
    threading.Thread(target=lambda: (time.sleep(1.5), webbrowser.open(url)), daemon=True).start()
    web.app.run(port=PORT)
