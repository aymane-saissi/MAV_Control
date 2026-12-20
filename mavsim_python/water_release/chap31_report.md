# Chapter 31: which missing measurement to ask for first

Chapter 30 showed that a line of cards cannot pin down the inputs nobody
recorded. This chapter asked which single extra measurement would help
most, by simulating passes whose truth is known and making the estimate
with and without each candidate. Plan: `chap31_plan.json`, fixed before
any simulation.

**None of the three marks is met.** The experiment does not produce a
trustworthy ranking of the measurements. It does give two clear results
and one lesson about the question itself:

1. **Measuring the drop size directly is the one single measurement
   that clearly helps**: it cuts the error in drop size by about 40 %
   (60 % when the cards come from the spray model itself).
2. **Weight and drop size together clearly help predict the width at
   another condition** (error down about 40 %; 58 % on the spray model).
   Neither does so clearly alone.
3. **Everything else is inside the noise.** Track, wind direction, a
   second card line and denser cards show changes of −19 % to +20 %
   whose 90 % intervals nearly all include zero, and their order changes
   between the two versions of the experiment.

**And the drift question was badly posed.** See "What went wrong with
the third target".

## Found in review (rerun in chapter 31-R)

The second target (width at another condition) takes its "true" value
from the surrogate, even in the version of the experiment whose cards
come from the spray model itself. So for that target the comparison on
spray-model cards is not independent of the surrogate. It needs the
reference width from separate runs of the spray model at the reference
condition (31-R). The results for drop size and drift do not use that
reference. Until rerun, the finding that weight and drop size together
help predict the width elsewhere should be read as resting on the
surrogate alone.

Rerun in `chap31R_report.md`: with an independent reference the gain is
about a third, not 58 %, and all of it comes from the drop size.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| V1 same best measurement on cards from the spray model for 2 of 3 targets, and rank correlation at least 0.7 for each | same best on 1 of 3; correlations 0.94, -0.09, 0.09 | **not met** |
| V2 for every target the best single measurement clearly reduces the error | clear for drop size and drift, not for width elsewhere | **not met** |
| V3 nothing clearly worse, and all four instruments at least as good as the best single one | nothing clearly worse; but all four were not as good as the best single one for drop size | **not met** |

![measurements](chap31_measurements.png)

## The numbers

Median error of the estimate against the truth. "Change" is against
cards only, with a 90 % interval from resampling the 120 passes;
"clear" means the interval excludes zero. The right-hand columns repeat
the experiment with cards made from 60 runs of the spray model itself.

### Median drop size (um)

| measurement added | error | change (90 %) | clear | error, spray-model cards | change |
|---|---|---|---|---|---|
| cards only | 18.71 | | | 22.55 | |
| aircraft weight (2 %) | 19.34 | +3 % (-15 to +29) | no | 27.44 | +22 % |
| median drop size (10 %) | 11.10 | -41 % (-58 to -23) | **yes** | 8.90 | -61 % |
| track over the cards (1 m) | 17.34 | -7 % (-26 to +9) | no | 17.01 | -25 % |
| wind direction (3 deg) | 19.04 | +2 % (-19 to +14) | no | 20.27 | -10 % |
| a second card line | 19.21 | +3 % (-22 to +34) | no | 20.48 | -9 % |
| cards twice as dense | 22.45 | +20 % (-13 to +64) | no | 24.22 | +7 % |
| track + wind direction | 19.15 | +2 % (-21 to +27) | no | 17.44 | -23 % |
| weight + drop size | 11.77 | -37 % (-55 to -14) | **yes** | 8.67 | -62 % |
| all four instruments | 13.23 | -29 % (-53 to -5) | **yes** | 10.55 | -53 % |

### Width the same aircraft would give at another condition (m)

| measurement added | error | change (90 %) | clear | error, spray-model cards | change |
|---|---|---|---|---|---|
| cards only | 1.41 | | | 1.54 | |
| aircraft weight (2 %) | 1.49 | +6 % (-11 to +25) | no | 1.82 | +18 % |
| median drop size (10 %) | 1.21 | -14 % (-37 to +6) | no | 0.94 | -39 % |
| track over the cards (1 m) | 1.51 | +7 % (-15 to +25) | no | 1.41 | -9 % |
| wind direction (3 deg) | 1.55 | +10 % (-9 to +32) | no | 1.56 | +1 % |
| a second card line | 1.20 | -15 % (-32 to +6) | no | 1.45 | -6 % |
| cards twice as dense | 1.21 | -14 % (-38 to +19) | no | 1.99 | +29 % |
| track + wind direction | 1.58 | +12 % (-12 to +32) | no | 1.31 | -15 % |
| weight + drop size | 0.85 | -39 % (-56 to -21) | **yes** | 0.65 | -58 % |
| all four instruments | 0.90 | -36 % (-53 to -18) | **yes** | 0.73 | -52 % |

