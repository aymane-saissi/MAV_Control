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
<title>Aeris{% if title %} · {{ title }}{% else %} · see what a spray job log really tells you{% endif %}</title>
<meta name="description" content="Aeris turns the log of an aerial spray job into a flow check, a coverage estimate with honest ranges, and a 3D replay.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%23145c3c'/%3E%3Cpath d='M6 22h20M6 16h20M6 10h12' stroke='%23d9f2e3' stroke-width='2.6' stroke-linecap='round'/%3E%3C/svg%3E">
{% if refresh %}<noscript><meta http-equiv="refresh" content="3"></noscript>{% endif %}
{% if replay %}<script type="importmap">{"imports":{"three":"{{ url_for('static', filename='vendor/three.module.min.js') }}","three/addons/controls/OrbitControls.js":"{{ url_for('static', filename='vendor/OrbitControls.js') }}"}}</script>{% endif %}
<style>
:root{--ink:#10201a;--soft:#55655e;--faint:#7d8c85;--line:#dfe5df;--bg:#f6f7f3;--card:#ffffff;--tint:#eaf3ec;--accent:#145c3c;--accent2:#1f7a4d;--onaccent:#ffffff;--warn:#9a5b06;--warnbg:#fdf3dc;--bad:#a3341f;--good:#1f7a4d;--deep:#0e2a1f;--ondeep:#dcebe2;--shadow:0 1px 2px rgba(16,32,26,.05),0 8px 24px rgba(16,32,26,.06)}
@media (prefers-color-scheme:dark){:root{--ink:#e7efe9;--soft:#a5b4ac;--faint:#7f8f87;--line:#27352e;--bg:#0c1411;--card:#131d18;--tint:#16261e;--accent:#5fd19f;--accent2:#7be0b3;--onaccent:#06140d;--warn:#f0c674;--warnbg:#272012;--bad:#ff9482;--good:#7be0b3;--deep:#0a1a13;--ondeep:#cfe3d7;--shadow:none}}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--accent2)}.wrap{max-width:1080px;margin:0 auto;padding:0 22px}
header.top{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
header.top .wrap{display:flex;align-items:center;gap:22px;height:58px}.brand{display:flex;align-items:center;gap:9px;font-weight:750;font-size:1.12rem;letter-spacing:-.01em;color:var(--ink);text-decoration:none}
.brand svg{width:26px;height:26px}.brand small{font-weight:500;color:var(--faint);font-size:.78rem;border:1px solid var(--line);border-radius:99px;padding:1px 8px;margin-left:2px}
nav.links{margin-left:auto;display:flex;gap:20px;font-size:.93rem}nav.links a{color:var(--soft);text-decoration:none}nav.links a:hover{color:var(--ink)}@media (max-width:640px){nav.links a.opt{display:none}}
h1{font-size:clamp(2rem,4.6vw,3.1rem);line-height:1.08;letter-spacing:-.03em;margin:0 0 .35em;font-weight:780;text-wrap:balance}h2{font-size:clamp(1.35rem,2.4vw,1.75rem);letter-spacing:-.02em;line-height:1.2;margin:0 0 .5em;text-wrap:balance}
h3{font-size:1.04rem;margin:0 0 .3em;letter-spacing:-.005em}p{margin:.55em 0}.lead{font-size:1.14rem;color:var(--soft);max-width:34em}.soft{color:var(--soft)}.eyebrow{font-size:.78rem;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:var(--accent2);margin-bottom:.7em}
section{padding:64px 0}section.tight{padding:40px 0}.hero{padding:56px 0 40px}.hero .wrap{display:grid;grid-template-columns:1.02fr 1fr;gap:44px;align-items:center}@media (max-width:860px){.hero .wrap{grid-template-columns:1fr}section{padding:44px 0}}
.shot{border-radius:14px;overflow:hidden;border:1px solid var(--line);box-shadow:var(--shadow);background:#a8c8e2;position:relative}.shot img{display:block;width:100%;height:auto}.shot figcaption{position:absolute;left:10px;bottom:10px;background:rgba(8,18,12,.72);color:#e3efe6;font-size:.74rem;padding:3px 9px;border-radius:6px}
.btn{display:inline-flex;align-items:center;gap:8px;font:inherit;font-weight:650;padding:12px 20px;border-radius:10px;border:1px solid var(--accent);background:var(--accent);color:var(--onaccent);cursor:pointer;text-decoration:none;transition:transform .12s,filter .12s}.btn:hover{filter:brightness(1.08);transform:translateY(-1px)}
.btn.ghost{background:transparent;color:var(--accent2);border-color:var(--line)}.btn.small{padding:8px 14px;font-size:.92rem}.row{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-top:22px}
.assure{display:flex;flex-wrap:wrap;gap:8px 18px;margin-top:20px;color:var(--faint);font-size:.87rem}.assure span::before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--accent2);margin-right:8px;vertical-align:middle}
.grid3{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px}.grid4{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px;box-shadow:var(--shadow)}.card .ico{width:38px;height:38px;border-radius:10px;background:var(--tint);display:grid;place-items:center;margin-bottom:14px;color:var(--accent2)}.card .ico svg{width:20px;height:20px}
.band{background:var(--tint);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.steps{counter-reset:s;display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:26px}.steps li{list-style:none;counter-increment:s;position:relative;padding-top:44px}
.steps li::before{content:counter(s);position:absolute;top:0;left:0;width:32px;height:32px;border-radius:50%;background:var(--accent);color:var(--onaccent);display:grid;place-items:center;font-weight:700;font-size:.95rem}.steps{padding:0;margin:26px 0 0}
.deep{background:var(--deep);color:var(--ondeep)}.deep h2{color:#fff}.deep .eyebrow{color:#7be0b3}.deep li{margin:.5em 0}.deep ul{padding-left:1.1em;margin:.6em 0 0}.deep .cols{display:grid;grid-template-columns:1fr 1.25fr;gap:40px;align-items:start}@media (max-width:820px){.deep .cols{grid-template-columns:1fr}}
.note{background:var(--warnbg);border:1px solid color-mix(in srgb,var(--warn) 45%,transparent);border-radius:12px;padding:13px 16px;margin:16px 0;font-size:.96rem}.bad{color:var(--bad);font-weight:600}.err{background:color-mix(in srgb,var(--bad) 10%,var(--card));border:1px solid var(--bad);color:var(--bad);border-radius:10px;padding:10px 14px;margin:0 0 16px;font-weight:600}
form .field label,label.lab{display:block;font-size:.86rem;font-weight:600;color:var(--soft);margin:0 0 5px}.field{margin-top:14px}input[type=number]{width:100%;padding:10px 11px;border:1px solid var(--line);border-radius:9px;background:var(--bg);color:var(--ink);font:inherit}input[type=number]:focus,.drop:focus-within{outline:2px solid var(--accent2);outline-offset:1px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px}@media (max-width:560px){.two{grid-template-columns:1fr}}.pair{display:grid;grid-template-columns:1.3fr 1fr;gap:6px}.fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:4px 18px;align-items:end}
.drop{display:block;border:2px dashed var(--line);border-radius:12px;padding:26px 18px;text-align:center;cursor:pointer;background:var(--bg);transition:border-color .15s,background .15s}.drop:hover,.drop.over{border-color:var(--accent2);background:var(--tint)}.drop input{position:absolute;opacity:0;width:1px;height:1px}.drop b{display:block;font-size:1.02rem}.drop span{color:var(--faint);font-size:.88rem}
details.more{border:1px solid var(--line);border-radius:12px;padding:0 16px;margin-top:18px;background:var(--bg)}details.more summary{cursor:pointer;padding:13px 0;font-weight:650;list-style:none;display:flex;justify-content:space-between;align-items:center}details.more summary::after{content:"+";font-size:1.3rem;color:var(--faint)}details.more[open] summary::after{content:"–"}details.more[open]{padding-bottom:16px}
code{background:var(--tint);border-radius:5px;padding:1px 6px;font-size:.88em}.check{display:flex;gap:10px;align-items:flex-start;margin-top:16px;font-size:.93rem;color:var(--soft)}.check input{margin-top:5px}
table{border-collapse:collapse;width:100%;font-size:.94rem}th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--faint);font-weight:650;font-size:.8rem;text-transform:uppercase;letter-spacing:.05em}tr:last-child td{border-bottom:0}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}.tablewrap{overflow-x:auto}
.stat{position:relative;overflow:hidden}.stat::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--bar,var(--accent2))}.stat .k{font-size:.84rem;color:var(--soft)}.stat .v{font-size:2rem;font-weight:760;letter-spacing:-.02em;line-height:1.15;margin:4px 0 2px;font-variant-numeric:tabular-nums}.stat .s{font-size:.86rem;color:var(--faint)}
.tag{display:inline-block;font-size:.76rem;font-weight:650;padding:2px 9px;border-radius:99px;background:var(--warnbg);color:var(--warn)}.tag.rec{background:var(--tint);color:var(--good)}.chips{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 0}.chip{font-size:.84rem;border:1px solid var(--line);border-radius:99px;padding:3px 12px;color:var(--soft);background:var(--card)}
.tabs{margin-top:8px}.tabs>input{position:absolute;opacity:0}.tabs>label{display:inline-block;padding:8px 14px;border:1px solid var(--line);border-radius:99px;margin:0 6px 10px 0;cursor:pointer;font-size:.9rem;font-weight:600;color:var(--soft);background:var(--card)}.tabs>input:checked+label{background:var(--accent);border-color:var(--accent);color:var(--onaccent)}.tabs>input:focus-visible+label{outline:2px solid var(--accent2);outline-offset:2px}
.tabs .pane{display:none}.tabs #m1:checked~.p1,.tabs #m2:checked~.p2,.tabs #m3:checked~.p3{display:block}.pane img{width:100%;height:auto;border-radius:12px;border:1px solid var(--line);background:#fff;display:block}
.spin{width:54px;height:54px;border-radius:50%;border:5px solid var(--line);border-top-color:var(--accent2);animation:sp 1s linear infinite;margin:0 auto 22px}@keyframes sp{to{transform:rotate(360deg)}}@media (prefers-reduced-motion:reduce){.spin{animation-duration:4s}html{scroll-behavior:auto}}
.wait{max-width:520px;margin:90px auto;text-align:center}.wait ol{text-align:left;display:inline-block;color:var(--soft);margin:18px auto 0;padding-left:1.2em}.wait li.done{color:var(--good)}.wait li.now{color:var(--ink);font-weight:650}
.replay{position:relative;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:#a8c8e2;margin:16px 0;box-shadow:var(--shadow)}.replay canvas{display:block;width:100%}.replay:fullscreen{border-radius:0;display:flex;flex-direction:column}.replay:fullscreen canvas{flex:1}
.rp-hud{position:absolute;left:12px;top:12px;background:rgba(8,18,12,.78);color:#e8f0e8;padding:7px 12px;border-radius:9px;font-size:.88rem}.rp-hud .on{color:#96eba0;font-weight:700}.rp-hud .off{color:#aab0b5}
.rp-events{position:absolute;right:12px;top:12px;max-width:46%}.rp-event{display:none;background:rgba(150,62,12,.92);color:#fff;padding:7px 12px;border-radius:9px;font-size:.84rem;margin-bottom:6px}
.rp-note{position:absolute;left:12px;bottom:104px;background:rgba(8,18,12,.6);color:#d4e6d6;padding:3px 9px;border-radius:6px;font-size:.72rem;max-width:calc(100% - 24px)}.rp-wait{position:absolute;inset:0;display:grid;place-items:center;color:#16202b}.replay.ready .rp-wait{display:none}
.rp-bar{background:var(--card);padding:10px 14px 12px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:.9rem}.rp-bar button,.rp-bar select{font:inherit;font-size:.88rem;margin:0;padding:7px 12px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer;font-weight:550}
.rp-bar #rp-play{background:var(--accent);border-color:var(--accent);color:var(--onaccent);min-width:76px}.rp-scrubwrap{position:relative;flex:1 1 100%;order:-1}.rp-scrubwrap input{width:100%;margin:0;accent-color:var(--accent2)}.rp-ticks i{position:absolute;top:-3px;width:3px;height:9px;background:#c2551b;border-radius:2px;pointer-events:none}.rp-legend{color:var(--soft);font-size:.82rem;flex:1 1 240px}
footer{border-top:1px solid var(--line);padding:30px 0 50px;color:var(--faint);font-size:.88rem}footer .wrap{display:flex;flex-wrap:wrap;gap:10px 30px;justify-content:space-between}footer p{max-width:46em;margin:0}
.sec{margin-top:46px}.sec>h2{margin-bottom:.35em}.sec>p.soft{margin-top:0}
</style></head><body>
<header class="top"><div class="wrap"><a class="brand" href="{{ url_for('home') }}"><svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="7" fill="#145c3c"/><path d="M6 22h20M6 16h20M6 10h12" stroke="#d9f2e3" stroke-width="2.6" stroke-linecap="round"/></svg>Aeris<small>pilot</small></a>
<nav class="links"><a class="opt" href="{{ url_for('home') }}#how">How it works</a><a class="opt" href="{{ url_for('home') }}#limits">Limits</a><a href="{{ url_for('home') }}#try">Try it</a></nav></div></header>
{{ body|safe }}
<footer><div class="wrap"><p><strong>Aeris</strong> is research software by SaySen. This pilot is a simulation: it measures nothing on the ground and must not be used to decide or to judge a real application.</p><p>Files you upload are read into memory, used for one report and discarded. Nothing is stored.</p></div></footer>
<script>
document.querySelectorAll('.drop').forEach(function(d){var i=d.querySelector('input'),b=d.querySelector('b'),t=b.textContent;function show(){b.textContent=i.files.length?i.files[0].name:t;d.classList.toggle('has',!!i.files.length)}
i.addEventListener('change',show);['dragenter','dragover'].forEach(function(e){d.addEventListener(e,function(ev){ev.preventDefault();d.classList.add('over')})});['dragleave','drop'].forEach(function(e){d.addEventListener(e,function(ev){ev.preventDefault();d.classList.remove('over')})});
d.addEventListener('drop',function(ev){if(ev.dataTransfer.files.length){i.files=ev.dataTransfer.files;show()}})});
</script>
</body></html>"""

ICON = dict(flow='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12h4l3-7 4 14 3-7h4"/></svg>',
            cover='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M3 15h18M9 4v16"/></svg>',
            miss='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7M12 17h.01"/></svg>',
            cube='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/></svg>')

HOME = """
<section class="hero"><div class="wrap">
<div><div class="eyebrow">Aerial application · research pilot</div>
<h1>See what your spray job log really tells you</h1>
<p class="lead">Upload the log of an aerial spray job. Aeris checks the flow the recorder reports, estimates how the field was covered, and replays the flight in 3D, with honest ranges for everything the log does not record.</p>
<form method="post" action="{{ url_for('run') }}" class="row"><input type="hidden" name="span" value="15.9"><button class="btn" name="sample" value="1">Run the sample job</button><a class="btn ghost" href="#try">Upload your own log</a></form>
<div class="assure"><span>About half a minute</span><span>No sign-up</span><span>Your file is not stored</span></div></div>
<figure class="shot" style="margin:0"><img src="{{ url_for('static', filename='hero.jpg') }}" alt="A field seen from above in the 3D replay, lanes coloured by dose, with one dark red stretch where the flow failed" width="940" height="440"><figcaption>The sample job in the 3D replay: one flow fault, one lane left out</figcaption></figure>
</div></section>

<section class="tight"><div class="wrap"><div class="grid4">
<div class="card"><div class="ico">{{ icon.flow|safe }}</div><h3>Flow faults</h3><p class="soft">Lanes where the reported flow departs from the aircraft's own usual behaviour, and what each one likely cost on the ground.</p></div>
<div class="card"><div class="ico">{{ icon.cover|safe }}</div><h3>Coverage, as a range</h3><p class="soft">How much of the field likely had too little or too much, with the range that the missing information leaves open.</p></div>
<div class="card"><div class="ico">{{ icon.cube|safe }}</div><h3>The flight in 3D</h3><p class="soft">Your track replayed in the browser, the ground coloured lane by lane. Pause, scrub, and look around.</p></div>
<div class="card"><div class="ico">{{ icon.miss|safe }}</div><h3>What is missing</h3><p class="soft">Which inputs were recorded and which were guessed, lanes not flown, and anything the model does not cover.</p></div>
</div></div></section>

<section class="band" id="how"><div class="wrap"><div class="eyebrow">How it works</div><h2>From a log file to a report in three steps</h2>
<ol class="steps">
<li><h3>You give it the log</h3><p class="soft">Time, position and the spray switch are enough. Flow asked for and reported, if the recorder has them, unlock the flow check.</p></li>
<li><h3>It tries forty versions of the day</h3><p class="soft">Wind, height, drop size and load are rarely in a log. Aeris lays a model of the spray along your track for forty different sets of them.</p></li>
<li><h3>You read what holds across all forty</h3><p class="soft">Totals and whole lanes that come out the same whatever the conditions are worth acting on. The report says which do.</p></li>
</ol></div></section>

<section id="try"><div class="wrap" style="max-width:820px"><div class="eyebrow">Try it</div><h2>Make a report</h2>
{% if error %}<p class="err" role="alert">{{ error }}</p>{% endif %}
<form class="card" method="post" action="{{ url_for('run') }}" enctype="multipart/form-data">
<label class="drop" tabindex="0"><input type="file" name="log" accept=".csv,text/csv"><b>Drop your log here, or click to choose</b><span>CSV with a header row, up to 6 MB</span></label>
<p class="soft" style="font-size:.9rem;margin-top:12px">Columns: <code>t</code> seconds · <code>spray</code> 1 or 0 · <code>x</code>,<code>y</code> metres or <code>lat</code>,<code>lon</code> degrees. Optional: <code>speed</code>, <code>flow_asked</code>, <code>flow_reported</code>. <a href="{{ url_for('sample') }}">Download the sample file</a> to see one.</p>
<div class="two"><div class="field"><label for="span">Wing span of the aircraft (m)</label><input id="span" type="number" name="span" step="0.1" min="11" max="18.5" value="15.9" required></div>
<div class="field"><label for="ls">Lane spacing (m), if you know it</label><input id="ls" type="number" name="lane_spacing" step="0.1" min="5" max="60" placeholder="worked out from the track"></div></div>
<details class="more"><summary>Add what else you know (optional)</summary>
<p class="soft" style="margin-top:0;font-size:.92rem">Leave blank what was not recorded: each blank becomes the whole range the model covers, and the report widens to match. Give a value and how far off it might be.</p>
<div class="fields">
{% for key, (name, label, unit) in known.items() %}<div class="field"><label>{{ label }}{% if unit %} ({{ unit }}){% endif %}</label><div class="pair"><input type="number" step="any" name="{{ key }}" placeholder="value" aria-label="{{ label }}"><input type="number" step="any" min="0" name="{{ key }}_pm" placeholder="±" aria-label="{{ label }}, how far off"></div></div>{% endfor %}
<div class="field"><label>wind direction it blows from (compass °), for lat/lon files</label><div class="pair"><input type="number" step="any" min="0" max="360" name="wind_from" placeholder="value" aria-label="wind direction"><input type="number" step="any" min="0" max="180" name="wind_from_pm" placeholder="± 20" aria-label="wind direction, how far off"></div></div>
</div>
<label class="check"><input type="checkbox" name="gaps" value="1"><span>Count ground between lanes as part of the field (up to three lane spacings). Use this if a gap is a lane that should have been flown.</span></label>
</details>
<div class="row"><button class="btn" type="submit">Make the report</button><button class="btn ghost" name="sample" value="1" formnovalidate>or run the sample job</button></div>
</form></div></section>

<section class="deep" id="limits"><div class="wrap"><div class="cols">
<div><div class="eyebrow">Straight about limits</div><h2>A simulation, and it says so</h2><p>Aeris is built in the open, chapter by chapter, against published field measurements. Where the model falls short, the report tells you, and widens its ranges to match.</p></div>
<ul><li><strong>A flow fault found in the recorder is real.</strong> Where it landed is an estimate.</li>
<li><strong>The spray model is wrong sideways.</strong> On eight published field passes its pattern sat 4 to 18 m to one side of where the spray landed. The report allows for that, so it speaks about the field and whole lanes, not single spots.</li>
<li><strong>Most logs record very little.</strong> Wind, nozzle setup, height and weather narrow the ranges a great deal when you can supply them.</li>
<li><strong>It has not been tested blind against collectors in a field.</strong> That is the next step, and it needs a partner.</li></ul>
</div></div></section>
"""

WAIT = """<div class="wrap"><div class="wait"><div class="spin" role="status" aria-label="working"></div><h2>Working on your report</h2>
<p class="soft">Usually under a minute. This page updates by itself.</p>
<ol id="steps"><li>Reading the log and finding the lanes</li><li>Laying the spray model along the track, forty times</li><li>Checking the flow and drawing the maps</li></ol></div></div>
<script>(function(){var t0=Date.now()-{{ age }}*1000,li=document.querySelectorAll('#steps li');function paint(){var s=(Date.now()-t0)/1000,k=s<3?0:(s<22?1:2);li.forEach(function(e,i){e.className=i<k?'done':(i===k?'now':'')})}
paint();setInterval(paint,1000);setInterval(function(){fetch('{{ url_for('status', job_id=job_id) }}').then(function(r){return r.json()}).then(function(d){if(d.state!=='running')location.reload()}).catch(function(){})},2000)})();</script>"""

REPORT = """<div class="wrap" style="padding-top:38px;padding-bottom:30px">
<div class="eyebrow">Report</div>
<h1 style="font-size:clamp(1.8rem,3.6vw,2.5rem)">{% if sample %}The sample job{% else %}Your spray job{% endif %}</h1>
<div class="chips"><span class="chip">{{ '%.1f'|format(r.area_ha) }} ha treated</span><span class="chip">{{ r.lanes }} lanes, about {{ '%.0f'|format(r.lane_spacing_m) }} m apart</span>{% if r.released_L %}<span class="chip">{{ '%.0f'|format(r.released_L) }} L released</span>{% endif %}<span class="chip">{{ r.assumed }} of {{ r.inputs }} inputs guessed</span></div>
<div class="note"><strong>Simulation, not measurement.</strong> {{ r.assumed }} of {{ r.inputs }} inputs were not recorded and were guessed across the whole range the model covers.{% if sample %} This job is made up.{% endif %}</div>

<div class="grid4">
<div class="card stat" style="--bar:#c2551b"><div class="k">Flow faults in the recorder</div><div class="v">{% if r.flow %}{{ r.flow.listed|length }}{% else %}–{% endif %}</div><div class="s">{% if r.flow %}of {{ r.flow.checked }} spray runs checked{% elif r.has_flow %}too few runs to check{% else %}no flow columns in the log{% endif %}</div></div>
<div class="card stat" style="--bar:#b23a2a"><div class="k">Likely under-dosed</div><div class="v">{{ pct(r.share_under[1]) }}</div><div class="s">of the field · {{ pct(r.share_under[0]) }} to {{ pct(r.share_under[2]) }}</div></div>
<div class="card stat" style="--bar:#3b6fb5"><div class="k">Likely over-dosed</div><div class="v">{{ pct(r.share_over[1]) }}</div><div class="s">of the field · {{ pct(r.share_over[0]) }} to {{ pct(r.share_over[2]) }}</div></div>
<div class="card stat"><div class="k">Product landing on the field</div><div class="v">{{ pct(r.ledger.on_field[1]) }}</div><div class="s">{{ pct(r.ledger.on_field[0]) }} to {{ pct(r.ledger.on_field[2]) }}</div></div>
</div>
<p class="soft" style="font-size:.88rem">Under-dosed means below 70 % of the dose asked for; over-dosed, above 130 %. The second line is the range across forty sets of conditions.</p>

<div class="sec"><h2>The flight in 3D</h2><p class="soft">Your track, replayed. The ground is coloured as each lane is flown. Choose "See the whole field" to drag and look around.</p>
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
<noscript><p class="soft">The 3D replay needs JavaScript. Everything below does not.</p></noscript></div>

<div class="sec"><h2>Flow</h2>
{% if not r.has_flow %}<p class="soft">The log has no <code>flow_asked</code> and <code>flow_reported</code> columns, so the flow could not be checked and amounts are relative.</p>
{% elif not r.flow %}<p class="soft">Too few spray runs to learn the aircraft's usual flow behaviour.</p>
{% elif not r.flow.listed %}<p>{{ r.flow.checked }} spray runs were checked against the aircraft's own behaviour on its first three. None stood out.</p>
{% else %}<p>{{ r.flow.checked }} spray runs were checked against the aircraft's own behaviour on its first three. <strong>{{ r.flow.listed|length }} stood out.</strong> This part comes from the recorder alone; no model of the spray is involved.</p>
<div class="card tablewrap" style="padding:6px 10px"><table><tr><th>spray run</th><th>starts at</th><th>what the recorder shows</th><th>likely cost on the ground</th></tr>
{% for f in r.flow.listed %}<tr><td><strong>{{ f.window }}</strong></td><td>{{ '%.0f'|format(f.t_start) }} s</td><td>{{ f.what|join('; ') }}</td>
<td>{% if f.footprint %}about <strong>{{ '{:,.0f}'.format(f.footprint.extra_m2[1]) }} m²</strong> more under-dosed ground than if the flow had been as asked ({{ '{:,.0f}'.format(f.footprint.extra_m2[0]) }} to {{ '{:,.0f}'.format(f.footprint.extra_m2[2]) }}); more in {{ f.footprint.draws_with_more }} of {{ f.footprint.draws }} sets of conditions{% else %}<span class="soft">not worked out</span>{% endif %}</td></tr>{% endfor %}</table></div>
<p class="soft" style="font-size:.9rem">The cost is an estimate from the spray model: its size is of the right order, its exact place is not known.</p>{% endif %}</div>

<div class="sec"><h2>Lanes</h2>
{% if r.lane_gaps %}<div class="card tablewrap" style="padding:6px 10px"><table><tr><th>between runs</th><th class="n">spacing</th><th class="n">usual</th><th></th></tr>
{% for g in r.lane_gaps %}<tr><td><strong>{{ g.between_runs[0] }} and {{ g.between_runs[1] }}</strong></td><td class="n">{{ '%.0f'|format(g.spacing_m) }} m</td><td class="n">{{ '%.0f'|format(g.usual_m) }} m</td><td class="soft">not flown, or not part of the field</td></tr>{% endfor %}</table></div>
{% if r.field_added_ha > 0 %}<p class="soft" style="font-size:.9rem">You asked for gaps to count as field: {{ '%.1f'|format(r.field_added_ha) }} ha between lanes were added and are counted as under-dosed where nothing reached them.</p>{% else %}<p class="soft" style="font-size:.9rem">These gaps are not counted in the figures above. Tick "count ground between lanes" on the form if they should be.</p>{% endif %}
{% else %}<p>No gap between neighbouring lanes is wider than one and a half times the usual spacing.</p>{% endif %}</div>

<div class="sec"><h2>The field</h2>
<div class="tabs"><input type="radio" name="m" id="m1" checked><label for="m1">Dose</label><input type="radio" name="m" id="m2"><label for="m2">Chance of too little</label><input type="radio" name="m" id="m3"><label for="m3">How sure</label>
<div class="pane p1"><p class="soft">Dose reaching the ground over the dose asked for, in the middle one of forty sets of conditions. Red is too little, yellow about right, green too much.</p><img alt="map of the dose over the dose asked for" src="{{ r.pictures.median }}"></div>
<div class="pane p2"><p class="soft">In how many of the forty each spot gets less than 70 % of the dose.</p><img alt="map of the share of draws under-dosed" src="{{ r.pictures.under }}"></div>
<div class="pane p3"><p class="soft">How far the forty agree about each spot. Where this is low, the map cannot say. Over the field the agreement averages {{ '%.2f'|format(r.mean_agreement) }} on a scale from 0.33 (no idea) to 1 (certain).</p><img alt="map of agreement between draws" src="{{ r.pictures.agreement }}"></div></div>
<div class="note">Read the maps for the field as a whole and for whole lanes, not for single spots. The spray model's sideways error is allowed for by letting the whole pattern sit up to 15 m to either side, which is most of a lane spacing.</div></div>

<div class="sec"><h2>What was known and what was guessed</h2>
<div class="card tablewrap" style="padding:6px 10px"><table><tr><th>input</th><th>used</th><th></th></tr>
{% for s in r.sheet %}<tr><td>{{ s.name }}</td><td>{% if s.wind %}{% if s.status == 'assumed' %}every direction{% else %}within {{ '%.0f'|format((s.high - s.low) / 2) }}° of what you gave{% endif %}{% elif s.low == s.high %}{{ '%g'|format(s.low) }}{% else %}{{ '%.4g'|format(s.low) }} to {{ '%.4g'|format(s.high) }}{% endif %}</td>
<td><span class="tag {{ 'rec' if s.status != 'assumed' else '' }}">{{ 'recorded' if s.status != 'assumed' else 'guessed' }}</span></td></tr>{% endfor %}</table></div>
<p class="soft" style="font-size:.9rem">Recording the wind, the nozzle setup, the height and the weather narrows the ranges a good deal. Fill them in on the form and run it again.</p>
{% if r.cut %}<h3 class="bad" style="margin-top:1.2em">Outside what the model covers</h3><ul>{% for c in r.cut %}<li>{{ plain.get(c.input, c.input) }}: you gave {{ '%.4g'|format(c.asked[0]) }} to {{ '%.4g'|format(c.asked[1]) }}; the model covers {{ '%g'|format(c.supported[0]) }} to {{ '%g'|format(c.supported[1]) }}. The report uses the part it covers and cannot speak for the rest.</li>{% endfor %}</ul>{% endif %}
{% if r.log.spray_rows_outside_speed_range %}<p class="bad">{{ r.log.spray_rows_outside_speed_range }} spraying rows are at a speed outside {{ '%g'|format(r.log.speed_range[0]) }} to {{ '%g'|format(r.log.speed_range[1]) }} m/s, which the model does not cover.</p>{% endif %}</div>

<div class="sec"><h2>What this report cannot say</h2>
<ul><li>Whether the spray model is right for your aircraft and nozzles. It has not been tested blind against collectors in a field.</li><li>Which single spots were missed. Forty sets of conditions are enough for totals, not for spots.</li>
<li>Anything about drift beyond the field's edge that should be relied on.</li><li>Where the spray landed at the very start and end of a lane.</li></ul>
<p class="soft" style="font-size:.86rem">{{ r.log.rows }} rows in the log, {{ r.log.spray_rows }} spraying, in {{ r.runs }} spray runs; {{ r.log.repeated_times }} repeated times; {{ r.log.gaps_over_2s_while_spraying }} gaps of more than 2 s while spraying. Map cells of {{ '%g'|format(r.cell_m) }} m; {{ r.draws }} sets of conditions.</p>
<div class="row"><a class="btn" href="{{ url_for('home') }}#try">Run another job</a></div></div>
</div>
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
    return page(HOME, known=engine.KNOWN, error=request.args.get('error'), icon=ICON)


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
    if j['state'] == 'running': return page(WAIT, title='working', refresh=True, age=int(time.time() - j['t']), job_id=job_id)
    if j['state'] == 'error': return redirect(url_for('home', error=j['error']))
    return page(REPORT, title='report', replay=True, job_id=job_id, r=j['result'], sample=j['sample'], pct=lambda v: f'{100 * v:.0f} %', plain=engine.PLAIN)


@app.get('/job/<job_id>/replay.json')
def replay_data(job_id):
    j = JOBS.get(job_id)
    if j is None or j['state'] != 'done': abort(404)
    return j['result']['replay']


@app.get('/job/<job_id>/status')
def status(job_id):
    j = JOBS.get(job_id)
    if j is None: abort(404)
    return dict(state=j['state'])


@app.get('/healthz')
def healthz():
    return 'ok'


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8000)))
