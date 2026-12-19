# Chapter 28c-R: the card stain worked out properly, and how far the unknown inputs move the answer

Chapter 28c found the model's spray pattern 1.5 to 5.5 times too wide on
eight field passes with rotary atomizers. An outside check then showed
the fault lay in how that chapter turned landed drops into card
coverage. This chapter repairs that, tests the repair, and runs the
inputs the paper does not give across what the evidence allows.

Plan: `chap28cR_plan.json`, with an addendum written before any result
was read.

**Three findings.**

1. **The width failure of 28c was an artefact.** With only the stain
   rule repaired and nothing else changed, the width is within 30 % of
   the cards on 7 of 8 passes (6 of 8 measured only where the cards
   stood). Median width 31.5 m against 28.8 m on the cards.
2. **The repair exposes a different failure that the flaw had hidden.**
   The cards' pattern sat 4 to 20 m to one side of the flight line. The
   model, flown "within 15 degrees of the wind" as the paper says,
   moves it 5 to 13 m at most. The shift seen is within reach on 1 pass
   of 5. In 28c this mark looked met only because the faulty rule
   inflated the fine drops that drift furthest.
3. **The unknown drop sizes decide the width.** With the atomizer
   spectra measured by USDA in a wind tunnel, the M-18B is unchanged but
   the Thrush becomes too wide, and the count falls to 5 of 8. No
   document says which spectrum the flights had.

**The verdict of chapter 28c is not changed** (see "What stands").

## What this study is

- **Not blind, and not a re-scoring.** All card readings were known. So
  was an exploratory result for the simple repair (6 of 8). After the
  plan was fixed, a fuller research folder arrived reporting exploratory
  runs for two of the measured spectra as well; the addendum records
  that and, on its advice, makes this a verification and sensitivity
  study in which no case is "the" verdict.
- **What no document gives:** how many atomizers were fitted, where,
  how fast they turned, what drop sizes they made, or whether the
  stated flows were measured. The totals equal rate x nominal width x
  speed exactly, so they may be calculated. With ten heads the flow per
  head (27 and 34 L/min) is above the maker's water reference of
  23 L/min, as reported in the research folder.

## The repair

A drop spreads on the card. Two published relations between drop and
stain diameter are used (`water_release/wsp_cards.py`), both as quoted
by Thomson and Lyn (2011): the USDA-ARS equation (primary) and Hill and
Inaba (1989), under which a drop below 53 um leaves no stain. Drops are
counted and sized **as they land**. Tracer accounting is untouched: the
fate shares still sum to one in every run.

The same landed drops, four ways (median width over the eight passes;
cards 28.8 m):

| stain rule | inputs of 28c: median W80, m | within 30 % | measured spectra: median W80, m | within 30 % |
|---|---|---|---|---|
| chapter 28c: original volume / landed diameter | 71.6 | 0 of 8 | 95.2 | 0 of 8 |
| USDA-ARS stain formula, landed liquid | 31.5 | 7 of 8 | 35.5 | 5 of 8 |
| Hill and Inaba, nothing under 53 um | 28.9 | 7 of 8 | 33.4 | 5 of 8 |
| plain landed liquid volume | 28.7 | 7 of 8 | 33.8 | 5 of 8 |

The three sound rules agree to within about 3 m. The rule of 28c stands
apart by a factor of two to three. The repair does not depend on which
published stain formula is used.

## The cases against the five marks of 28c

Stain rule: USDA-ARS. "As simulated" means the model is not moved to
the cards' centre.

| case | width within 30 %, full profile | the same, at the card stations only | median W80, m | Thrush / M-18B width (cards 0.72) | shift within reach | shape r, centred | shape r, as simulated | variation in swath within x2 |
|---|---|---|---|---|---|---|---|---|
| **repair only**: inputs of 28c | 7 of 8 | 6 of 8 | 31.5 | 0.82 | 1 of 5 | 0.65 | 0.53 | 5 of 8 |
| repair only, second seed | 7 of 8 | 6 of 8 | 31.4 | 0.82 | 1 of 5 | 0.65 | 0.52 | 5 of 8 |
| measured spectrum nearest each aircraft | 5 of 8 | 5 of 8 | 35.5 | 1.05 | 1 of 5 | 0.63 | 0.45 | 6 of 8 |
| the same, second seed | 5 of 8 | 5 of 8 | 35.6 | 1.05 | 1 of 5 | 0.62 | 0.44 | 5 of 8 |
| the same, flown straight into the wind | 5 of 8 | 5 of 8 | 35.2 | 1.01 | 1 of 5 | 0.67 | 0.35 | 6 of 8 |
| the same, 15 degrees off the wind | 4 of 8 | 5 of 8 | 36.0 | 1.11 | 1 of 5 | 0.70 | 0.53 | 6 of 8 |
| next finer measured spectrum | 4 of 8 | 4 of 8 | 39.1 | 1.07 | 1 of 5 | 0.51 | 0.43 | 7 of 8 |
| eight heads | 4 of 8 | 5 of 8 | 36.7 | 1.02 | 1 of 5 | 0.62 | 0.46 | 7 of 8 |
| fourteen heads | 5 of 8 | 5 of 8 | 36.2 | 1.06 | 1 of 5 | 0.65 | 0.45 | 6 of 8 |

