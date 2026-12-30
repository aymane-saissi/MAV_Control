"""The Aeris pilot as a small web application.

    /                    the main page
    /job/sample          the workspace on the made-up sample job (also /demo)
    /run                 starts a job from an uploaded log
    /job/<id>            the workspace on that job (it waits while the job is made)
    /job/<id>/data.json  what the workspace draws
    /job/<id>/report     the same findings as a page to read or print
    /sample.csv          the sample job's file

Jobs run in a background thread and are kept in memory for half an hour.
Uploaded files are read into memory and never written to disk. Run with one
worker process (the job store is in memory):

    gunicorn --workers 1 --threads 4 --timeout 180 --chdir pilot app:app
"""
import os, time, uuid, threading, traceback
from pathlib import Path
import io
from flask import Flask, Request, request, redirect, url_for, render_template_string, send_file, abort
import engine

class MemoryRequest(Request):
    """uploads are held in memory whatever their size: the default would put anything over 500 kB in a temporary file on disk"""
    def _get_file_stream(self, total_content_length, content_type, filename=None, content_length=None):
        return io.BytesIO()


app = Flask(__name__); app.request_class = MemoryRequest; app.config['MAX_CONTENT_LENGTH'] = 6 * 1024 * 1024


@app.before_request
def one_address():
    """the site has one address. A visitor who comes by the host's own name for the service (…onrender.com) is sent to it; the health check is left alone."""
    home = os.environ.get('AERIS_CANONICAL_HOST', '').strip().lower(); host = request.host.split(':')[0].lower()
    if home and host != home and host.endswith('.onrender.com') and request.path != '/healthz' and request.method in ('GET', 'HEAD'):
        return redirect('https://' + home + request.full_path.rstrip('?'), code=301)
# "Request a pilot": a form on this site, sent by e-mail, when the site has been given somewhere to send it and the means (all in the environment, never in the code):
#   AERIS_REQUEST_TO     the address requests go to
#   AERIS_SMTP_USER, AERIS_SMTP_PASSWORD     the mail account that sends them (for Gmail: an app password); AERIS_SMTP_HOST and AERIS_SMTP_PORT default to Gmail's
# Without them the button leads to AERIS_CONTACT instead (a page, or a mailto: address).
def mail_ready():
    return all(os.environ.get(k) for k in ('AERIS_REQUEST_TO', 'AERIS_SMTP_USER', 'AERIS_SMTP_PASSWORD'))


