# Chapter 33: a wider surrogate that says when it is asked too much

The surrogate of chapter 29 knew one shape of drop-size spectrum and one
layout of ten rotary heads, and it answered quietly when asked about anything
else. This chapter widens the family it covers and adds an explicit check for
unsupported inputs.

All seven pass marks, fixed beforehand in `chap33_plan.json`, are met.

The surrogate is still a copy of the spray model, faults included. Nothing
here is evidence about a field.

## What changed

Three inputs are added to the nine of chapter 29:

| new input | range | chapter 29 had |
|---|---|---|
| spectrum spread, Dv90 / Dv10 of a Rosin-Rammler curve | 2.0 to 4.5 | 3.2 |
| number of rotary heads, evenly spaced | 6 to 14 (even) | 10 |
| outermost head, as a share of the half span | 0.60 to 0.90 | 0.78 |

The method is unchanged (`water_release/surrogate.py`): principal components
of the 19 quantile positions of the deposit across the track, one Gaussian
process each, now on twelve inputs. Nine components are kept.

**Runs.** 360 new training runs of the spray model on a Latin hypercube in
the twelve inputs, plus the 240 training runs of chapter 29, which lie on one
slice of the new family. 80 new test runs, never used in fitting. 40 "outside"
runs with one input, taken in turn, pushed 10 to 60 % of its range beyond the
range. 20,000 drops each; 480 runs took 5.1 hours of processor time.

**The check** (`surrogate.unsupported`) reports, by name, any input outside
its trained range. For a measured spectrum, `surrogate.describe_spectrum`
turns the table into a median and a spread and measures how far the measured
curve is from the family curve with those two numbers; above 0.10 the shape
is reported as not in the family.

## Results

| mark | result | verdict |
|---|---|---|
| X1 width W80 within 10 % of the spray model on at least 80 % of the 80 test runs | 90 % (median error 3.2 %) | met |
| X2 centre within 1.5 m on at least 80 % | 99 % | met |
| X3 the stated 90 % interval holds on 80 to 97 % | 86 % | met |
| X4 measured spectra and the King layout, 80,000-drop runs of 28c-R: within 10 % on at least 6 of 8 each | 8 of 8 and 8 of 8 | met |
| X5 the check flags all 40 outside runs and at most 5 % of the test runs | 40 of 40 and 0 of 80 | met |
| X6 on the outside runs the 90 % interval still holds on at least 70 % | 80 % | met |
| X7 on the 60 test runs of chapter 29, still within 10 % on at least 80 % | 98 % | met |

![results](chap33_surrogate.png)

## What each result means

**Inside the ranges (X1 to X3).** With three more inputs and 2.5 times the
runs, the surrogate is about as good as chapter 29's was on its narrower
family: RMS width error 1.7 m here against 1.3 m there. The largest error on
the 80 test runs is 14 %. An answer takes 0.3 ms against 36 s for the spray
model, about 110,000 times faster (chapter 29: 340,000; the larger training
set costs a factor of three).

**Measured spectra (X4).** The eight field passes of chapter 28c-R were run
there with measured, tabulated wind-tunnel spectra. Entered here as a median
and a spread, the surrogate is within 9 % of those long runs on all eight and
within 2 % on five. This is not an improvement: chapter 29, given the median
alone, was within 7 % on the same eight. For these two spectra the second
number adds nothing measurable, which fits the small effect of the spread
found below.

**Another layout (X4).** The King et al. layout puts ten cages one metre
apart from 1 to 5 m; the family has no such layout, only "ten heads, the
outermost at 0.69 of the half span". The surrogate is within 6 % on all eight
runs. I had recorded this as doubtful. For the width of the deposit, where
the outermost head sits is what matters; the spacing of the inner ones does
not.

Three of these sixteen runs are flagged by the check, all for the same
reason: the first Thrush pass was flown at 4.6 °C, and the trained range
starts at 5 °C. The surrogate is within 4 % on them.

**Head count, not a mark.** On the sixteen 28c-R runs with 8 and 14 heads,
the surrogate is within 10 % on all sixteen.

**The check (X5).** The range part cannot miss a run that is outside a
range; this mark confirms it is wired correctly and does not cry wolf inside.

**Outside the ranges (X6).** This is the result that matters for trusting the
flag. On the 40 outside runs:

| | test runs (inside) | outside runs |
|---|---|---|
| width within 10 % | 90 % | 70 % |
| RMS width error | 1.7 m | 3.5 m |
| largest error | 14 % | 30 % |
| 90 % interval holds | 86 % | 80 % |
| mean half-width of the interval | 2.4 m | 4.0 m |

