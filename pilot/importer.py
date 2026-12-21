"""Reads a visitor's CSV as it was exported, not only in the site's own layout (chapter 40).

    columns, notes = read(text)

columns: arrays under the site's own names (t in seconds from the first row; x, y in metres or lat, lon in degrees; spray 1/0;
speed in m/s; flow_asked and flow_reported in L/min), for whichever of them the file has.
notes: one line per column, saying what it was read as and what was converted, to show the visitor.
A file that cannot be read is refused with a ReadError that names the column or the fault. Dates are used to order rows and are not kept.
This is not an importer for any recorder's native format.
"""
import csv, io, re
from datetime import datetime
import numpy as np


class ReadError(ValueError): pass


NAMES = dict(
    t=('t', 'time', 'timestamp', 'utc', 'utc_time', 'gps_time', 'datetime', 'date_time', 'seconds', 'elapsed', 'elapsed_time', 'time_utc'),
    lat=('lat', 'latitude'), lon=('lon', 'long', 'lng', 'longitude'), x=('x', 'easting', 'east'), y=('y', 'northing', 'north'),
    spray=('spray', 'spraying', 'boom', 'boom_on', 'spray_on', 'applying', 'valve', 'boom_state', 'spray_switch', 'spray_state', 'boom_status'),
    speed=('speed', 'ground_speed', 'groundspeed', 'gs', 'sog', 'velocity', 'speed_over_ground'),
    flow_asked=('flow_asked', 'target_flow', 'flow_target', 'set_flow', 'required_flow', 'flow_required', 'flow_setpoint', 'flow_set', 'asked_flow', 'flow_commanded'),
    flow_reported=('flow_reported', 'flow', 'actual_flow', 'flow_actual', 'flow_rate', 'measured_flow', 'flow_measured', 'applied_flow', 'flow_applied', 'reported_flow'),
    date=('date', 'day'))
ROLE = {n: role for role, names in NAMES.items() for n in names}
UNITS = dict(speed={'mph': 0.44704, 'kts': 0.514444, 'kt': 0.514444, 'knots': 0.514444, 'kn': 0.514444, 'kmh': 1 / 3.6, 'km_h': 1 / 3.6, 'kph': 1 / 3.6, 'ms': 1.0, 'm_s': 1.0, 'mps': 1.0},
             flow={'gpm': 3.785411784, 'gal_min': 3.785411784, 'galmin': 3.785411784, 'usgpm': 3.785411784, 'lpm': 1.0, 'l_min': 1.0, 'lmin': 1.0},
             length={'ft': 0.3048, 'feet': 0.3048, 'm': 1.0, 'metres': 1.0, 'meters': 1.0}, angle={'deg': 1.0, 'degrees': 1.0}, time={'s': 1.0, 'sec': 1.0, 'seconds': 1.0}, none={})
KIND = dict(t='time', lat='angle', lon='angle', x='length', y='length', spray='none', speed='speed', flow_asked='flow', flow_reported='flow', date='none')
SAY = dict(t='time', lat='latitude', lon='longitude', x='x', y='y', spray='the spray switch', speed='speed over the ground', flow_asked='the flow asked for', flow_reported='the flow reported')
WORDS = dict(on=1.0, off=0.0, true=1.0, false=0.0, yes=1.0, no=0.0, open=1.0, closed=0.0)


def tidy(s):
    return re.sub(r'_+', '_', re.sub(r'[^a-z0-9]+', '_', s.strip().lower())).strip('_')


def understand(header):
    """(role, factor, unit said) for one column name, or None if it is not one the site uses. Raises if the unit is not known."""
    m = re.match(r'^(.*?)[\(\[]\s*(.*?)\s*[\)\]]\s*$', header.strip()); name, unit = (tidy(m.group(1)), tidy(m.group(2).replace('/', '_'))) if m else (tidy(header), None)
    if name in ROLE and unit is None: return ROLE[name], 1.0, None
    if unit is None:                                                             # a unit written as an ending: speed_mph, flow_reported_gal_min
        for n in sorted(ROLE, key=len, reverse=True):
            if name.startswith(n + '_'): name, unit = n, name[len(n) + 1:]; break
    if name not in ROLE: return None
    role = ROLE[name]; table = UNITS[KIND[role]]
    if unit not in table: raise ReadError(f"Column '{header.strip()}': the unit '{unit}' is not one this site knows for {SAY.get(role, role)}" + (f" ({', '.join(sorted(table))})." if table else '.'))
    return role, table[unit], unit