CONTACT = '/request' if mail_ready() else os.environ.get('AERIS_CONTACT', 'https://saysen.org')
ASKED = {}                                                                 # address -> times of recent requests, to refuse a flood
JOBS, LOCK, KEEP_S, MAX_RUNNING = {}, threading.Lock(), 1800, 2
HERE = Path(__file__).resolve().parent

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aeris{% if title %} · {{ title }}{% else %} · see what a spray job log really tells you{% endif %}</title>
<meta name="description" content="Aeris turns the log of an aerial spray job into a flow check, a coverage estimate with honest ranges, and a 3D replay.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%2314181e'/%3E%3Cpath d='M5 23L16 7l11 16' fill='none' stroke='%23ffb224' stroke-width='3' stroke-linejoin='round'/%3E%3Cpath d='M10 19h12' stroke='%23e6eaf0' stroke-width='2.4'/%3E%3C/svg%3E">
{% if refresh %}<meta http-equiv="refresh" content="3">{% endif %}
{% if replay %}<script type="importmap">{"imports":{"three":"{{ url_for('static', filename='vendor/three.module.min.js') }}","three/addons/controls/OrbitControls.js":"{{ url_for('static', filename='vendor/OrbitControls.js') }}"}}</script>{% endif %}
<style>
:root{--ink:#e6eaf0;--soft:#9aa4b2;--faint:#6b7684;--line:#262d38;--bg:#0d1014;--card:#14181e;--tint:#191e26;--accent:#ffb224;--accent2:#56c7e8;--onaccent:#1a1203;--warn:#ffb224;--warnbg:rgba(255,178,36,.07);--bad:#ff6b57;--good:#5fd38d;--deep:#14181e;--ondeep:#9aa4b2;--shadow:none;--amber:#ffb224;--mono:ui-monospace,"SF Mono","JetBrains Mono","Cascadia Mono",Menlo,Consolas,monospace;--sans:"Inter Tight","Inter",ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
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
.vrow{display:flex;flex-wrap:wrap;gap:8px 18px;justify-content:space-between;align-items:center;padding:10px 0;border-bottom:1px solid var(--line)}.vrow:last-child{border-bottom:0}.vbtn{display:flex;gap:5px;flex-wrap:wrap}.vbtn button{font:500 11px/1 var(--mono);padding:7px 9px;border:1px solid var(--line);border-radius:5px;background:transparent;color:var(--soft);cursor:pointer}.vbtn button:hover{color:var(--ink);border-color:var(--soft)}.vbtn button[aria-pressed=true]{background:var(--amber);border-color:var(--amber);color:#1a1203}.vbtn button[data-v=not_real][aria-pressed=true]{background:var(--bad);border-color:var(--bad);color:#fff}input[type=text]{width:100%;padding:10px 11px;border:1px solid var(--line);border-radius:9px;background:var(--bg);color:var(--ink);font:inherit}
/* the console identity of the workspace and the main page: graphite, hairlines, amber, monospace figures */
body{font-family:var(--sans)}header.top{background:rgba(13,16,20,.86)}header.top .wrap{height:54px}.brand{font-weight:700;letter-spacing:.18em;font-size:13px;gap:10px}.brand svg{width:24px;height:24px}
nav.links a{font-size:14px}.eyebrow{font-family:var(--mono);font-size:11px;font-weight:500;letter-spacing:.16em;color:var(--amber)}h1{font-weight:760;letter-spacing:-.03em}
.card{border-radius:8px;padding:20px}.stat .v{font-family:var(--mono);font-weight:600;letter-spacing:-.02em}.stat .k,th{font-family:var(--mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--faint);font-weight:500}.stat::before{width:3px}
.chip{font-family:var(--mono);font-size:11.5px;border-radius:5px;background:var(--card)}.note{border-radius:8px;border-color:rgba(255,178,36,.35)}.note strong{color:var(--amber)}
.btn{border-radius:7px;font-size:15px;padding:11px 18px}.btn.ghost{color:var(--ink)}.tabs>label{border-radius:6px;font-family:var(--mono);font-size:12px;font-weight:500}.pane img,.card img{border-radius:6px;border-color:var(--line);background:var(--card)}
td strong{color:var(--ink)}td{color:var(--soft)}td:first-child{color:var(--ink);font-family:var(--mono)}details summary{color:var(--soft)}
@media print{:root{--ink:#111;--soft:#333;--faint:#555;--line:#bbb;--bg:#fff;--card:#fff;--tint:#f3f3f3;--warnbg:#fff7e0;--amber:#8a5a00;--accent:#8a5a00;--accent2:#12506a;--bad:#a3341f}header.top,.btn,footer{display:none}body{font-size:12px}}
</style></head><body>
<header class="top"><div class="wrap"><a class="brand" href="{{ url_for('home') }}"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M5 25L16 6l11 19" fill="none" stroke="#ffb224" stroke-width="3" stroke-linejoin="round"/><path d="M10 20h12" stroke="#e6eaf0" stroke-width="2.4"/></svg>AERIS</a>
<nav class="links"><a href="{{ url_for('job', job_id=job_id) }}">Workspace</a></nav></div></header>
{{ body|safe }}
<footer><div class="wrap"><p><strong>Aeris</strong> is research software by SaySen. This pilot is a simulation: it measures nothing on the ground and must not be used to decide or to judge a real application.</p><p>Your file is read in memory and not kept. The review stays in memory for up to 30 minutes, or until you delete it. Nothing is written to disk.</p></div></footer>
<script>
document.querySelectorAll('.drop').forEach(function(d){var i=d.querySelector('input'),b=d.querySelector('b'),t=b.textContent;function show(){b.textContent=i.files.length?i.files[0].name:t;d.classList.toggle('has',!!i.files.length)}
i.addEventListener('change',show);['dragenter','dragover'].forEach(function(e){d.addEventListener(e,function(ev){ev.preventDefault();d.classList.add('over')})});['dragleave','drop'].forEach(function(e){d.addEventListener(e,function(ev){ev.preventDefault();d.classList.remove('over')})});
d.addEventListener('drop',function(ev){if(ev.dataTransfer.files.length){i.files=ev.dataTransfer.files;show()}})});
</script>
</body></html>"""

REPORT = """<div class="wrap" style="padding-top:38px;padding-bottom:30px">
<div class="eyebrow">Report</div>
<h1 style="font-size:clamp(1.8rem,3.6vw,2.5rem)">{% if sample %}The sample job{% else %}Your spray job{% endif %}</h1>
<div class="chips"><span class="chip">{{ '%.1f'|format(r.area_ha) }} ha {{ 'inside the boundary' if r.boundary_given else 'treated' }}</span>{% if r.not_assessed_ha > 0 %}<span class="chip">{{ '%.1f'|format(r.not_assessed_ha) }} ha not assessed (speed outside the model)</span>{% endif %}<span class="chip">{{ r.lanes }} lanes, about {{ '%.0f'|format(r.lane_spacing_m) }} m apart</span>{% if r.released_L %}<span class="chip">{{ '%.0f'|format(r.released_L) }} L released</span>{% endif %}<span class="chip">{{ r.assumed }} of {{ r.inputs }} inputs guessed</span></div>
{% if r.read_as and not sample %}<details style="margin:10px 0"><summary class="soft" style="cursor:pointer;font-size:.9rem">How your file was read</summary><ul class="soft" style="font-size:.9rem">{% for n in r.read_as %}<li>{{ n }}</li>{% endfor %}</ul></details>{% endif %}
{% if r.flow and r.flow.whole_job %}<div class="note" style="border-color:var(--bad)"><strong style="color:var(--bad)">{% if r.flow.whole_job == 'no flow' %}No spray run in this file reports any flow.{% elif r.flow.whole_job == 'readings missing' %}No spray run in this file has flow readings.{% else %}No spray run in this file has usable flow readings.{% endif %}</strong> Either nothing was sprayed or the flow meter did not work: the recorder cannot tell which.{% if not r.flow_only %} The maps below assume the flow asked for.{% endif %}</div>{% endif %}
{% if no3d %}<div class="note"><strong>Your browser could not start 3D graphics,</strong> so here is the written report. Everything Aeris found is on this page; only the replay is missing. <a href="{{ url_for('upload') }}">Review your own log</a></div>{% endif %}
<div class="note"><strong>Simulation, not measurement.</strong> {{ r.assumed }} of {{ r.inputs }} inputs were not recorded and were guessed across the whole range the model covers.{% if sample %} This job is made up.{% endif %}</div>

<div class="grid4">
<div class="card stat" style="--bar:#ffb224"><div class="k">Flow faults in the recorder</div><div class="v">{% if r.flow %}{{ r.flow.listed|length }}{% else %}–{% endif %}</div><div class="s">{% if r.flow %}of {{ r.flow.checked }} spray runs checked{% elif r.has_flow %}too few runs to check{% else %}no flow columns in the log{% endif %}</div></div>
<div class="card stat" style="--bar:#ff6b57"><div class="k">Likely under-dosed</div><div class="v">{{ pct(r.share_under[1]) }}</div><div class="s">of the field · {{ pct(r.share_under[0]) }} to {{ pct(r.share_under[2]) }}</div></div>
<div class="card stat" style="--bar:#56c7e8"><div class="k">Likely over-dosed</div><div class="v">{{ pct(r.share_over[1]) }}</div><div class="s">of the field · {{ pct(r.share_over[0]) }} to {{ pct(r.share_over[2]) }}</div></div>
<div class="card stat"><div class="k">Product landing on the field</div><div class="v">{{ pct(r.ledger.on_field[1]) }}</div><div class="s">{{ pct(r.ledger.on_field[0]) }} to {{ pct(r.ledger.on_field[2]) }}{% if r.ledger.not_assessed[1] > 0.005 %} · {{ pct(r.ledger.not_assessed[1]) }} more on ground not assessed{% endif %}</div></div>
</div>
<p class="soft" style="font-size:.88rem">Under-dosed means below 70 % of the dose asked for; over-dosed, above 130 %. The second line is the range across forty sets of conditions.</p>

<div class="row" style="margin-top:8px"><a class="btn" href="{{ url_for('job', job_id=job_id) }}">Open in the 3D workspace</a></div>

<div class="sec"><h2>Flow</h2>
{% if not r.has_flow %}<p class="soft">The log has no flow asked for and flow reported, so the flow could not be checked and amounts are relative.</p>
{% elif not r.flow %}<p class="soft">Too few spray runs to learn the aircraft's usual flow behaviour.</p>
{% elif not r.flow.listed %}<p>{{ r.flow.checked }} spray runs were checked against the usual flow of this job (the middle of its {{ r.flow.usual_from }} ordinary runs). None stood out.</p>
{% else %}<p>{{ r.flow.checked }} spray runs were checked against the usual flow of this job (the middle of its {{ r.flow.usual_from }} ordinary runs). <strong>{{ r.flow.listed|length + r.flow.more }} stood out.</strong> This part comes from the recorder alone; no model of the spray is involved.</p>
<div class="card tablewrap" style="padding:6px 10px"><table><tr><th>spray run</th><th>starts at</th><th>what the recorder shows</th><th>likely cost on the ground<br><span style="font-weight:400;text-transform:none;letter-spacing:0">an estimate from the spray model, not from the recorder</span></th></tr>
{% for f in r.flow.listed %}<tr><td><strong>{{ f.run }}</strong></td><td>{{ '%.0f'|format(f.t_start) }} s</td><td>{% if f.kind != 'flow fault' %}<strong class="bad">{{ f.kind }}</strong>: {% endif %}{{ f.what|join('; ') }}</td>
<td>{% if f.flown_again %}the same ground was flown again by run{{ 's' if f.flown_again_by|length > 1 else '' }} {{ f.flown_again_by|join(', ') }}{% elif f.footprint %}about <strong>{{ '{:,.0f}'.format(f.footprint.extra_m2[1]) }} m²</strong> more under-dosed ground than if the flow had been as asked ({{ '{:,.0f}'.format(f.footprint.extra_m2[0]) }} to {{ '{:,.0f}'.format(f.footprint.extra_m2[2]) }}); more in {{ f.footprint.draws_with_more }} of {{ f.footprint.draws }} sets of conditions{% elif f.kind == 'readings missing' %}<span class="soft">not known: the map assumes the flow asked for on this run</span>{% else %}<span class="soft">not worked out</span>{% endif %}</td></tr>{% endfor %}</table></div>
{% if r.flow.more %}<p class="soft" style="font-size:.9rem">and {{ r.flow.more }} more.</p>{% endif %}
{% for c in r.flow.cautions %}<p class="soft" style="font-size:.9rem">{{ c }}</p>{% endfor %}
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
<div class="note">Read the maps for the field as a whole and for whole lanes, not for single spots. On eight published field passes the spray model's pattern sat 4 to 18 m to one side of where the spray landed. The maps allow for that by letting the whole pattern sit up to 15 m to either side, which is most of a lane spacing and still short of the largest error seen.</div></div>

<div class="sec"><h2>What was known and what was guessed</h2>
<div class="card tablewrap" style="padding:6px 10px"><table><tr><th>input</th><th>used</th><th></th></tr>
{% for s in r.sheet %}<tr><td>{{ s.name }}</td><td>{% if s.wind %}{% if s.status == 'assumed' %}every direction{% else %}within {{ '%.0f'|format((s.high - s.low) / 2) }}° of what you gave{% endif %}{% elif s.low == s.high %}{{ '%g'|format(s.low) }}{% else %}{{ '%.4g'|format(s.low) }} to {{ '%.4g'|format(s.high) }}{% endif %}</td>
<td><span class="tag {{ 'rec' if s.status != 'assumed' else '' }}">{{ 'recorded' if s.status != 'assumed' else 'guessed' }}</span></td></tr>{% endfor %}</table></div>
<p class="soft" style="font-size:.9rem">Recording the wind, the nozzle setup, the height and the weather narrows the ranges a good deal. Fill them in on the form and run it again.</p>
{% if r.cut %}<h3 class="bad" style="margin-top:1.2em">Outside what the model covers</h3><ul>{% for c in r.cut %}<li>{{ plain.get(c.input, c.input) }}: you gave {{ '%.4g'|format(c.asked[0]) }} to {{ '%.4g'|format(c.asked[1]) }}; the model covers {{ '%g'|format(c.supported[0]) }} to {{ '%g'|format(c.supported[1]) }}. The report uses the part it covers and cannot speak for the rest.</li>{% endfor %}</ul>{% endif %}
{% if r.log.spray_rows_outside_speed_range %}<p class="bad">{{ r.log.spray_rows_outside_speed_range }} spraying rows are at a speed outside {{ '%g'|format(r.log.speed_range[0]) }} to {{ '%g'|format(r.log.speed_range[1]) }} m/s, which the model does not cover.</p>{% endif %}</div>

<div class="sec" id="verdicts"><h2>Your verdicts, and the pilot record</h2>
<p class="soft">For operators taking part in a pilot. Say of each finding whether it is real, then download the record and send it to SaySen. It is made in your browser; this site does not receive it.</p>
<div class="card" style="padding:14px 18px">{% for f in record.findings %}<div class="vrow" data-k="{{ f.id }}"><div><strong>{% if f.type == 'flow' %}Spray run {{ f.run }}{% else %}Between runs {{ f.between_runs[0] }} and {{ f.between_runs[1] }}{% endif %}</strong> <span class="soft">{{ f.what|join('; ') }}</span></div>
<div class="vbtn">{% for v, label in (('act', 'Real, act on it'), ('minor', 'Real, minor'), ('not_real', 'Not real'), ('cannot_tell', 'Cannot tell')) %}<button type="button" data-v="{{ v }}" aria-pressed="false">{{ label }}</button>{% endfor %}</div></div>{% else %}<p class="soft" style="margin:0">Nothing was listed on this job, so there is nothing to judge. The record can still be sent: it says so.</p>{% endfor %}</div>
<div class="fields" style="margin-top:14px"><div class="field"><label for="rec-without">Minutes the same review takes you without Aeris</label><input id="rec-without" type="number" min="0" step="1"></div>
<div class="field"><label for="rec-way">How you review a job today</label><input id="rec-way" type="text" maxlength="200"></div><div class="field"><label for="rec-note">Anything to add (optional)</label><input id="rec-note" type="text" maxlength="400"></div></div>
<div class="row"><button class="btn" type="button" id="rec-save">Download the record</button><button class="btn ghost" type="button" id="rec-show">Show what is in it</button></div>
<pre id="rec-pre" style="display:none;max-height:260px;overflow:auto;font-size:.78rem;color:var(--soft);border:1px solid var(--line);border-radius:8px;padding:12px;margin-top:12px"></pre>
<p class="soft" style="font-size:.86rem">The record holds the size of the job, each finding with your verdict, and the minutes. It holds no position, no date or time of day, no file name and no track.{% if sample %} This is the made-up sample job: a record of it is marked as such and is not counted.{% endif %}</p>
<script type="application/json" id="rec-data">{{ record|tojson }}</script>
<script>
(function(){var base=JSON.parse(document.getElementById('rec-data').textContent),key='aeris-verdicts:'+location.pathname.replace(/[/]report$/,''),v={};try{v=JSON.parse(sessionStorage.getItem(key)||'{}')}catch(e){v={}}
function paint(){document.querySelectorAll('.vrow').forEach(function(r){r.querySelectorAll('button').forEach(function(b){b.setAttribute('aria-pressed',String(v[r.dataset.k]===b.dataset.v))})})}
document.querySelectorAll('.vrow').forEach(function(r){r.addEventListener('click',function(ev){var b=ev.target.closest('button');if(!b)return;v[r.dataset.k]=v[r.dataset.k]===b.dataset.v?undefined:b.dataset.v;try{sessionStorage.setItem(key,JSON.stringify(v))}catch(e){}paint()})});paint();
var seen=0,since=document.visibilityState==='visible'?performance.now():null;document.addEventListener('visibilitychange',function(){if(document.visibilityState==='visible')since=performance.now();else if(since!==null){seen+=performance.now()-since;since=null}});
function record(){var w=parseFloat(document.getElementById('rec-without').value),r=JSON.parse(JSON.stringify(base));r.findings.forEach(function(f){f.verdict=v[f.id]||null});r.minutes_with_aeris=Math.round((seen+(since!==null?performance.now()-since:0))/6000)/10;
r.minutes_without_stated=isFinite(w)?w:null;r.usual_way=document.getElementById('rec-way').value.trim().slice(0,200);r.note=document.getElementById('rec-note').value.trim().slice(0,400);return r}
document.getElementById('rec-show').onclick=function(){var p=document.getElementById('rec-pre');p.textContent=JSON.stringify(record(),null,1);p.style.display=p.style.display==='none'?'block':'none'};
document.getElementById('rec-save').onclick=function(){var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(record(),null,1)],{type:'application/json'}));a.download='aeris-pilot-record.json';a.click();setTimeout(function(){URL.revokeObjectURL(a.href)},2000)};
window.aerisPilotRecord=record})();
</script></div>
<div class="sec"><h2>What this report cannot say</h2>
<ul><li>Whether the spray model is right for your aircraft and nozzles. It has not been tested blind against collectors in a field.</li><li>Which single spots were missed. Forty sets of conditions are enough for totals, not for spots.</li>
<li>Anything about drift beyond the field's edge that should be relied on.</li><li>Where the spray landed at the very start and end of a lane.</li></ul>
<p class="soft" style="font-size:.86rem">{{ r.log.rows }} rows in the log, {{ r.log.spray_rows }} spraying, in {{ r.runs }} spray runs; {{ r.log.repeated_times }} repeated times; {{ r.log.gaps_over_2s_while_spraying }} gaps of more than 2 s while spraying. Map cells of {{ '%g'|format(r.cell_m) }} m; {{ r.draws }} sets of conditions.</p>
<div class="row"><a class="btn" href="{{ url_for('job', job_id=job_id) }}">Back to the workspace</a></div></div>
</div>
"""


REPORT_FLOW = """<div class="wrap" style="padding-top:38px;padding-bottom:30px">
<div class="eyebrow">Report · recorder only</div>
<h1 style="font-size:clamp(1.8rem,3.6vw,2.5rem)">{% if sample %}The sample job{% else %}Your spray job{% endif %}</h1>
<div class="chips"><span class="chip">{{ '%.1f'|format(r.area_ha) }} ha flown with the spray switch on</span><span class="chip">{{ r.lanes }} lanes, about {{ '%.0f'|format(r.lane_spacing_m) if r.lane_spacing_m >= 10 else '%.1f'|format(r.lane_spacing_m) }} m apart</span>{% if r.released_L %}<span class="chip">{{ '%.0f'|format(r.released_L) }} L released, by the recorder</span>{% endif %}<span class="chip">{{ r.runs }} spray runs</span></div>
{% if r.read_as and not sample %}<details style="margin:10px 0"><summary class="soft" style="cursor:pointer;font-size:.9rem">How your file was read</summary><ul class="soft" style="font-size:.9rem">{% for n in r.read_as %}<li>{{ n }}</li>{% endfor %}</ul></details>{% endif %}
{% if r.flow and r.flow.whole_job %}<div class="note" style="border-color:var(--bad)"><strong style="color:var(--bad)">{% if r.flow.whole_job == 'no flow' %}No spray run in this file reports any flow.{% elif r.flow.whole_job == 'readings missing' %}No spray run in this file has flow readings.{% else %}No spray run in this file has usable flow readings.{% endif %}</strong> Either nothing was sprayed or the flow meter did not work: the recorder cannot tell which.{% if not r.flow_only %} The maps below assume the flow asked for.{% endif %}</div>{% endif %}
{% if no3d %}<div class="note"><strong>Your browser could not start 3D graphics,</strong> so here is the written report. Everything Aeris found is on this page; only the replay is missing. <a href="{{ url_for('upload') }}">Review your own log</a></div>{% endif %}
<div class="note"><strong>No spray model was used.</strong> This job was flown at {% if r.why.speed_m_s[1] - r.why.speed_m_s[0] < 0.5 %}about {{ '%.1f'|format(r.why.speed_m_s[1]) if r.why.speed_m_s[1] < 20 else '%.0f'|format(r.why.speed_m_s[1]) }}{% else %}{{ '%.0f'|format(r.why.speed_m_s[0]) }} to {{ '%.0f'|format(r.why.speed_m_s[1]) }}{% endif %} m/s; the model covers {{ '%.0f'|format(r.why.model_covers_m_s[0]) }} to {{ '%.0f'|format(r.why.model_covers_m_s[1]) }} m/s. So this report has no dose map and no coverage figures. What follows comes from the recorder and the track alone.</div>
<div class="sec"><h2>Flow</h2>
{% if not r.has_flow %}<p class="soft">The log has no flow asked for and flow reported, so the flow could not be checked and amounts are relative.</p>
{% elif not r.flow %}<p class="soft">Too few spray runs to learn the aircraft's usual flow behaviour.</p>
{% elif not r.flow.listed %}<p>{{ r.flow.checked }} spray runs were checked against the usual flow of this job (the middle of its {{ r.flow.usual_from }} ordinary runs). None stood out.</p>
{% else %}<p>{{ r.flow.checked }} spray runs were checked against the usual flow of this job (the middle of its {{ r.flow.usual_from }} ordinary runs). <strong>{{ r.flow.listed|length + r.flow.more }} stood out.</strong> This part comes from the recorder alone; no model of the spray is involved.</p>
<div class="card tablewrap" style="padding:6px 10px"><table><tr><th>spray run</th><th>starts at</th><th>what the recorder shows</th><th>flown again?</th></tr>
{% for f in r.flow.listed %}<tr><td><strong>{{ f.run }}</strong></td><td>{{ '%.0f'|format(f.t_start) }} s</td><td>{% if f.kind != 'flow fault' %}<strong class="bad">{{ f.kind }}</strong>: {% endif %}{{ f.what|join('; ') }}</td>
<td>{% if r.flow_only and not f.flown_again %}<span class="soft">not worked out: the spray model was not used</span>{% elif f.flown_again %}the same ground was flown again by run{{ 's' if f.flown_again_by|length > 1 else '' }} {{ f.flown_again_by|join(', ') }}{% elif f.footprint %}about <strong>{{ '{:,.0f}'.format(f.footprint.extra_m2[1]) }} m²</strong> more under-dosed ground than if the flow had been as asked ({{ '{:,.0f}'.format(f.footprint.extra_m2[0]) }} to {{ '{:,.0f}'.format(f.footprint.extra_m2[2]) }}); more in {{ f.footprint.draws_with_more }} of {{ f.footprint.draws }} sets of conditions{% elif f.kind == 'readings missing' %}<span class="soft">not known: the map assumes the flow asked for on this run</span>{% else %}<span class="soft">not worked out</span>{% endif %}</td></tr>{% endfor %}</table></div>
{% if r.flow.more %}<p class="soft" style="font-size:.9rem">and {{ r.flow.more }} more.</p>{% endif %}
{% for c in r.flow.cautions %}<p class="soft" style="font-size:.9rem">{{ c }}</p>{% endfor %}
{% endif %}</div>

<div class="sec"><h2>Lanes</h2>
{% if r.lane_gaps %}<div class="card tablewrap" style="padding:6px 10px"><table><tr><th>between runs</th><th class="n">spacing</th><th class="n">usual</th><th></th></tr>
{% for g in r.lane_gaps %}<tr><td><strong>{{ g.between_runs[0] }} and {{ g.between_runs[1] }}</strong></td><td class="n">{{ '%.0f'|format(g.spacing_m) }} m</td><td class="n">{{ '%.0f'|format(g.usual_m) }} m</td><td class="soft">not flown, or not part of the field</td></tr>{% endfor %}</table></div>
{% if r.field_added_ha > 0 %}<p class="soft" style="font-size:.9rem">You asked for gaps to count as field: {{ '%.1f'|format(r.field_added_ha) }} ha between lanes were added and are counted as under-dosed where nothing reached them.</p>{% else %}<p class="soft" style="font-size:.9rem">These gaps are not counted in the figures above. Tick "count ground between lanes" on the form if they should be.</p>{% endif %}
{% else %}<p>No gap between neighbouring lanes is wider than one and a half times the usual spacing.</p>{% endif %}</div>

{% if r.pictures.flow %}<div class="sec"><h2>The flow along the lanes</h2><p class="soft">Flow reported over flow asked for, painted where the aircraft flew with the spray switch on. Recorder data: it says what left the boom, not what reached the crop.</p><div class="card" style="padding:10px"><img src="{{ r.pictures.flow }}" alt="Flow reported over flow asked for along every lane" style="width:100%;height:auto"></div></div>{% endif %}
<div class="sec" id="verdicts"><h2>Your verdicts, and the pilot record</h2>
<p class="soft">For operators taking part in a pilot. Say of each finding whether it is real, then download the record and send it to SaySen. It is made in your browser; this site does not receive it.</p>
<div class="card" style="padding:14px 18px">{% for f in record.findings %}<div class="vrow" data-k="{{ f.id }}"><div><strong>{% if f.type == 'flow' %}Spray run {{ f.run }}{% else %}Between runs {{ f.between_runs[0] }} and {{ f.between_runs[1] }}{% endif %}</strong> <span class="soft">{{ f.what|join('; ') }}</span></div>
<div class="vbtn">{% for v, label in (('act', 'Real, act on it'), ('minor', 'Real, minor'), ('not_real', 'Not real'), ('cannot_tell', 'Cannot tell')) %}<button type="button" data-v="{{ v }}" aria-pressed="false">{{ label }}</button>{% endfor %}</div></div>{% else %}<p class="soft" style="margin:0">Nothing was listed on this job, so there is nothing to judge. The record can still be sent: it says so.</p>{% endfor %}</div>
<div class="fields" style="margin-top:14px"><div class="field"><label for="rec-without">Minutes the same review takes you without Aeris</label><input id="rec-without" type="number" min="0" step="1"></div>
<div class="field"><label for="rec-way">How you review a job today</label><input id="rec-way" type="text" maxlength="200"></div><div class="field"><label for="rec-note">Anything to add (optional)</label><input id="rec-note" type="text" maxlength="400"></div></div>
<div class="row"><button class="btn" type="button" id="rec-save">Download the record</button><button class="btn ghost" type="button" id="rec-show">Show what is in it</button></div>
<pre id="rec-pre" style="display:none;max-height:260px;overflow:auto;font-size:.78rem;color:var(--soft);border:1px solid var(--line);border-radius:8px;padding:12px;margin-top:12px"></pre>
<p class="soft" style="font-size:.86rem">The record holds the size of the job, each finding with your verdict, and the minutes. It holds no position, no date or time of day, no file name and no track.{% if sample %} This is the made-up sample job: a record of it is marked as such and is not counted.{% endif %}</p>
<script type="application/json" id="rec-data">{{ record|tojson }}</script>
<script>
(function(){var base=JSON.parse(document.getElementById('rec-data').textContent),key='aeris-verdicts:'+location.pathname.replace(/[/]report$/,''),v={};try{v=JSON.parse(sessionStorage.getItem(key)||'{}')}catch(e){v={}}
function paint(){document.querySelectorAll('.vrow').forEach(function(r){r.querySelectorAll('button').forEach(function(b){b.setAttribute('aria-pressed',String(v[r.dataset.k]===b.dataset.v))})})}
document.querySelectorAll('.vrow').forEach(function(r){r.addEventListener('click',function(ev){var b=ev.target.closest('button');if(!b)return;v[r.dataset.k]=v[r.dataset.k]===b.dataset.v?undefined:b.dataset.v;try{sessionStorage.setItem(key,JSON.stringify(v))}catch(e){}paint()})});paint();
var seen=0,since=document.visibilityState==='visible'?performance.now():null;document.addEventListener('visibilitychange',function(){if(document.visibilityState==='visible')since=performance.now();else if(since!==null){seen+=performance.now()-since;since=null}});
function record(){var w=parseFloat(document.getElementById('rec-without').value),r=JSON.parse(JSON.stringify(base));r.findings.forEach(function(f){f.verdict=v[f.id]||null});r.minutes_with_aeris=Math.round((seen+(since!==null?performance.now()-since:0))/6000)/10;
r.minutes_without_stated=isFinite(w)?w:null;r.usual_way=document.getElementById('rec-way').value.trim().slice(0,200);r.note=document.getElementById('rec-note').value.trim().slice(0,400);return r}
document.getElementById('rec-show').onclick=function(){var p=document.getElementById('rec-pre');p.textContent=JSON.stringify(record(),null,1);p.style.display=p.style.display==='none'?'block':'none'};
document.getElementById('rec-save').onclick=function(){var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(record(),null,1)],{type:'application/json'}));a.download='aeris-pilot-record.json';a.click();setTimeout(function(){URL.revokeObjectURL(a.href)},2000)};
window.aerisPilotRecord=record})();
</script></div>
<div class="sec"><h2>What this report cannot say</h2>
<ul><li>Anything about the dose on the ground, coverage or drift. The spray model does not cover this aircraft's speed.</li><li>Whether a flow meter that reads normally was matched by spray from the boom.</li><li>Whether a fault that is on most runs of the job is a fault: the usual flow is learned from the job itself.</li></ul>
<p class="soft" style="font-size:.86rem">{{ r.log.rows }} rows in the log, {{ r.log.spray_rows }} spraying, in {{ r.runs }} spray runs.</p>
<div class="row"><a class="btn" href="{{ url_for('job', job_id=job_id) }}">Back to the workspace</a></div></div>
</div>
"""
WAIT = """<div class="wrap wait"><div class="spin"></div><h2>Building the review</h2><p class="soft">Usually under a minute. This page asks again by itself every few seconds.</p>
<p><a href="{{ url_for('report', job_id=job_id, no3d=1) }}">Ask now</a></p></div>"""

UPLOAD = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Aeris · review your own log</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%2314181e'/%3E%3Cpath d='M5 23L16 7l11 16' fill='none' stroke='%23ffb224' stroke-width='3' stroke-linejoin='round'/%3E%3Cpath d='M10 19h12' stroke='%23e6eaf0' stroke-width='2.4'/%3E%3C/svg%3E">
<link rel="stylesheet" href="{{ url_for('static', filename='main.css') }}"></head><body>
<header class="top"><div class="wrap"><a class="logo" href="{{ url_for('home') }}"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M5 25L16 6l11 19" fill="none" stroke="#ffb224" stroke-width="3" stroke-linejoin="round"/><path d="M10 20h12" stroke="#e6eaf0" stroke-width="2.4"/></svg>AERIS</a>
<nav><a class="opt" href="{{ url_for('home') }}#pilot">The pilot</a><a class="opt" href="{{ contact }}">Request a pilot</a></nav></div></header>
<section class="ask"><div class="wrap"><div class="lab">Review your own log</div><h1>Without the 3D replay</h1>
<p class="lead">For a browser that cannot show 3D graphics. You get the written report: the same findings, the maps as pictures, your verdicts and the pilot record.</p>
{% if error %}<p class="err" role="alert">{{ error }}</p>{% endif %}
<form class="form" method="post" action="{{ url_for('run') }}" enctype="multipart/form-data"><input type="hidden" name="plain" value="1">
<label>The log, as CSV<input type="file" name="log" accept=".csv,text/csv,.txt" required></label>
<div class="row"><label>Wing span in metres<input name="span" type="number" step="0.1" min="5" max="30" value="15.9"></label><label>Lane spacing in metres (leave empty to read it from the track)<input name="lane_spacing" type="number" step="0.1" min="2" max="60"></label></div>
<label>Field boundary, optional: a CSV of its corners in order<input type="file" name="boundary" accept=".csv,text/csv"></label>
<div class="cta"><button class="btn" type="submit">Review this job</button><a class="btn line" href="{{ url_for('report', job_id='sample', no3d=1) }}">See the sample job's report</a></div>
<p class="fine">CSV · UP TO 6 MB · READ IN MEMORY, NOT KEPT · THE REVIEW STAYS UP TO 30 MINUTES</p></form>
</div></section>
<footer><div class="wrap"><p><strong>Aeris</strong> is research software by SaySen. It is a simulation: it measures nothing on the ground and must not be used to decide or to judge a real application.</p><p>Your file is read in memory and not kept. The review made from it stays in memory for up to 30 minutes, or until you delete it. Nothing is written to disk.</p></div></footer>
</body></html>"""

