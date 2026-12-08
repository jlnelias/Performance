"""Génère le rapport complet Route du Rhum 2026 (HTML autonome + PDF)."""
import base64
import re
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, Image as RLImage, PageBreak)

PNG = "ocean_fifty_traces.png"
GIF = "ocean_fifty_replay.gif"

# ---------------------------------------------------------------- contenus --
S = {}
S["titre"] = "Rapport d'analyse — Route du Rhum 2026"
S["sous"] = "Flotte complète &amp; classe Ocean Fifty · données de tracking officielles, journal d'instruments Edenred, polaire constructeur"

S["synthese"] = [
    "<b>Course :</b> 117 bateaux — 83 finis, 19 abandons, 1 disqualification, 14 en course à la clôture du tracking (23/11 15h00 TU). Départ commun (coup de canon) le <b>01/11/2026 à 12h02 TU</b> au large de Saint-Malo, arrivée à Pointe-à-Pitre, orthodromie 3 468 nm.",
    "<b>Vainqueur Ocean Fifty :</b> <b>Edenred</b> (Basile Bourgnon) — temps officiel <b>9 j 17 h 10 min 23 s</b> (arrivée 11/11 06:12:23 heure française), 4 244 nm parcourus, efficacité de route 1,224, 5<sup>e</sup> au scratch derrière 4 Ultim.",
    "<b>Records Edenred</b> (journal d'instruments embarqués, 30 s) : <b>24 h : 606,5 nm à 25,0 kn</b> (109 % de la polaire) — meilleure performance 24 h de la classe ; 10 h : 272,4 nm à 26,6 kn (109 %) ; 1 h : 29,5 kn (116 %).",
    "<b>Conformité à la polaire :</b> médiane 94,9 % sur toute la course (97,7 % en navigation active). Au-dessus de la polaire au portant (104 % en médiane, surf), en-dessous au près (79 %) et pendant la tempête des 07–08/11 (77–80 %).",
    "<b>Le % polaire n'est calculé que pour Edenred</b> : seul ce bateau fournit le vent réellement rencontré (journal embarqué). Les autres bateaux n'étaient pas dans la même zone géographique — un vent de grille météo horaire fausserait le dénominateur de dizaines de points.",
]

S["sources"] = [
    ("Tracking officiel (xSFEMXCK-externe.txt)", "36 645 lignes, 117 bateaux, 2 472 blocs <code>POSREPORT</code>, du 10/07 au 23/11/2026. Format : <code>rang_snapshot;id;lat;lon;horodatage;cap/vitesse</code>. Distances par haversine (R = 3 440,065 nm), filtre anti-téléportation (segments &gt; 60 kn écartés ; &gt; 40 kn dans les fenêtres glissantes)."),
    ("Cartographie officielle Route du Rhum (Geovoile)", "Classement complet avec temps à la seconde ; paramètres de course (départ <code>Date.UTC(2026,10,1,12,2)</code>, ligne Saint-Malo 48,72°N/1,84°O, arrivée Pointe-à-Pitre 16,225°N/61,53°O) et mapping des 117 bateaux (nom, skipper, classe, couleur). Découpage : 1–8 Ultim, 9–19 Ocean Fifty, 20–41 IMOCA, 42–90 Class40, 91–117 Vintage."),
    ("Polaire Edenred (Edenred R.csv)", "Grille TWA 30–180° × TWS 2–40 kn, vitesses en nœuds. Pic : 29,12 kn à 105°/24 kn. Interpolation bilinéaire TWA × TWS. Zones mortes exclues : ligne 30° nulle, 160–180° nulles, mode survie &gt; 30 kn."),
    ("Journal d'instruments Edenred (n1hi6LQB-complet.txt)", "59 823 trames <code>$TANAV</code> à 30 s (31/10 → 28/11/2026) du bateau virtuel EDENREDV : position, STW, SOG, cap, TWD, AWA, AWS, TWA, TWS. Cohérence vérifiée : TWD = cap + TWA."),
    ("Départ commun — validation", "Coup de canon commun le 01/11/2026 12h02 TU (13h02 heure française). Contrôle données : SOLIDAIRES a manœuvré la veille puis est resté immobile 10 h ; 115 bateaux passent ≥ 3 kn le 01/11 entre 08 h et 13 h TU. Toutes les durées sont recalculées depuis 12h02 TU."),
    ("STW vs SOG", "Le % polaire utilise la STW (vitesse surface, hors courant). Dans le simulateur, STW = SOG (pas de courant modélisé)."),
]