def number(v, comma):
    v = v.strip()
    if comma: v = v.replace(',', '.')
    return float(v) if v else np.nan


def clock(values):
    """times of day or dates and times, as seconds from the first row"""
    out = []
    for v in values:
        v = v.strip(); m = re.match(r'^(\d{1,2}):(\d{2}):(\d{2}(?:[.,]\d+)?)$', v)
        if m: out.append(int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3).replace(',', '.'))); continue
        try: out.append(datetime.fromisoformat(v.replace('Z', '+00:00').replace('/', '-')).timestamp())
        except ValueError: return None
    out = np.array(out); wrap = np.cumsum(np.concatenate(([0.0], np.where(np.diff(out) < -43200, 86400.0, 0.0))))             # a clock time passing midnight
    return out + wrap - out[0]


def read(text):
    text = text.lstrip('\ufeff'); first = text.split('\n', 1)[0]
    if not first.strip(): raise ReadError('The file has no rows.')
    delim = max((';', '\t', ','), key=first.count); comma = delim != ','
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=delim) if any(c.strip() for c in r)]
    if len(rows) < 2: raise ReadError('The file has no rows.')
    header, body = rows[0], rows[1:]; found = {}; notes = []
    for i, h in enumerate(header):
        u = understand(h)
        if u is None: continue
        role = u[0]
        if role in found: raise ReadError(f"Two columns could both be {SAY.get(role, role)}: '{header[found[role][0]].strip()}' and '{h.strip()}'. Remove or rename one.")
        found[role] = (i,) + u[1:]
    cols = {}
    for role, (i, factor, unit) in found.items():
        if role == 'date': continue
        raw = [r[i] if i < len(r) else '' for r in body]; name = header[i].strip()
        if role == 't':
            try: v = np.array([number(c, comma) for c in raw]); how = 'seconds'
            except ValueError:
                v = clock(raw); how = 'a clock time or date and time, turned into seconds from the first row; the date is not kept'
                if v is None: raise ReadError(f"Column '{name}' is neither seconds, a clock time (12:34:56) nor a date and time.")
            cols['t'] = v; notes.append(f"'{name}' read as time ({how})"); continue
        if role == 'spray':
            try: v = np.array([WORDS[c.strip().lower()] if c.strip().lower() in WORDS else number(c, comma) for c in raw])
            except ValueError: raise ReadError(f"Column '{name}' holds something that is neither a number nor on/off, true/false, yes/no.")
            cols['spray'] = v; notes.append(f"'{name}' read as the spray switch"); continue
        try: v = np.array([number(c, comma) for c in raw])
        except ValueError: raise ReadError(f"Column '{name}' holds something that is not a number.")
        cols[role] = v * factor; given = KIND[role] in ('speed', 'flow', 'length')
        notes.append(f"'{name}' read as {SAY[role]}" + (f", converted from {unit.replace('_', '/')}" if unit and factor != 1.0 else (f" in {dict(speed='m/s', flow='L/min', length='metres')[KIND[role]]}" + ('' if unit else ' (no unit given)') if given else '')))
    if 't' not in cols: raise ReadError(f"The file needs a time column (for example 't', 'time' or 'timestamp'). It has: {', '.join(h.strip() for h in header)}.")
    if 'spray' not in cols and 'flow_asked' in cols:
        cols['spray'] = (np.nan_to_num(cols['flow_asked']) > 0).astype(float); notes.append('no spray-switch column: spraying taken as the flow asked for being above zero')
    if comma: notes.append(f"columns separated by {'semicolons' if delim == ';' else 'tabs'}; a comma in a number read as the decimal mark")
    return cols, notes
