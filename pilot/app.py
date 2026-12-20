"""The Aeris pilot as a small web application.

    /               what it is, and the form
    /run            starts a job (an uploaded log, or the sample)
    /job/<id>       waits, then shows the report
    /sample.csv     the made-up sample job

Jobs run in a background thread and are kept in memory for half an hour.
Uploaded files are read into memory and never written to disk. Run with one
worker process (the job store is in memory):

    gunicorn --workers 1 --threads 4 --timeout 180 --chdir pilot app:app
"""
import os, time, uuid, threading, traceback
from pathlib import Path
from flask import Flask, request, redirect, url_for, render_template_string, send_file, abort
import engine

app = Flask(__name__); app.config['MAX_CONTENT_LENGTH'] = 6 * 1024 * 1024
JOBS, LOCK, KEEP_S, MAX_RUNNING = {}, threading.Lock(), 1800, 2
HERE = Path(__file__).resolve().parent

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aeris pilot{% if title %} · {{ title }}{% endif %}</title>{% if refresh %}<meta http-equiv="refresh" content="3">{% endif %}
{% if replay %}<script type="importmap">{"imports":{"three":"{{ url_for('static', filename='vendor/three.module.min.js') }}","three/addons/controls/OrbitControls.js":"{{ url_for('static', filename='vendor/OrbitControls.js') }}"}}</script>{% endif %}
<style>
:root{--ink:#16202b;--soft:#5a6875;--line:#d9e0e6;--bg:#f6f8fa;--card:#fff;--accent:#1f6f54;--warn:#8a5a00;--warnbg:#fff6df;--bad:#9b2c1f}
@media (prefers-color-scheme:dark){:root{--ink:#e6edf3;--soft:#9aa7b3;--line:#2c3742;--bg:#0f151b;--card:#161e26;--accent:#58c79c;--warn:#f0c674;--warnbg:#2a2413;--bad:#ff8b7a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:980px;margin:0 auto;padding:28px 18px 60px}h1{font-size:1.9rem;margin:.2em 0 .3em}h2{font-size:1.25rem;margin:1.8em 0 .5em}h3{font-size:1.02rem;margin:1.2em 0 .3em}
p{margin:.5em 0}a{color:var(--accent)}.soft{color:var(--soft)}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px 20px;margin:14px 0}
.note{background:var(--warnbg);border:1px solid var(--warn);color:var(--ink);border-radius:10px;padding:12px 16px;margin:14px 0}.bad{color:var(--bad);font-weight:600}
table{border-collapse:collapse;width:100%;font-size:.94rem}th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--soft);font-weight:600}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}
.big{font-size:1.7rem;font-weight:700;line-height:1.2}.tag{display:inline-block;font-size:.8rem;padding:1px 8px;border-radius:99px;border:1px solid var(--line);color:var(--soft)}.tag.rec{border-color:var(--accent);color:var(--accent)}
label{display:block;font-size:.9rem;color:var(--soft);margin-top:10px}input[type=number],input[type=text]{width:100%;padding:7px 9px;border:1px solid var(--line);border-radius:7px;background:var(--bg);color:var(--ink);font:inherit}
input[type=file]{margin-top:6px;max-width:100%}button{font:inherit;font-weight:600;padding:10px 18px;border-radius:8px;border:1px solid var(--accent);background:var(--accent);color:#fff;cursor:pointer;margin:14px 10px 0 0}
button.ghost{background:transparent;color:var(--accent)}img{max-width:100%;height:auto;border-radius:8px;border:1px solid var(--line);background:#fff}code{background:var(--bg);border:1px solid var(--line);border-radius:5px;padding:0 5px;font-size:.9em}
.fields{align-items:end}.replay{position:relative;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:#a8c8e2;margin:14px 0}.replay canvas{display:block;width:100%}.replay:fullscreen{border-radius:0;display:flex;flex-direction:column}.replay:fullscreen canvas{flex:1}
.rp-hud{position:absolute;left:10px;top:10px;background:rgba(8,18,10,.78);color:#e8f0e8;padding:6px 10px;border-radius:7px;font-size:.88rem}.rp-hud .on{color:#96eba0;font-weight:700}.rp-hud .off{color:#aab0b5}
.rp-events{position:absolute;right:10px;top:10px;max-width:46%}.rp-event{display:none;background:rgba(120,50,10,.9);color:#fff;padding:6px 10px;border-radius:7px;font-size:.84rem;margin-bottom:6px}
.rp-note{position:absolute;left:10px;bottom:98px;background:rgba(8,18,10,.6);color:#d4e6d6;padding:3px 8px;border-radius:6px;font-size:.72rem}.rp-wait{position:absolute;inset:0;display:grid;place-items:center;color:#16202b}.replay.ready .rp-wait{display:none}
.rp-bar{background:var(--card);padding:8px 12px 10px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:.9rem}.rp-bar button,.rp-bar select{font:inherit;font-size:.88rem;margin:0;padding:6px 11px;border-radius:7px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer;font-weight:500}
.rp-scrubwrap{position:relative;flex:1 1 100%;order:-1}.rp-scrubwrap input{width:100%;margin:0}.rp-ticks i{position:absolute;top:-3px;width:3px;height:9px;background:#c2551b;border-radius:2px;pointer-events:none}.rp-legend{color:var(--soft);font-size:.82rem;flex:1 1 240px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}footer{margin-top:40px;color:var(--soft);font-size:.88rem}
</style></head><body><main>
<p class="soft"><a href="{{ url_for('home') }}"><strong>Aeris</strong></a> · pilot</p>
{{ body|safe }}
<footer>Aeris is research software by SaySen. This pilot is a simulation: it does not measure anything on the ground, and must not be used to decide or to judge a real application.
Files you upload are read into memory, used for this one report and discarded; nothing is stored.</footer>
</main></body></html>"""

HOME = """
<h1>See what a spray job log can and cannot tell you</h1>
<p>Give Aeris the log of an aerial spray job. It lays a model of the spray along the recorded track, for forty different guesses at everything the log does not record, and reports back:</p>
<div class="grid">
<div class="card"><h3>Flow</h3><p class="soft">Lanes where the flow the recorder reports departs from the aircraft's own usual behaviour, and how much ground each fault is likely to have cost.</p></div>
<div class="card"><h3>Coverage</h3><p class="soft">How much of the field is likely to have had too little or too much, as a range, and a map.</p></div>
<div class="card"><h3>What is missing</h3><p class="soft">Which inputs were recorded and which were guessed, lanes not flown, and anything outside what the model covers.</p></div>
</div>
<div class="note"><strong>Read this first.</strong> The map is a simulation. The spray model behind it has been compared with published field measurements and is wrong in known ways: on eight field passes its pattern sat 4 to 18 m to one side of where the spray landed.
The report allows for that, which is why it speaks of ranges and of the field as a whole, not of single spots. A flow fault found in the recorder is real; where it landed is an estimate.</div>
{% if error %}<p class="bad">{{ error }}</p>{% endif %}
<form class="card" method="post" action="{{ url_for('run') }}" enctype="multipart/form-data">
<h2 style="margin-top:0">Try it</h2>
<p>No log to hand? <button class="ghost" name="sample" value="1" formnovalidate>Run the sample job</button> <span class="soft">A made-up job of 23 lanes with one lane left out and one flow fault. <a href="{{ url_for('sample') }}">Download it</a> to see the format.</span></p>
<h3>Your log</h3>
<p class="soft">A CSV file with a header row. Columns: <code>t</code> (seconds), <code>spray</code> (1 while spraying, else 0), and the position as <code>x</code>, <code>y</code> in metres or <code>lat</code>, <code>lon</code> in degrees.
Optional: <code>speed</code> (m/s), and <code>flow_asked</code> with <code>flow_reported</code> (L/min). Up to 6 MB.</p>
<input type="file" name="log" accept=".csv,text/csv">
<div class="pair"><div><label>Wing span of the aircraft (m)</label><input type="number" name="span" step="0.1" min="11" max="18.5" value="15.9" required></div>
<div><label>Lane spacing (m), if you know it; otherwise it is worked out from the track</label><input type="number" name="lane_spacing" step="0.1" min="5" max="60"></div></div>
<h3>Anything else you know</h3>
<p class="soft">Leave blank what was not recorded. Each blank is replaced by the whole range the model covers, and the report widens accordingly. Give a value and how far off it might be.</p>
<div class="grid fields">
{% for key, (name, label, unit) in known.items() %}<div><label>{{ label }}{% if unit %} ({{ unit }}){% endif %}</label><div class="pair"><input type="number" step="any" name="{{ key }}" placeholder="value"><input type="number" step="any" min="0" name="{{ key }}_pm" placeholder="± how far off"></div></div>{% endfor %}
<div><label>wind direction: where it blows from (compass degrees). Only for files with lat and lon</label><div class="pair"><input type="number" step="any" min="0" max="360" name="wind_from" placeholder="value"><input type="number" step="any" min="0" max="180" name="wind_from_pm" placeholder="± (default 20)"></div></div>
</div>
<label style="margin-top:16px"><input type="checkbox" name="gaps" value="1"> Count ground between lanes as part of the field (up to three lane spacings). Use this if a gap in the lanes is a lane that should have been flown.</label>
<button type="submit">Make the report</button>
</form>
<h2>What it is built on</h2>
<p class="soft">A model of aerial spray drops, evaporation and the aircraft's wake, compared chapter by chapter with published field studies; a fast statistical copy of it for booms of hydraulic nozzles, aircraft of 1.4 to 7.5 t and any wind direction; and a flow check learned from each aircraft's own first spray runs.
Every result, including the failures, is in the project's repository.</p>
"""

WAIT = """<h1>Working on it</h1><p>Laying the spray model along the track for forty sets of conditions. This usually takes under a minute; the page refreshes by itself.</p><p class="soft">Started {{ age }} s ago.</p>"""

REPORT = """
<h1>Report{% if sample %}: the sample job{% endif %}</h1>
<div class="note">Simulation, not measurement. {{ r.assumed }} of {{ r.inputs }} inputs were not recorded and were guessed across the whole range the model covers.{% if sample %} This job is made up.{% endif %}</div>
<div class="grid">
<div class="card"><div class="soft">treated area</div><div class="big">{{ '%.1f'|format(r.area_ha) }} ha</div><div class="soft">{{ r.lanes }} lanes, about {{ '%.0f'|format(r.lane_spacing_m) }} m apart</div></div>
<div class="card"><div class="soft">likely under-dosed (below 70 % of the dose)</div><div class="big">{{ pct(r.share_under[1]) }}</div><div class="soft">of the field; anything from {{ pct(r.share_under[0]) }} to {{ pct(r.share_under[2]) }}</div></div>
<div class="card"><div class="soft">likely over-dosed (above 130 %)</div><div class="big">{{ pct(r.share_over[1]) }}</div><div class="soft">anything from {{ pct(r.share_over[0]) }} to {{ pct(r.share_over[2]) }}</div></div>
<div class="card"><div class="soft">product landing on the field</div><div class="big">{{ pct(r.ledger.on_field[1]) }}</div><div class="soft">{{ pct(r.ledger.on_field[0]) }} to {{ pct(r.ledger.on_field[2]) }}{% if r.released_L %} of {{ '%.0f'|format(r.released_L) }} L released{% endif %}</div></div>
</div>

<h2>The flight in 3D</h2>
<p>Your track, replayed. The ground is coloured as each lane is flown. Drag to look around once you choose "See the whole field".</p>
<div class="replay" id="replay" data-src="{{ url_for('replay_data', job_id=job_id) }}">
<div class="rp-wait">Loading the replay…</div><div class="rp-hud" id="rp-hud"></div><div class="rp-events" id="rp-events"></div>
<div class="rp-note">The colours on the ground are a simulation. Surroundings are invented; the aircraft is a schematic at twice its size.</div>
<div class="rp-bar"><div class="rp-scrubwrap"><div class="rp-ticks" id="rp-ticks"></div><input type="range" id="rp-scrub" min="0" max="1000" value="0" aria-label="position in the flight"></div>
<button id="rp-play">Pause</button>
<select id="rp-speed" aria-label="speed"><option value="1">1×</option><option value="5" selected>5×</option><option value="20">20×</option><option value="60">60×</option></select>
<button id="rp-view">See the whole field</button>
<select id="rp-map" aria-label="what the ground shows"><option value="dose">Ground: dose</option><option value="under">Ground: chance of too little</option><option value="agreement">Ground: how sure</option></select>
<button id="rp-full">Full screen</button><span class="rp-legend" id="rp-legend">red: too little · yellow: about right · green: too much</span></div>
</div>
<script type="module" src="{{ url_for('static', filename='replay.js') }}"></script>
<noscript><p class="soft">The 3D replay needs JavaScript. Everything below does not.</p></noscript>

<h2>Flow</h2>
{% if not r.has_flow %}<p class="soft">The log has no <code>flow_asked</code> and <code>flow_reported</code> columns, so the flow could not be checked and amounts are relative.</p>
{% elif not r.flow %}<p class="soft">Too few spray runs to learn the aircraft's usual flow behaviour.</p>
{% elif not r.flow.listed %}<p>{{ r.flow.checked }} spray runs were checked against the aircraft's own behaviour on its first three. None stood out.</p>
{% else %}<p>{{ r.flow.checked }} spray runs were checked against the aircraft's own behaviour on its first three. <strong>{{ r.flow.listed|length }} stood out.</strong> This part comes from the recorder alone; no model of the spray is involved.</p>
<table><tr><th>spray run</th><th>starts at</th><th>what the recorder shows</th><th>likely cost on the ground</th></tr>
{% for f in r.flow.listed %}<tr><td>{{ f.window }}</td><td>{{ '%.0f'|format(f.t_start) }} s</td><td>{{ f.what|join('; ') }}</td>
<td>{% if f.footprint %}about {{ '%.0f'|format(f.footprint.extra_m2[1]) }} m² more under-dosed ground than if the flow had been as asked ({{ '%.0f'|format(f.footprint.extra_m2[0]) }} to {{ '%.0f'|format(f.footprint.extra_m2[2]) }}); more in {{ f.footprint.draws_with_more }} of {{ f.footprint.draws }} sets of conditions{% else %}<span class="soft">not worked out</span>{% endif %}</td></tr>{% endfor %}</table>
<p class="soft">The cost is an estimate from the spray model: its size is of the right order, its exact place is not known.</p>{% endif %}

<h2>Lanes</h2>
{% if r.lane_gaps %}<table><tr><th>between runs</th><th class="n">spacing</th><th class="n">usual</th><th></th></tr>
{% for g in r.lane_gaps %}<tr><td>{{ g.between_runs[0] }} and {{ g.between_runs[1] }}</td><td class="n">{{ '%.0f'|format(g.spacing_m) }} m</td><td class="n">{{ '%.0f'|format(g.usual_m) }} m</td><td class="soft">not flown, or not part of the field</td></tr>{% endfor %}</table>
{% if r.field_added_ha > 0 %}<p class="soft">You asked for gaps to count as field: {{ '%.1f'|format(r.field_added_ha) }} ha between lanes were added and are counted as under-dosed where nothing reached them.</p>{% else %}<p class="soft">These gaps are not counted in the figures above. Tick "count ground between lanes" on the form if they should be.</p>{% endif %}
{% else %}<p>No gap between neighbouring lanes is wider than one and a half times the usual spacing.</p>{% endif %}

<h2>The field</h2>
<p>Dose reaching the ground over the dose asked for, in the middle one of forty sets of conditions. Red is too little, yellow about right, green too much.</p>
<img alt="map of the dose over the dose asked for" src="{{ r.pictures.median }}">
<p>In how many of the forty each spot gets less than 70 % of the dose.</p>
<img alt="map of the share of draws under-dosed" src="{{ r.pictures.under }}">
<p>How far the forty agree about each spot (too little, about right, too much). Where this is low, the map cannot say. Over the field the agreement averages {{ '%.2f'|format(r.mean_agreement) }} on a scale from 0.33 (no idea) to 1 (certain).</p>
<img alt="map of agreement between draws" src="{{ r.pictures.agreement }}">
<div class="note">Read the maps for the field as a whole and for whole lanes, not for single spots. The spray model's sideways error is allowed for by letting the whole pattern sit up to 15 m to either side, which is most of a lane spacing.
Recording the wind, the nozzle setup, the height and the weather narrows the ranges a good deal; nothing yet makes the map reliable spot by spot.</div>

<h2>What was known and what was guessed</h2>
<table><tr><th>input</th><th>used</th><th></th></tr>
{% for s in r.sheet %}<tr><td>{{ s.name }}</td><td>{% if s.wind %}{% if s.status == 'assumed' %}every direction{% else %}within {{ '%.0f'|format((s.high - s.low) / 2) }}° of what you gave{% endif %}{% elif s.low == s.high %}{{ '%g'|format(s.low) }}{% else %}{{ '%.4g'|format(s.low) }} to {{ '%.4g'|format(s.high) }}{% endif %}</td>
<td><span class="tag {{ 'rec' if s.status != 'assumed' else '' }}">{{ 'recorded' if s.status != 'assumed' else 'guessed' }}</span></td></tr>{% endfor %}</table>
{% if r.cut %}<h3 class="bad">Outside what the model covers</h3><ul>{% for c in r.cut %}<li>{{ plain.get(c.input, c.input) }}: you gave {{ '%.4g'|format(c.asked[0]) }} to {{ '%.4g'|format(c.asked[1]) }}; the model covers {{ '%g'|format(c.supported[0]) }} to {{ '%g'|format(c.supported[1]) }}. The report uses the part it covers and cannot speak for the rest.</li>{% endfor %}</ul>{% endif %}
{% if r.log.spray_rows_outside_speed_range %}<p class="bad">{{ r.log.spray_rows_outside_speed_range }} spraying rows are at a speed outside {{ '%g'|format(r.log.speed_range[0]) }} to {{ '%g'|format(r.log.speed_range[1]) }} m/s, which the model does not cover.</p>{% endif %}

<h2>The log</h2>
<p class="soft">{{ r.log.rows }} rows, {{ r.log.spray_rows }} spraying, in {{ r.runs }} spray runs. {{ r.log.repeated_times }} repeated times; {{ r.log.gaps_over_2s_while_spraying }} gaps of more than 2 s while spraying. Map cells of {{ '%g'|format(r.cell_m) }} m; {{ r.draws }} sets of conditions.</p>

<h2>What this report cannot say</h2>
<ul><li>Whether the spray model is right for your aircraft and nozzles. It has not been tested blind against collectors in a field.</li><li>Which single spots were missed. Forty sets of conditions are enough for totals, not for spots.</li>
<li>Anything about drift beyond the field's edge that should be relied on.</li><li>Where the spray landed at the very start and end of a lane.</li></ul>
<p><a href="{{ url_for('home') }}">Run another</a></p>
"""


def page(body, **kw):
    return render_template_string(PAGE, body=render_template_string(body, **kw), title=kw.get('title'), refresh=kw.get('refresh'), replay=kw.get('replay'))


def work(job_id, text, span, lane_spacing, known, gaps, wind_from, wind_pm):
    try:
        T = engine.read_log(text, lane_spacing)
        if wind_from is not None and not T['north_up']: wind_from = None          # a direction means nothing without north
        result = engine.run(T, span, known, gaps, wind_from, wind_pm); JOBS[job_id].update(state='done', result=result)
    except engine.LogError as e:
        JOBS[job_id].update(state='error', error=str(e))
    except Exception:
        traceback.print_exc(); JOBS[job_id].update(state='error', error='Something went wrong while making the report. The file may hold something this pilot does not expect.')


@app.get('/')
def home():
    return page(HOME, known=engine.KNOWN, error=request.args.get('error'))


@app.get('/sample.csv')
def sample():
    return send_file(HERE / 'sample_job.csv', mimetype='text/csv', as_attachment=True, download_name='aeris_sample_job.csv')


@app.post('/run')
def run():
    now = time.time()
    with LOCK:
        for k in [k for k, j in JOBS.items() if now - j['t'] > KEEP_S]: del JOBS[k]
        if sum(j['state'] == 'running' for j in JOBS.values()) >= MAX_RUNNING: return redirect(url_for('home', error='The pilot is busy with other reports. Please try again in a minute.'))
    is_sample = request.form.get('sample') == '1'; f = request.files.get('log')
    if is_sample: text = (HERE / 'sample_job.csv').read_text()
    elif f and f.filename:
        try: text = f.read().decode('utf-8-sig')
        except UnicodeDecodeError: return redirect(url_for('home', error='The file is not plain text. Save it as CSV (UTF-8).'))
    else: return redirect(url_for('home', error='Choose a file, or run the sample job.'))
    num = lambda name: float(request.form[name]) if request.form.get(name, '').strip() else None
    try:
        span = num('span') or 15.9; known = {}
        for key, (name, _, _) in engine.KNOWN.items():
            v = num(key)
            if v is not None: pm = abs(num(key + '_pm') or 0.0); known[name] = (v - pm, v + pm)
        lane, wind_from, wind_pm = num('lane_spacing'), num('wind_from'), num('wind_from_pm') or 20.0
    except ValueError: return redirect(url_for('home', error='One of the numbers on the form could not be read.'))
    job_id = uuid.uuid4().hex; JOBS[job_id] = dict(state='running', t=now, sample=is_sample)
    threading.Thread(target=work, args=(job_id, text, span, lane, known, request.form.get('gaps') == '1', wind_from, wind_pm), daemon=True).start()
    return redirect(url_for('job', job_id=job_id))


@app.get('/job/<job_id>')
def job(job_id):
    j = JOBS.get(job_id)
    if j is None: abort(404)
    if j['state'] == 'running': return page(WAIT, title='working', refresh=True, age=int(time.time() - j['t']))
    if j['state'] == 'error': return redirect(url_for('home', error=j['error']))
    return page(REPORT, title='report', replay=True, job_id=job_id, r=j['result'], sample=j['sample'], pct=lambda v: f'{100 * v:.0f} %', plain=engine.PLAIN)


@app.get('/job/<job_id>/replay.json')
def replay_data(job_id):
    j = JOBS.get(job_id)
    if j is None or j['state'] != 'done': abort(404)
    return j['result']['replay']


@app.get('/healthz')
def healthz():
    return 'ok'


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8000)))
