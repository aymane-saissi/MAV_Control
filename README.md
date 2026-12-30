# Aeris

**Simulation of fixed-wing aircraft and of what they release: from flight
dynamics and autopilots to where a spray lands on a field, with every model
tested against published measurements and every failure recorded.**

Aeris is developed by Aymane Saissi (SaySen). It began as a working copy of
the `mavsim_python` teaching code that accompanies Beard and McLain's
*Small Unmanned Aircraft: Theory and Practice*, and has grown well beyond
it: flight-log replay, system identification, nozzle and tank models, the
physics of a liquid release, aerial spray application, fast statistical
copies of the spray model, and an automatic report for a recorded spray
job. See [Credits and licence](#credits-and-licence).

## What state it is in

Read this before anything else.

- **It is a research code, not a product.** Nothing here should be used to
  decide how to spray a field or to judge a real application.
- **The spray model has been compared with published field data and is
  wrong in known ways.** Its pattern widths are within 30 % on five to
  seven of eight field passes; its sideways carry is too small by 4 to 18 m
  on the same passes, and the cause is not established (chapters 28c-R, 36).
- **The fast models copy the spray model, faults included.** They are
  accurate copies (width within 10 % on 94 % of unseen runs); that says
  nothing about the ground.
- **Maps of recorded jobs are simulation.** For the flights in the
  repository almost nothing but track and flow was recorded, and from that
  about 2 to 3 % of a field can be classed cell by cell (chapter 36-R).
- **A blind test against field collectors has not been done.** It is
  chapter 28d, and it needs data from a partner: a flight track, a wind
  measured at the collectors, and collector readings withheld until the
  predictions are sealed. The procedure for it exists (chapters 34, 34-R).

Each chapter states what it set out to show before it ran, and reports
whether it did. Of the later chapters, many record a failure. Those are
part of the result.

## What is inside

| chapters | what |
|---|---|
| 2 to 14 | The flight simulator of the book: frames, dynamics, forces, trim, autopilot, sensors, estimation, path following, path planning, cameras. With corrections to the stall model, the gust model and the sensors. |
| 15 to 17 | Engine failure and glide, a multi-aircraft mission, a package dropped onto a moving vehicle. |
| 18, 19 | A real fixed-wing flight log imported and replayed; an airframe and its autopilot identified on some laps and checked on others. |
| 20, 21 | A spray nozzle against rig measurements; tank, nozzle and airframe coupled in the closed loop. |
| 22, 23 | Where a dropped load of water lands: fitted to drop-test tables, then predicted from physics with nothing fitted. |
| 24 to 27 | Aerial spray application: boom, drops, evaporation, wake, drift; mixed nozzles; swath and overlap; a variable-rate pass. Compared with published field studies. |
| 28 | Real recorder logs: import and replay, a flow model carried from one aircraft to another, eight field passes with rotary atomizers. |
| 29, 33, 35 | Fast copies of the spray model with error bars and a check that says when they are asked too much: rotary atomizers; then booms of hydraulic nozzles in any wind direction. |
| 30 to 32 | What a line of cards can and cannot tell; which extra measurement is worth asking for; learning an aircraft's flow from its first spray runs. |
| 34 to 36 | One run from a flight log to a deposit map with its uncertainty and a written list of discrepancies; the sideways error; how far a whole-field map can be relied on. |

Chapters marked `-R` (30-R, 31-R, 32-R, 34-R, 36-R, 38-R, 41-R) are reruns made after
an outside review found a fault. The original chapter and its verdict are
kept; the rerun says what changed.

The full list, with the result of each chapter in a paragraph, is
[`mavsim_python/launch_files/ROADMAP.txt`](mavsim_python/launch_files/ROADMAP.txt).

## Quick start

    cd mavsim_python
    pip install numpy scipy matplotlib pyqtgraph pyqt6 pyopengl pynput pillow

    python launch_files/chap12/mavsim_chap12.py          # a path-planning simulation
    python launch_files/chap35/mavsim_chap35.py          # a recorded spray job replayed over its deposit map
    python -m pytest -q tests                            # 85 tests, about 15 seconds

Every chapter has a folder in `launch_files/` holding

- `mavsim_chapNN.py`: the interactive demonstration; its settings are at the top of the file;
- `record_chapNN_video.py`: the script that made the chapter's video (`xvfb-run -a python ... out.mp4`; needs `ffmpeg`);
- `instructions_chapNN.txt`: what it is, how to run it, what it found, its limits.

The 3D demonstrations need a display. The videos made from them are at the
top of the repository (`chapNN_*.mp4`).

## Layout

    mavsim_python/
        models, controllers, estimators, planners, message_types, parameters
                             the flight simulator
        viewers/             3D worlds and replay viewers
        flight_data/         imported flight logs and the reports of chapters 18 and 19
        water_release/       everything about what the aircraft releases:
            spray_boom.py, cloud_model.py, physics_config.py     the spray model
            surrogate.py, boom_family.py                         its fast copies
            job_report*.py                                       flight log to map and report
            chapNN_plan.json                                     what a chapter set out to show, fixed beforehand
            chapNN_results.json, chapNN_report.md, chapNN_*.png  what it found
            agri/                                                published data, transcribed, with sources
        tools/               the scripts that run each chapter's test
        tests/               regression tests, and one test per chapter holding its verdict
        launch_files/        demonstrations, video scripts, instructions, ROADMAP.txt

## How the chapters are kept honest

1. A plan (`chapNN_plan.json`) is committed before the data it will be
   judged on is opened or the runs are made. It holds the pass marks and
   what the author expected.
2. The marks are reported as met or not met. They are not moved afterwards.
3. Anything added after seeing a result is labelled as added afterwards and
   carries no mark.
4. Expectations that turned out wrong are listed in the report.
5. A fault found later is corrected in a new chapter; the old verdict stays.
6. `tests/test_standing_marks.py` holds every verdict, so a change that
   would alter one fails the test suite.

## Some results

| | |
|---|---|
| Flow model built on one AT-502B, tested on another (28b) | three of four marks; error 14.3 % of steady flow against 17.9 and 26.3 % for simpler models |
| A new aircraft's flow learned from its first three spray runs (32, 32-R) | error from 12.0 % to about 8.6 %; a plain table is as good as anything cleverer |
| Fast copy of the spray model, rotary atomizers (29, 33) | width within 10 % on 90 % of unseen runs; flags every input outside its range |
| Fast copy, booms of hydraulic nozzles, any wind (35) | width within 10 % on 94 % of unseen runs; 50,000 times faster than the spray model |
| Spray model against eight field card lines (28c-R, 36) | width within 30 % on five to seven; centre off by 4 to 18 m, unexplained |
| A flow failure on one lane of a recorded job (34 to 36-R) | found in the recorder; its footprint on the ground about 2,700 m² in simulation, place uncertain |
| The flow check made per spray run (37) | a run with no flow or no readings is always listed, under its own number; planted faults found 95 to 100 %; the rule as first planned raised false alarms on 46 % of ordinary runs and was repaired afterwards (1.7 %) |
| The flow check against 6,682 planted faults (38) | finds a steady loss from 7.5 %, timing errors from 1 to 2 s, any stop or gap in the readings; misses unsteady flow; unreliable with a recorder reading once a second or a fault on the first three runs. Two of seven marks met; not yet repaired |
| The flow check repaired (38-R) | eight of nine marks: false alarms 0.3 %, unsteady flow found, a fault on an early run listed without spoiling the rest. With a recorder reading once a second only large faults are found (a steady loss from 25 %) |
| The commercial pilot (40) | protocol fixed and the site ready (five of five software marks). Not run: time saved and actionable findings are not yet measured |
| A review without the spray model (41) | jobs flown outside 45 to 75 m/s (helicopters, drones) get the flow check and lane gaps, with no coverage map; five of six marks; made-up jobs only |
| Six failures of the site found by review (41-R) | all fixed, eight of eight marks; and one chapter 38-R result withdrawn as an artefact of its benchmark |
| What a recorder can show (42) | a recorder that samples loses a stop shorter than its interval with chance 1 − length / interval, one that averages never does; at one reading a second a 10 % loss is always in the readings and listed 80 % of the time. Four of seven marks; recorder and jobs are models |
| The spray in the replay is the model's own (43) | the mist drawn behind the aircraft on the site was a decoration; it is now drops out of a run of the spray model, within 8 mm of its paths, in proportion to the flow reported, in a farm world built in code. Seven of seven marks; the drops are for one set of conditions and the scenery is invented |
| The chapter 12 flight through real cities (44) | the same planner and full simulation in the real building footprints of La Défense, the City of London and Nishi-Shinjuku (5,670, 7,324 and 15,156 buildings, © OpenStreetMap contributors): 15 of 15 tours flown clean, never nearer than 16 m to a building. Seven of seven marks; untagged heights are guessed, facades are drawn by rule, winds were light |
| The farm world of the replay in detail (45) | crop rows per pixel, hedges, trees, woods, a stream, a road, two farms and hills round the replayed job, all invented and labelled so because a customer's field is never looked up. Three of five marks: one bar set by guess, and 8.3 frames a second with shadows on without a graphics card against the 9 set (about 9 after a repair) |
| A replay world made of real things (46) | scanned ground and cladding, a photographed sky that lights the scene and real plants photographed from six sides, all CC0 and stored with the site. Seven of seven marks; the map, found to have been 8 % see-through, is now opaque. A machine without a graphics card keeps the drawn world; not run on a real graphics card |
| A better flow detector, hand-written and learned (39) | neither beat the present check: one of seven marks. New level, slope and spread measures help; two timing measures do not. Learning added 4 points to hand rules on the same measures |
| How much of a field map can be trusted cell by cell (36-R) | 3 % from track and flow alone; 40 % with everything recorded; 79 % if the model had no sideways error |

## Data

Published measurements are transcribed in `water_release/agri/` and
`flight_data/`, each with its source. Three points:

- The recorder logs of chapter 28 come from public accident-investigation
  dockets. They are used only for the spraying work they contain, stored
  without place, date or registration, and nothing here says or implies
  anything about the cause of any accident. Anyone reusing them should
  check the terms under which they were published.
- The card lines of Zhang et al. (2015) have been used in nine chapters.
  No result on them is a blind test.
- The scenery in every 3D demonstration and video is invented, and the
  aircraft are schematics.

## Credits and licence

Aeris is built on **`mavsim_python`** by **Randal W. Beard and Timothy W.
McLain** (Brigham Young University), the code that accompanies their book
*Small Unmanned Aircraft: Theory and Practice* (Princeton University
Press, 2012). The simulator in `models`, `controllers`, `estimators`,
`planners`, `message_types`, `parameters` and parts of `viewers` and
`tools` derives from it, with changes. Chapters 2 to 14 follow the book.
The book, its slides and the original templates are published by its
authors on GitHub as `mavsim_public`.

Everything from chapter 15 on, and all of `water_release/`, is the work of
Aymane Saissi.

Licensed under the **GNU General Public License v3** (see `LICENSE`), as
the original is.

Published data belong to their authors and are cited where they are used.

The city districts in `mavsim_python/worlds/` (chapter 44) are derived from
**OpenStreetMap**: © OpenStreetMap contributors, made available under the
Open Database Licence (ODbL), https://www.openstreetmap.org/copyright. Those
files are under that licence, not the GPL.

The sky, materials and plant pictures in `pilot/static/world/` (chapter 46)
are from **Poly Haven** (https://polyhaven.com) and are CC0; each is listed
in `pilot/static/world/ASSETS.md`. three.js and its loaders in
`pilot/static/vendor/` and `pilot/tools/` are MIT-licensed.
