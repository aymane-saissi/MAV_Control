"""
mavsim_python
    - Chapter 40: the commercial pilot, as an operator would meet it

    Starts the Aeris pilot site on this machine and opens it in the
    browser. The interactive 3D replay is the site's workspace.

    OPEN chooses where the browser lands:
      'pilot'      the part of the main page that says what a pilot involves
      'sample'     the workspace on the made-up sample job: give each
                   finding a verdict, then "Pilot record"
      'foreign'    the same job written the way another recorder might
                   export it (semicolons, decimal commas, mph, gallons
                   a minute, feet, on/off words), uploaded for you;
                   "How your file was read" is on the left, under the
                   inputs
    LAYOUT picks the file for 'foreign' from pilot/check_pilot.py's
    twelve, or 'everything_at_once'.

    Stop with Ctrl-C. Nothing is written to disk.
    See water_release/chap40_report.md.
"""
import io, os, sys, threading, time, webbrowser
from pathlib import Path
PILOT = Path(__file__).resolve().parents[3] / 'pilot'
sys.path.insert(0, os.fspath(PILOT))

OPEN = 'foreign'          # 'pilot', 'sample' or 'foreign'
LAYOUT = 'everything_at_once'
PORT = 8040


def foreign(layout='everything_at_once'):
    """the sample job as another recorder might write it"""
    import check_pilot as CP
    if layout != 'everything_at_once': return CP.layouts()[layout]
    return CP.layout(['Time', 'Easting (ft)', 'Northing (ft)', 'Ground Speed (mph)', 'Boom State', 'Flow Target [gal/min]', 'Flow Actual [gal/min]'],
                     lambda t, x, y, v, on, a, r: [f'{t:.2f}', f'{x / 0.3048:.3f}', f'{y / 0.3048:.3f}', f'{v / 0.44704:.4f}', 'on' if on else 'off', '' if a is None else f'{a / 3.785411784:.5f}', '' if r is None else f'{r / 3.785411784:.5f}'], ';', True)


if __name__ == '__main__':
    import app as web
    where = '/#pilot'
    if OPEN == 'sample': where = '/job/sample'
    elif OPEN == 'foreign':
        where = web.app.test_client().post('/run', data=dict(span='15.9', log=(io.BytesIO(foreign(LAYOUT).encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']
    url = f'http://127.0.0.1:{PORT}{where}'; print('Aeris pilot at', url)
    threading.Thread(target=lambda: (time.sleep(1.5), webbrowser.open(url)), daemon=True).start()
    web.app.run(port=PORT)
