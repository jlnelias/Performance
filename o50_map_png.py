import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from collections import defaultdict

BOATS = {
    9: ("Le Rire", "#1f77b4"), 10: ("Edenred", "#d62728"), 11: ("La French Fab", "#2ca02c"),
    12: ("Viabilis", "#ff7f0e"), 13: ("Upwind", "#9467bd"), 14: ("Lazare", "#8c564b"),
    15: ("Plastic", "#e377c2"), 16: ("Sodebo Fifty", "#17becf"), 17: ("Elvest", "#7f7f7f"),
    18: ("Wewise", "#bcbd22"), 19: ("Solidaires en Peloton", "#00b35a"),
}
START = (48.39, -2.01)
FINISH = (16.1329, -61.3177)
ACORES = (38.5, -28.5)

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
    except ValueError:
        continue
    tracks[bid].append((lat, lon))

fig, ax = plt.subplots(figsize=(11, 9), dpi=150)
for bid, tr in tracks.items():
    name, color = BOATS[bid]
    lats = [t[0] for t in tr]
    lons = [t[1] for t in tr]
    ax.plot(lons, lats, color=color, lw=1.1, alpha=0.85, label=name)
    if bid in (14, 15, 17):
        ax.plot(lons[-1], lats[-1], "x", color=color, ms=10, mew=2.5)

ax.plot(*START[::-1], marker="*", color="k", ms=18, ls="none", zorder=5)
ax.annotate("Saint-Malo (départ)", START[::-1], textcoords="offset points", xytext=(8, 6), fontsize=9, fontweight="bold")
ax.plot(*FINISH[::-1], marker="*", color="k", ms=18, ls="none", zorder=5)
ax.annotate("Pointe-à-Pitre (arrivée)", FINISH[::-1], textcoords="offset points", xytext=(12, 4), fontsize=9, fontweight="bold")
ax.plot(*ACORES[::-1], marker="^", color="#555", ms=7, ls="none")
ax.annotate("Açores", ACORES[::-1], textcoords="offset points", xytext=(6, -2), fontsize=8, color="#555")

ax.set_xlim(-64, 1)
ax.set_ylim(12.5, 51)
ax.set_aspect(1 / 0.72)
ax.grid(True, ls=":", alpha=0.5)
ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")
ax.set_title("Route du Rhum 2026 — traces des Ocean Fifty\n(départ commun 01/11/2026 12h02 TU — Saint-Malo → Pointe-à-Pitre)", fontsize=12)
ax.legend(loc="lower left", fontsize=8.5, framealpha=0.9, title="Ocean Fifty (× = abandon)")

fig.tight_layout()
fig.savefig("ocean_fifty_traces.png", bbox_inches="tight")
print("PNG écrit : ocean_fifty_traces.png")
