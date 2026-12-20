# Chapter 32-R: learning an aircraft's flow from its first spray runs, rerun

Chapter 32 found that a flow model carried from one Air Tractor 502B can
learn another from its first three spray runs, and that it makes no
difference how. A review raised three points: the one-, two- and three-run
comparison was scored on different numbers of windows; every method
over-predicted volume and no reason was given; and everything rested on one
choice of calibration runs. This rerun takes each in turn. Plan:
`chap32R_plan.json`, fixed before any of the new comparisons was run.

**Three of five marks met.**

- Three runs are enough, now judged on the same windows throughout.
- The excess volume cannot be removed by matching volume on the calibration
  runs. It is not in those runs at all.
- Chapter 32's advice to refit the physical model does not survive a change
  of calibration runs. A plain table is as accurate and steadier.

The verdicts of chapter 32 stand as recorded; this chapter does not replace
them. The methods are chapter 32's, unchanged
(`water_release/flow_learning.py`); the new code is
`water_release/flow_learning_r.py` and `tools/test_flow_learning_r.py`.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| G1 physical refit after 3 runs within 0.5 points of 8 runs; never rising more than 0.3 from one run to the next | 8.64 against 8.56 %; largest rise 0.25 | met |
| G2 volume-matched refit: total volume within 1 %, per window within 2 %, error no more than 0.2 points higher | total +1.18 %; per window 1.58 %; error unchanged | **not met** |
| G3 over nine groups of three runs, the refit's worst error within 1.5 points of its best | 9.40 to 10.84 %: 1.44 points | met |
| G4 no other method beats the refit on 8 of 9 groups, and the refit's mean within 0.3 points of the best | most wins 7 of 9; refit 0.34 points behind the table on the mean | **not met** |
| G5 with every third row only, the refit within 1.5 times its full-log error | 12.12 against 8.54 % (limit 12.81) | met |

![results](chap32R_flow_learning.png)

Errors are RMS as a percentage of steady flow, as in chapter 32.

## A. The same windows for every number of runs

Calibration on the first k windows; every k scored on the same 45 windows
(the 9th onwards).

| runs | other aircraft's model | gain refitted | physical refit | table | learned alone | hybrid | refit volume, % | hybrid minus refit, 90 % |
|---|---|---|---|---|---|---|---|---|
| 1 | 12.09 | 12.12 | 9.66 | 11.09 | 10.18 | 10.21 | +1.46 | +0.33 to +0.82 |
| 2 | 12.09 | 12.12 | 9.25 | 9.35 | 8.67 | 8.88 | +1.30 | −0.80 to +0.03 |
| 3 | 12.09 | 12.13 | 8.64 | 8.78 | 8.57 | 8.75 | +1.21 | −0.09 to +0.31 |
| 4 | 12.09 | 12.10 | 8.89 | 9.06 | 8.67 | 8.77 | +1.35 | −0.26 to +0.03 |
| 5 | 12.09 | 12.11 | 8.61 | 8.81 | 8.54 | 8.69 | +1.17 | −0.10 to +0.25 |
| 6 | 12.09 | 12.08 | 8.55 | 8.46 | 8.21 | 8.23 | +0.63 | −0.49 to −0.18 |
| 7 | 12.09 | 12.07 | 8.58 | 8.44 | 8.18 | 8.28 | +0.71 | −0.55 to −0.05 |
| 8 | 12.09 | 12.07 | 8.56 | 8.42 | 8.19 | 8.19 | +0.71 | −0.55 to −0.20 |

Chapter 32's reading holds on consistent windows: one run brings most of the
gain, three bring the physical refit to within 0.1 points of where it ends.

Two things chapter 32 could not see, because it stopped at three runs:

- **The physical refit stops improving at three runs; the learned methods do
  not.** From six runs on, the learned and hybrid methods are 0.3 to 0.4
  points ahead of the refit, and the interval excludes zero. The difference
  is small, but it is the first sign in these chapters of a learned
  correction doing better than the physical model.
- **The volume error falls** from about +1.2 % to +0.7 % once six runs are
  used.

## B. Volume

Calibration on the first three windows, scored on the 50 after them. Each
method is also run "volume matched": its prediction multiplied by reported
over predicted volume on the calibration windows.

| method | volume as fitted, % | volume matched, % | per window, matched, % | error as fitted | error matched | excess as fitted: start-up / steady / shut-off |
|---|---|---|---|---|---|---|
| other aircraft's model | +1.07 | +1.23 | 1.57 | 12.00 | 12.01 | −1.43 / +0.88 / +1.62 |
| gain refitted | +1.54 | +1.23 | 1.57 | 12.04 | 12.01 | −1.37 / +1.27 / +1.64 |
| physical refit | +1.15 | +1.18 | 1.58 | 8.54 | 8.54 | +0.14 / +0.70 / +0.31 |
| table | +1.23 | +1.21 | 1.58 | 8.70 | 8.69 | +0.08 / +0.77 / +0.38 |
| learned alone | +1.27 | +1.18 | 1.56 | 8.49 | 8.47 | +0.16 / +0.77 / +0.34 |
| hybrid | +1.89 | +1.23 | 1.59 | 8.67 | 8.56 | +0.18 / +1.27 / +0.44 |

**Matching volume does nothing for the refit** (the factor is 1.0003),
because on the three calibration windows its volume was already right
(−0.1, −0.2 and +0.4 %). The excess appears only afterwards: 42 of the 50
later windows are over-predicted, by 0.9 % at the median. Matching brings
every method to the same +1.2 %, which removes the hybrid's extra 0.7
points and nothing else.

