import csv, math, statistics
from datetime import datetime

LOG = "n1hi6LQB-complet.txt"
POLAR = "Edenred R.csv"
GUN = datetime(2026, 11, 1, 12, 2, 0)

# --- polaire: grille (TWA x TWS) -> vitesse ---
grid = {}
tws_list = []
for row in csv.reader(open(POLAR, encoding="utf-8", errors="replace")):
    if not row:
        continue
    if row[0].startswith("TWA"):
        tws_list = [float(x.replace("nd", "").strip()) for x in row[1:] if x.strip()]
        continue
    try:
        twa = float(row[0].replace("°", "").replace("\ufffd", "").strip())
    except ValueError:
        continue
    vals = []
    for x in row[1:]:
        try:
            vals.append(float(x))
        except ValueError:
            vals.append(0.0)
    grid[twa] = vals

twas = sorted(grid)
def polar_speed(twa, tws):
    twa = twa % 360
    if twa > 180:
        twa = 360 - twa
    if twa < twas[0] or twa > twas[-1] or not tws_list:
        return None
    tj = min(range(len(tws_list)), key=lambda k: abs(tws_list[k]-tws))
    ti = min(range(len(twas)), key=lambda k: abs(twas[k]-twa))
    return grid[twas[ti]][tj]

def interp_polar(twa, tws):
    twa = twa % 360
    if twa > 180:
        twa = 360 - twa
    if twa < twas[0] or twa > twas[-1]:
        return None
    # interp bilinéaire
    hi = next((k for k, v in enumerate(twas) if v >= twa), len(twas)-1)
    lo = max(hi-1, 0)
    t1, t2 = twas[lo], twas[hi]
    f = 0 if t2 == t1 else (twa-t1)/(t2-t1)
    def at(t):
        j = min(range(len(tws_list)), key=lambda k: abs(tws_list[k]-tws))
        col = tws_list[j]
        if col == tws or len(tws_list) == 1:
            return grid[t][j]
        if col > tws and j > 0:
            c0, c1 = tws_list[j-1], tws_list[j]
            g = (tws-c0)/(c1-c0)
            return grid[t][j-1]*(1-g) + grid[t][j]*g
        if col < tws and j < len(tws_list)-1:
            c0, c1 = tws_list[j], tws_list[j+1]
            g = (tws-c0)/(c1-c0)
            return grid[t][j]*(1-g) + grid[t][j+1]*g
        return grid[t][j]
    return at(t1)*(1-f) + at(t2)*f

# --- parsing du log ---
def dms(v, hemi):
    deg = int(v/100)
    mn = v - deg*100
    r = deg + mn/60
    return -r if hemi in "SW" else r

samples = []
for line in open(LOG, encoding="utf-8", errors="replace"):
    if not line.startswith("$TANAV"):
        continue
    p = line.rstrip("\n").split(",")
    if len(p) < 22:
        continue
    try:
        t = datetime.strptime(p[1], "%d/%m/%Y %H:%M:%S")
        lat = dms(float(p[3]), p[4])
        lon = dms(float(p[5]), p[6])
        stw = float(p[8])
        sog = float(p[12])
        twd = float(p[16])
        awa = float(p[18])
        aws = float(p[20])
        twa = float(p[22])
        tws = float(p[24])
    except (ValueError, IndexError):
        continue
    samples.append((t, lat, lon, stw, sog, twd, awa, aws, twa, tws))

samples.sort(key=lambda s: s[0])
race = [s for s in samples if GUN <= s[0] <= datetime(2026, 11, 11, 6, 0)]
print(f"Échantillons: {len(samples)} total | {len(race)} en course (01/11 12:02 TU -> 11/11 06h)")

# --- % polaire instantané ---
recs = []
n_hors = 0
for t, lat, lon, stw, sog, twd, awa, aws, twa, tws in race:
    if tws < 1 or stw < 1.5:
        continue
    eff = twa % 360
    if eff > 180:
        eff = 360 - eff
    if eff < 40 or eff > 150 or tws > 30:   # hors domaine polaire (zones mortes / survie)
        n_hors += 1
        continue
    pv = interp_polar(twa, tws)
    if not pv or pv < 1:
        continue
    recs.append((t, stw, sog, twa, tws, pv, 100*stw/pv, 100*sog/pv))