MAIN = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aeris · review an aerial spray job from its log</title><meta name="description" content="Aeris reads the log of an aerial spray job and shows what it can and cannot tell you: flow faults, lanes not flown, and coverage as an honest range, replayed in 3D.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%2314181e'/%3E%3Cpath d='M5 23L16 7l11 16' fill='none' stroke='%23ffb224' stroke-width='3' stroke-linejoin='round'/%3E%3Cpath d='M10 19h12' stroke='%23e6eaf0' stroke-width='2.4'/%3E%3C/svg%3E">
<link rel="stylesheet" href="{{ url_for('static', filename='main.css') }}"></head><body>
<header class="top"><div class="wrap"><a class="logo" href="{{ url_for('home') }}"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M5 25L16 6l11 19" fill="none" stroke="#ffb224" stroke-width="3" stroke-linejoin="round"/><path d="M10 20h12" stroke="#e6eaf0" stroke-width="2.4"/></svg>AERIS</a>
<nav><a class="opt" href="#finds">What it finds</a><a class="opt" href="#how">How it works</a><a class="opt" href="#trust">What to trust</a><a class="opt" href="#pilot">The pilot</a><a class="opt" href="{{ contact }}">Request a pilot</a><a class="btn sm" href="{{ url_for('job', job_id='sample') }}">Open the demo</a></nav></div></header>

