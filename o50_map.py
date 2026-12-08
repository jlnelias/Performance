import math
from collections import defaultdict

BOATS = {
    9: "R", 10: "E", 11: "F", 12: "V", 13: "U",
    14: "Z", 15: "P", 16: "S", 17: "T", 18: "W", 19: "O",
}
NAMES = {9: "Le Rire", 10: "Edenred", 11: "La French Fab", 12: "Viabilis",
         13: "Upwind", 14: "Lazare", 15: "Plastic", 16: "Sodebo Fifty",
         17: "Elvest", 18: "Wewise", 19: "Solidaires en Peloton"}
START = (48.39, -2.01)
FINISH = (16.1329, -61.3177)
COLS, ROWS = 118, 36
LAT0, LAT1 = 13.0, 50.5
LON0, LON1 = -63.0, 0.0

tracks = defaultdict(list)
with open("xSFEMXCK-externe.txt") as f:
    for line in f:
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
        tracks[bid].append((lat, lon, p[4]))

def cell(lat, lon):
    c = int((lon - LON0) / (LON1 - LON0) * COLS)
    r = int((LAT1 - lat) / (LAT1 - LAT0) * ROWS)
    return r, c

grid = [[set() for _ in range(COLS)] for _ in range(ROWS)]
for bid, tr in tracks.items():
    for lat, lon, _ in tr:
        r, c = cell(lat, lon)
        if 0 <= r < ROWS and 0 <= c < COLS:
            grid[r][c].add(bid)

out = []
for r in range(ROWS):
    row = []
    lat_here = LAT1 - (r + 0.5) / ROWS * (LAT1 - LAT0)
    lab = ""
    if abs(lat_here % 5) < (LAT1 - LAT0) / ROWS:
        lab = f"{int(round(lat_here / 5) * 5):>2}N"
    for c in range(COLS):
        s = grid[r][c]
        if not s:
            row.append(" ")
        elif len(s) == 1:
            row.append(BOATS[next(iter(s))])
        else:
            row.append("+")
    out.append(row)

def mark(g, lat, lon, ch):
    r, c = cell(lat, lon)
    if 0 <= r < ROWS and 0 <= c < COLS:
        g[r][c] = ch

mark(out, *START, "D")
mark(out, *FINISH, "A")

last = {}
for bid, tr in tracks.items():
    last[bid] = tr[-1]

for bid in (14, 15, 17):
    if bid in tracks:
        r, c = cell(tracks[bid][-1][0], tracks[bid][-1][1])
        if 0 <= r < ROWS and 0 <= c < COLS:
            out[r][c] = "x"
mark(out, *START, "D")
mark(out, *FINISH, "A")

print("TRACE DES OCEAN FIFTY — Route du Rhum 2026 (depart Saint-Malo 01/11 12:02 TU)")
print("Une lettre = trace d'un seul bateau | '+' = plusieurs bateaux superposes")
print("D = depart (Saint-Malo) | A = arrivee (Pointe-a-Pitre) | x = point d'abandon")
print("        " + "|" + "-" * (COLS - 2) + "|")
ruler1 = [" "] * COLS
ruler2 = [" "] * COLS
for deg in range(0, 61, 10):
    c = min(COLS - 1, int((-deg - LON0) / (LON1 - LON0) * COLS))
    ruler1[c] = "|"
    lab = f"{deg}W"
    start = c - len(lab) + 1 if deg == 0 else c
    for k, ch in enumerate(lab):
        if 0 <= start + k < COLS:
            ruler2[start + k] = ch
print("        " + "".join(ruler1))
print("        " + "".join(ruler2))
for r in range(ROWS):
    lat_here = LAT1 - (r + 0.5) / ROWS * (LAT1 - LAT0)
    lab = f"{int(round(lat_here / 5) * 5):>2} " if abs(lat_here % 5) < (LAT1 - LAT0) / ROWS else "   "
    print(lab + "|" + "".join(out[r]) + "|")
print("        " + "|" + "" * COLS + "|")

print()
arrived = [b for b in BOATS if math.hypot((last[b][0] - FINISH[0]) * 60, (last[b][1] - FINISH[1]) * 60 * math.cos(math.radians(16))) < 30]
notarrived = [b for b in BOATS if b not in arrived]
print("Legende (situation a la cloture du tracking) :")
for bid in sorted(arrived, key=lambda b: last[b][2]) + sorted(notarrived, key=lambda b: -last[b][0]):
    lat, lon, ts = last[bid]
    arr = "ARRIVE" if bid in arrived else ("ABANDON" if ts > "11/02/26" else "JAMAIS PARTI")
    print(f"  {BOATS[bid]} = {NAMES[bid]:<22} dernier point {ts}  {lat:.2f}N {abs(lon):.2f}W   {arr}")