print(f"Échantillons exploitables (dans le domaine polaire): {len(recs)} | hors polaire écartés: {n_hors}")
pcts = [r[6] for r in recs]
pcts_sog = [r[7] for r in recs]
print()
print(f"=== % POLAIRE GLOBAL EDENRED (STW/polaire, en course) ===")
print(f"moyenne {statistics.mean(pcts):.1f}% | médiane {statistics.median(pcts):.1f}% | p10 {sorted(pcts)[len(pcts)//10]:.1f}% | p90 {sorted(pcts)[9*len(pcts)//10]:.1f}%")
print(f"Version SOG (avec courant): moyenne {statistics.mean(pcts_sog):.1f}% | médiane {statistics.median(pcts_sog):.1f}%")

# distribution par allure
def twa_bucket(a):
    a %= 360
    if a > 180: a = 360-a
    if a <= 50: return "40-50 (près serré)"
    if a <= 70: return "50-70 (près)"
    if a <= 90: return "70-90 (travers)"
    if a <= 120: return "90-120 (largue)"
    if a <= 150: return "120-150 (grand large)"
    return "150-180 (vent arrière)"
from collections import defaultdict
byb = defaultdict(list)
for r in recs:
    byb[twa_bucket(r[3])].append(r[6])
print()
print("=== % POLAIRE PAR ALLURE ===")
print(f"{'Allure':<22} {'n':>7} {'méd %':>7} {'TWS méd':>8}")
for b in sorted(byb, key=lambda x: byb[x] and 0):
    v = byb[b]
    print(f"{b:<22} {len(v):>7} {statistics.median(v):>6.0f}% {statistics.median([r[4] for r in recs if twa_bucket(r[3])==b]):>7.1f} kn")

# par jour
print()
print("=== % POLAIRE PAR JOUR (médiane, STW) ===")
byd = defaultdict(list)
for r in recs:
    byd[r[0].strftime("%d/%m")].append(r[6])
for d in sorted(byd, key=lambda x: (x[3:], x[:2])):
    v = byd[d]
    print(f"{d}: méd {statistics.median(v):>5.0f}%  (n={len(v)})")

# % pendant les fenêtres record (fenêtre glissante + sommes préfixes)
seg = []
for k in range(len(recs)-1):
    ddt = (recs[k+1][0]-recs[k][0]).total_seconds()/3600.0
    seg.append((ddt, recs[k][1]*ddt, recs[k][6]*ddt))
pd_ = [0.0]; pp = [0.0]; pt = [0.0]
for ddt, dist, psum in seg:
    pd_.append(pd_[-1]+dist)
    pp.append(pp[-1]+psum)
    pt.append(pt[-1]+ddt)

def pct_window(h1, tol_h):
    best = None
    n = len(recs)
    j = 0
    for i in range(n):
        if j < i:
            j = i
        while j+1 < n and (recs[j+1][0]-recs[i][0]).total_seconds()/3600.0 <= h1+tol_h:
            j += 1
        dt = (recs[j][0]-recs[i][0]).total_seconds()/3600.0
        if dt >= h1-tol_h and dt > 0:
            dist = pd_[j]-pd_[i]
            psum = pp[j]-pp[i]
            sumdt = pt[j]-pt[i]
            v = dist/dt
            mp = psum/sumdt if sumdt > 0 else 0
            if best is None or v > best[0]:
                best = (v, dist, dt, recs[i][0], recs[j][0], mp)
    return best

print()
print("=== FENÊTRES RECORD (vitesse = STW moyenne) et % polaire moyen sur la fenêtre ===")
for h, tol in [(1, 0.1), (10, 0.25), (24, 0.25)]:
    b = pct_window(h, tol)
    if b:
        v, d, dt, t0, t1, mp = b
        print(f"Best {h:>2} h : {d:.1f} nm à {v:.1f} kn ({t0.strftime('%d/%m %H:%M')} -> {t1.strftime('%d/%m %H:%M')}) | % polaire moyen {mp:.0f}%")

# polarité des records absolus — filtrés (navigation active)
active = [r for r in recs if r[1] >= 8.0 and r[5] >= 8.0]
print()
print(f"=== TOP 5 % POLAIRE INSTANTANÉS (STW) — filtre STW>=8 et polaire>=8 : {len(active)}/{len(recs)} échantillons ===")
for r in sorted(active, key=lambda r: -r[6])[:5]:
    print(f"{r[0].strftime('%d/%m %H:%M:%S')} | STW {r[1]:.1f} kn | TWA {r[3]:.0f}° TWS {r[4]:.1f} kn | polaire {r[5]:.1f} kn -> {r[6]:.0f}%")
print()
med_a = statistics.median(r[6] for r in active)
moy_a = statistics.mean(r[6] for r in active)
print(f"Sans les échantillons < 8 kn : médiane {med_a:.1f}%  moyenne {moy_a:.1f}%  (n={len(active)})")