**Where it is.** For the adapted methods most of the excess is in steady
spraying (0.7 of 1.15 points for the refit), not in start-up or shut-off.
So it is a matter of level: over the rest of the flight the recorder
reports about 1 % less flow, relative to what was asked, than in the first
three windows.

**It is not a steady drift.** A straight line through the per-window
errors rises by 0.01 points per window (0.9 % over the first half, 1.5 %
over the second), small beside the scatter between windows (−2 to +4 %, one
at +10 %).

**It depends on which runs are used.** In part C the refit's total volume
on the last 25 windows ranges from −0.2 to +1.5 % across the nine groups.
Three windows do not fix the level to better than about 1 %; six or more do
better (+0.7 %, part A). The 1 % mark of chapter 32 was tighter than three
runs can deliver.

## C. Which three runs

The last 25 windows are one fixed evaluation set. Calibration on each of
nine groups of three consecutive windows from the first 27.

| windows | other aircraft's model | gain refitted | physical refit | table | learned alone | hybrid | refit volume, % |
|---|---|---|---|---|---|---|---|
| 1–3 | 12.58 | 12.63 | 9.50 | 9.60 | 9.46 | 9.65 | +1.54 |
| 4–6 | 12.58 | 12.53 | 9.45 | 9.39 | 9.04 | 9.15 | +0.45 |
| 7–9 | 12.58 | 12.57 | 9.62 | 9.51 | 9.51 | 9.64 | +1.51 |
| 10–12 | 12.58 | 12.54 | 10.41 | 10.28 | 9.93 | 10.17 | +1.01 |
| 13–15 | 12.58 | 12.52 | 9.59 | 9.48 | 9.24 | 9.40 | −0.19 |
| 16–18 | 12.58 | 12.51 | 10.84 | 9.51 | 9.58 | 9.49 | +0.26 |
| 19–21 | 12.58 | 12.56 | 9.40 | 9.40 | 9.48 | 9.47 | +1.06 |
| 22–24 | 12.58 | 12.52 | 10.61 | 9.41 | 11.31 | 10.95 | −0.11 |
| 25–27 | 12.58 | 12.55 | 9.64 | 9.42 | 9.28 | 9.35 | +1.11 |
| **mean** | 12.58 | 12.55 | 9.90 | **9.56** | 9.65 | 9.70 | |
| worst minus best | | | 1.44 | 0.90 | 2.26 | 1.80 | |

Learning from three runs always works: every full method on every group is
well below the unadapted 12.6 %. The first three runs were not a lucky
choice; they are among the better groups for the refit.

**But the refit is not the safest method.** On two groups (16–18 and 22–24)
it is more than a point worse than the table. On one of those the learned
and hybrid methods fail as well, and only the table stays at 9.4 %. Averaged
over the groups the table is best and has the smallest spread. Chapter 32
recommended refitting the physical model as "as accurate as anything else";
with other runs it is 0.34 points behind the table on average, which is why
G4 is not met, by 0.04 of a point.

The last 25 windows are harder than the flight as a whole (the first-three
refit scores 9.5 % here against 8.5 % on all 50 later windows).

## D. Coarser recording

Calibration on the first three windows, scored on the rest.

| rows kept | other aircraft's model | physical refit | table | learned alone | hybrid |
|---|---|---|---|---|---|
| all (0.2 s apart) | 12.00 | 8.54 | 8.70 | 8.49 | 8.67 |
| every second | 14.39 | 10.46 | 10.77 | 10.31 | 10.30 |
| every third | 16.41 | 12.12 | 13.61 | 11.10 | 11.10 |

Each step costs every method about two points. The learned and hybrid
methods lose least and the table most: its bins are too narrow for rows
0.6 s apart.

## What to take from it

- Three spray runs are enough to learn a new aircraft's flow behaviour to
  about half a point of the best this model can do. That stands.
- **Chapter 32's recommendation changes.** No single method is best. With
  three runs and a full-rate log, a table is the steadiest; the physical
  refit is usually equal but can be a point worse on some runs; with six or
  more runs, or a coarse log, the learned correction is slightly ahead.
- Total volume cannot be promised to better than about 1 % from three runs.

## Expectations recorded beforehand

| expectation | outcome |
|---|---|
| G1 met, flattening near 8.3 to 8.6 %, a small rise possible | right |
| G2 doubtful, more likely not met | right, but for the wrong reason: I expected a trend through the flight and found a step after the first windows with no clear trend |
| most of the excess volume in the shut-off rows | **wrong**: mostly in steady spraying |
| G3 doubtful, spread of 1.5 to 2.5 points | spread 1.44, met narrowly |
| G4 met | **wrong**: not met, by 0.04 of a point |
| G5 doubtful, 12 to 13 % | 12.1 %, met |

## Limits

- One flight of one aircraft. Calibration and evaluation come from the same
  flight; nothing says what is learned holds on another day, load or product.
- The "applied" channel is the recorder's own, not an independent meter. The
  1 % change in level after the first windows may be the meter, the pump or
  the product; nothing in the log says which.
- Part C's groups overlap nothing with the evaluation set, but nine groups
  is a small number, and G3 and G4 were each decided by less than 0.1 of a
  point.
- The reverse direction (2018 aircraft as learner) has ten windows and was
  already seen; it is in the results file and is not used.

## Reproduce

    python tools/test_flow_learning_r.py      # about a minute
    python launch_files/chap32R/mavsim_chap32R.py

Video: `chap32R_flow_learning_rerun.mp4` at the top of the repository.