S["flotte"] = [
    "Durée de course (finisseurs) : médiane 16,0 j · p25 11,9 j · p75 17,3 j · min 6,7 j · max 22,2 j.",
    "Distance parcourue : médiane 4 110 nm · max 4 444 nm · ratio distance/orthodromie médian 1,185 (max 1,281).",
    "Vitesse moyenne : médiane 10,64 kn · p90 16,95 kn · max 27,53 kn. Vitesse max flotte : 39,2 kn.",
    "Podium scratch (Ultim) : 6,7 j · 7,2 j · 8,9 j — puis Edenred 5<sup>e</sup> en 9,7 j, meilleur temps des multicoques de 50 pieds et toutes classes confondues hors Ultim.",
]

# O50 : bateau, arrivée TU (tracking), dist nm, Vmoy kn, Vmax kn, efficacité, statut
O50 = [
    ("Edenred", "11/11 05:12 (officiel)", 4244, 18.06, 29.3, 1.224, "Vainqueur"),
    ("Solidaires en Peloton", "11/11 13:55", 4099, 15.89, 28.9, 1.182, "Arrivé"),
    ("Wewise", "11/11 13:55", 4188, 17.24, 29.4, 1.208, "Arrivé"),
    ("Sodebo Fifty", "11/11 13:55", 4162, 17.13, 28.7, 1.200, "Arrivé"),
    ("Upwind", "11/12 04:33", 4110, 15.89, 28.5, 1.185, "Arrivé"),
    ("Viabilis", "11/12 06:00", 4168, 16.03, 28.7, 1.202, "Arrivé"),
    ("Le Rire", "11/12 07:00", 4210, 16.19, 27.6, 1.214, "Arrivé"),
    ("La French Fab", "11/12 13:00", 4239, 15.88, 25.5, 1.222, "Arrivé"),
    ("Elvest", "11/12 10:46 — 38,32N/28,37W", 1805, 17.9, 30.2, "—", "Abandon"),
    ("Lazare", "11/16 09:30 — 47,44N/3,21W", 3277, 27.0, 27.0, "—", "Abandon"),
    ("Plastic", "—", 0, "—", "—", "—", "Non partant"),
]
S["o50_note"] = "Heures de passage issues du tracking (granularité 10–30 min) ; pour Edenred, le classement officiel fait foi : 05:12:23 TU."

# Bateau, 1h kn, 10h nm, 10h kn, 24h nm, 24h kn, Vmax kn
WIN = [
    ("Edenred", 35.2, 273.1, 27.3, 610.5, 25.70, 29.3),
    ("Wewise", 32.1, 269.2, 26.9, 599.9, 25.26, 29.4),
    ("La French Fab", 32.3, 235.7, 23.6, 522.8, 21.78, 25.5),
    ("Viabilis", 32.2, 262.4, 26.2, 573.9, 24.17, 28.7),
    ("Upwind", 32.4, 259.2, 25.9, 565.4, 23.81, 28.5),
    ("Le Rire", 29.7, 265.4, 26.5, 569.0, 23.71, 27.6),
    ("Lazare", 31.3, 248.5, 24.9, 563.9, 23.50, 27.0),
    ("Sodebo Fifty", 26.6, 246.7, 24.7, 560.0, 23.34, 28.7),
    ("Elvest", 35.8, 266.9, 26.7, 549.0, 22.87, 30.2),
    ("Solidaires en Peloton", 29.8, 249.5, 25.0, 539.7, 22.49, 28.9),
]

REC = [
    ("1 h", "29,5 kn", "32,5 nm", "01/11 16:24 → 17:30 TU", "116 %", "TWA ~120–130°, TWS 18–22 kn, polaire ~25,5 kn"),
    ("10 h", "26,6 kn", "272,4 nm", "01/11 14:24 → 02/11 00:38 TU", "109 %", "grand large portant, TWS 18–24 kn"),
    ("24 h", "25,0 kn", "606,5 nm", "01/11 14:27 → 02/11 14:42 TU", "109 %", "transfert alizé, TWS 16–24 kn"),
]

ALLURE = [
    ("Grand large 120–150°", "11 844", "104 %", "19,6 kn", "surf sur les creux, > polaire théorique"),
    ("Largue 90–120°", "5 259", "91 %", "15,7 kn", "allure de transition du transfer d'alizé"),
    ("Travers 70–90°", "2 097", "82 %", "11,1 kn", "zones de vent faible / mer formée"),
    ("Près 50–70°", "4 390", "79 %", "17,3 kn", "houle contraire, manœuvres, empannages"),
    ("Près serré 40–50°", "1 237", "86 %", "24,6 kn", "bon rendement dans le vent établi"),
]