The surrogate is twice as wrong outside, and its error bars widen but not
quite enough. The inputs that hurt most when pushed out are release height,
wind speed and angle to the wind (median errors 13 to 16 %); the worst single
runs are a release height of 2.3 m (30 %), four heads (25 %) and humidity at
99 % (22 %, the interval missing by 8 m). All three head-count runs outside
the range drew four heads; none tested 16 or 18. Pushing mass, airspeed or humidity down
a little costs almost nothing.

Asking the surrogate at the true inputs is better than clipping them to the
range, which is what chapter 29 did for the field passes: clipped, the
interval holds on only 60 % of the outside runs.

**The spectrum-shape check.** Of the nine wind-tunnel cases, seven are within
0.07 of a family curve. Two are reported as not in the family: W70 (0.26) and
W71 (0.13), the two coarsest; W71's median of 307 µm is also above the
trained range. No run tests whether the 0.10 threshold is in the right place:
the two measured spectra with long runs (W72 and W78) are both at 0.07 and
both are predicted well. That threshold is a choice, not a finding.

## Which inputs matter

The surrogate at 200 random settings, one input moved from the bottom to the
top of its range (computed after the marks were judged):

| input | change in width W80 | change in centre |
|---|---|---|
| median drop size, 100 to 300 µm | −17.6 m | −4.7 m |
| outer head position, 0.60 to 0.90 | +6.3 m | +0.8 m |
| mass, 3000 to 5000 kg | +6.1 m | −0.1 m |
| airspeed, 45 to 70 m/s | −5.2 m | +0.1 m |
| humidity, 55 to 95 % | +4.3 m | +0.4 m |
| release height, 3 to 5 m | +3.4 m | +1.3 m |
| angle to the wind, 0 to 15° | +1.6 m | +4.6 m |
| wind speed, 0.5 to 5 m/s | +1.0 m | +3.9 m |
| temperature, 5 to 16 °C | −1.0 m | 0.0 m |
| spectrum spread, 2.0 to 4.5 | +0.7 m (1.8 m either way) | +0.5 m |
| heads, 6 to 14 | −0.5 m (1.3 m either way) | −0.2 m |
| wing span, 14 to 18.5 m | +0.2 m | +0.1 m |

Of the three new inputs, only the outer head position moves the width much.
The Gaussian processes give the spread and the head count short length
scales (0.16 and 0.15 of the range, the shortest of all), which means their
effect is wiggly, not that it is large.

## Expectations recorded beforehand

- X1 "met, about 85 %": 90 %. Right.
- X2, X3, X5, X7 met: right.
- X4 "met for the spectra, doubtful for the King layout": both met; the doubt
  was wrong.
- X6 "doubtful, 60 to 80 %": 80 %, met.
- "Head count will matter little": right.
- "Spectrum spread will matter, less than the median": mostly wrong. It hardly
  moves the width on average. It still explains the chapter 29 misfit on
  measured spectra, because the measured cases differ in spread and median
  together.

## Recorded before any result

- Chapter 29 set Dv10 and Dv90 from its "median" input; the true median of
  that spectrum is 1.017 times the input. Its runs enter the new family at
  their true median. Chapter 29's own results are unaffected, but its "median
  drop size" axis reads 1.7 % low.
- The first launch was stopped to keep the outside runs physical (no negative
  wind speed, spread at least 1.4, humidity at most 99 %); only training runs
  had finished, and a machine restart then lost them, so all were run again.
- The Gaussian process fit now uses the exact gradient of the same
  likelihood; without it one component took over ten minutes at this size.

## Limits

- A copy of the spray model: where the model is wrong, the surrogate is
  wrong the same way, and the check cannot see that.
- One family of spectrum shapes (Rosin-Rammler), evenly spaced heads, flight
  within 15° of the wind.
- The check knows ranges one input at a time. It does not know about
  combinations that are inside every range but far from any training run.
- Outside runs pushed one input at a time; two or more outside together are
  not tested.
- The surrogate file is 3 MB and an answer takes 0.3 ms; both grow with the
  number of training runs.

## Reproduce

    python tools/make_surrogate_runs_wide.py   # about 90 minutes on 4 cores; each run is saved
    python tools/test_surrogate_wide.py        # fits and judges, about 5 minutes
    python launch_files/chap33/mavsim_chap33.py
    python -m pytest tests
