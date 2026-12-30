# The Aeris pilot

A small web application for potential customers: upload the log of an
aerial spray job, get back the job report of chapters 34 to 36-R. Flow
faults found in the recorder, how much of the field is likely to have had
too little or too much (as a range), a map, and a plain list of what was
recorded, what was guessed and what the model does not cover.

It says on every page that it is a simulation and not a measurement.

The site opens on a main page that says what Aeris does and what to trust,
with the figures of the sample job. From there a visitor goes to the
workspace, already loaded with that made-up sample job: a 3D
replay of the flight beside a map from above (the drops behind the
aircraft are the spray model's own, chapter 43; the farmland round the
field is made up in code and says so), a timeline of the flow asked
for and reported, a list of findings on the left (click one and the view
goes there), and instruments on the right. "Open log" takes a visitor's
own file. The same findings are available as a page to read or print
("Full report"). It is drawn with three.js, which is kept in
`static/vendor/` (MIT licence) so the page loads nothing from elsewhere.

## Run it on your own machine

From the top of the repository:

    pip install -r requirements.txt
    python pilot/app.py                      # then open http://localhost:8000
    python -m pytest -q pilot                # its tests, about a minute

## What a visitor uploads

A CSV with a header row.

| column | meaning |
|---|---|
| `t` | time in seconds |
| `spray` | 1 while spraying, otherwise 0 |
| `x`, `y` or `lat`, `lon` | position in metres, or in degrees |
| `speed` (optional) | speed over the ground in m/s; worked out from the positions if absent |
| `flow_asked`, `flow_reported` (optional) | boom flow in L/min; without them the flow cannot be checked |

`sample_job.csv` is a made-up job in this format (`make_sample.py` writes
it). Nothing in it comes from a real flight.

Limits: 6 MB, 80,000 rows, 25,000 spraying rows. Larger jobs are mapped on
coarser cells.

The site also reads the layouts an operator is likely to have
(`importer.py`): semicolons or tabs, a decimal comma, common column names,
units in the column name (`Ground Speed (mph)`, `speed_kts`,
`Flow [gal/min]`, `x (ft)`), clock times or dates and times, and on/off
words for the spray switch. It shows the visitor how each column was read.
It does not read any recorder's native format.

## The pilot

The main page has a section that explains the pilot to an operator. In the workspace every finding
has four verdict buttons, and "Pilot record" makes a small file in the
browser for the operator to send: the size of the job, the findings with
their verdicts and the minutes spent, with no position, date or file name.
The site does not receive it. `python pilot/summarise_records.py records/`
counts the records sent in (one folder per operator) against the marks
fixed in `mavsim_python/water_release/chap40_plan.json`.
`python pilot/check_pilot.py` checks all of this on the running site.

## What it does with the file

Reads it into memory, turns latitude and longitude into metres from the
first point, makes the report, and keeps the report in memory for half an
hour so the page can be reloaded; "Delete this review now" in the
workspace removes it at once. Nothing is written to disk and the file
itself is not kept: uploads are held in memory whatever their size.

The flow is checked for every spray run (`water_release/flow_check_r.py`,
chapters 37 to 38-R): a run with no flow reported, or with its readings missing, is
listed under its own run number, with whether a later run flew the same
ground again. Ground flown outside the speed range the model covers is
shown grey and left out of the totals. A field boundary can be given as a
second CSV (`x`,`y` or `lat`,`lon`, the corners in order); ground inside
it that was never flown then counts.

A job flown wholly outside the speeds the spray model covers (45 to
75 m/s) gets a review without the model: the flow check, the lane gaps
and a replay coloured by flow reported over flow asked for, with no dose
map and no coverage figure (chapter 41; `python pilot/check_flow_only.py`).

If the browser cannot start 3D graphics, the visitor is taken to the
written report, which carries the verdict buttons and the pilot record;
`/upload` is an upload page that needs no 3D (chapter 41-R;
`python pilot/check_41r.py`).

"Request a pilot" is a form on the site (`/request`) once the site has
been told where to send requests and how. Set these in the service's
environment, never in the code: `AERIS_REQUEST_TO` (the address requests
go to), `AERIS_SMTP_USER` and `AERIS_SMTP_PASSWORD` (the mail account
that sends them; for Gmail, an app password), and optionally
`AERIS_SMTP_HOST` and `AERIS_SMTP_PORT` (Gmail's by default). A request is
sent as one e-mail and not kept. Without those settings the button leads
to `AERIS_CONTACT` instead (a page, or a `mailto:` address; by default
https://saysen.org).

`python pilot/check_site.py` checks these on the running site (it needs
node with playwright for the browser part).

With `AERIS_CANONICAL_HOST` set (to `aeris.saysen.org`), a visitor who
comes by the service's own `…onrender.com` address is sent on to that
one address; `/healthz` is answered wherever it is asked.

## Putting it on Render

1. In Render choose **New > Blueprint** and pick this repository.
   `render.yaml` at the top of the repository describes the service: one
   Python web service, started with
   `gunicorn --workers 1 --threads 4 --timeout 180 --chdir pilot app:app`.
   Keep it at one worker: reports in progress are held in memory.
2. Render builds it and gives it an address ending in `.onrender.com`.
   Open it and run the sample job.
3. In the service's **Settings > Custom Domains** add `aeris.saysen.org`.
   Render shows the record to create.
4. Where the DNS of `saysen.org` is managed, add that record: a `CNAME`
   for `aeris` pointing at the `.onrender.com` address. Render issues the
   certificate by itself once the record is visible.

A report on the sample job takes about five seconds on a laptop core; on
the smallest paid instance allow up to a minute for a 100 ha job. The free
instance sleeps when idle and takes a while to wake, which makes a poor
first impression.

## Before sending people to it

- The recorded jobs of chapter 28 are **not** in the pilot, and should not
  be added: their terms ask that raw tracks stay out of public
  demonstrations.
- The page tells visitors their file is not stored. If logging or
  analytics are ever added, that sentence must change with them.
- There is no sign-in and no limit on who can use it beyond two reports at
  a time. That is fine for a link shared with a few people, not for
  something advertised.