JOURS = [
    ("01/11", "109 %", "départ, alizé de naissance de dépression — records"),
    ("02/11", "107 %", "portant établi"),
    ("03/11", "105 %", "portant établi"),
    ("04/11", "102 %", "portant établi"),
    ("05/11", "89 %", "transition, vent plus faible"),
    ("06/11", "100 %", "reconnexion au flux"),
    ("07/11", "80 %", "tempête — TWS > 30 kn hors domaine polaire"),
    ("08/11", "77 %", "tempête / mode survie"),
    ("09/11", "83 %", "mer résiduelle, reprise progressive"),
    ("10/11", "87 %", "alizé de retour"),
    ("11/11", "67 %", "approche et arrivée (manœuvres)"),
]

S["polaire_note"] = [
    "27 003 trames en course (01/11 12h02 TU → arrivée), 24 827 exploitables dans le domaine polaire (TWA 40–150°, TWS ≤ 30 kn), 1 809 écartées.",
    "<b>Global (STW / polaire au (TWA, TWS) rencontré) :</b> médiane 94,9 % · moyenne 92,6 % · p10–p90 : 63,6–117,0 %. En navigation active uniquement (STW ≥ 8 kn et polaire ≥ 8 kn, 21 197 échantillons) : médiane 97,7 %, moyenne 95,3 %.",
    "Lecture : le bateau virtuel est paramétré à un <b>coefficient 105 %</b> de la polaire (100 % pour Wewise). La médiane 94,9 % = 105 % moins les pertes opérationnelles (manœuvres, près, transitions). Au grand large, le surf fait dépasser le potentiel théorique (104 % en médiane, 116 % sur le record 1 h).",
    "Les pics instantanés &gt; 150 % sont des artefacts transitoires (gustes, changement de cap pendant que la polaire de référence est en retard) — la statistique robuste est la médiane.",
]

S["tactique"] = [
    "<b>Sortie de Manche :</b> dispersion immédiate — Edenred et Le Rire ressortent au nord, Upwind et Solidaires filent directement à l'ouest.",
    "<b>Patte ouest de Solidaires en Peloton :</b> la trace la plus décalée de la flotte (45–40°N / 50–45°W) ; le choix a payé : 2<sup>e</sup> O50 à l'arrivée.",
    "<b>Près d'anticyclone (25–30°N) :</b> zone d'étalement maximale — Le Rire au nord, Wewise et Viabilis au sud, Sodebo isolé à l'est.",
    "<b>Alizés (20–15°N) :</b> re-convergence générale puis descente directe sur Pointe-à-Pitre.",
    "<b>Abandons :</b> Elvest aux abords des Açores (38,32N/28,37W, 11/12) ; Lazare après un ballet d'attente autour de la Bretagne (11/16) ; Plastic n'a jamais quitté Saint-Malo.",
]

S["limites"] = [
    "Granularité du tracking officiel (10–30 min) : heures d'arrivée des bateaux arrondies ; les records 1 h/10 h/24 h de la comparaison de flotte sont des minores possibles. Le journal 30 s d'Edenred lève cette limite pour le vainqueur.",
    "Le % polaire n'a été calculé que pour Edenred (vent embarqué requis) ; pour les autres O50, seul un « TWS équivalent » est proposé (18 kn pour 7 bateaux, 20 kn pour Le Rire et Wewise, 14–16 kn pour les plus lents).",
    "Domaine polaire borné (TWA 40–150°, TWS ≤ 30 kn) : les heures de tempête sont exclues du calcul, d'où les médianes journalières moins pénalisées que la réalité ressentie.",
    "Statuts ABD/détection d'arrivée déduits du tracking (dernier point, proximité de l'arrivée) ; le classement officiel fait foi en cas d'écart.",
]

