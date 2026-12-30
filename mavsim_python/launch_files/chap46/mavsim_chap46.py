"""
mavsim_python
    - Chapter 46: a replay world made of real things

    Starts the Aeris pilot site on this machine and opens the 3D replay
    of a job in the browser. The interactive 3D demonstration is the
    workspace.

    The world round the job is still invented, and the caption says so,
    but it is no longer drawn by rule. It is made of scanned ground and
    building materials, a photographed sky that also lights the scene,
    and real trees, shrubs and crop plants photographed from six sides
    and drawn on crossed cards. All of it is CC0 from Poly Haven, stored
    in pilot/static/world (listed in ASSETS.md); nothing is fetched.

    The track, the dose map and its colours, and the drops' positions
    are the review's own and are not touched. In the 3D view the real
    plants standing on sprayed ground are tinted by the map; the Map
    pane shows the map exactly.

    JOB chooses the job: 'sample', 'windy' or 'recorder'.
    WORLD: 'real' asks for the scanned world whatever the machine;
    'auto' lets the page decide from its first frames (a machine that
    cannot keep about 18 frames a second keeps the drawn world of
    chapter 45); 'drawn' refuses it.
    Press 3D, then Free, and look round with the mouse.
    Stop with Ctrl-C. Nothing is written to disk.
    See water_release/chap46_report.md.
"""
import os, sys, threading, time, webbrowser
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).resolve().parents[1] / 'chap43'))
from mavsim_chap43 import upload, PILOT

JOB = 'sample'            # 'sample', 'windy' or 'recorder'
WORLD = 'real'            # 'real', 'auto' or 'drawn'
PORT = 8046

if __name__ == '__main__':
    sys.path.insert(0, os.fspath(PILOT))
    import app as web
    url = f"http://127.0.0.1:{PORT}{upload(web.app.test_client(), JOB)}{dict(real='?full', auto='', drawn='?plain')[WORLD]}"; print('Aeris pilot at', url)
    threading.Thread(target=lambda: (time.sleep(1.5), webbrowser.open(url)), daemon=True).start()
    web.app.run(port=PORT)
