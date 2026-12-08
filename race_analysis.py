import math
from collections import defaultdict
from datetime import datetime

FILE = "xSFEMXCK-externe.txt"

def parse_coord(s):
    v = float(s[:-1])
    return -v if s[-1] in "SW" else v

def parse_ts(s):
    return datetime.strptime(s, "%m/%d/%y %H:%M:%S")

def hav_nm(lat1, lon1, lat2, lon2):
    R = 3440.065
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(a))

START = (48.39, -2.01)          # ligne de départ (Brest)
FINISH = (16.1329, -61.3177)    # ligne d'arrivée (Antigua)
GC = hav_nm(*START, *FINISH)

boats = defaultdict(list)
flags = defaultdict(set)        # id -> {ABD, DSQ}
with open(FILE) as f:
    for line in f:
        line = line.strip()
        if not line or line == "POSREPORT":
            continue
        p = line.split(";")
        key, bid = p[0], int(p[1])
        lat, lon, ts = parse_coord(p[2]), parse_coord(p[3]), parse_ts(p[4])
        sog = None
        if "/" in p[5]:
            try:
                sog = float(p[5].split("/", 1)[1])
            except ValueError:
                pass
        boats[bid].append((ts, lat, lon, sog))
        if key in ("ABD", "DSQ"):
            flags[bid].add(key)

tracks = {}
for b, pts in boats.items():
    seen, uniq = set(), []
    for rec in sorted(pts, key=lambda r: r[0]):
        if rec[0] not in seen:
            seen.add(rec[0])
            uniq.append(rec)
    tracks[b] = uniq

def pct(v, p):
    v = sorted(v)
    k = (len(v) - 1) * p
    f = int(k)
    return v[f] + (v[min(f+1, len(v)-1)] - v[f]) * (k - f)

def best24(tr):
    best = 0.0
    for i in range(len(tr)):
        for j in range(i+1, len(tr)):
            dt = (tr[j][0] - tr[i][0]).total_seconds()/3600.0
            if dt > 25:
                break
            if dt >= 23:
                d = hav_nm(tr[i][1], tr[i][2], tr[j][1], tr[j][2])
                best = max(best, d*24.0/dt)
    return best

results = []
for bid, tr in tracks.items():
    dist = 0.0
    max_sog = 0.0
    prev = None
    dep = None
    fin_t = None
    for rec in tr:
        ts, lat, lon, sog = rec
        if dep is None and hav_nm(lat, lon, *START) > 5 and ts > datetime(2026, 10, 15):
            dep = ts
        if dep is not None and fin_t is None and hav_nm(lat, lon, *FINISH) < 3:
            fin_t = ts
        if prev is not None:
            dt = (ts - prev[0]).total_seconds()/3600.0
            if dt > 0:
                d = hav_nm(prev[1], prev[2], lat, lon)
                if d/dt < 60:
                    dist += d
        prev = rec
        if sog is not None and 0 < sog < 60:
            max_sog = max(max_sog, sog)
    end_pos = (tr[-1][1], tr[-1][2])
    end_t = tr[-1][0]
    fl = flags[bid]
    status = "DSQ" if "DSQ" in fl else ("ABD" if "ABD" in fl else ("FINI" if fin_t else "ENCOURS"))
    dur = (fin_t - dep).total_seconds()/3600.0 if (fin_t and dep) else None
    if dur and dur > 0:
        avg = dist/dur
    else:
        avg = None
    results.append({
        "id": bid, "status": status, "dep": dep, "fin": fin_t, "end_t": end_t,
        "dur": dur, "dist": dist, "avg": avg, "max": max_sog, "b24": best24(tr),
        "end_pos": end_pos, "n": len(tr),
    })

finis = [r for r in results if r["status"] == "FINI" and r["fin"]]
finis.sort(key=lambda r: r["fin"])
enc = [r for r in results if r["status"] == "ENCOURS"]
abd = [r for r in results if r["status"] == "ABD"]
dsq = [r for r in results if r["status"] == "DSQ"]