Read against the marks (width 6 of 8; ratio within 25 % of 0.72, that
is 0.54 to 0.90; shift 4 of 5; shape 0.6; variation 5 of 8):

- **Repair only:** width met, two-aircraft ratio met (0.82), shape met,
  variation met, **shift not met**. Four of five, a different four
  from chapter 28c.
- **Measured spectra:** width not met (5 of 8), ratio not met (1.05:
  the Thrush comes out as wide as the M-18B), shift not met, shape and
  variation met. Two of five.
- **The conclusion on width reverses across the input cases** (4 to 7
  of 8). Wind angle and head count change little; the drop-size
  spectrum for the Thrush changes a lot.

![eight passes](chap28cR_patterns.png)

## Pass by pass

| pass | wind m/s | cards W80 | repair only | measured spectrum | rule of 28c | cards' centre, m | model's centre at 7.5 deg | most the geometry allows | shape r, centred | as simulated |
|---|---|---|---|---|---|---|---|---|---|---|
| M18B pass 1 | 0.9 | 33.5 | 35.9 | 35.8 | 57 | +5.3 | +1.4 | 5.2 | 0.60 | 0.51 |
| M18B pass 2 | 1.1 | 36.9 | 35.1 | 35.3 | 65 | +9.9 | +1.7 | 6.2 | 0.66 | 0.50 |
| M18B pass 3 | 1.4 | 26.5 | 33.2 | 33.9 | 79 | +13.5 | +2.3 | 9.1 | 0.72 | 0.40 |
| M18B pass 4 | 4.6 | 38.8 | 33.3 | 33.9 | 116 | +19.5 | +5.2 | 13.0 | 0.77 | 0.31 |
| T510G pass 1 | 1.3 | 26.4 | 29.7 | 36.8 | 39 | +4.1 | +1.7 | 8.1 | 0.59 | 0.54 |
| T510G pass 2 | 2.3 | 21.9 | 28.3 | 36.6 | 58 | +8.0 | +2.7 | not bounded | 0.63 | 0.58 |
| T510G pass 3 | 3.0 | 31.1 | 27.5 | 37.0 | 78 | -7.0 | -3.1 | not bounded | 0.49 | 0.71 |
| T510G pass 4 | 3.4 | 17.9 | 26.9 | 35.3 | 98 | -0.4 | -3.3 | not bounded | 0.71 | 0.84 |

- **Width.** The M-18B is the same with either spectrum (its measured
  spectrum, W72 at 200 um, is close to what 28c assumed). The Thrush's
  nearest measured case (W78, 111 um, from a 35 degree blade at
  135 mph) is much finer than assumed and gives 35 to 37 m against 18
  to 31 m on the cards; the coarser W72 gives 27 to 29 m. A 45 degree
  blade turns more slowly than the 35 degrees of the tests, so the real
  spray was probably coarser than W78. That is an argument, not a
  measurement.
- **Thrush pass 4** is too wide in every case (27 to 35 m against
  18 m). Nothing tried explains it.
- **Head layout.** The ten-cage Thrush layout of King et al. (2022), at
  1 to 5 m either side, gives 29 to 24 m with the
  assumed spectrum against 27 to 30 m for the layout used here:
  1 to 3 m narrower. Eight or fourteen heads move the median by about a
  metre.
- **Seeds.** The second seed changes no count in the repair-only case
  and one count (variation, 6 to 5 of 8) with the measured spectra.

## The shift

