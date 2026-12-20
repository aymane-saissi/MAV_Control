# Chapter 32: learning one aircraft's flow behaviour from its first few spray runs

Chapter 28b found that a flow model carried from one Air Tractor 502B to
another got volume and steady flow right but start-up wrong. This
chapter asks whether the new aircraft can be learned from its first one
to three spray runs, and whether a learned ("AI") correction on top of
the physical model beats refitting the physical model or a plain table.
Plan: `chap32_plan.json`, fixed before any run.

**Three of six marks met.**

- **Learning from the first three runs works**: the error on the 2024
  aircraft falls from 12.0 % to about 8.6 %, close to the 8.1 % a model
  fitted to its whole log reaches.
- **How it is learned makes no difference.** Refitting the physical
  model (8.54 %), a plain table (8.70 %), learning with no physics
  (8.49 %) and the hybrid (8.67 %) cannot be told apart.
- **The hybrid does not beat the physical refit** (mark F2 not met). An
  earlier exploratory result in the other direction suggested it might.
  On the direction nobody had run, with fifty evaluation windows instead
  of seven, it does not.

## Found in review (rerun in chapter 32-R)

The comparison between one, two and three calibration runs scored each
on all later windows, so on 52, 51 and 50 windows respectively: not
quite the same test. Repeated on the same 50 windows the numbers barely
move (physical refit 9.60, 9.16, 8.54 %; hybrid 10.15, 8.80, 8.67 %)
and every conclusion below stands. The three-run results, on which all
six marks are judged, are unaffected. Made consistent in `chap32R_report.md`, which
also finds that the advice below to refit the physical model does not
hold for other choices of calibration runs: a plain table is as accurate
and steadier.

## The test

The learner is the 2024 aircraft; its starting model comes from the 2018
aircraft. Calibration is on its first one, two or three spray windows;
scoring is on the 50 windows after those, never used for fitting or for any
choice. The reverse direction (2024 model, 2018 aircraft, seven
evaluation windows) had already been run by an outside check and is
shown only for comparison.

## Results against the marks (2024 aircraft, three calibration runs)

| mark, set beforehand | result | verdict |
|---|---|---|
| F1 every adapted method (M1 to M5) better than the unadapted model | four of five are; refitting the gain alone is not (12.04 against 12.00 %) | **not met** |
| F2 hybrid better than the physical refit, 90 % interval of the difference excluding zero | hybrid 8.67 %, refit 8.54 %; difference -0.07 to +0.32 points | **not met** |
| F3 hybrid no worse than the table | 8.67 against 8.70 % | met |
| F4 the best method keeps total volume within 1 % and per window within 2 % | best is learning alone: total +1.27 %, per window 1.62 % | **not met** |
| F5 hybrid with one calibration run within 1.5 times its error with three | 10.21 against 8.67 % | met |
| F6 with every second row removed: hybrid still ahead of refit, and within 1.5 times its full-log error | 10.30 against 10.46 %; 10.30 against 8.67 % | met |

![results](chap32_flow_learning.png)

## All methods

RMS error as a percentage of steady flow, by number of calibration
runs; then, for three runs, the error at start-up and at shut-off and
the volume error.

### The test: 2018 model learning the 2024 aircraft (50 evaluation windows)

| method | 1 run | 2 runs | 3 runs | start-up | shut-off | volume, total % | volume, per window % |
|---|---|---|---|---|---|---|---|
| M0 the other aircraft's model, unchanged | 12.05 | 12.06 | 12.00 | 32.4 | 22.8 | +1.07 | 1.47 |
| M1 gain refitted | 12.09 | 12.09 | 12.04 | 32.3 | 23.0 | +1.54 | 1.79 |
| M2 physical model refitted | 9.63 | 9.20 | 8.54 | 20.5 | 16.5 | +1.15 | 1.57 |
| M3 table, no physics | 11.13 | 9.32 | 8.70 | 21.0 | 16.8 | +1.23 | 1.59 |
| M4 learned alone, no physics | 10.18 | 8.57 | 8.49 | 20.7 | 15.8 | +1.27 | 1.62 |
| M5 hybrid: physics + learned correction | 10.21 | 8.80 | 8.67 | 21.2 | 15.9 | +1.89 | 2.09 |
| M5 with the shut-off correction only | 11.09 | 11.16 | 11.04 | 32.3 | 15.8 | +0.34 | 1.23 |
| M5 with the start-up correction only | 11.29 | 9.97 | 9.90 | 21.2 | 23.0 | +3.09 | 3.42 |