S["annexe"] = [
    ("Scripts d'analyse", "<code>race_analysis.py</code> (flotte), <code>group_9_19.py</code> + <code>o50_windows.py</code> (Ocean Fifty, moyennes glissantes), <code>edenred_polar.py</code> (% polaire), <code>o50_map*.py</code> (cartes ASCII / PNG / GIF / HTML). Python 3.12+, bibliothèque standard."),
    ("Exemple SDK Mistral (main.py)", "Complétion de chat minimale : <code>pip install mistralai</code>, <code>from mistralai.client import Mistral</code> (SDK 3.x), modèle <code>mistral-small-latest</code>, clé lue dans <code>MISTRAL_API_KEY</code> (générée dans Mistral Studio, console.mistral.ai). Exécution : <code>python3 main.py</code>."),
    ("Données à placer dans le dossier", "<code>xSFEMXCK-externe.txt</code> (tracking), <code>Edenred R.csv</code> (polaire), <code>n1hi6LQB-complet.txt</code> (journal embarqué)."),
    ("Cartes", "<code>ocean_fifty_traces.png</code> (statique), <code>ocean_fifty_replay.gif</code> (replay horodaté, 189 frames de 2 h), <code>carte_ocean_fifty.html</code> (interactive : curseur temporel, lecture/pause, vitesse ×6 à ×240, fond OpenStreetMap)."),
]

# ------------------------------------------------------------------- HTML --
def html_table(headers, rows, cls=""):
    h = "".join(f"<th>{x}</th>" for x in headers)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'

png_b64 = base64.b64encode(open(PNG, "rb").read()).decode()
gif_b64 = base64.b64encode(open(GIF, "rb").read()).decode()

css = """
body{font-family:'Segoe UI',system-ui,sans-serif;max-width:960px;margin:0 auto;padding:24px;color:#1a2433;line-height:1.55}
h1{font-size:26px;margin-bottom:2px} h2{font-size:20px;border-bottom:2px solid #0a5;border-bottom-color:#1a6fb5;padding-bottom:4px;margin-top:36px}
.sub{color:#5a6b80;margin-top:0}
table{border-collapse:collapse;width:100%;margin:14px 0;font-size:13.5px}
th{background:#1a6fb5;color:#fff;text-align:left;padding:7px 9px} td{padding:6px 9px;border-bottom:1px solid #dfe6ee}
tr:nth-child(even) td{background:#f4f7fb}
.kpi{display:flex;flex-wrap:wrap;gap:12px;margin:18px 0}
.kpi div{flex:1;min-width:180px;background:#f0f6fc;border-left:4px solid #1a6fb5;padding:10px 14px;border-radius:0 6px 6px 0}
.kpi b{display:block;font-size:20px;color:#123c5f}
ul li{margin:7px 0} code{background:#eef2f7;padding:1px 5px;border-radius:4px;font-size:12.5px}
.note{background:#fff8e6;border-left:4px solid #e2a400;padding:10px 14px;border-radius:0 6px 6px 0;font-size:14px}
img.full{width:100%;border:1px solid #dfe6ee;border-radius:6px;margin:10px 0}
.badge{display:inline-block;padding:1px 8px;border-radius:10px;font-size:11.5px;font-weight:600;background:#e2f2e5;color:#1d6b2e}
.badge.abd{background:#fbe4e4;color:#9b2222}
@media print{body{max-width:none}.pagebreak{page-break-before:always}}
"""

rows_o50 = []
for n, arr, d, vm, vx, eff, st in O50:
    badge = f'<span class="badge{" abd" if st in ("Abandon", "Non partant") else ""}">{st}</span>'
    rows_o50.append((n, arr, f"{d:,}".replace(",", " ") if d else "—", vm, vx, eff, badge))

rows_win = [(n, f"{a:.1f}", f"{b:.1f}", f"{c:.1f}", f"{d:.1f}", f"{e:.2f}", f"{f:.1f}") for n, a, b, c, d, e, f in WIN]
rows_rec = [(a, b, c, d, e, f) for a, b, c, d, e, f in REC]
rows_al = [(a, b, c, d, e) for a, b, c, d, e in ALLURE]
rows_j = [(a, b, c) for a, b, c in JOURS]

