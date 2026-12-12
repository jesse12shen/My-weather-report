import json, re, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src, out = sys.argv[1], sys.argv[2]
p = json.load(open(src))["properties"]
tz = ZoneInfo("America/Los_Angeles")

def dur_hours(s):
    m = re.match(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?)?", s)
    return int(m.group(1) or 0) * 24 + int(m.group(2) or 0)

def hourly(key, conv=lambda v: v):
    series = {}
    for item in p[key]["values"]:
        start, dur = item["validTime"].split("/")
        t0 = datetime.fromisoformat(start)
        if item["value"] is None: continue
        for h in range(dur_hours(dur)):
            series[(t0 + timedelta(hours=h)).astimezone(tz)] = conv(item["value"])
    return series

params = [
    ("windSpeed", "Wind speed (mph)", lambda v: v * 0.621371, "Blues"),
    ("windGust", "Wind gusts (mph)", lambda v: v * 0.621371, "Blues"),
    ("temperature", "Temperature (°F)", lambda v: v * 9 / 5 + 32, "Oranges"),
    ("relativeHumidity", "Relative humidity (%)", lambda v: v, "Greens"),
    ("skyCover", "Sky cover (%)", lambda v: v, "Greys"),
    ("probabilityOfPrecipitation", "Chance of rain (%)", lambda v: v, "Purples"),
]

all_times = set()
data = {}
for key, label, conv, cmap in params:
    data[key] = hourly(key, conv)
    all_times |= set(data[key])
days = sorted({t.date() for t in all_times})

fig, axes = plt.subplots(3, 2, figsize=(14, 12), constrained_layout=True)
for ax, (key, label, conv, cmap) in zip(axes.flat, params):
    grid = np.full((len(days), 24), np.nan)
    for t, v in data[key].items():
        grid[days.index(t.date()), t.hour] = v
    im = ax.imshow(grid, aspect="auto", cmap=cmap, interpolation="nearest")
    ax.set_title(label, loc="left", fontsize=12)
    ax.set_yticks(range(len(days)), [d.strftime("%a %b %-d") for d in days], fontsize=9)
    ax.set_xticks(range(0, 24, 3), [f"{h:02d}:00" for h in range(0, 24, 3)], fontsize=9)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0)
    cb = fig.colorbar(im, ax=ax, shrink=0.85)
    cb.outline.set_visible(False)
fig.suptitle(f"Palo Alto NWS forecast grid (MTR 91,89), hourly, Pacific time\nIssued {datetime.fromisoformat(p['updateTime']).astimezone(tz):%b %-d %-I:%M %p}",
             x=0.01, ha="left", fontsize=14)
fig.savefig(out, dpi=130)
for key, *_ in params:
    v = list(data[key].values()); print(key, round(min(v),1), round(max(v),1))
