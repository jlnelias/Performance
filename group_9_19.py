import math
from collections import defaultdict
from datetime import datetime, timedelta

FILE = "xSFEMXCK-externe.txt"
IDS = [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]

def pc(s):
    v = float(s[:-1])
    return -v if s[-1] in "SW" else v

def ts(s):
    return datetime.strptime(s, "%m/%d/%y %H:%M:%S")

def hav(a1, o1, a2, o2):
    R = 3440.065
    p1, p2 = math.radians(a1), math.radians(a2)
    dp, dl = p2 - p1, math.radians(o2 - o1)
    x = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(x))

START = (48.39, -2.01)
FINISH = (16.1329, -61.3177)
GC = hav(*START, *FINISH)

boats = defaultdict(list)
flags = defaultdict(set)
for line in open(FILE):
    line = line.strip()
    if not line or line == "POSREPORT":
        continue
    p = line.split(";")
    bid = int(p[1])
    if bid not in IDS:
        continue
    sog = None
    if "/" in p[5]:
        try:
            sog = float(p[5].split("/", 1)[1])
        except ValueError:
            pass
    boats[bid].append((ts(p[4]), pc(p[2]), pc(p[3]), sog))
    if p[0] in ("ABD", "DSQ"):
        flags[bid].add(p[0])

data = {}
for bid, pts in boats.items():
    seen, tr = set(), []
    for rec in sorted(pts, key=lambda r: r[0]):
        if rec[0] not in seen:
            seen.add(rec[0])
            tr.append(rec)
    data[bid] = tr

def best24(tr):
    best = 0.0
    for i in range(len(tr)):
        for j in range(i+1, len(tr)):
            dt = (tr[j][0]-tr[i][0]).total_seconds()/3600.0
            if dt > 25:
                break
            if dt >= 23:
                d = hav(tr[i][1], tr[i][2], tr[j][1], tr[j][2])
                best = max(best, d*24.0/dt)
    return best

print("=== MÉTRIQUES DÉTAILLÉES — BATEAUX 9 à 19 ===")
print(f"{'ID':>3} {'Statut':>8} {'Départ':>11} {'Arrivée/Fin':>11} {'Durée':>6} {'Dist':>6} {'Vmoy':>6} {'Vmax':>5} {'B24h':>5} {'LatMax':>6} {'LatMin':>6} {'LonMin':>7} {'Eff':>5}")
summary = {}
for bid in IDS:
    tr = data[bid]
    dist = 0.0
    prev = None
    dep = fin = None
    maxsog = 0.0
    latmax = max(p[1] for p in tr)
    latmin = min(p[1] for p in tr)
    lonmin = min(p[2] for p in tr)
    for rec in tr:
        t, la, lo, sog = rec
        if dep is None and hav(la, lo, *START) > 5 and t > datetime(2026, 10, 15):
            dep = t
        if dep is not None and fin is None and hav(la, lo, *FINISH) < 3:
            fin = t
        if prev is not None:
            dt = (t - prev[0]).total_seconds()/3600.0
            if dt > 0:
                d = hav(prev[1], prev[2], la, lo)
                if d/dt < 60:
                    dist += d
        prev = rec
        if sog and 0 < sog < 60:
            maxsog = max(maxsog, sog)
    endt = tr[-1][0]
    st = "DSQ" if "DSQ" in flags[bid] else ("ABD" if "ABD" in flags[bid] else ("FINI" if fin else "ENCOURS"))
    dur = (fin - dep).total_seconds()/3600.0/24 if (fin and dep) else None
    avg = dist/((fin-dep).total_seconds()/3600.0) if (fin and dep and fin > dep) else None
    endpos = (tr[-1][1], tr[-1][2])
    rest = hav(endpos[0], endpos[1], *FINISH)
    summary[bid] = dict(st=st, dep=dep, fin=fin or endt, dur=dur, dist=dist, avg=avg,
                        vmax=maxsog, b24=best24(tr), end=endt, endpos=endpos, rest=rest,
                        latmax=latmax, latmin=latmin, lonmin=lonmin)
    r = summary[bid]
    print(f"{bid:>3} {st:>8} {(r['dep'].strftime('%m/%d %H:%M') if r['dep'] else '—'):>11} {r['fin'].strftime('%m/%d %H:%M'):>11} "
          f"{(f'{dur:.1f}j' if dur else '—'):>6} {dist:>6.0f} {(f'{avg:.2f}' if avg else '—'):>6} {maxsog:>5.1f} {r['b24']:>5.0f} "
          f"{latmax:>6.2f} {latmin:>6.2f} {lonmin:>7.2f} {dist/GC:>5.3f}")

print()
print("=== POSITION RESPECTIVE À DATES CLÉS (distance restante à parcourir, nm) ===")
dates = [datetime(2026,11,3), datetime(2026,11,6), datetime(2026,11,9), datetime(2026,11,12), datetime(2026,11,15), datetime(2026,11,18)]
hdr = "Date      " + "".join(f"{i:>8}" for i in IDS)
print(hdr + "   (— = hors course / non parti)")
for d in dates:
    row = f"{d.strftime('%m/%d')}     "
    for bid in IDS:
        tr = data[bid]
        pts = [p for p in tr if p[0] <= d]
        if not pts:
            row += f"{'—':>8}"
            continue
        p = pts[-1]
        if summary[bid]["st"] == "ENCOURS" and (d - p[0]).total_seconds() > 3*86400:
            row += f"{'?':>8}"
            continue
        rest = hav(p[1], p[2], *FINISH)
        row += f"{rest:>8.0f}"
    print(row)

print()
print("=== CLASSEMENT DU GROUPE (par temps de course) ===")
finis = [(r["dur"], bid) for bid, r in summary.items() if r["dur"]]
for dur, bid in sorted(finis):
    r = summary[bid]
    print(f"{bid:>3}: {dur:.1f} j (arrivée {r['fin'].strftime('%m/%d %H:%M')})")
print()
print("=== DERNIERS 3 JOURS AVANT ARRIVÉE : VMoy (kn) — finisseurs ===")
for bid in IDS:
    r = summary[bid]
    if r["st"] != "FINI":
        continue
    tr = data[bid]
    last = [p for p in tr if p[0] >= r["fin"] - timedelta(days=3)]
    d = 0.0
    for i in range(1, len(last)):
        dt = (last[i][0]-last[i-1][0]).total_seconds()/3600.0
        if dt > 0:
            dd = hav(last[i-1][1], last[i-1][2], last[i][1], last[i][2])
            if dd/dt < 60:
                d += dd
    print(f"ID {bid:>3}: Vmoy 3 derniers jours {d/72:.2f} kn")
