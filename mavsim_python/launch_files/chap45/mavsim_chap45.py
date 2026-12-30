"""
mavsim_python
    - Chapter 45: the farm world of the site's replay, in detail

    Starts the Aeris pilot site on this machine and opens the 3D replay
    of a job in the browser. The interactive 3D demonstration is the
    workspace.

    The track, the dose map and the drops behind the aircraft are the
    review's own (chapters 36-R, 41, 43). Everything round them is made
    up in code, and the caption says so: crop rows worked out for every
    pixel, wheelings and a headland; fields of other crops, stubble,
    ploughed soil and mown grass; hedges of uneven height; broadleaves,
    conifers and rows of poplars; small woods; a stream; tracks and a
    road with poles and wires; two farms with barns, sheds, silos and a
    house; hills on the horizon. Nothing is fetched: a customer's field
    is never looked up anywhere.

    JOB chooses the job:
      'sample'       the sample job
      'windy'        the same with the wind stated as 6 m/s
      'recorder'     the sample job at 30 m/s: a recorder-only review,
                     with the same world and no drops

    FULL keeps the shadows and the sharpness on a slow machine (without
    it the page lightens itself after a few seconds if it cannot keep
    about 18 frames a second).
    Press 3D, then Free, and look round with the mouse.
    Stop with Ctrl-C. Nothing is written to disk.
    See water_release/chap45_report.md.
"""
import os, sys, threading, time, webbrowser
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).resolve().parents[1] / 'chap43'))
from mavsim_chap43 import upload, PILOT

JOB = 'sample'            # 'sample', 'windy' or 'recorder'
FULL = True
PORT = 8045

if __name__ == '__main__':
    sys.path.insert(0, os.fspath(PILOT))
    import app as web
    url = f"http://127.0.0.1:{PORT}{upload(web.app.test_client(), JOB)}{'?full' if FULL else ''}"; print('Aeris pilot at', url)
    threading.Thread(target=lambda: (time.sleep(1.5), webbrowser.open(url)), daemon=True).start()
    web.app.run(port=PORT)
