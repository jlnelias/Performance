# Performance — Route du Rhum 2026

Analyse de performance comparative de la Route du Rhum 2026 à partir des données
de tracking officielles (117 bateaux), avec étude approfondie de la classe
**Ocean Fifty** et analyse polaire du vainqueur de la classe, **Edenred**
(Basile Bourgnon).

Départ : 01/11/2026 12h02 TU (coup de canon commun, Saint-Malo) — arrivée : Pointe-à-Pitre.

## Fichiers

| Script | Rôle |
|---|---|
| `race_analysis.py` | Analyse flotte complète : parsing du tracking, statuts ABD/DSQ, durées, distances, vitesse moyenne/max, best 24 h, classement |
| `group_9_19.py` | Analyse dédiée aux Ocean Fifty (bateaux 9 à 19) |
| `o50_windows.py` | Meilleures moyennes glissantes 1 h / 10 h / 24 h de chaque Ocean Fifty + indice % du potentiel polaire |
| `edenred_polar.py` | Edenred uniquement : % polaire instantané et fenêtres record, calculés depuis le journal d'instruments embarqués (`$TANAV`) et la polaire `Edenred R.csv` |
| `o50_map.py` | Carte ASCII des traces des 10 Ocean Fifty |
| `o50_map_png.py` | Carte PNG statique des traces (nécessite `matplotlib`) |
| `o50_map_gif.py` | **Replay animé horodaté** de la course en GIF, 1 frame / 2 h (nécessite `matplotlib` + `pillow`) |
| `o50_map_html.py` | Génère `carte_ocean_fifty.html` : carte interactive (traces progressives, curseur temporel, lecture/pause, vitesse ×6 à ×240, horodatage TU) |
| `main.py` | Exemple minimal de complétion de chat avec le SDK Mistral (`mistralai` >= 3.x, modèle `mistral-small-latest`) |

### Sorties prêtes à l'emploi

- `rapport_route_du_rhum.pdf` — **rapport complet (7 pages)** : synthèse, méthodologie, classement O50,
  moyennes glissantes, records Edenred, % polaire par allure et par jour, carte
- `rapport_route_du_rhum.html` — même rapport, HTML autonome (images et replay animé intégrés)
- `ocean_fifty_traces.png` — carte statique
- `ocean_fifty_replay.gif` — replay animé horodaté (01/11 12h02 TU → 16/11)
- `carte_ocean_fifty.html` — carte interactive à ouvrir dans un navigateur
  (fond de carte OpenStreetMap chargé en ligne) ; peut être publiée via GitHub Pages
- `gen_rapport.py` — régénère le rapport (HTML + PDF) ; nécessite `reportlab` et `pillow`

## Données à fournir

Les scripts lisent les données dans le répertoire courant :

- `xSFEMXCK-externe.txt` — tracking officiel (format : `rang_snapshot;id;lat;lon;horodatage;cap/vitesse`)
- `Edenred R.csv` — polaire d'Edenred (grille TWA × TWS, vitesses en nœuds)
- `n1hi6LQB-complet.txt` — journal d'instruments embarqués d'Edenred (trames `$TANAV`, 30 s)

## Usage

```bash
python3 race_analysis.py     # flotte complète
python3 group_9_19.py        # Ocean Fifty
python3 o50_windows.py       # moyennes glissantes O50
python3 edenred_polar.py     # % polaire Edenred
python3 o50_map.py           # carte ASCII des traces O50
```

Python 3.12+. Les scripts d'analyse utilisent uniquement la bibliothèque standard ;
les cartes PNG/GIF nécessitent en plus `matplotlib` et `pillow`, le rapport `reportlab` :

```bash
pip install matplotlib pillow
```

`main.py` nécessite le SDK et une clé API :

```bash
pip install mistralai
export MISTRAL_API_KEY="votre-clé"   # générée dans Mistral Studio (https://console.mistral.ai)
python3 main.py
```

## Résultats clés

### Flotte
- 117 bateaux : 83 finis, 14 en course à la clôture, 19 ABD, 1 DSQ.
- Orthodromie Saint-Malo → Pointe-à-Pitre : 3 468 nm.

### Ocean Fifty
- Vainqueur : **Edenred** (Basile Bourgnon), 9 j 17 h 10 min 23 s, 4 244 nm parcourus
  (efficacité de route 1,224), 5ᵉ au scratch derrière 4 Ultim.
- Meilleures moyennes glissantes d'Edenred (journal d'instruments) :
  - **1 h : 29,5 kn** (32,5 nm) le 01/11 16:24→17:30 TU, 116 % de la polaire ;
  - **10 h : 26,6 kn** (272,4 nm) le 01/11 14:24→02/11 00:38 TU, 109 % ;
  - **24 h : 25,0 kn** (606,5 nm) le 01/11 14:27→02/11 14:42 TU, 109 % —
    meilleure performance 24 h de la classe.
- Abandons : Elvest (11/12, Açores), Lazare (11/16) ; Plastic n'a pas pris le départ.

### % polaire Edenred (STW / polaire au (TWA, TWS) rencontré)
- Global : médiane **94,9 %**, moyenne 92,6 % (24 827 échantillons exploitables) ;
  en navigation active uniquement (STW ≥ 8 kn) : médiane 97,7 %.
- Par allure : grand large **104 %** (surf > polaire théorique), largue 91 %,
  travers 82 %, près **79 %**, près serré 86 %.
- Creux 07–08/11 (77–80 %) : passage dépressionnaire, TWS > 30 kn hors domaine polaire.

Le % polaire n'est calculé que pour Edenred : seul ce bateau fournit le vent
réellement rencontré (journal embarqué), condition nécessaire pour que le ratio
ait un sens — les autres bateaux n'étaient pas dans la même zone géographique.
