import math, csv
from collections import defaultdict
from datetime import datetime

FILE = "xSFEMXCK-externe.txt"
POLAR = "Edenred R.csv"
IDS = [9, 10, 11, 12, 13, 14, 16, 17, 18, 19]
NAMES = {9:"Le Rire",10:"Edenred",11:"La French Fab",12:"Viabilis",13:"Upwind",14:"Lazare",
         16:"Sodebo Fifty",17:"Elvest",18:"Wewise",19:"Solidaires"}
GUN = datetime(2026, 11, 1, 12, 2, 0)
MAX_SEG_KN = 40

def pc(s):
    v = float(s[:-1])
    return -v if s[-1] in "SW" else v

def hav(a1, o1, a2, o2):
    R = 3440.065
    p1, p2 = math.radians(a1), math.radians(a2)
    dp, dl = p2 - p1, math.radians(o2 - o1)
    x = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(x))

pts = defaultdict(list)
for line in open(FILE):
    line = line.strip()
    if not line or line == "POSREPORT":
        continue
    p = line.split(";")
    bid = int(p[1])
    if bid not in IDS:
        continue
    t = datetime.strptime(p[4], "%m/%d/%y %H:%M:%S")
    sog = None
    if "/" in p[5]:
        try:
            sog = float(p[5].split("/", 1)[1])
        except ValueError:
            pass
    pts[bid].append((t, pc(p[2]), pc(p[3]), sog))

FINISH = (16.1329, -61.3177)
race = {}
for bid in IDS:
    tr = sorted(pts[bid], key=lambda r: r[0])
    seg = [r for r in tr if r[0] >= GUN]
    end = None
    prev = None
    for rec in seg:
        if prev and hav(prev[1], prev[2], rec[1], rec[2]) < 0.05 and (rec[0]-prev[0]).total_seconds() > 6*3600:
            end = prev[0]
            break
        prev = rec
    if end is None:
        end = seg[-1][0]
    race[bid] = [r for r in seg if r[0] <= end]

def window(tr, i, j):
    d = 0.0
    for k in range(i, j):
        dt = (tr[k+1][0]-tr[k][0]).total_seconds()/3600.0
        dd = hav(tr[k][1], tr[k][2], tr[k+1][1], tr[k+1][2])
        if dt > 0 and dd/dt <= MAX_SEG_KN:
            d += dd
    return d

def best_window(tr, h, tol):
    best = None
    for i in range(len(tr)):
        for j in range(i+1, len(tr)):
            dt = (tr[j][0]-tr[i][0]).total_seconds()/3600.0
            if dt > h + tol:
                break
            if dt >= h - tol:
                d = window(tr, i, j)
                v = d/dt
                if best is None or v > best[0]:
                    best = (v, d, dt, tr[i][0], tr[j][0])
    return best

rows = []
with open(POLAR, encoding="utf-8", errors="replace") as f:
    for row in csv.reader(f):
        if not row or row[0].startswith("TWA"):
            continue
        twa = float(row[0].replace("°", "").replace("\ufffd", "").strip())
        vals = []
        for x in row[1:]:
            try:
                vals.append(float(x))
            except ValueError:
                vals.append(0.0)
        rows.append((twa, vals))
tws = list(range(2, 41, 2))
def polar_max(t):
    return max(v[tws.index(t)] for _, v in rows)

print("=== POLAIRE EDENRED — vitesse max toutes allures ===")
for t in [12, 14, 16, 18, 20, 22, 24, 26, 28, 30]:
    bt = max(rows, key=lambda r: r[1][tws.index(t)])[0]
    print(f"TWS {t:>2} kn -> {polar_max(t):>5.2f} kn à {bt:.0f}° TWA")

print()
print("=== MEILLEURES MOYENNES GLISSANTES (en course, TU) ===")
print(f"{'Bateau':<14} {'1h':>12} {'10h(nm)':>8} {'10h(kn)':>8} {'24h(nm)':>8} {'24h(kn)':>8} {'Vmax':>5}")
out = {}
for bid in IDS:
    tr = race[bid]
    b1 = best_window(tr, 1, 0.10)
    b10 = best_window(tr, 10, 0.25)
    b24 = best_window(tr, 24, 0.25)
    vmax = max((r[3] for r in tr if r[3] and r[3] < 60), default=0)
    out[bid] = (b1, b10, b24, vmax)
    print(f"{NAMES[bid]:<14} {b1[0]:>9.1f} kn {b10[1]:>8.1f} {b10[0]:>8.1f} {b24[1]:>8.1f} {b24[0]:>8.2f} {vmax:>5.1f}")

print()
print("=== FENÊTRES RECORD (début -> fin, TU) ===")
for bid in IDS:
    b1, b10, b24, vmax = out[bid]
    print(f"{NAMES[bid]:<14} 1h: {b1[3].strftime('%m/%d %H:%M')}->{b1[4].strftime('%H:%M')} | "
          f"10h: {b10[3].strftime('%m/%d %H:%M')}->{b10[4].strftime('%m/%d %H:%M')} | "
          f"24h: {b24[3].strftime('%m/%d %H:%M')}->{b24[4].strftime('%m/%d %H:%M')}")

print()
print("=== % DU POTENTIEL POLAIRE (best 24h vs max polaire toutes allures) ===")
print(f"{'Bateau':<14}" + "".join(f"  TWS {t} kn" for t in [16, 20, 24]) + "  TWS équiv.")
for bid in IDS:
    b1, b10, b24, vmax = out[bid]
    v24 = b24[0]
    cells = "".join(f"{100*v24/polar_max(t):>10.0f}%" for t in [16, 20, 24])
    eq = next((t for t in tws if polar_max(t) >= v24), ">40")
    print(f"{NAMES[bid]:<14}{cells}   {eq} kn")
print()
print("(sans les TWS/TWA météo réels, le % exact aux conditions rencontrées est")
print(" incalculable ; TWS équiv. = vent qu'il faudrait au bateau à sa meilleure")
print(" allure polaire pour tenir cette moyenne 24 h)")
