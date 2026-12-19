# Chapter 30: estimating the inputs nobody recorded

The paper behind chapters 28c and 28c-R gives no drop sizes, no exact
angle between flight and wind, and no track. This chapter asks what the
cards themselves say about those, using the surrogate of chapter 29 in
place of the spray model. Plan: `chap30_plan.json`, fixed before any
estimate.

**Two of four marks met, and the two failures are the main result.**

- On made-up cards where the true inputs are known, the method's 90 %
  intervals for drop size held the truth only 65 % of the time. **Its
  error bars are too narrow.** The drop-size estimates below should be
  read as wider than printed.
- Estimating drop size from three passes did not let it predict the
  fourth: the measured width fell inside the predicted interval on 4 of
  8 passes, against a mark of 6.

So the cards do not pin down the unrecorded inputs. What they do show,
firmly, is which missing measurements would.

**Conditions on everything here.** All estimates assume the spray model
is right, through a surrogate with ten heads, one shape of drop-size
spectrum and flight within 15 degrees of the wind. Every card reading
had been seen in earlier chapters.

## Found in review (rerun in chapter 30-R)

The leave-one-out prediction (marks B2 and B3) set the overall level of
coverage from an estimate that had used all eight passes, including the
one being predicted. That is an indirect leak. Recomputed with the
level taken from the training passes' own estimate, the result is the
same: 4 of 8 inside, median error 4.481 m instead of 4.483 m. The
verdicts stand. The corrected method, with the overconfidence found by
B1 repaired, is in `chap30R_report.md`.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| B1 on synthetic cards from the spray model: truth inside the 90 % interval in 80 to 100 % of 60 cases | drop size 65 %, centre 77 % | **not met** |
| B2 measured W80 inside the interval predicted from the other three passes, on 6 of 8 | 4 of 8 | **not met** |
| B3 those predictions no worse than assuming 200 um (28c-R) | median error 4.48 m against 4.55 m | met, by nothing |
| B4 at least 80 % of cards inside their 90 % predictive intervals | 97 % | met |

![estimates](chap30_inference.png)

## B1: the method is overconfident

Sixty card lines were made from runs of the spray model itself, each
with a hidden drop size, wind side and flight-line offset, and card
scatter of 50 %. The method then estimated each alone.

| | drop size | centre of the pattern |
|---|---|---|
| truth inside the 90 % interval | 65 % | 77 % |
| typical error | 31 um | 0.7 m |
| typical interval width | 80 um | 3.0 m |

The typical error is fair (31 um on a 200 um range; 0.7 m). The claimed
certainty is not: intervals that should hold 90 % of the time held 65 %
and 77 %. Likely reasons, none tested here: the surrogate's own error
is left out of the estimate; the far tails of the pattern are filled in
by a rule; the card scatter is taken as normal. One observation made
afterwards points at the tails: moving the flight line by one metre can
change the fit by tens of log-likelihood units, because a card that
reads a little where the model expects almost nothing is punished very
hard. A fit that sharp will always claim more certainty than it has. This was found on the
pre-registered check and is reported as it fell; the method is not
adjusted in this chapter.

## What the cards say about drop size

Read with the warning above.

| | median, um | 90 % interval as computed | interval / prior range |
|---|---|---|---|
| M-18B, four passes | 210 | 170 to 220 | 0.28 |
| Thrush 510G, four passes | 230 | 185 to 295 | 0.61 |

For comparison, the USDA wind-tunnel cases used in 28c-R: W72 200 um
(nearest to the M-18B), W78 111 um and W76 79 um (nearest to the
Thrush). The M-18B estimate sits on W72. The Thrush estimate is well
above its nearest wind-tunnel case, as 28c-R argued it should be
(slower-turning blade).

Three things undercut these numbers:

**1. The passes of one aircraft disagree.** Each pass alone:

| pass | median, um | 90 % interval |
|---|---|---|
| M-18B 1 | 165 | 115 to 230 |
| M-18B 2 | 155 | 100 to 210 |
| M-18B 3 | 260 | 170 to 280 |
| M-18B 4 | 210 | 165 to 220 |
| Thrush 1 | 255 | 185 to 295 |
| Thrush 2 | 230 | 155 to 290 |
| Thrush 3 | 170 | 110 to 190 |
| Thrush 4 | 290 | 250 to 300 |

One aircraft with one set of atomizers should give one drop size. The
M-18B passes range from 155 to 260 um and the Thrush from 170 to 290.
Either the spray changed between passes, or something else the model
lacks is being absorbed into "drop size".

**2. Drop size trades against aircraft mass.** The mass is not
recorded either; 4200 and 3500 kg were assumed.

| | mass 15 % lighter | as assumed | 15 % heavier |
|---|---|---|---|
| M-18B median drop size, um | 145 | 210 | 215 |
| Thrush median drop size, um | 210 | 230 | 260 |

A 15 % change in assumed mass moves the M-18B estimate by 65 um, far
outside its printed interval. A heavier aircraft has a stronger wake,
which spreads the spray as finer drops would. **Without the weight at
the time of the pass, drop size cannot be estimated from the width.**

**3. Including the surrogate's own error** gives M-18B 190 um
(165 to 220) and Thrush 225 (190 to 295): wider for the
M-18B, as B1 says it should be.

## Angle and offset cannot be told apart

