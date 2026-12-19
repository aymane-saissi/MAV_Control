# Chapter 29: a fast surrogate of the spray model, with its own error bars

One run of the spray model takes 42 seconds on average at 20,000
drops and several minutes at 80,000. A surrogate was trained on 240 runs
and judged on 60 it never saw. It answers in 0.12 milliseconds.

**All eight marks, fixed beforehand, are met.**

**What this is not.** The surrogate copies the spray model, faults
included. Nothing here is evidence about a real field, and no standing
verdict changes on its word. Its use is to make the next chapter
possible: searching the inputs nobody recorded needs thousands of runs.

Plan: `chap29_plan.json` (first written as chapter 30 and renumbered
before any result).

## What is emulated

One pass of a low-wing aircraft with ten rotary atomizers, flown into
the wind. Nine inputs: wing span, mass, airspeed, height, wind speed,
angle between flight and wind, median drop size, humidity, temperature.
Output: where the deposit falls across the track, as the 19 positions at
which the running total reaches 5, 10, ..., 95 %, for card coverage and
for landed volume. Width (W80), centre and the profile follow from those.

The surrogate (`water_release/surrogate.py`, numpy and scipy only)
reduces the 19 positions to 7 principal components and fits a Gaussian
process to each. Its error bars are the processes' own spread.

## Results

| mark, set beforehand | result | verdict |
|---|---|---|
| E1 width within 10 % of the spray model on 80 % of test runs | 93 % | met |
| E2 centre within 1.5 m on 80 % | 97 % | met |
| E3 largest error over the 19 positions, median at most 2 m | 1.3 m | met |
| E4 its 90 % interval for width holds on 80 to 97 % | 92 % | met |
| E5 lower width error than nearest run and than ridge regression | 1.33 m against 4.20 and 1.69 m | met |
| E6 within 10 % of the 80,000-drop runs on 6 of the 8 field passes, both seeds | 8 and 8 of 8 | met |
| E7 same count of passes within 30 % of the cards as the physics (7 of 8), give or take one | 7 of 8 | met |
| E8 at least 10,000 times faster | 341,840 times | met |

![test](chap29_surrogate.png)

In more detail, on the 60 test runs:

| | card coverage | landed volume |
|---|---|---|
| width error, median | 1.7 % | 1.6 % |
| width error, RMS | 1.33 m | 1.01 m |
| centre error, median | 0.12 m | 0.07 m |
| 90 % interval holds | 92 % | 87 % |
| the spray model against itself with another seed: width, RMS | 0.34 m | 0.19 m |

## What each result means

**It is accurate to about 1.3 m in width**, on widths of 25 to 60 m.
That is four times the spray model's own run-to-run scatter (0.34 m),
so the surrogate's error is real, not just noise in the runs it is
compared with.

**The error bars are honest.** The stated 90 % interval held on 92 % of
the test runs for coverage and 87 % for volume. A typical interval is
±1.7 m.

**The margin over ridge regression is modest** (1.33 against 1.69 m).
Over these ranges the width responds almost linearly to the inputs. The
Gaussian process earns its place through the error bars and the full
profile more than through accuracy. Nearest-run lookup is three times
worse.

**It holds at higher fidelity.** The 16 repair-only runs of chapter
28c-R used four times the drops. The surrogate is within 3 % of them on
seven passes and 6 % on the eighth, and gives the same count against
the cards (7 of 8).

| pass | cards W80 | physics, 80,000 drops | surrogate | its 90 % interval | error | inside the trained ranges |
|---|---|---|---|---|---|---|
| M-18B 1 | 33.5 | 35.9 | 35.7 | 34.1 to 37.4 | -0.7 % | yes |
| M-18B 2 | 36.9 | 35.1 | 35.1 | 33.8 to 36.5 | +0.1 % | yes |
| M-18B 3 | 26.5 | 33.2 | 32.3 | 30.8 to 33.7 | -2.6 % | yes |
| M-18B 4 | 38.8 | 33.3 | 31.4 | 29.8 to 33.0 | -5.9 % | yes |
| Thrush 1 | 26.4 | 29.7 | 29.9 | 28.1 to 31.9 | +0.7 % | no (4.6 C, range starts at 5) |
| Thrush 2 | 21.9 | 28.3 | 28.4 | 26.8 to 30.0 | +0.2 % | yes |
| Thrush 3 | 31.1 | 27.5 | 27.1 | 25.7 to 28.7 | -1.3 % | yes |
| Thrush 4 | 17.9 | 26.9 | 26.0 | 24.6 to 27.5 | -3.4 % | yes |

**The share of liquid that lands** (0.44 to 0.98 over the test runs) is
reproduced to 0.005.

## Which inputs matter

The fitted length scale of each input, as a share of its range; the
smaller, the more the profile changes with it.

| input | length scale |
|---|---|
| median drop size | 0.19 |
| wind speed | 0.32 |
| angle to the wind | 0.34 |
| airspeed | 0.35 |
| humidity | 0.37 |
| height | 0.44 |
| wing span | 0.51 |
| mass | 0.64 |
| temperature | 1.51 |

Drop size matters most, then wind speed, wind angle and airspeed.
Temperature hardly matters over 5 to 16 °C. This is the model's
sensitivity, not the field's; it agrees with chapter 28c-R, where the
drop-size spectrum moved the width and head count did not.

## Outside what it was trained on

The surrogate knows one family of drop-size spectra (a fixed shape
scaled by its median). The measured spectra of 28c-R have other shapes.
Entered by their median alone:

| pass | spectrum | median, um | physics W80 | surrogate W80 | error |
|---|---|---|---|---|---|
| M-18B 1 | W72 | 200 | 35.8 | 35.7 | -0 % |
| M-18B 2 | W72 | 200 | 35.3 | 35.1 | -1 % |
| M-18B 3 | W72 | 200 | 33.9 | 32.3 | -5 % |
| M-18B 4 | W72 | 200 | 33.9 | 31.4 | -7 % |
| Thrush 1 | W78 | 111 | 36.8 | 35.0 | -5 % |
| Thrush 2 | W78 | 111 | 36.6 | 36.5 | -0 % |
| Thrush 3 | W78 | 111 | 37.0 | 37.3 | +1 % |
| Thrush 4 | W78 | 111 | 35.3 | 36.3 | +3 % |

Within 7 % here, but that is luck of these shapes, not a property: the
surrogate has no input for the shape of the spectrum, and its error
bars do not cover it. The head layout is also fixed at ten.

## Expectations recorded beforehand

| expectation | outcome |
|---|---|
| E1, E3, E5, E7, E8 met | right |
| E2 doubtful | met comfortably (97 %): the centre turned out easy |
| E4 met or a little too narrow | met (92 %) |
| E6 met for the M-18B, doubtful for the Thrush | met on all eight |

## Limits

- A copy of a model. Where the spray model is wrong (chapters 24f to
  24h; the sideways shift in 28c-R), the surrogate is wrong the same way.
- One spectrum shape, ten heads, flight into the wind within 15 degrees,
  flat ground, the stated ranges. Outside them it should not be used;
  it will still give a number.
- Trained at 20,000 drops; the far tails (below 5 % and above 95 %) are
  not emulated.
- 300 runs in nine dimensions: corners of the ranges are thinly covered.

## Reproduce

    python tools/make_surrogate_runs.py     # about 55 minutes on 4 cores; each run is saved
    python tools/test_surrogate.py          # fits and judges; about 10 minutes
    python launch_files/chap29/mavsim_chap29.py