| | M-18B 1 | M-18B 2 | M-18B 3 | M-18B 4 | Thrush 1 |
|---|---|---|---|---|---|
| cards' centre from the flight line, m | +5.3 | +9.9 | +13.5 | +19.5 | +4.1 |
| model at 7.5 degrees, m | +1.4 | +1.7 | +2.3 | +5.2 | +1.7 |
| model at 15 degrees with the finest measured spray, m | 5.2 | 6.2 | 9.1 | 13.0 | 8.1 |

The cards shifted two to four times further than the model does, and on
four of five passes further than the stated geometry allows at all.
Three explanations, which this data cannot separate:

- the aircraft did not fly over the middle card (there is no track; a
  few metres either way is ordinary);
- the crosswind was larger than "within 15 degrees" of a wind read
  every ten minutes at the airfield's station;
- the model carries the spray sideways too little.

The third would be a physics fault and matters most, but the first two
are entirely plausible and need no fault. Shape correlation without
centring (0.31 to 0.84, median 0.53) is lower than with it (median
0.65) for this reason.

## The same flaw in chapter 24g

Chapter 24g compared the volume median diameter on cards with the
model's, weighting landed diameters by original volume. Rerun with
landed liquid as the weight, against its original mark (7 of 9 groups
within one standard deviation):

| tip | angle | cards, um | model before | model now | |
|---|---|---|---|---|---|
| 4006 | 38 | 207 ± 46 | 256 | 269 | out |
| 4006 | 53 | 218 ± 69 | 238 | 254 | in |
| 4006 | 23 | 294 ± 93 | 284 | 297 | in |
| 4012 | 38 | 249 ± 56 | 256 | 263 | in |
| 4012 | 53 | 273 ± 54 | 232 | 241 | in |
| 4012 | 23 | 373 ± 157 | 278 | 286 | in |
| 4020 | 38 | 266 ± 79 | 275 | 281 | in |
| 4020 | 53 | 264 ± 67 | 267 | 273 | in |
| 4020 | 23 | 415 ± 145 | 317 | 323 | in |

8 of 9 before, 8 of 9 now: met, unchanged. The model's card diameters
rise by 10 to 16 um on most groups, as expected (evaporated fine drops
count for less). The 2009 deposit check from the same run is unchanged
(3 of 5, not met). No other chapter uses landed diameters.

## What stands

- **Chapter 28c's recorded verdict stays: width not met, four of five.**
  It was the pre-registered run and it failed. Its cause is now known
  to be the coverage rule, not the spray. `tests/test_standing_marks.py`
  still holds it, and now also holds this chapter's case results.
- **Withdrawn from 28c:** "the model adds a long tail of fine spray",
  and the link drawn between that and the failures of chapters 24f to
  24h. Also withdrawn: that the shift mark was met in any meaningful
  sense.
- **Not claimed here:** that the model's width is validated. Seven of
  eight depends on an assumed spectrum; with measured spectra it is
  five. The honest statement is: width consistent with the cards for
  the M-18B under every input tried; for the Thrush only if its spray
  was coarser than the nearest wind-tunnel case.

## Expectations recorded beforehand

| expectation | outcome |
|---|---|
| repair only: 5 or 6 of 8 on width | 7 of 8 (6 at the stations) |
| measured spectra: M-18B met, Thrush doubtful, 5 or 6 of 8 | right: 5 of 8, all three misses on the Thrush |
| counts across the input cases from about 3 to 7 of 8 | 4 to 7 |
| S2 met | right for repair only, **wrong** for measured spectra |
| S3 met | **wrong**: 1 of 5 in every case |
| S4, S5 met | right |
| 24g card check still met, diameters a little higher | right |

## What would settle it

Ranked by how much each would narrow the answer:

1. The drop-size spectrum as flown (or rotation speed, blade and flow
   per head, from which it can be estimated).
2. The aircraft's track over the card line, or even its offset from
   the middle card.
3. The wind direction at the time of each pass.
4. How many heads, and where.

A request to the paper's authors for exactly these is drafted in the
research folder and has not been sent.

## Limits

- Eight passes, one card line each.
- The wind-tunnel tests are of water at 2 to 14 L/min per head; none
  used a 45 degree blade; three exceed the maker's later speed limit.
  Below 56 um they do not resolve the spectrum.
- The stain formulas are for other liquids and card batches; only
  relative coverage across a pass is used.
- 80,000 drops a run.

## Reproduce

    python tools/test_rotary_patterns_r.py      # about 3 hours on 4 cores; each run is saved
    python tools/test_stoneville.py             # the 24g check, about 1.5 hours
    python -m pytest -q tests
