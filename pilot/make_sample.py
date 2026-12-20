"""Write sample_job.csv: a made-up spray job for the pilot. 24 lanes of 800 m,
20 m apart, flown back and forth at about 62 m/s; one lane is not flown and on
one lane the flow fails for two seconds. Nothing in it comes from a real flight.

usage: python pilot/make_sample.py
"""
import csv
from pathlib import Path
import numpy as np

rng = np.random.default_rng(7); dt, speed, asked, length, spacing = 0.2, 62.0, 360.0, 800.0, 20.0; rows = []; t = 0.0
for lane in range(24):
    if lane == 9: continue                                              # a lane left out
    y = lane * spacing + rng.normal(0, 0.8); n = int(length / speed / dt); fwd = lane % 2 == 0; v = speed + rng.normal(0, 1.0)
    for k in range(-15, n + 15):                                        # three seconds of run-in and run-out with the spray off
        s = k * v * dt; x = s if fwd else length - s; on = 0 <= k < n; since = k * dt; flow = 0.0
        if on:
            flow = asked * (1 - np.exp(-(since + dt) / 0.3)) * (1 + rng.normal(0, 0.01))
            if lane == 15 and abs(since - 0.5 * n * dt) <= 1.0: flow *= 0.3   # the fault
        elif 0 <= k - n < 3: flow = asked * np.exp(-(k - n + 1) * dt / 0.15)
        rows.append((round(t, 2), round(x, 2), round(y + rng.normal(0, 0.15), 2), round(v, 2), int(on), asked, round(flow, 1))); t += dt
    t += 25.0                                                            # the turn is not in the file
with open(Path(__file__).with_name('sample_job.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['t', 'x', 'y', 'speed', 'spray', 'flow_asked', 'flow_reported']); w.writerows(rows)
print(len(rows), 'rows')