<section class="hero" style="padding-bottom:0"><div class="wrap">
<div class="lab">Aerial application · job review</div>
<h1>Every spray job leaves a log. <em>Read it properly.</em></h1>
<p class="lead">Aeris takes the log your aircraft already records and shows what happened on the job: where the flow failed, which lanes were not flown, and how the field was likely covered, replayed in 3D with honest ranges for everything the log leaves out.</p>
<div class="cta"><a class="btn" href="{{ url_for('job', job_id='sample') }}">Open the demo job<svg width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8h10M9 4l4 4-4 4"/></svg></a><a class="btn line" href="{{ url_for('job', job_id='sample', open=1) }}">Review your own log</a></div>
<div class="fine">NO SIGN-UP · ABOUT HALF A MINUTE · YOUR FILE IS NOT KEPT</div>
<a class="window" href="{{ url_for('job', job_id='sample') }}" aria-label="Open the demo job in the workspace"><div class="chrome"><i></i><i></i><i></i><span>AERIS · SAMPLE JOB · 35.5 HA · 23 LANES</span></div>
<img src="{{ url_for('static', filename='shot-workspace.jpg') }}" width="1440" height="860" alt="The Aeris workspace: a flow fault on spray run 15 selected, shown in the 3D replay and on the map from above, with the flow timeline underneath and coverage gauges at the right"></a>
</div></section>

