# Chapter 40: the commercial pilot

The pilot is meant to measure two things with real operators: the time a
review of a job takes with Aeris against without it, and how many of the
discrepancies it lists an operator judges real and worth acting on.

**Neither has been measured. No operator has used the site, and no pilot
record exists.** Nothing in this chapter is a result about time saved or
about actionable discrepancies.

What this chapter does is fix beforehand what will be measured and what
will count as success, and build what the site lacked for an operator to
take part. Plan and protocol: `chap40_plan.json`, written before the
code. Check: `pilot/check_pilot.py`.

**Five software marks, five met.** They say the site is ready for a pilot
to be run and counted. They say nothing about how the pilot will go.

> **Amended with chapter 41-R, while no record existed.** A review showed that the time mark P1 could be given on a single timing among thirty jobs. P1 is now judged only if at least 20 jobs, and at least two thirds of all jobs, state both times; the summary says how many do. The other marks are unchanged.

## The protocol, fixed beforehand

Operators review their own completed jobs. For each job they upload the
file, look at every finding, give each a verdict (real and worth acting
on; real but minor; not real; cannot tell), state how long the same
review takes them their usual way, and send the record the site makes.

A verdict on the pilot is given only with at least 5 operators and 30
jobs. Fewer is reported as a count.

| mark | what must hold |
|---|---|
| P1 time | the median over jobs of minutes with Aeris over minutes without is 0.5 or less |
| P2 real | at least 70 % of judged findings are real (worth acting on, or minor) |
| P3 actionable | at least 3 findings judged "real, act on it" per 10 jobs |
| P4 not real | no more than 20 % of judged findings are "not real" |
| P5 judged | at least 80 % of findings get a verdict other than "cannot tell" |

Weaknesses of this protocol, known now: minutes without Aeris are the
operator's own estimate, not a timing; operators who agree to a pilot are
not a sample of operators; "real" is an opinion, not a measurement on the
ground; minutes with the page in view overstate attention. A timed
comparison on the same jobs would be better and is not planned.

The five thresholds are mine. They can be changed, but only before the
first record arrives, and the change should be written into the plan.

## What was built

- **An importer for the CSV an operator actually has** (`pilot/importer.py`).
  Commas, semicolons or tabs; a decimal comma; column names by common
  spellings; units taken from the column name (mph, knots, km/h; gallons
  or litres a minute; feet or metres); time as seconds, as a clock time or
  as a date and time (the date is not kept); the spray switch as 1/0 or as
  words; and, with no spray column, spraying taken as asked flow above
  zero. The site shows the visitor how each column was read and every
  conversion made.
- **A verdict on each finding**, four buttons under every flow fault and
  lane gap in the workspace. Kept in the browser only.
- **The pilot record**: a small file made in the browser for the operator
  to download and send. It holds the size of the job, each finding with
  its verdict, the minutes in view, the operator's stated minutes
  without Aeris and a note. The site does not receive it.
- **A summary tool** (`pilot/summarise_records.py`) that turns the
  records sent in into the five measures, and gives no verdict below 5
  operators and 30 jobs.
- **A section of the main page that explains the pilot**: what the
  operator does, what will be counted, and what Aeris will not find. It
  was first built as a page of its own, in another style; it was folded
  into the main page afterwards.

## Results against the software marks

| mark, set beforehand | result | verdict |
|---|---|---|
| C1 the sample job in 12 other layouts gives the same runs and findings, lane spacing within 1 %, volumes within 0.5 % | 12 of 12; largest difference 0.002 % | met |
| C2 8 files that cannot be read are refused with a message naming the column or the fault | 8 of 8 | met |
| C3 a record made from a job in latitude and longitude with dates holds no number near a position, no date, no clock time, no file name, and follows its layout | 22 numbers, none near; none of the others | met |
| C4 on 30 made-up records with known answers the summary is exact | exact; and no verdict given at 29 jobs | met |
| C5 verdicts and the record make no request to the server; the site's tests pass; a 5 MB upload in another layout writes no file | 0 requests; tests pass; 0 files | met |

The twelve layouts: semicolons with decimal commas; tabs; other column
names; speed in mph; speed in knots; flow in gallons a minute; position in
feet; clock times passing midnight; dates and times with latitude and
longitude; on/off words; no spray column; extra columns in another order
with no speed. The messages for the eight refused files are in
`chap40_results.json`.

## Found while filming, after the marks (no mark)

A job read with every spraying speed outside the range the spray model
covers (45 to 75 m/s) made the site fail with a general error. It is now
refused with the speeds that were read and a pointer to the speed
column's unit. This matters for a pilot beyond the bug: an operator whose
aircraft sprays slower than 45 m/s, or who flies a helicopter or a drone,
gets no review at all, although the flow check needs no spray model. A
flow-only review for such jobs is the obvious next piece and is not built.

## What was expected, written beforehand

- C1 "11 or 12 of 12, the likeliest slip being the layout with no spray
  column": 12 of 12; no slip.
- C2 to C5 met: right.
- P1 to P5: no expectation was given. I have no basis for one.

## Limits

- The layouts and the files to refuse were written by the same hand as
  the importer. They show it does what it was built to do, not that it
  reads what operators will bring. No file exported by a real recorder
  has been tried, and no recorder's native format is read.
- The record's layout is version 1 and will change once real records
  show what is missing.
- The record does not name the operator. Who sent what is known only to
  whoever receives the files; the summary tool takes one folder per
  operator.
- Everything about dose on the ground remains a simulation. An operator's
  "real" for a flow fault is a judgement of the recorder's trace; for a
  map it would be a judgement of a simulation, which is why the verdicts
  are on flow faults and lane gaps only.
- "Request a pilot" leads where the site is pointed (`AERIS_CONTACT`);
  by default to saysen.org.

## Files

`pilot/importer.py`, `pilot/summarise_records.py`, `pilot/check_pilot.py`,
`pilot/app.py` (the main page), `pilot/static/workspace.js`;
`chap40_plan.json`, `chap40_results.json`; `launch_files/chap40/`; video
`chap40_commercial_pilot.mp4` at the top of the repository.
