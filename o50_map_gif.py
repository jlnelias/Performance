import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from collections import defaultdict
from datetime import datetime, timedelta

BOATS = {
    9: ("Le Rire", "#1f77b4"), 10: ("Edenred", "#d62728"), 11: ("La French Fab", "#2ca02c"),
    12: ("Viabilis", "#ff7f0e"), 13: ("Upwind", "#9467bd"), 14: ("Lazare", "#8c564b"),
    16: ("Sodebo Fifty", "#17becf"), 17: ("Elvest", "#7f7f7f"),
    18: ("Wewise", "#bcbd22"), 19: ("Solidaires en Peloton", "#00b35a"),
}
START = (48.39, -2.01)
FINISH = (16.1329, -61.3177)
ACORES = (38.5, -28.5)
GUN = datetime(2026, 11, 1, 12, 2, 0)
END = datetime(2026, 11, 16, 12, 0, 0)
STEP = timedelta(hours=2)

tracks = defaultdict(list)
for line in open("xSFEMXCK-externe.txt"):
    p = line.strip().split(";")
    if len(p) < 6 or p[1] == "id":
        continue
    bid = int(p[1])
    if bid not in BOATS:
        continue
    try:
        lat = float(p[2][:-1]) * (1 if p[2].endswith("N") else -1)
        lon = float(p[3][:-1]) * (1 if p[3].endswith("E") else -1)
        t = datetime.strptime(p[4], "%m/%d/%y %H:%M:%S")
    except ValueError:
        continue
    tracks[bid].append((t, lat, lon))
for bid in tracks:
    tracks[bid].sort()

def pos_at(tr, t):
    lo, hi = 0, len(tr) - 1
    if t <= tr[0][0]:
        return None
    if t >= tr[-1][0]:
        return tr[-1][1], tr[-1][2]
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if tr[mid][0] <= t:
            lo = mid
        else:
            hi = mid
    t0, la0, lo0 = tr[lo]
    t1, la1, lo1 = tr[hi]
    f = (t - t0).total_seconds() / (t1 - t0).total_seconds()
    return la0 + f * (la1 - la0), lo0 + f * (lo1 - lo0)

fig, ax = plt.subplots(figsize=(8.5, 7.5), dpi=100)
ax.set_xlim(-64, 1)
ax.set_ylim(12.5, 51)
ax.set_aspect(1 / 0.72)
ax.grid(True, ls=":", alpha=0.5)
ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")
ax.plot(START[1], START[0], marker="*", color="k", ms=16, ls="none", zorder=5)
ax.plot(FINISH[1], FINISH[0], marker="*", color="k", ms=16, ls="none", zorder=5)
ax.plot(ACORES[1], ACORES[0], marker="^", color="#555", ms=6, ls="none")
ax.annotate("Açores", (ACORES[1], ACORES[0]), textcoords="offset points", xytext=(6, -2), fontsize=8, color="#555")
title = ax.set_title("", fontsize=11)
lines, dots = {}, {}
for bid, (name, color) in BOATS.items():
    lines[bid], = ax.plot([], [], color=color, lw=1.2, alpha=0.9, label=name)
    dots[bid], = ax.plot([], [], "o", color=color, ms=5, zorder=6)
ax.legend(loc="lower left", fontsize=8, framealpha=0.9)

frames = []
t = GUN - timedelta(hours=1)
while t <= END:
    frames.append(t)
    t += STEP
frames += [END] * 8

def update(t):
    title.set_text(f"Ocean Fifty — Route du Rhum 2026\n{t.strftime('%d/%m/%Y %H:%M')} TU")
    for bid, tr in tracks.items():
        past = [q for q in tr if q[0] <= t]
        name, color = BOATS[bid]
        if past:
            lines[bid].set_data([q[2] for q in past], [q[1] for q in past])
        p = pos_at(tr, t)
        if p and past:
            dots[bid].set_data([p[1]], [p[0]])
        else:
            dots[bid].set_data([], [])
    return list(lines.values()) + list(dots.values()) + [title]

anim = FuncAnimation(fig, update, frames=frames, blit=False)
anim.save("ocean_fifty_replay.gif", writer=PillowWriter(fps=6))
print("GIF écrit : ocean_fifty_replay.gif", len(frames), "frames")