sections = f"""
<h1>{S['titre']}</h1>
<p class="sub">{S['sous']}</p>

<h2>1. Synthèse</h2>
<ul>{''.join(f'<li>{x}</li>' for x in S['synthese'])}</ul>
<div class="kpi">
<div><b>9 j 17 h 10 min 23 s</b>Temps officiel Edenred (vainqueur O50)</div>
<div><b>606,5 nm / 24 h</b>Record Edenred à 25,0 kn (109 % polaire)</div>
<div><b>94,9 %</b>Conformité polaire médiane (course complète)</div>
<div><b>4 244 nm</b>Distance parcourue — efficacité 1,224</div>
</div>

<h2>2. Sources et méthodologie</h2>
<ul>{''.join(f'<li><b>{t}</b> — {d}</li>' for t, d in S['sources'])}</ul>

<h2>3. La course en chiffres (117 bateaux)</h2>
<ul>{''.join(f'<li>{x}</li>' for x in S['flotte'])}</ul>

<h2>4. Classe Ocean Fifty — classement et lecture tactique</h2>
{html_table(["Bateau", "Arrivée (TU)", "Dist. (nm)", "Vmoy (kn)", "Vmax (kn)", "Efficacité", "Statut"], rows_o50)}
<p class="note">{S['o50_note']}</p>
<ul>{''.join(f'<li>{x}</li>' for x in S['tactique'])}</ul>

<h2>5. Meilleures vitesses moyennes glissantes (Ocean Fifty)</h2>
{html_table(["Bateau", "1 h (kn)", "10 h (nm)", "10 h (kn)", "24 h (nm)", "24 h (kn)", "Vmax (kn)"], rows_win)}
<p>Source : trace officielle (points 10–30 min), fenêtres glissantes avec filtre anti-téléportation (segments &gt; 40 kn écartés). Edenred domine en 10 h et 24 h ; Elvest détient la pointe 1 h (35,8 kn) avant son abandon.</p>

<h2>6. Edenred — fenêtres record (journal d'instruments, 30 s)</h2>
{html_table(["Fenêtre", "Vitesse", "Distance", "Période (TU)", "% polaire", "Conditions"], rows_rec)}
<p>Le journal 30 s affine la trace officielle : les valeurs 10 h/24 h concordent à ~1 % ; la fenêtre 1 h de la trace (35,2 kn) est surestimée par la granularité des points.</p>
<div class="pagebreak"></div>
<h2>7. Edenred face à sa polaire (Edenred R.csv)</h2>
<ul>{''.join(f'<li>{x}</li>' for x in S['polaire_note'])}</ul>
{html_table(["Allure", "Échantillons", "% polaire (méd.)", "TWS médian", "Lecture"], rows_al)}
{html_table(["Jour", "% polaire (méd.)", "Contexte"], rows_j)}
<img class="full" src="data:image/png;base64,{png_b64}" alt="Traces Ocean Fifty">
<h2>8. Replay et carte interactive</h2>
<p>Replay animé horodaté (1 frame = 2 h, du 01/11 12h02 TU au 16/11) :</p>
<img class="full" src="data:image/gif;base64,{gif_b64}" alt="Replay animé Ocean Fifty">
<p>Carte interactive (curseur temporel, lecture/pause, vitesse ×6 à ×240) : <a href="carte_ocean_fifty.html">carte_ocean_fifty.html</a> — à ouvrir dans un navigateur, ou publiée via GitHub Pages.</p>

<h2>9. Limites et précautions de lecture</h2>
<ul>{''.join(f'<li>{x}</li>' for x in S['limites'])}</ul>

<h2>10. Annexe technique</h2>
<ul>{''.join(f'<li><b>{t}</b> — {d}</li>' for t, d in S['annexe'])}</ul>
"""
html = f"<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'><title>{S['titre']}</title><style>{css}</style></head><body>{sections}</body></html>"
open("rapport_route_du_rhum.html", "w").write(html)
print("HTML écrit :", len(html), "octets")

# -------------------------------------------------------------------- PDF --
styles = {
    "h1": ParagraphStyle("h1", fontSize=19, spaceAfter=2, leading=23),
    "sub": ParagraphStyle("sub", fontSize=9.5, textColor=colors.HexColor("#5a6b80"), spaceAfter=14),
    "h2": ParagraphStyle("h2", fontSize=13.5, spaceBefore=14, spaceAfter=6, leading=17,
                         textColor=colors.HexColor("#123c5f")),
    "p": ParagraphStyle("p", fontSize=9.5, leading=13.5, spaceAfter=5),
    "li": ParagraphStyle("li", fontSize=9.5, leading=13.5, leftIndent=12, spaceAfter=3, bulletIndent=2),
    "cell": ParagraphStyle("cell", fontSize=8, leading=10.5),
    "cellh": ParagraphStyle("cellh", fontSize=8, leading=10.5, textColor=colors.white),
    "note": ParagraphStyle("note", fontSize=8.5, leading=11.5, textColor=colors.HexColor("#6b5410"),
                           backColor=colors.HexColor("#fff8e6"), borderPadding=5, spaceAfter=6),
}

def P(t, s="p"):
    return Paragraph(t, styles[s])