### Already seen: 2024 model learning the 2018 aircraft (7 evaluation windows)

| method | 1 run | 2 runs | 3 runs | start-up | shut-off | volume, total % | volume, per window % |
|---|---|---|---|---|---|---|---|
| M0 the other aircraft's model, unchanged | 14.29 | 14.26 | 14.04 | 27.6 | 25.6 | -1.22 | 1.23 |
| M1 gain refitted | 14.29 | 14.28 | 14.04 | 27.5 | 25.6 | -1.35 | 1.36 |
| M2 physical model refitted | 8.01 | 5.09 | 4.03 | 9.1 | 6.0 | +0.92 | 0.97 |
| M3 table, no physics | 10.84 | 4.35 | 4.47 | 12.6 | 1.5 | +0.65 | 1.01 |
| M4 learned alone, no physics | 8.25 | 3.29 | 3.12 | 8.3 | 2.1 | +0.47 | 0.66 |
| M5 hybrid: physics + learned correction | 5.54 | 4.52 | 4.61 | 11.2 | 5.6 | -0.48 | 0.63 |
| M5 with the shut-off correction only | 10.42 | 10.54 | 9.89 | 27.5 | 5.6 | +1.15 | 1.16 |
| M5 with the start-up correction only | 11.23 | 10.57 | 10.65 | 8.2 | 25.6 | -3.26 | 3.28 |

## What each result means

**The gain is not what differs between aircraft.** Refitting the gain
alone changes nothing (12.04 against 12.00 %). Steady flow already
carried over in chapter 28b; what has to be learned is the shape of
start-up and shut-off. That is why F1 fails, by 0.04 of a point, on the
one method that could not have helped.

**Three runs are enough, and one is most of it.** With one run the
methods reach 9.6 to 11.1 %; with three, 8.5 to 8.7 %. The floor for
this aircraft is about 8.1 %.

**The methods are indistinguishable on the test.** At three runs the
four full methods span 8.49 to 8.70 %. The 90 % interval for hybrid
minus refit is -0.07 to +0.32 points and for hybrid minus table
-0.20 to +0.16: both include zero. With two runs the hybrid was ahead of
the refit (-0.81 to -0.01); with one run, behind (+0.35 to +0.83). There is
no consistent winner.

**The other direction told a different story, and it was the small
one.** On the 2018 aircraft, learning alone looks best (3.12 %) and the
refit beats the hybrid (4.03 against 4.61 %). That is seven windows
from one flight. The earlier exploratory figure of 3.29 % for a
shut-off correction was on those same seven. The fifty-window test does
not support reading a ranking into them.

**Both corrections are needed.** The shut-off correction alone leaves
11.0 %, the start-up correction alone 9.9 %; together 8.7 %. Start-up
carries more of the gain on this aircraft.

**Volume is slightly over-predicted by everything**, by 1.2 to 1.9 % in
total, including the unadapted model (+1.1 %). The learned methods do
not conserve volume any better than the physical ones, and the hybrid
is the worst of them (+1.9 %). F4 fails on this.

**Coarser recording** costs every method 1.6 to 2.1 points (rows 0.4 s
apart instead of 0.2 s) and changes no ordering that matters.

## Expectations recorded beforehand

| expectation | outcome |
|---|---|
| F1 met | **wrong**: gain refit alone did not help |
| F2: hybrid better than refit by about half a point | **wrong**: 0.13 worse |
| F3 doubtful, about equal | right: equal |
| F4 met | **wrong**: +1.3 % in total |
| F5, F6 met | right |
| unadapted 10 to 12 %, adapted 8 to 9 % | right (12.0; 8.5 to 8.7) |

## What to take from it

- A new aircraft's flow behaviour can be learned from its first three
  spray runs to within half a point of the best possible.
- For that, **refit the physical model**. It is as accurate as anything
  else, has six numbers with meanings, and needs no settings chosen.
  Nothing here justifies adding a learned correction.
- This is one flight per aircraft. Whether what is learned holds on
  another day, load or product is not tested.

## Limits

- The "applied" channel is the recorder's own, not an independent meter.
- Calibration and evaluation come from the same flight.
- Nothing here bears on a prescription change or on the ground.
- The kernel settings were chosen inside the calibration windows as
  planned; no method was tuned on the evaluation windows.

## Reproduce

    python tools/test_flow_learning.py      # about a minute
    python launch_files/chap32/mavsim_chap32.py