<svg class="trace" viewBox="0 0 1200 74" preserveAspectRatio="none" aria-hidden="true"><path d="M0 60 L40 60 L46 16 L52 20 L150 20 L156 60 L190 60 L196 16 L202 20 L300 20 L306 60 L340 60 L346 16 L352 20 L450 20 L456 60 L490 60 L496 16 L502 20 L548 20 L552 47 L574 47 L578 20 L600 20 L606 60 L640 60 L646 16 L652 20 L750 20 L756 60 L790 60 L796 16 L802 20 L900 20 L906 60 L940 60 L946 16 L952 20 L1050 20 L1056 60 L1090 60 L1096 16 L1102 20 L1200 20" fill="none" stroke="#ffb224" stroke-width="1.6" vector-effect="non-scaling-stroke"/><path d="M563 4 l-5 -0 l5 8 l5 -8z" fill="#ffb224"/></svg>

<section id="finds"><div class="wrap"><div class="lab">What it finds</div><h2>Three kinds of finding, kept apart by how far you can trust them</h2>
<p class="sub">These figures are from the demo job, a made-up flight of 23 lanes with two problems planted in it. Aeris found both.</p>
<div class="tiles">
<div class="tile a"><div class="src">From the recorder</div><div class="big">−12<small> % volume</small></div><p class="cap">spray run 15 · two seconds at 30 % of the flow asked for</p><h3>Flow faults</h3><p>Every spray run is checked against the usual flow of the whole job. A run that departs from it is listed under its own number. What it likely cost on the ground is added as an estimate from the spray model, marked as such.</p></div>
<div class="tile c"><div class="src">From the track</div><div class="big">40<small> m where 20 m is usual</small></div><p class="cap">between runs 9 and 10</p><h3>Lanes not flown</h3><p>Gaps between neighbouring lanes wider than one and a half spacings are listed and outlined on the map. A lane skipped, or ground that is not field: you decide.</p></div>
<div class="tile"><div class="src">From the spray model</div><div class="big">14<small> % likely under-dosed</small></div><div class="rng"><i></i><b></b></div><p class="cap" style="margin-top:-8px">anything from 8 to 35 %, depending on what was not recorded</p><h3>Coverage, as a range</h3><p>A model of the spray is laid along your track forty times, for forty sets of wind, height, drop size and load. You get the middle and the spread, not one confident number.</p></div>
</div></div></section>

<section class="band" id="how"><div class="wrap"><div class="lab">How it works</div><h2>From a log file to a review in under a minute</h2><p class="sub">No hardware, no install. If your recorder can export a CSV, that is enough.</p>
<ol class="steps">
<li><h3>Give it the log</h3><p>Time, position and the spray switch are all it needs. Add flow asked for and flow reported and it checks the flow as well.</p></li>
<li><h3>Add what you know</h3><p>Wind, nozzle setup, height, weather. Each one you can supply narrows the ranges. Leave the rest blank and Aeris tries every plausible value.</p></li>
<li><h3>Review the job</h3><p>Watch the flight in 3D, scrub the flow timeline, click a finding to go to it. Take the written report with you.</p></li>
</ol></div></section>

<section><div class="wrap"><div class="split">
<div><div class="lab">The workspace</div><h2>Built to be worked in, not just looked at</h2>
<ul><li><b>3D replay and a map from above, side by side.</b> The ground is coloured lane by lane as it is flown.</li><li><b>A flow timeline for the whole job.</b> Asked against reported, with every fault marked. Click to jump.</li>
<li><b>Findings you can click.</b> The camera flies to the fault or the gap and the replay goes to that moment.</li><li><b>Three ways to colour the ground.</b> Dose, chance of too little, and how sure the map is.</li></ul>
<div class="cta"><a class="btn line" href="{{ url_for('job', job_id='sample') }}">Try it on the demo job</a></div></div>
<figure class="frame" style="margin:0"><img src="{{ url_for('static', filename='shot-gap.jpg') }}" width="844" height="646" loading="lazy" alt="The 3D view and the map coloured by chance of too little, with the flow fault ringed in amber and the gap between two lanes outlined"><figcaption>GROUND: CHANCE OF TOO LITTLE · FAULT RINGED · GAP OUTLINED</figcaption></figure>
</div></div></section>

<section class="band" id="trust"><div class="wrap"><div class="lab">What to trust</div><h2>It tells you where its own answer is weak</h2><p class="sub">Aeris is built in the open against published field measurements, failures included. The workspace carries a SIMULATION badge on every screen for a reason.</p>
<div class="trust">
<div class="y"><h3>Rely on</h3><p><b>Flow faults.</b> They come from the recorder alone. No model of the spray is involved.</p><p><b>Lane gaps.</b> They come from the track alone.</p><p><b>Totals and whole lanes,</b> read as ranges. Supplying wind and nozzle setup tightens them.</p></div>
<div class="n"><h3>Do not rely on</h3><p><b>Single spots on the map.</b> On eight published field passes the model's pattern sat 4 to 18 m to one side of where the spray landed. Aeris allows for 15 m either way, which covers all but the largest of those, and will not point at a spot.</p><p><b>Drift beyond the field's edge.</b></p><p><b>Any decision about a real application.</b> This is research software and has not yet been tested blind against collectors in a field.</p></div>
</div></div></section>

<section id="pilot"><div class="wrap"><div class="lab">The pilot</div><h2>Try it on your own jobs, and tell us if it is right</h2>
<p class="sub">A pilot is a few weeks of reviewing your own completed jobs with Aeris and saying, finding by finding, whether it was right and whether it mattered. A few minutes a job.</p>
<ol class="steps">
<li><h3>Export a job as CSV</h3><p>From your recorder or flow controller. Commas or semicolons, mph or knots, gallons or litres a minute: the site reads common layouts and shows you how it read each column. Helicopters and drones, flown slower than the spray model covers, get the flow check and the lane gaps without the coverage map.</p></li>
<li><h3>Give each finding a verdict</h3><p>Real and worth acting on, real but minor, not real, or cannot tell. Four buttons under every finding in the workspace.</p></li>
<li><h3>Send us the pilot record</h3><p>A small file made in your browser: the size of the job, the findings with your verdicts, the minutes spent. No position, no date, no file name, no track.</p></li>
</ol>
<div class="trust" style="margin-top:34px">
<div class="y"><h3>What we will count</h3><p>Fixed before the first operator took part, so the answer cannot be chosen afterwards. With at least 5 operators and 30 jobs:</p><p><b>Time.</b> A review takes half as long as your usual way, or less.</p><p><b>Findings.</b> At least 70 % of those judged are real, at least 3 worth acting on per 10 jobs, and no more than 20 % not real.</p><p>If a mark is not met, we will say so.</p></div>
<div class="n"><h3>What it will not find</h3><p><b>Small faults in a file that records once a second.</b> At that rate only large ones show: a steady loss from about a quarter of the flow.</p><p><b>A fault that is on most runs of a job.</b> The usual flow is learned from the job itself.</p><p><b>A meter that reads normally while the boom does not spray.</b> Aeris reads the recorder, nothing else.</p></div>
</div>
<div class="cta" style="margin-top:30px"><a class="btn" href="{{ contact }}">Request a pilot</a><a class="btn line" href="{{ url_for('job', job_id='sample', open=1) }}">Review your own log</a></div>
</div></section>

<section class="close"><div class="wrap"><div class="lab">Try it</div><h2>See what your last job's log has to say</h2>
<div class="cta"><a class="btn" href="{{ url_for('job', job_id='sample', open=1) }}">Review your own log</a><a class="btn line" href="{{ contact }}">Request a pilot</a></div><div class="fine">CSV · UP TO 6 MB · READ IN MEMORY · REVIEW KEPT 30 MINUTES AT MOST, THEN GONE</div>
<p class="sub" style="margin:26px auto 0;font-size:15px">Running an operation and want this on your own jobs, with your recorder's files and your nozzle setups? <a href="{{ contact }}">Ask SaySen for a pilot.</a></p></div></section>