| pass | cards' centre, m | angle to the wind, deg (90 %) | flight-line offset, m (90 %) | correlation between the two | cards inside their 90 % band |
|---|---|---|---|---|---|
| M-18B 1 | +5.3 | -6.5 (-10.5 to -0.5) | +8.0 (+3.5 to +10.0) | -0.97 | 86 % |
| M-18B 2 | +9.9 | +8.5 (+5.0 to +15.0) | +8.0 (+5.5 to +10.5) | -0.89 | 96 % |
| M-18B 3 | +13.5 | +11.5 (+7.0 to +15.0) | +12.5 (+10.5 to +14.5) | -0.69 | 100 % |
| M-18B 4 | +19.5 | +14.0 (+10.0 to +15.0) | +11.5 (+10.0 to +12.5) | -0.75 | 97 % |
| Thrush 1 | +4.1 | +14.0 (+10.5 to +15.0) | +4.5 (+3.5 to +6.0) | -0.24 | 95 % |
| Thrush 2 | +8.0 | +13.0 (+8.0 to +15.0) | +7.0 (+5.0 to +9.0) | -0.40 | 100 % |
| Thrush 3 | -7.0 | -1.5 (-4.0 to +1.0) | -5.5 (-7.0 to -4.0) | -0.85 | 100 % |
| Thrush 4 | -0.4 | +4.5 (-2.0 to +14.0) | -1.5 (-4.5 to +1.5) | -0.03 | 100 % |

- **A crosswind and a flight line off the middle card both move the
  pattern sideways**, and one card line cannot separate them
  (correlations down to −0.97).
- **The offsets needed are large.** Four M-18B passes need the track 8
  to 12 m off the middle card, on passes 3 and 4 even with the angle
  near its 15 degree limit. Under a prior that calls 5 m typical, that is two
  standard deviations four times running, always to the same side. It
  is more likely that the crosswind was larger than the paper's "within
  15 degrees", or that the model drifts spray too little, than that the
  pilot missed by 10 m every time. This chapter cannot say which.
- The card scatter is estimated at 60 to 70 % of the expected reading,
  in line with the paper's own coefficients of variation.

## B2 and B3: predicting a pass from the others

| pass | measured W80, m | predicted from the other three | 90 % interval | inside | drop size from the others, um | 28c-R with 200 um assumed |
|---|---|---|---|---|---|---|
| M-18B 1 | 33.5 | 34.8 | 30.0 to 38.6 | yes | 205 (175 to 215) | 35.9 |
| M-18B 2 | 36.9 | 34.1 | 29.4 to 38.1 | yes | 210 (205 to 220) | 35.1 |
| M-18B 3 | 26.5 | 31.7 | 26.9 to 36.2 | **no** | 210 (160 to 220) | 33.2 |
| M-18B 4 | 38.8 | 30.7 | 23.7 to 37.1 | **no** | 205 (110 to 225) | 33.3 |
| Thrush 1 | 26.4 | 27.7 | 21.4 to 33.4 | yes | 220 (170 to 295) | 29.7 |
| Thrush 2 | 21.9 | 25.7 | 19.3 to 31.8 | yes | 245 (185 to 300) | 28.3 |
| Thrush 3 | 31.1 | 23.4 | 17.8 to 28.9 | **no** | 285 (245 to 300) | 27.5 |
| Thrush 4 | 17.9 | 26.1 | 20.3 to 31.0 | **no** | 195 (170 to 225) | 26.9 |

Four of eight inside, with intervals about 11 m wide. The median error
(4.48 m) equals that of simply assuming 200 um (4.55 m):
estimating the drop size bought nothing. The misses are the passes
whose own cards disagree with their siblings (M-18B 3 and 4, Thrush 3
and 4).

## What this means

- **Do not quote a drop size for these flights from this chapter.**
  The intervals are too narrow by the method's own test, the answer
  moves with an assumed mass, and the passes disagree.
- **The fit to the cards is good (97 % inside their bands) and means
  little.** With an offset, an angle and an amount free for each pass,
  a card line can always be fitted. B4 was an easy mark.
- **The useful output is negative and specific.** Width alone cannot
  separate drop size from aircraft weight; one card line cannot
  separate crosswind from track offset. Chapter 31 should rank the
  missing measurements with that in hand: weight at the pass, the track
  over the cards, wind direction at the pass, and the drop sizes.

## Expectations recorded beforehand

| expectation | outcome |
|---|---|
| B1 met for the centre | **wrong**: 77 % |
| B1 met for drop size, with wide intervals | **wrong**: 65 %, and the intervals were not wide enough |
| B4 met | right |
| B2 met on 6 or 7 of 8 | **wrong**: 4 |
| B3 doubtful, gain may be nil | right: nil |
| M-18B near 200 um; Thrush 170 to 250, coarser than its wind-tunnel case | right (210 and 230) |
| angle and offset inseparable; offsets of 5 to 15 m needed on M-18B 2 to 4 | right (8 to 12 m, and on pass 1 too) |

## Limits

- Conditional on the spray model and on a surrogate with one spectrum
  shape, ten heads and angles up to 15 degrees. Angles pinned at 15 on
  four passes show the range is too small for what the data want.
- Eight passes, one card line each.
- The estimate uses the surrogate's mean; its error is included only in
  one sensitivity run.
- The synthetic cards of B1 share the method's noise model. Real cards
  are probably worse behaved, so 65 % is, if anything, generous.

## Reproduce

    python tools/test_inference.py        # about 15 minutes
    python launch_files/chap30/mavsim_chap30.py
