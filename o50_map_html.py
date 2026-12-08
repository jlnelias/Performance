import json
from collections import defaultdict
from datetime import datetime

BOATS = {
    9: ("Le Rire", "#1f77b4"), 10: ("Edenred", "#d62728"), 11: ("La French Fab", "#2ca02c"),
    12: ("Viabilis", "#ff7f0e"), 13: ("Upwind", "#9467bd"), 14: ("Lazare", "#8c564b"),
    15: ("Plastic", "#e377c2"), 16: ("Sodebo Fifty", "#17becf"), 17: ("Elvest", "#7f7f7f"),
    18: ("Wewise", "#bcbd22"), 19: ("Solidaires en Peloton", "#00b35a"),
}
GUN = datetime(2026, 11, 1, 12, 2, 0)
KEEP = timedelta_min = 20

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
    if t >= GUN:
        tracks[bid].append((t, lat, lon))

data = []
for bid, tr in tracks.items():
    tr.sort()
    kept, last = [], None
    for t, lat, lon in tr:
        if last is None or (t - last).total_seconds() >= KEEP * 60:
            kept.append([round((t - GUN).total_seconds() / 3600, 3), round(lat, 4), round(lon, 4)])
            last = t
    if not kept:
        continue
    name, color = BOATS[bid]
    data.append({"name": name, "color": color, "pts": kept})

html = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>Ocean Fifty — Route du Rhum 2026</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
 body{margin:0;font-family:sans-serif}
 #map{position:absolute;inset:0}
 .panel{position:absolute;top:10px;left:50%;transform:translateX(-50%);z-index:1000;background:#fff;
        padding:10px 14px;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.3);text-align:center;min-width:520px}
 #stamp{font-size:15px;font-weight:bold;margin-bottom:6px}
 #slider{width:100%}
 .btns{margin-top:6px;display:flex;gap:8px;justify-content:center;align-items:center}
 button{padding:3px 14px;cursor:pointer}
 select{padding:2px}
 .legend{position:absolute;bottom:14px;left:10px;z-index:1000;background:#ffffffee;padding:8px 12px;
         border-radius:8px;font-size:12px;line-height:1.5}
 .legend span{display:inline-block;width:22px;height:3px;margin-right:5px;vertical-align:middle}
</style>
</head>
<body>
<div id="map"></div>
<div class="panel">
  <div id="stamp">—</div>
  <input id="slider" type="range" min="0" max="100" value="0" step="0.01">
  <div class="btns">
    <button id="play">▶ Lecture</button>
    <label>Vitesse <select id="speed"><option value="6">×6</option><option value="24" selected>×24</option><option value="72">×72</option><option value="240">×240</option></select></label>
    <label><input type="checkbox" id="trails" checked> Traces complètes</label>
  </div>
</div>
<div class="legend" id="legend"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const GUN = new Date(Date.UTC(2026,10,1,12,2,0));
const boats = __DATA__;
const map = L.map('map').setView([38,-32],4);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© OpenStreetMap'}).addTo(map);
L.marker([48.39,-2.01]).addTo(map).bindTooltip('Saint-Malo (départ 01/11 12h02 TU)');
L.marker([16.1329,-61.3177]).addTo(map).bindTooltip('Pointe-à-Pitre (arrivée)');
const MAXH = Math.max(...boats.map(b=>b.pts[b.pts.length-1][0]));
const lines=[],dots=[],done=[];
for(const b of boats){
  const latlngs=b.pts.map(p=>[p[1],p[2]]);
  lines.push(L.polyline([],{color:b.color,weight:3}).addTo(map));
  done.push(L.polyline(latlngs,{color:b.color,weight:1.5,opacity:.25,dashArray:'2 4'}));
  dots.push(L.circleMarker([b.pts[0][1],b.pts[0][2]],{radius:6,color:b.color,fillColor:b.color,fillOpacity:1}).addTo(map)
    .bindTooltip(b.name,{permanent:false}));
  if(document.getElementById('trails').checked) done[done.length-1].addTo(map);
}
const lg=document.getElementById('legend');
lg.innerHTML='<b>Ocean Fifty</b><br>'+boats.map(b=>`<span style="background:${b.color}"></span>${b.name}`).join('<br>');
const slider=document.getElementById('slider'),stamp=document.getElementById('stamp'),
      playBtn=document.getElementById('play'),speedSel=document.getElementById('speed'),
      trails=document.getElementById('trails');
let playing=false,last=null,h=0;
function fmt(h){
  const d=new Date(GUN.getTime()+h*3600e3);
  return d.getUTCDate()+'/'+(d.getUTCMonth()+1)+'/'+d.getUTCFullYear()+' '+
         String(d.getUTCHours()).padStart(2,'0')+':'+String(d.getUTCMinutes()).padStart(2,'0')+' TU';
}
function interp(pts,t){
  if(t<=pts[0][0])return pts[0].slice(1);
  if(t>=pts[pts.length-1][0])return pts[pts.length-1].slice(1);
  let lo=0,hi=pts.length-1;
  while(hi-lo>1){const m=(lo+hi)>>1; if(pts[m][0]<=t)lo=m; else hi=m;}
  const f=(t-pts[lo][0])/(pts[hi][0]-pts[lo][0]);
  return [pts[lo][1]+f*(pts[hi][1]-pts[lo][1]), pts[lo][2]+f*(pts[hi][2]-pts[lo][2])];
}
function draw(){
  slider.value=100*h/MAXH;
  stamp.textContent=fmt(h);
  boats.forEach((b,i)=>{
    const past=b.pts.filter(p=>p[0]<=h).map(p=>[p[1],p[2]]);
    const cur=interp(b.pts,h);
    lines[i].setLatLngs(past.length?past:[[cur[0],cur[1]]]);
    dots[i].setLatLng(cur);
  });
}
slider.addEventListener('input',()=>{playing=false;playBtn.textContent='▶ Lecture';h=slider.value/100*MAXH;draw();});
trails.addEventListener('change',()=>done.forEach((d,i)=>trails.checked?d.addTo(map):map.removeLayer(d)));
playBtn.addEventListener('click',()=>{playing=!playing;playBtn.textContent=playing?'⏸ Pause':'▶ Lecture';last=performance.now();});
function loop(now){
  if(playing){
    h+= (now-last)/1000*parseFloat(speedSel.value);
    if(h>=MAXH){h=MAXH;playing=false;playBtn.textContent='▶ Lecture';}
    draw();
  }
  last=now;requestAnimationFrame(loop);
}
draw();requestAnimationFrame(loop);
</script>
</body>
</html>
"""
html = html.replace("__DATA__", json.dumps(data, separators=(",", ":")))
open("carte_ocean_fifty.html", "w").write(html)
print("HTML écrit : carte_ocean_fifty.html", len(html), "octets,", len(data), "bateaux")