print("=== VUE D'ENSEMBLE ===")
print(f"117 bateaux | Finis: {len(finis)} | En course à la clôture: {len(enc)} | ABD: {len(abd)} | DSQ: {len(dsq)}")
print(f"Orthodromie départ->arrivée: {GC:.0f} nm")
deps = sorted(r['dep'] for r in results if r['dep'])
print(f"Départs réels: premier {deps[0].strftime('%m/%d %H:%M')} | dernier {deps[-1].strftime('%m/%d %H:%M')} | médian {pct(deps, .5).strftime('%m/%d %H:%M')}")
print()
print("=== CLASSEMENT À L'ARRIVÉE (ordre chronologique) ===")
print(f"{'#':>3} {'ID':>4} {'Arrivée':>12} {'Durée':>7} {'Dist(nm)':>8} {'Vmoy(kn)':>8} {'Vmax':>5} {'Best24':>6} {'Effic.':>6}")
for i, r in enumerate(finis, 1):
    eff = r["dist"]/GC
    print(f"{i:>3} {r['id']:>4} {r['fin'].strftime('%m/%d %H:%M'):>12} {r['dur']/24:>5.1f}j {r['dist']:>8.0f} {r['avg']:>8.2f} {r['max']:>5.1f} {r['b24']:>6.0f} {eff:>6.3f}")
print()
durs = [r["dur"]/24 for r in finis]
dists = [r["dist"] for r in finis]
avgs = [r["avg"] for r in finis]
mx = [r["max"] for r in finis]
b24 = [r["b24"] for r in finis]
print("=== STATISTIQUES FLOTTE (finisseurs) ===")
print(f"Durée (j)   : min {min(durs):.1f} | p25 {pct(durs,.25):.1f} | méd {pct(durs,.5):.1f} | p75 {pct(durs,.75):.1f} | max {max(durs):.1f}")
print(f"Distance nm : min {min(dists):.0f} | méd {pct(dists,.5):.0f} | max {max(dists):.0f}")
print(f"Vmoy kn     : min {min(avgs):.2f} | méd {pct(avgs,.5):.2f} | p90 {pct(avgs,.9):.2f} | max {max(avgs):.2f}")
print(f"Vmax kn     : méd {pct(mx,.5):.1f} | max {max(mx):.1f}")
print(f"Best24 nm   : méd {pct(b24,.5):.0f} | max {max(b24):.0f}")
effs = [r["dist"]/GC for r in finis]
print(f"Ratio route (dist/ortho): méd {pct(effs,.5):.3f} | min {min(effs):.3f} | max {max(effs):.3f}")
print()
print("=== TOP 10 VITESSE MOYENNE SUR LA COURSE ===")
for r in sorted(results, key=lambda r: -(r["avg"] or 0))[:10]:
    s = f"{r['avg']:.2f}" if r["avg"] else "—"
    print(f"ID {r['id']:>3} [{r['status']:>7}] Vmoy {s:>6} kn | dist {r['dist']:>5.0f} nm")
print()
print("=== TOP 10 VITESSE MAX ===")
for r in sorted(results, key=lambda r: -r["max"])[:10]:
    print(f"ID {r['id']:>3} [{r['status']:>7}] Vmax {r['max']:.1f} kn")
print()
print("=== TOP 10 RUN 24H ===")
for r in sorted(results, key=lambda r: -r["b24"])[:10]:
    print(f"ID {r['id']:>3} [{r['status']:>7}] {r['b24']:.0f} nm/24h")
print()
print("=== EN COURSE À LA CLÔTURE (23/11 15:00) ===")
for r in sorted(enc, key=lambda r: hav_nm(r["end_pos"][0], r["end_pos"][1], *FINISH)):
    rm = hav_nm(r["end_pos"][0], r["end_pos"][1], *FINISH)
    print(f"ID {r['id']:>3} | restant {rm:>5.0f} nm | dernier point {r['end_pos'][0]:.2f},{r['end_pos'][1]:.2f}")
print()
print("=== ABD / DSQ ===")
for r in sorted(abd + dsq, key=lambda r: r["end_t"]):
    print(f"ID {r['id']:>3} [{r['status']}] {r['end_t'].strftime('%m/%d %H:%M')} à {r['end_pos'][0]:.2f},{r['end_pos'][1]:.2f} | dist {r['dist']:>5.0f} nm | Vmax {r['max']:.1f} kn")