<footer><div class="wrap"><p><strong>Aeris</strong> is research software by SaySen. It is a simulation: it measures nothing on the ground and must not be used to decide or to judge a real application.</p><p>Your file is read in memory and not kept. The review made from it stays in memory for up to 30 minutes, or until you delete it. Nothing is written to disk.</p></div></footer>
</body></html>"""


WORK = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aeris · spray job review</title><meta name="description" content="Aeris: review an aerial spray job from its log. Flow faults, coverage with honest ranges, and the flight replayed in 3D.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%2314181e'/%3E%3Cpath d='M5 23L16 7l11 16' fill='none' stroke='%23ffb224' stroke-width='3' stroke-linejoin='round'/%3E%3Cpath d='M10 19h12' stroke='%23e6eaf0' stroke-width='2.4'/%3E%3C/svg%3E">
<script type="importmap">{"imports":{"three":"{{ url_for('static', filename='vendor/three.module.min.js') }}","three/addons/controls/OrbitControls.js":"{{ url_for('static', filename='vendor/OrbitControls.js') }}","three/addons/loaders/RGBELoader.js":"{{ url_for('static', filename='vendor/RGBELoader.js') }}"}}</script>
<link rel="stylesheet" href="{{ url_for('static', filename='workspace.css') }}"></head><body>
<div class="app" id="app" data-src="{{ url_for('data', job_id=job_id) }}" data-home="{{ url_for('job', job_id='sample') }}" data-report="{{ url_for('report', job_id=job_id, no3d=1) }}">
<header class="bar">
<a class="logo" href="{{ url_for('home') }}"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M5 25L16 6l11 19" fill="none" stroke="#ffb224" stroke-width="3" stroke-linejoin="round"/><path d="M10 20h12" stroke="#e6eaf0" stroke-width="2.4"/></svg>AERIS</a>
<div class="job"><b id="jobname">Loading</b><i id="jobmeta"></i></div>
<button class="tb primary" id="open"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 11V2M4.5 5.5L8 2l3.5 3.5M2 11v2.5h12V11"/></svg>Open log</button>
<form method="post" action="{{ url_for('run') }}" style="display:contents"><input type="hidden" name="span" value="15.9"><button class="tb opt" name="sample" value="1">Sample job</button></form>
<span class="sep opt"></span><span class="seglab">View</span><div class="seg" role="group" aria-label="view"><button data-mode="3d">3D</button><button data-mode="split">Split</button><button data-mode="map">Map</button></div>
<span class="seglab">Ground</span><div class="seg" role="group" aria-label="what the ground shows"><button data-layer="dose">Dose</button><button data-layer="under">Too little</button><button data-layer="agreement">How sure</button></div>
<span class="grow"></span><a class="tb opt" href="{{ url_for('report', job_id=job_id) }}">Full report</a><button class="tb" id="record">Pilot record</button><button class="tb" id="about">About &amp; limits</button><a class="tb opt" href="{{ contact }}" style="color:var(--amber);text-decoration:none">Request a pilot</a><span class="sim" title="Nothing here is measured on the ground">SIMULATION</span>
</header>

<aside class="side left">
<div class="sect"><h2>Flow faults <span class="n" id="n-faults">0</span></h2><div id="faults"></div></div>
<div class="sect"><h2>Lane gaps <span class="n" id="n-gaps">0</span></h2><div id="gaps"></div></div>
<div class="sect"><h2>Inputs recorded <span class="n" id="n-inputs"></span></h2><dl class="kv" id="inputs"></dl>
<p class="hint" style="margin-top:10px">Everything marked guess is tried across the whole range the model covers. <button class="link" id="open2">Add what you know</button> to narrow the result.</p><div class="limits" id="unsupported" style="margin-top:8px"></div>
<details id="readas" style="margin-top:10px;display:none"><summary class="hint" style="cursor:pointer">How your file was read</summary><ul class="hint" id="readas-list" style="margin:6px 0 0 16px;padding:0"></ul></details>
{% if job_id != 'sample' %}<form method="post" action="{{ url_for('delete', job_id=job_id) }}" style="margin-top:10px"><button class="link" style="color:var(--soft)">Delete this review now</button></form>{% endif %}</div>
</aside>

<main class="view" id="view">
<div class="veil" id="veil"><div><div class="ring"></div><h3>Building the review</h3><p>Usually under a minute.</p><ol><li>reading the log, finding the lanes</li><li>laying the spray model along the track, forty times</li><li>checking the flow, drawing the maps</li></ol></div></div>
<div class="tag" id="tag3d">3D · REPLAY</div><div class="tag" id="tagmap">MAP · FROM ABOVE</div>
<div class="camseg" id="camseg"><div class="seg" role="group" aria-label="camera"><button data-cam="chase">Follow</button><button data-cam="orbit">Free</button></div></div>
<div class="toasts" id="toasts"></div><div class="legendbar" id="legendbar"></div>
<div class="note">Ground colours are a simulation · surroundings invented · aircraft of no particular make</div>
</main>

<section class="dock">
<div class="transport"><button class="play" id="play" aria-label="Pause"></button><span class="clock" id="clock">0:00</span>
<div class="seg" role="group" aria-label="speed"><button data-speed="1">1×</button><button data-speed="5">5×</button><button data-speed="20">20×</button><button data-speed="60">60×</button></div>
<span class="grow"></span><span class="keys"><kbd>space</kbd> play · <kbd>←</kbd><kbd>→</kbd> step · click the strip to jump · <span style="color:#ffb224">▼</span> fault</span></div>
<div class="strip" id="strip"><canvas></canvas></div>
</section>

<aside class="side right">
<div class="sect"><h2>Now</h2><div class="live"><div class="cell wide"><div class="lab">Spray</div><div class="val" id="l-state">–</div></div><div class="cell wide"><div class="lab">Flow reported</div><div class="val" id="l-flow">–</div></div>
<div class="cell"><div class="lab">Speed</div><div class="val" id="l-speed">–</div></div><div class="cell"><div class="lab">Spray run</div><div class="val" id="l-run">–</div></div></div></div>
<div class="sect"><h2>Coverage of the field</h2><div class="gauge" id="g-under"></div><div class="gauge" id="g-over"></div>
<p class="hint" style="margin:0">Under-dosed: below 70 % of the dose asked for. Over-dosed: above 130 %. The band is what the unrecorded conditions leave open.</p></div>
<div class="sect"><h2>Where the product went</h2><div id="ledger"></div></div>
<div class="sect"><h2>How sure the map is <span class="n" id="certainty"></span></h2><div class="limits"><p>From 0.33 (no idea) to 1 (certain), averaged over the field. Read totals and whole lanes, not single spots: on eight published field passes the model's pattern sat 4 to 18 m to one side of where the spray landed. The map allows for 15 m either way, which covers all but the largest of those.</p></div></div>
</aside>
</div>

<dialog id="dlg"><form method="post" action="{{ url_for('run') }}" enctype="multipart/form-data">
<div class="dhead"><h3>Open a spray job log</h3><button type="button" class="x" id="close" aria-label="Close">×</button></div>
<div class="dbody">{% if error %}<div class="err" role="alert">{{ error }}</div>{% endif %}
<label class="drop" tabindex="0"><input type="file" name="log" accept=".csv,text/csv"><b>Drop the log here, or click to choose</b><span>CSV with a header row · up to 6 MB · read in memory, not kept</span></label>
<p class="hint">Columns: <code>t</code> seconds · <code>spray</code> 1/0 · <code>x</code>,<code>y</code> metres or <code>lat</code>,<code>lon</code> degrees. Optional: <code>speed</code>, <code>flow_asked</code>, <code>flow_reported</code>. <a href="{{ url_for('sample') }}">Download a sample file</a>.</p>
<div class="frow"><div class="f"><label for="span">Wing span (m)</label><input id="span" type="number" name="span" step="0.1" min="11" max="18.5" value="15.9" required></div><div class="f"><label for="ls">Lane spacing (m), if known</label><input id="ls" type="number" name="lane_spacing" step="0.1" min="5" max="60" placeholder="from the track"></div></div>
<details class="more"><summary>What else was recorded (optional)</summary><p class="hint" style="margin-top:0">Give a value and how far off it might be. Blanks are tried across the whole range the model covers.</p>
<div class="frow">{% for key, (name, label, unit) in known.items() %}<div class="f"><label>{{ label }}{% if unit %} ({{ unit }}){% endif %}</label><div class="pm"><input type="number" step="any" name="{{ key }}" placeholder="value" aria-label="{{ label }}"><input type="number" step="any" min="0" name="{{ key }}_pm" placeholder="±" aria-label="{{ label }}, how far off"></div></div>{% endfor %}
<div class="f"><label>wind blows from (compass °), lat/lon files only</label><div class="pm"><input type="number" step="any" min="0" max="360" name="wind_from" placeholder="value" aria-label="wind direction"><input type="number" step="any" min="0" max="180" name="wind_from_pm" placeholder="± 20" aria-label="wind direction, how far off"></div></div></div>
<div class="f" style="margin-top:12px"><label for="bnd">Field boundary (optional): a CSV of its corners in order, <code>x</code>,<code>y</code> or <code>lat</code>,<code>lon</code> like the log</label><input id="bnd" type="file" name="boundary" accept=".csv,text/csv"></div>
<label class="chk"><input type="checkbox" name="gaps" value="1"><span>No boundary file: count ground between lanes as field (up to three lane spacings), for when a gap is a lane that should have been flown.</span></label></details>
<p class="hint">Your file is read in memory and not kept. The review stays in memory for up to 30 minutes so you can reload it, and you can delete it sooner. Nothing is written to disk.</p></div>
<div class="dfoot"><button type="button" class="tb" id="cancel">Cancel</button><button class="tb primary" type="submit">Review this job</button></div></form></dialog>

<dialog id="dlg-record"><div class="dhead"><h3>Pilot record</h3><button type="button" class="x" id="close3" aria-label="Close">×</button></div><div class="dbody about">
<p>For operators taking part in a pilot. Give each finding on the left a verdict, then download this record and send it to SaySen. It is made in your browser; this site does not receive it.</p>
<div id="rec-sum"></div>
<div class="f" style="margin-top:12px"><label for="rec-without">How many minutes does the same review take you without Aeris?</label><input id="rec-without" type="number" min="0" step="1" placeholder="minutes"></div>
<div class="f"><label for="rec-way">How do you review a job today?</label><input id="rec-way" type="text" maxlength="200" placeholder="for example: the recorder's own map, on a laptop"></div>
<div class="f"><label for="rec-note">Anything to add (optional)</label><input id="rec-note" type="text" maxlength="400"></div>
<p class="hint">The record holds the size of the job, each finding with your verdict, and the minutes above. It holds no position, no date or time of day, no file name and no track.</p></div>
<div class="dfoot"><button type="button" class="tb" id="rec-show">Show what is in it</button><button type="button" class="tb primary" id="rec-save">Download the record</button></div><pre id="rec-pre" style="display:none;max-height:220px;overflow:auto;margin:0 18px 16px;font-size:11px;color:var(--soft)"></pre></dialog>

<dialog id="dlg-about"><div class="dhead"><h3>About Aeris, and its limits</h3><button type="button" class="x" id="close2" aria-label="Close">×</button></div><div class="dbody about">
<p><b>Aeris reviews an aerial spray job from its log.</b> It checks the flow the recorder reports against the aircraft's own behaviour, then lays a model of the spray along the recorded track for forty different sets of everything the log does not record: wind, height, drop size, load, nozzle setup, weather.</p>
<h4>What to trust</h4><p><b>Flow faults</b>, including a run with no flow at all or no readings, come from the recorder alone and are real. <b>Lane gaps</b> come from the track alone and are real. <b>Totals</b> for the field, and whole lanes, are estimates worth reading as ranges.</p>
<h4>What not to trust</h4><p><b>Single spots on the map.</b> On eight published field passes the spray model's pattern sat 4 to 18 m to one side of where the spray landed. Aeris allows for that, which is why it will not point at a spot.</p>
<p><b>Drift beyond the field's edge</b>, and anything about a job outside what the model covers; those are flagged in the Inputs panel.</p>
<h4>Status</h4><p>Research software by SaySen. It has not been tested blind against collectors in a field. It must not be used to decide or to judge a real application.</p></div></dialog>

<script>
(function(){var d=document.getElementById('dlg'),a=document.getElementById('dlg-about');function o(){d.showModal()}
['open','open2'].forEach(function(i){document.getElementById(i).onclick=o});document.getElementById('close').onclick=document.getElementById('cancel').onclick=function(){d.close()};
document.getElementById('about').onclick=function(){a.showModal()};document.getElementById('close2').onclick=function(){a.close()};
[d,a].forEach(function(x){x.addEventListener('click',function(e){if(e.target===x)x.close()})});{% if error or open %}o();{% endif %}
var z=d.querySelector('.drop'),i=z.querySelector('input'),b=z.querySelector('b'),t=b.textContent;function show(){b.textContent=i.files.length?i.files[0].name:t}
i.addEventListener('change',show);['dragenter','dragover'].forEach(function(e){z.addEventListener(e,function(v){v.preventDefault();z.classList.add('over')})});['dragleave','drop'].forEach(function(e){z.addEventListener(e,function(v){v.preventDefault();z.classList.remove('over')})});
z.addEventListener('drop',function(v){if(v.dataTransfer.files.length){i.files=v.dataTransfer.files;show()}})})();
</script>
<script type="module" src="{{ url_for('static', filename='workspace.js') }}"></script>
<noscript><p style="padding:20px">Aeris needs JavaScript for the workspace. The <a href="{{ url_for('report', job_id=job_id) }}">full report</a> does not.</p></noscript>
</body></html>"""