doc = SimpleDocTemplate("rapport_route_du_rhum.pdf", pagesize=A4,
                        leftMargin=1.6*cm, rightMargin=1.6*cm, topMargin=1.6*cm, bottomMargin=1.6*cm)
E = [P(S["titre"], "h1"), P(S["sous"].replace("&amp;", "&"), "sub")]

E.append(P("1. Synthèse", "h2"))
for x in S["synthese"]:
    E.append(P("• " + x, "li"))
E.append(P("2. Sources et méthodologie", "h2"))
for t, d in S["sources"]:
    E.append(P(f"• <b>{t}</b> — {d}", "li"))
E.append(P("3. La course en chiffres (117 bateaux)", "h2"))
for x in S["flotte"]:
    E.append(P("• " + x, "li"))

def pdf_table(headers, rows, widths):
    data = [[P(f"<b>{h}</b>", "cellh") for h in headers]]
    for r in rows:
        data.append([P(re.sub(r"<[^>]+>", "", str(c)), "cell") for c in r])
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a6fb5")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f7fb")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d4e0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t

E.append(PageBreak())
E.append(P("4. Classe Ocean Fifty — classement", "h2"))
E.append(pdf_table(["Bateau", "Arrivée (TU)", "Dist. (nm)", "Vmoy", "Vmax", "Effic.", "Statut"],
                   rows_o50, [3.4*cm, 4.6*cm, 1.9*cm, 1.5*cm, 1.5*cm, 1.4*cm, 2.6*cm]))
E.append(P(S["o50_note"], "note"))
E.append(P("Lecture tactique", "h2"))
for x in S["tactique"]:
    E.append(P("• " + x, "li"))
E.append(P("5. Meilleures vitesses moyennes glissantes (Ocean Fifty)", "h2"))
E.append(pdf_table(["Bateau", "1 h (kn)", "10 h (nm)", "10 h (kn)", "24 h (nm)", "24 h (kn)", "Vmax"],
                   rows_win, [4.2*cm, 1.8*cm, 2.1*cm, 2.1*cm, 2.1*cm, 2.1*cm, 1.5*cm]))
E.append(P("Trace officielle (points 10–30 min), fenêtres glissantes, segments > 40 kn écartés. Edenred domine en 10 h et 24 h.", "note"))
E.append(P("6. Edenred — fenêtres record (journal d'instruments, 30 s)", "h2"))
E.append(pdf_table(["Fenêtre", "Vitesse", "Distance", "Période (TU)", "% polaire", "Conditions"],
                   rows_rec, [1.5*cm, 1.6*cm, 1.9*cm, 5.3*cm, 1.7*cm, 4.9*cm]))
E.append(PageBreak())
E.append(P("7. Edenred face à sa polaire", "h2"))
for x in S["polaire_note"]:
    E.append(P("• " + x, "li"))
E.append(pdf_table(["Allure", "Éch.", "% méd.", "TWS méd.", "Lecture"],
                   rows_al, [3.6*cm, 1.3*cm, 1.5*cm, 1.6*cm, 8.9*cm]))
E.append(Spacer(1, 6))
E.append(pdf_table(["Jour", "% méd.", "Contexte"], rows_j, [1.6*cm, 1.8*cm, 13.5*cm]))
E.append(Spacer(1, 8))
im = RLImage(PNG, width=16.6*cm, height=16.6*cm*Image.open(PNG).height/Image.open(PNG).width)
E.append(im)
E.append(PageBreak())
E.append(P("8. Cartes dynamiques", "h2"))
g0 = Image.open(GIF); g0.seek(0); g0.convert("RGB").save("/tmp/gif_first_frame.png")
E.append(RLImage("/tmp/gif_first_frame.png", width=15*cm, height=15*cm*Image.open('/tmp/gif_first_frame.png').height/Image.open('/tmp/gif_first_frame.png').width))
E.append(P("Replay animé : <b>ocean_fifty_replay.gif</b> (189 frames de 2 h, horodatage affiché). "
           "Carte interactive : <b>carte_ocean_fifty.html</b> (curseur temporel, lecture/pause, vitesse ×6 à ×240, fond OpenStreetMap).", "p"))
E.append(P("9. Limites et précautions de lecture", "h2"))
for x in S["limites"]:
    E.append(P("• " + x, "li"))
E.append(P("10. Annexe technique", "h2"))
for t, d in S["annexe"]:
    E.append(P(f"• <b>{t}</b> — {d}", "li"))

doc.build(E)
print("PDF écrit : rapport_route_du_rhum.pdf")
