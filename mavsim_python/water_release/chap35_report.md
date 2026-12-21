# Chapter 35: a fast copy of the spray model for booms of hydraulic nozzles, in any wind direction

The fast model of chapters 29 and 33 knows rotary atomizers, winds within
15° of the flight line, aircraft of 3 to 5 t and 5 to 16 °C. The recorded
jobs of chapter 28 were almost certainly flown with hydraulic nozzles, in an
unknown wind, and one aircraft is heavier than that. Chapters 34 and 34-R
could therefore say little about them. This chapter makes the fast model for
that kind of aircraft and puts it into the job report. Plan:
`chap35_plan.json`, fixed before the runs.

**Six marks, five met.** The one not met is my own choice of ranges: ten of
chapter 26's thirty setups lie just outside them.

Nothing here is a new comparison with a field measurement. The fast model
copies the spray model, faults included.

> **Note added with chapter 37.** The flow listings in this chapter are by "window", a group of nearby spray runs, not by spray run: "window 30" is spray run 42, and windows that were mostly zero flow were dropped before being looked at, so runs 43 to 45 of the AT-502B job (spray switch on, no flow reported) are not listed here. See `chap37_report.md`. The verdicts of this chapter stand as recorded.

## The family

Thirteen inputs: wing span (11 to 18.5 m), mass (1.4 to 7.5 t), speed over
the ground (45 to 75 m/s), release height (2 to 6 m), wind speed (0.5 to
6 m/s), angle between flight and wind (0 to 90°), median drop size (150 to
500 µm), spectrum spread, boom length as a share of the span (0.60 to
0.80), nozzle pressure (150 to 400 kPa), nozzle deflection (0 to 60°),
humidity (30 to 95 %), temperature (5 to 35 °C). Forty nozzles evenly along
the boom.

A hydraulic nozzle enters as the spectrum it gives, the pressure and the
deflection. Which nozzle at which airspeed gives which spectrum is not
modelled; it has to come from a nozzle table.

720 runs of the spray model (600 to train, 80 to test, 40 with one input
outside), 21 s each. Code: `tools/make_surrogate_runs_boom.py`,
`water_release/boom_family.py`, `tools/test_surrogate_boom.py`. The fast
model answers 50,000 times faster.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| P1 on 80 test runs: W80 within 10 % on at least 85 %; centre close on at least 85 %; 90 % interval for W80 holds on 80 to 97 % | 93.8 %; 100 %; 87.5 % | met |
| P2 share landed to 0.03 (RMS), liquid left to 0.05 | 0.007 and 0.006 | met |
| P3 all 40 runs with an input outside flagged, no test run flagged | 40 and 0 | met |
| P4 the spray model gives the same pattern with the wind from behind, on 18 of 20 pairs | 20 of 20 | met |
| P5 within 10 % of chapter 26's long runs on 24 of 30 setups, none flagged as outside the family | 30 of 30 within 10 %, but **10 flagged** | **not met** |
| P6 the recorded AT-502B job: no range cut, no run set aside | none, none | met |

![surrogate](chap35_surrogate.png)

**P5.** The fast model's W80 is within 9 % of every one of chapter 26's
thirty long runs (400,000 drops, half the time step). But I set the
family's ranges without checking them against those setups: the five with
the boom at 85 % of the span are above my 80 %, and the five with the fine
spray have a median of 141 µm, below my 150 µm. On those ten the fast model
was extrapolating, slightly, and happened to be right. The mark asked for
none to be outside, so it is not met. The ranges are left as they were
fixed.

**P4.** Wind from behind at the same crossing angle: W80 within 3 % and the
centre within 0.3 m on all twenty pairs, at crossing angles up to 90°. So
the family covers every wind direction: one side is the mirror of the
other, and behind is the same as ahead.

## What moves the pattern

Mean change from the bottom to the top of each input's range:

| input | W80 (m) | centre (m) |
|---|---|---|
| median drop size | −11.3 | −4.2 |
| release height | +10.7 | +3.3 |
| mass | +8.1 | −1.8 |
| boom share of span | +5.5 | +0.3 |
| wind speed | +5.1 | +7.2 |
| humidity | +4.3 | +0.6 |
| angle between flight and wind | +3.4 | +6.4 |
| speed | −2.4 | +0.7 |
| temperature | −2.1 | −0.4 |
| wing span | −0.3 | +1.5 |
| spectrum spread, nozzle pressure, deflection | under 0.5 | under 0.5 |

Nozzle pressure and deflection hardly matter here, because they enter only
through how fast the liquid leaves the nozzle. In reality they matter
through the drop size they produce, which this family takes as given.

## Two things that did not go as planned