def page(body, **kw):
    return render_template_string(PAGE, body=render_template_string(body, **kw), title=kw.get('title'), refresh=kw.get('refresh'), replay=kw.get('replay'))


def work(job_id, text, span, lane_spacing, known, gaps, wind_from, wind_pm, boundary_text=None):
    try:
        T = engine.read_log(text, lane_spacing); boundary = engine.read_boundary(boundary_text, T) if boundary_text else None
        if wind_from is not None and not T['north_up']: wind_from = None          # a direction means nothing without north
        result = engine.run(T, span, known, gaps, wind_from, wind_pm, boundary=boundary); JOBS[job_id].update(state='done', result=result)
    except engine.LogError as e:
        JOBS[job_id].update(state='error', error=str(e))
    except Exception:
        traceback.print_exc(); JOBS[job_id].update(state='error', error='Something went wrong while making the report. The file may hold something this pilot does not expect.')


def ensure_sample():
    """the sample job, made once and kept: what a visitor sees first"""
    with LOCK:
        if 'sample' in JOBS: return
        JOBS['sample'] = dict(state='running', t=time.time(), sample=True, keep=True)
    threading.Thread(target=work, args=('sample', (HERE / 'sample_job.csv').read_text(), 15.9, None, {}, False, None, 20.0), daemon=True).start()


@app.get('/')
def home():
    ensure_sample()                                    # so the demo is ready by the time a visitor clicks through
    return render_template_string(MAIN, contact=CONTACT)