### How far the wind carried the spray from the track (m)

| measurement added | error | change (90 %) | clear | error, spray-model cards | change |
|---|---|---|---|---|---|
| cards only | 0.63 | | | 0.65 | |
| aircraft weight (2 %) | 0.73 | +15 % (-6 to +22) | no | 0.60 | -7 % |
| median drop size (10 %) | 0.52 | -18 % (-34 to -4) | **yes** | 0.56 | -13 % |
| track over the cards (1 m) | 0.58 | -8 % (-25 to +6) | no | 0.68 | +4 % |
| wind direction (3 deg) | 0.51 | -19 % (-35 to -6) | **yes** | 0.60 | -8 % |
| a second card line | 0.56 | -12 % (-31 to +9) | no | 0.53 | -18 % |
| cards twice as dense | 0.62 | -2 % (-33 to +25) | no | 0.53 | -18 % |
| track + wind direction | 0.54 | -15 % (-35 to +1) | no | 0.59 | -9 % |
| weight + drop size | 0.56 | -11 % (-35 to +8) | no | 0.58 | -11 % |
| all four instruments | 0.44 | -31 % (-46 to -15) | **yes** | 0.36 | -44 % |

## What each result means

**Drop size.** Only a direct measurement clearly helps, and it holds on
both versions of the experiment (rank correlation 0.94 between them for
this target). Knowing the weight alone does not help here. That sits
awkwardly with chapter 30, where changing the assumed weight of the
M-18B by 15 % moved its estimate by 65 um. Both can be true: across
120 varied passes the weight matters little on average, while for one
aircraft in one condition it can matter a lot. It means the weight is
not a reliable route to the drop size.

**Width elsewhere.** An operator's question, and the one case where a
pair beats its parts: weight and drop size together cut the error by
39 % (interval −56 to −21 %), while each alone is not clear. The two
single-measurement orderings disagree completely (rank correlation
−0.09), so nothing should be read into which single one came first.

**Cards.** A second line or denser cards did not clearly help any
target. More of the same measurement does not break a trade-off between
two unknowns.

**All four instruments together** were not better than drop size alone
for drop size (13.2 against 11.1 um, within noise but outside the 10 %
allowance of the mark). With 120 passes the experiment cannot resolve
differences of that size.

## What went wrong with the third target

The third target was meant to stand for the question chapter 28c-R left
open: does the model carry the spray sideways far enough? The
expectation was that the track over the cards would matter most.

It did not, and the reason is in the design, not the field. Inside the
simulation the spray model is true by construction, so the drift is
whatever the model says for the drop size and wind: a metre or three.
It is already known to 0.6 m from the cards alone, and no instrument
has much left to add.

But the open question is whether the model's drift is right. That
cannot be answered by any estimate made inside the model. It needs a
comparison the model does not control: where the pattern landed against
where the aircraft actually flew and what the wind actually was.

**So the case for recording the track and the wind direction stands,
but on logic, not on this simulation.** They are not needed to sharpen
an estimate; they are needed to test the model at all.

## What to ask for

`chap31_data_request.md` turns this into a short list. In brief:

1. **Drop size** as flown: a measured spectrum, or the rotation speed,
   blade and flow per head from which it follows. Shown here to help.
2. **Aircraft weight** at each pass: cheap, and with drop size it is
   what predicts the pattern elsewhere. Shown here to help as a pair.
3. **The track over the card line and the wind direction at the pass.**
   Not shown to help by this simulation; needed to test the model's
   drift, for the reason above.
4. More or denser cards: no case made for them here.

Nothing has been sent to anyone.

## Expectations recorded beforehand

| expectation | outcome |
|---|---|
| drift: the track first by a wide margin, wind direction second | **wrong**: the track made no clear difference; wind direction and drop size did, slightly |
| drop size: measuring it first | right |
| drop size: among the rest, weight first | **wrong**: weight alone did nothing |
| width elsewhere: the pair much better than either alone | right |
| denser cards help little | right |
| V1, V2 and V3 met | **wrong on all three** |

## Limits

- Everything is inside the spray model and its surrogate. The ranking
  says what would pin down the model's inputs, not whether the model is
  right. The third target shows how much that matters.
- 120 simulated passes are too few to order measurements whose effects
  differ by 10 to 20 %. A larger run might, and would need its own plan.
- The assumed accuracies are judgements (weight to 2 %, drop size to
  10 %, track to 1 m, wind direction to 3 degrees).
- The estimate is the one chapter 30 found overconfident. Error against
  truth is used here, which does not depend on its error bars, but its
  sharp fit still adds noise to every comparison.

## Reproduce

    python tools/test_measurements.py     # about 6 minutes on 4 cores
    python launch_files/chap31/mavsim_chap31.py