**The product's own pattern cannot be emulated.** The plan was to lay the
map with the pattern of the product (what each drop carried at the nozzle)
in place of the liquid's, correcting an approximation of 34-R. On the test
runs the product pattern's W80 is within 10 % on only 41 % (RMS error
31 %). Its outer points are set by a few fine drops that have lost their
water and drift hundreds of metres; in a run of 20,000 drops they are
noise. I decided, after seeing that and before running any job, to lay the
map with the liquid's pattern as 34-R does, scaled by the share of product
that lands. Standardising the points first was tried once (the middle half
of the pattern came right on 71 % of runs, the W80 on 35 %) and not
adopted. The product's far tail needs many more drops per run, not a
better emulator.

**Card coverage is emulated less well than liquid**: W80 within 10 % on
76 % of test runs. Not used in this chapter; noted for whoever uses it.

**Outside the ranges the fast model can be badly wrong**: on the 40
outside runs its W80 is within 10 % on 73 %, with an RMS error of 190 %
(a few runs far out). All 40 were flagged.

The rebuilt effective swath, which I expected to be poor, was within 15 %
of chapter 26's on all thirty setups.

## The recorded jobs

The pipeline of 34-R with this family (`water_release/job_report_h.py`).
The wind's direction is drawn round the whole compass, and each run gets
the pattern for its own heading, so the two runs flown across the lanes are
assessed like the rest. The sideways allowance of ±15 m is carried over
from 34-R; it was found on rotary-atomizer cards and is borrowed here.

| | AT-502B (flow recorded) | AT-402B (flag only) | AT-802 (flag only) |
|---|---|---|---|
| treated area | 93 ha | 27 ha | 97 ha |
| inputs assumed | 11 of 13 | 11 of 13 | 11 of 13 |
| not supported | nothing | nothing | speed: 163 spraying rows above 75 m/s |
| below 70 % of the dose | 19 % (9 to 32) | 28 % (16 to 41) | 25 % (9 to 37) |
| above 130 % | 3 % (1 to 18) | 4 % (1 to 24) | 10 % (1 to 33) |
| product landing on the treated area | 85 % (81 to 92) | 79 % (72 to 91) | 90 % (77 to 96) |
| under- or over-dosed whatever the conditions | 0.5 ha under, lane starts; none over | none | none |

![job](chap35_job_report.png)

- **The ranges are wide** because eleven of thirteen inputs are guesses.
  The model is no longer the wrong kind for these aircraft; the logs are
  still silent on almost everything it needs. A weather record and the
  nozzle setup would narrow them more than any further modelling.
- **AT-502B against 34-R** (rotary model, wind near the lanes): below 70 %
  on 19 % of the area against 22 %; above 130 % on 3 % against 6 %. The two
  models tell the same story within their ranges.
- **Run 42.** The flow fault is in the recorder, unchanged. Draw by draw,
  40 of 40 draws have more under-dosed ground at the fault than on the
  240 m before it, by 2,940 m² (1,320 to 4,500); 34-R gave 2,230 (1,400 to
  3,450). The footprint is of the same order under a different model of
  the spray: roughly 70 to 220 m of one lane.
- **AT-802.** Its top speeds are outside the family, and the report says
  so. Its lanes show five gaps wider than usual, one of 483 m between two
  parts of the job.
- The automatic reports: `chap35_report_at502b.md`, `chap35_report_at402b.md`,
  `chap35_report_at802.md`.

## Expectations recorded beforehand

| expectation | outcome |
|---|---|
| P1 width within 10 % on 80 to 90 %, doubtful | 94 %, met |
| P2 landed share about 0.03, doubtful | 0.007, met easily |
| P3 met | right |
| P4 18 to 20 of 20 | 20 |
| P5 22 to 28 of 30 within 10 % | 30 within 10 %; I did not foresee the flags |
| P6 met | right |
| rebuilt effective swath within 15 % on about half | **wrong**: all thirty |
| (not foreseen) | the product pattern could not be emulated |

## Limits

- A copy of the spray model. Its comparisons with field data for hydraulic
  nozzles are those of chapters 24f to 26: mixed, and not repeated here.
- No card lines for hydraulic nozzles exist in the repository, so the error
  bars for the field (the ±15 m) are borrowed from another kind of
  atomizer.
- Span and mass were drawn independently; part of the family is aircraft
  that do not exist. Forty nozzles, evenly spaced, 1 % solids, are fixed.
- The wake is built from ground speed (34-R). One wind for a whole job.
- The share "not landed within 600 m" is where the model stops, not a
  measure of drift.

## Reproduce

    python tools/make_surrogate_runs_boom.py     # about 80 minutes on 4 cores; each run is saved
    python tools/test_surrogate_boom.py          # fit and marks P1 to P5: about 3 minutes once fitted
    python tools/test_job_report_boom.py         # the three jobs and P6: about 2 minutes
    python launch_files/chap35/mavsim_chap35.py

Video: `chap35_boom_nozzles_any_wind.mp4` at the top of the repository.

## Found in review (redone in chapter 36-R)

The run-42 comparison here set 240 m around the fault against the 240 m
before it, but the run ends at 694 m, so the first stretch was about
214 m. Chapter 36-R measures the fault on the same ground against the
flow asked for: 2,655 m² (1,790 to 3,780) in place of the 2,940 m² above.