REQUEST = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Aeris · request a pilot</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%2314181e'/%3E%3Cpath d='M5 23L16 7l11 16' fill='none' stroke='%23ffb224' stroke-width='3' stroke-linejoin='round'/%3E%3Cpath d='M10 19h12' stroke='%23e6eaf0' stroke-width='2.4'/%3E%3C/svg%3E">
<link rel="stylesheet" href="{{ url_for('static', filename='main.css') }}"></head><body>
<header class="top"><div class="wrap"><a class="logo" href="{{ url_for('home') }}"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M5 25L16 6l11 19" fill="none" stroke="#ffb224" stroke-width="3" stroke-linejoin="round"/><path d="M10 20h12" stroke="#e6eaf0" stroke-width="2.4"/></svg>AERIS</a>
<nav><a class="opt" href="{{ url_for('home') }}#pilot">The pilot</a><a class="btn sm" href="{{ url_for('job', job_id='sample') }}">Open the demo</a></nav></div></header>
<section class="ask"><div class="wrap">
{% if sent %}<div class="lab">Request a pilot</div><h1>Thank you. Your request is on its way.</h1>
<p class="lead">We will write back to the address you gave. In the meantime the demo job shows what a review looks like.</p>
<div class="cta"><a class="btn" href="{{ url_for('job', job_id='sample') }}">Open the demo job</a><a class="btn line" href="{{ url_for('home') }}">Back to the main page</a></div>
{% else %}<div class="lab">Request a pilot</div><h1>Tell us about your operation</h1>
<p class="lead">A pilot is a few weeks of reviewing your own completed jobs with Aeris. Leave a few details and we will write back.</p>
{% if error %}<p class="err" role="alert">{{ error }}</p>{% endif %}
<form class="form" method="post" action="{{ url_for('ask') }}">
<div class="row"><label>Your name<input name="name" required maxlength="100" autocomplete="name" value="{{ f.name }}"></label><label>E-mail<input name="email" type="email" required maxlength="150" autocomplete="email" value="{{ f.email }}"></label></div>
<div class="row"><label>Company or operation<input name="company" maxlength="150" autocomplete="organization" value="{{ f.company }}"></label><label>Country or region<input name="region" maxlength="100" value="{{ f.region }}"></label></div>
<div class="row"><label>Aircraft<input name="aircraft" maxlength="150" placeholder="for example: two AT-502B" value="{{ f.aircraft }}"></label><label>Recorder or flow controller<input name="recorder" maxlength="150" placeholder="make and model, if you know it" value="{{ f.recorder }}"></label></div>
<label>Anything else we should know<textarea name="message" rows="5" maxlength="2000" placeholder="How many jobs a season, what you would like Aeris to check, questions">{{ f.message }}</textarea></label>
<label class="trap" aria-hidden="true">Leave this empty<input name="website" tabindex="-1" autocomplete="off"></label>
<div class="cta"><button class="btn" type="submit">Send the request</button><a class="btn line" href="{{ url_for('home') }}#pilot">What a pilot involves</a></div>
<p class="fine">SENT TO SAYSEN BY E-MAIL · NOT STORED ON THIS SITE · USED ONLY TO ANSWER YOU</p></form>{% endif %}
</div></section>
<footer><div class="wrap"><p><strong>Aeris</strong> is research software by SaySen. It is a simulation: it measures nothing on the ground and must not be used to decide or to judge a real application.</p></div></footer>
</body></html>"""
FIELDS = (('name', 100), ('email', 150), ('company', 150), ('region', 100), ('aircraft', 150), ('recorder', 150), ('message', 2000))


def send_request(f):
    """one request for a pilot, sent by e-mail; nothing is kept here"""
    import smtplib
    from email.message import EmailMessage
    m = EmailMessage(); m['Subject'] = 'Aeris: request for a pilot from ' + f['name'][:60]; m['From'] = os.environ['AERIS_SMTP_USER']; m['To'] = os.environ['AERIS_REQUEST_TO']; m['Reply-To'] = f['email']
    m.set_content('\n'.join(f'{k.capitalize()}: {f[k]}' for k, _ in FIELDS[:-1]) + '\n\n' + f['message'] + '\n\n(sent from the Request a pilot form of the Aeris site)')
    host, port = os.environ.get('AERIS_SMTP_HOST', 'smtp.gmail.com'), int(os.environ.get('AERIS_SMTP_PORT', '587'))
    user, word = os.environ['AERIS_SMTP_USER'].strip(), ''.join(os.environ['AERIS_SMTP_PASSWORD'].split())       # an app password is shown in groups of four: the spaces are not part of it
    last = None
    for p in dict.fromkeys((port, 465 if port != 465 else 587)):                                    # the port asked for, then the other of the two
        try:
            with (smtplib.SMTP_SSL(host, p, timeout=20) if p == 465 else smtplib.SMTP(host, p, timeout=20)) as srv:
                if p != 465: srv.starttls()
                srv.login(user, word); srv.send_message(m); return
        except Exception as e:
            last = e; print(f'mail: port {p}: {type(e).__name__}: {str(e)[:200]}', flush=True)
    print(f'mail: the password has {len(word)} characters once spaces are removed, {"all" if word.isalpha() and word.isascii() else "not all"} plain letters; a Google app password is 16 letters', flush=True)   # its shape only, never the password
    try:                                                                                               # where exactly does the server stop answering? Reply codes only are logged, never what was sent
        import base64
        with smtplib.SMTP(host, 587, timeout=20) as srv:
            steps = [('greeting and EHLO', srv.ehlo()[0])]; steps.append(('STARTTLS', srv.starttls()[0])); steps.append(('EHLO again', srv.ehlo()[0])); steps.append(('offers', ' '.join(sorted(srv.esmtp_features))[:160]))
            steps.append(('AUTH LOGIN', srv.docmd('AUTH', 'LOGIN')[0])); steps.append(('user name', srv.docmd(base64.b64encode(user.encode()).decode())[0])); steps.append(('password', srv.docmd(base64.b64encode(word.encode()).decode())[0]))
    except Exception as e: steps.append(('then', type(e).__name__))
    print('mail: step by step: ' + '; '.join(f'{k}: {v}' for k, v in steps) + f'; the user name has {len(user)} characters and {"an" if "@" in user else "no"} @', flush=True)
    raise last


@app.route('/request', methods=['GET', 'POST'])
def ask():
    if not mail_ready(): return redirect(os.environ.get('AERIS_CONTACT', 'https://saysen.org'))
    blank = {k: '' for k, _ in FIELDS}
    if request.method == 'GET': return render_template_string(REQUEST, f=blank, sent=request.args.get('sent'), error=None)
    f = {k: ' '.join(request.form.get(k, '').split())[:n] if k != 'message' else request.form.get(k, '').replace('\r', '').strip()[:n] for k, n in FIELDS}
    again = lambda why: (render_template_string(REQUEST, f=f, sent=None, error=why), 400)
    if request.form.get('website'): return redirect(url_for('ask', sent=1))                       # a field people cannot see was filled in: not a person. Say thank you, send nothing
    if not f['name'] or '@' not in f['email'] or '.' not in f['email'].split('@')[-1] or ' ' in f['email']: return again('Please give your name and an e-mail address we can answer.')
    now = time.time(); who = request.headers.get('X-Forwarded-For', request.remote_addr or '').split(',')[0].strip()
    with LOCK:
        for k in list(ASKED):
            ASKED[k] = [t for t in ASKED[k] if now - t < 3600]
            if not ASKED[k]: del ASKED[k]
        if len(ASKED.get(who, [])) >= 3 or sum(len(v) for v in ASKED.values()) >= 40: return again('Too many requests have come from here in the last hour. Please try again later.')
        ASKED.setdefault(who, []).append(now)
    try: send_request(f)
    except Exception:
        traceback.print_exc(); return again('The request could not be sent just now. Nothing was lost on your side: please try again in a few minutes.')
    return redirect(url_for('ask', sent=1))


@app.get('/pilot')
def pilot():
    return redirect(url_for('home') + '#pilot')


@app.get('/demo')
def demo():
    return redirect(url_for('job', job_id='sample'))


@app.get('/sample.csv')
def sample():
    return send_file(HERE / 'sample_job.csv', mimetype='text/csv', as_attachment=True, download_name='aeris_sample_job.csv')


@app.post('/run')
def run():
    now = time.time(); plain = request.form.get('plain') == '1'; back = (lambda why: redirect(url_for('upload', error=why))) if plain else (lambda why: redirect(url_for('job', job_id='sample', error=why)))
    with LOCK:
        for k in [k for k, j in JOBS.items() if now - j['t'] > KEEP_S and not j.get('keep')]: del JOBS[k]
        if sum(j['state'] == 'running' for j in JOBS.values()) >= MAX_RUNNING: return back('The pilot is busy with other reports. Please try again in a minute.')
    is_sample = request.form.get('sample') == '1'; f = request.files.get('log')
    if is_sample: return redirect(url_for('report', job_id='sample', no3d=1) if plain else url_for('job', job_id='sample'))
    if f and f.filename:
        try: text = f.read().decode('utf-8-sig')
        except UnicodeDecodeError: return back('The file is not plain text. Save it as CSV (UTF-8).')
    else: return back('Choose a file, or run the sample job.')
    num = lambda name: float(request.form[name]) if request.form.get(name, '').strip() else None
    try:
        span = num('span') or 15.9; known = {}
        for key, (name, _, _) in engine.KNOWN.items():
            v = num(key)
            if v is not None: pm = abs(num(key + '_pm') or 0.0); known[name] = (v - pm, v + pm)
        lane, wind_from, wind_pm = num('lane_spacing'), num('wind_from'), num('wind_from_pm') or 20.0
    except ValueError: return back('One of the numbers on the form could not be read.')
    bf = request.files.get('boundary'); btext = None
    if bf and bf.filename:
        try: btext = bf.read().decode('utf-8-sig')
        except UnicodeDecodeError: return back('The boundary file is not plain text. Save it as CSV (UTF-8).')
    job_id = uuid.uuid4().hex; JOBS[job_id] = dict(state='running', t=now, sample=is_sample)
    threading.Thread(target=work, args=(job_id, text, span, lane, known, request.form.get('gaps') == '1', wind_from, wind_pm, btext), daemon=True).start()
    return redirect(url_for('report', job_id=job_id, no3d=1) if plain else url_for('job', job_id=job_id))


@app.get('/job/<job_id>')
def job(job_id):
    if job_id == 'sample': ensure_sample()
    if job_id not in JOBS: abort(404)
    return render_template_string(WORK, job_id=job_id, known=engine.KNOWN, error=request.args.get('error'), open=request.args.get('open'), contact=CONTACT)


@app.get('/job/<job_id>/data.json')
def data(job_id):
    """everything the workspace draws, once the job is done"""
    if job_id == 'sample': ensure_sample()
    j = JOBS.get(job_id)
    if j is None: abort(404)
    if j['state'] != 'done': return dict(state=j['state'], error=j.get('error'))
    return dict({k: v for k, v in j['result'].items() if k != 'pictures'}, state='done', sample=j['sample'])


@app.get('/job/<job_id>/report')
def report(job_id):
    j = JOBS.get(job_id)
    if j is None: abort(404)
    no3d = request.args.get('no3d')
    if j['state'] == 'running':
        if not no3d: return redirect(url_for('job', job_id=job_id))
        return page(WAIT, title='building the review', job_id=job_id, refresh=True, contact=CONTACT)                 # no 3D, perhaps no script: the page asks again by itself
    if j['state'] != 'done':
        return redirect(url_for('upload', error=j.get('error') or 'Something went wrong while making the report.')) if no3d else redirect(url_for('job', job_id=job_id))
    r = j['result']
    return page(REPORT_FLOW if r.get('flow_only') else REPORT, title='report', job_id=job_id, r=r, sample=j['sample'], pct=lambda v: f'{100 * v:.0f} %', plain=engine.PLAIN, no3d=no3d, contact=CONTACT, record=record_base(r, j['sample']))


def record_base(r, sample):
    """what the pilot record holds apart from the operator's own answers; the same layout as the workspace makes (static/workspace.js)"""
    flow = r.get('flow') or {}
    findings = [dict(id=f'f{i}', type='flow', run=f['run'], kind=f['kind'], what=f['what'], flown_again=bool(f['flown_again']), verdict=None) for i, f in enumerate(flow.get('listed', []))]
    findings += [dict(id=f'g{i}', type='lane gap', between_runs=g['between_runs'], what=[f"{g['spacing_m']:.0f} m apart where {g['usual_m']:.0f} m is usual"], verdict=None) for i, g in enumerate(r['replay']['gaps'])]
    return dict(aeris_pilot_record=1, job=dict(sample=bool(sample), area_ha=round(r['area_ha'], 1), lanes=r['lanes'], spray_runs=r['runs'], recorder_interval_s=r['interval_s'], has_flow=bool(r['has_flow']), flow_only=bool(r.get('flow_only')),
                                              inputs_recorded=r['inputs'] - r['assumed'], inputs=r['inputs'], flow_findings_not_shown=flow.get('more', 0)), findings=findings)


@app.get('/upload')
def upload():
    return render_template_string(UPLOAD, error=request.args.get('error'), contact=CONTACT)


@app.post('/job/<job_id>/delete')
def delete(job_id):
    """a visitor removes their review at once, not after half an hour"""
    with LOCK:
        if job_id in JOBS and not JOBS[job_id].get('keep'): del JOBS[job_id]
    return redirect(url_for('home'))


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
