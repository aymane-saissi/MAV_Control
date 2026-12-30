"""
mavsim_python
    - Chapter 43: the spray in the replay is the spray model's own,
      in a farm world

    Starts the Aeris pilot site on this machine and opens the 3D replay
    of a job in the browser. The interactive 3D demonstration is the
    workspace.

    What is drawn behind the aircraft is no longer a decoration. Each
    white point is a drop out of one run of the spray model
    (water_release/spray_boom.py) at the middle of every input's range,
    placed where the model put a drop of that age. Fewer are drawn where
    the recorder reported less flow, none where it reported none.

    JOB chooses the job:
      'sample'       the sample job: wind direction not recorded, so the
                     drops are drawn for a wind across the lanes
      'windy'        the same job with the wind stated as 6 m/s: the
                     drops are carried further
      'calm'         the same with 1 m/s
      'recorder'     the sample job at 30 m/s: the spray model does not
                     cover it, so no drops are drawn at all

    The fields, hedges, trees, tracks, farmyard, sky and aircraft are
    made up in code; nothing is fetched and nothing is the real place.

    FULL keeps the shadows on even on a slow machine.
    Stop with Ctrl-C. Nothing is written to disk.
    See water_release/chap43_report.md.
"""
import io, os, sys, threading, time, webbrowser
from pathlib import Path
PILOT = Path(__file__).resolve().parents[3] / 'pilot'
sys.path.insert(0, os.fspath(PILOT))

JOB = 'sample'            # 'sample', 'windy', 'calm' or 'recorder'
FULL = True
PORT = 8043


def upload(c, job='sample'):
    """the address of the job's workspace on the site"""
    import check_flow_only as CF
    if job == 'sample': return '/job/sample'
    text, more = (CF.slowed(), {}) if job == 'recorder' else (CF.SAMPLE, {'wind_speed': dict(windy='6', calm='1')[job], 'wind_speed_pm': '0'})
    return c.post('/run', data=dict(span='15.9', log=(io.BytesIO(text.encode()), 'job.csv'), **more), content_type='multipart/form-data').headers['Location']


if __name__ == '__main__':
    import app as web
    url = f"http://127.0.0.1:{PORT}{upload(web.app.test_client(), JOB)}{'?full' if FULL else ''}"; print('Aeris pilot at', url)
    threading.Thread(target=lambda: (time.sleep(1.5), webbrowser.open(url)), daemon=True).start()
    web.app.run(port=PORT)
