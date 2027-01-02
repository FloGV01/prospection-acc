# Une batterie commune. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** montrer, pour une centrale et ses voisins, où poser des batteries, ce que gagne l'investisseur, ce que touchent les hôtes, et quel prix demander.

**Architecture:** les règles et l'argent dans `app/batterie.js`, sans écran ; l'énergie dans `app/moteur.js` (`talon`, `stocker`) ; les textes dans `app/batterie-vue.js` ; `app/fiche.js` ne fait que brancher. Les réglages viennent de `[batterie]` dans `config.toml`, les saisies des lignes `b_…_bat_…` et `h_…`.

**Tech Stack:** Python 3.12, `uv run pytest` ; JavaScript sans dépendance, testé par `node -e`.

**Spec:** `docs/specs/2027-01-01-batteries.md`. Sources : `docs/recherches/2027-01-01-batteries.md`.

**Statut :** validé par Florent, 01/01/2027. Complété le 02/01/2027 par deux lots demandés ensuite : sept marchés, réseau, inflation et impôt, puis raccordement et ligne partagée. Leurs chiffres et leurs règles sont dans la conception, qui fait foi.

## Pour Florent : ce que tu auras

1. **Analyse** : l'investisseur gagne-t-il assez, et qu'est-ce qui le ferait entrer.
2. **Prospect** : quels voisins sont assez gros, et quoi leur demander.
3. **BP** : gains de chacun, prix garanti et prix d'achat à demander, effet sur la boucle.
4. **Paramètres** : curseurs pour les tailles, le partage, le marché et une offre d'agrégateur.

À faire chez toi, à la fin : refaire les données des deux zones, sans nouveau téléchargement prévu. Sans cela, l'app marche comme avant et la batterie ne s'affiche pas. La mise en ligne n'est pas dans ce plan : elle attend ta demande.

## Global Constraints

- Français, sans tiret long. Une valeur estimée porte toujours son origine. Seuils et règles dans `config.toml`, avec source et date.
- Aucun calcul dans `fiche.js` ni `batterie-vue.js`. `app/bp.js`, `app/finance.js` et `app/decision.js` ne changent pas.
- Unités : kW, kWh, k€ par MW et par an pour le marché, €/kWh pour l'achat. Batteries de 2 h, 100 à 1 000 kW, étude de 15 ans.
- Réserve et solaire partagé jamais additionnés. Un investisseur qui perd se voit toujours.
- Ne jamais enlever ni réécrire une ligne enregistrée par Florent. Aucune offre d'agrégateur ni nom d'entreprise dans git.
- Écran : tout graphique par `Schemas.mesures`, lire dans BP, écrire dans Paramètres, contrôle à 1280 et 375 px, clair et sombre.
- Commits locaux en français. Aucun `git push`, aucune mise en ligne.

## Review Focus

1. Un voisin à 99,96 kW : l'écran dit 99 kW et « trop petit », jamais « 100 kW, trop petit » (tâche 4).
2. Florent retire un hôte : aucun autre n'entre à sa place, et tout retirer ne donne ni zéro trompeur ni erreur (tâches 4 et 6).
3. Données pas encore refaites, sans `batterie` ni `compteurs`, ou `compteurs` à `null` : l'app s'ouvre comme avant, sans erreur (tâches 4 et 7).
4. Une taille écrite, puis une consommation corrigée à la baisse : la taille est ramenée à la dizaine sous la limite, ou l'hôte sort s'il passe sous 100 kW ; l'écran le dit dans les deux cas (tâches 4 et 6).
5. Un investisseur remboursé grâce à une offre, puis qui reperd à la fin : « jamais remboursée », pas l'année du premier passage au-dessus de zéro (tâche 5).
6. Aucun voisin gardé dans la boucle, le cas de 52 groupes sur 57 : le bloc « Effet sur la boucle » dit quand même quelque chose d'utile (tâches 5 et 6).

---

### Task 1: les réglages et le nombre de compteurs

**Files:** Modify `config.toml` (après `[bp]`, avant `[finance]`), `src/prospection/consommateurs.py`, `src/prospection/app.py`. Test `tests/test_consommateurs.py`, `tests/test_app.py`.

**Interfaces:**
- Produces: `reglages.json` contient `"batterie": cfg["batterie"]` ; `voisins.json` contient `compteurs`, `null` quand Enedis ne le donne pas (`Consommateur.compteurs: int | None = None`, ajouté à `VOISIN`).

- [x] **Step 1: tests qui échouent**

```python
def test_le_nombre_de_compteurs_sort():            # test_consommateurs.py, avec l'aide « ligne » du fichier
    # une ligne avec nombre_de_sites 4 -> compteurs == 4 ; sans ce champ -> None ; un consommateur estimé -> None

def test_les_reglages_de_la_batterie():            # test_app.py
    b = CFG["batterie"]; r = {x["cle"]: x for x in b["reglages"]}
    assert [r["bat_baisse"][k] for k in ("prudent", "normal", "optimiste")] == [65, 28, 15]
    assert [r["bat_plancher"][k] for k in ("prudent", "normal", "optimiste")] == [56, 72, 95]
    assert all(re.search(r"20\d\d|datée", x["source"]) for x in r.values())      # une source porte sa date
    assert all(x["preuve"] in ("texte", "vendeur", "supposé", "toi") for x in r.values())
    assert all(x["min"] <= x[k] <= x["max"] for x in r.values() for k in ("prudent", "normal", "optimiste"))
```

Et dans le test qui lit déjà `reglages.json` : `reglages["batterie"] == CFG["batterie"]`.

- [x] **Step 2: les voir échouer** : `uv run pytest tests/test_consommateurs.py tests/test_app.py -q`.
- [x] **Step 3: écrire.** `[batterie]`, valeurs exactes :

```toml
[batterie]
# Une batterie commune, payée par un tiers investisseur. Conception : docs/specs/2027-01-01-batteries.md. Sources : docs/recherches/2027-01-01-batteries.md, 01/01/2027.
kw_min = 100
kw_max = 1000
pas_kw = 10
tailles = [100, 150, 250, 500, 750, 1000]
heures = 2
rendement = 85                    # aller et retour, %
talon = 10                        # centile : puissance consommée 90 % du temps
voisins_max = 3                   # au départ seulement. Choix de Claude
groupe_min_kw = 250               # RTE, règles chap. 4, 4.S.4 : pas seulement des sites plus petits
certificats_fin = "2027-10-01"    # RTE, règles chap. 4, 4.S.1 et 4.S.2
annee_prix = 2026                 # année du prix de départ
duree = 15                        # Florent, 01/01/2027
cout = [[100, 450], [250, 380], [1000, 300]]      # €/kWh, en ligne droite entre ces points
repere = { garanti = 126, ans = 7, source = "contrat de 7 ans en Allemagne selon Aurora, 10/2025, lu en extrait" }
marche = [["Janvier à mars", 177], ["Avril à septembre", 381], ["Octobre", 207], ["Novembre et décembre", 138]]      # calculé, du 01/01 au 11/12/2026
```

`reglages` : une ligne par réglage, avec `cle, nom, unite, prudent, normal, optimiste, min, max, pas, preuve, source`, et `entier`, `choix`, `normal_seul` s'il y a lieu. `source` est la phrase affichée sous le curseur, mot pour mot, second tableau.

| cle | nom | unite | prudent, normal, optimiste | min, max, pas | preuve |
|---|---|---|---|---|---|
| `bat_hotes` | Part laissée aux hôtes | % des recettes | 10, 10, 10 | 0, 40, 1 | supposé |
| `bat_rendement` | Rendement visé par l'investisseur | % par an | 8, 8, 8 | 4, 15, 0.5 | supposé |
| `bat_groupe` | Achetées ensemble | | 0, 0, 0 | 0, 1, 1, `choix = [0, 1]` | toi |
| `bat_prix` | Prix du devis | €/kWh | 0, 0, 0 (0 : barème) | 0, 2000, 1 | toi |
| `bat_annee` | Mise en service | | 2028 partout | 2027, 2029, 1, `choix = [2027, 2028, 2029]` | supposé |
| `bat_baisse` | Baisse de la réserve, par an | % | 65, 28, 15, `normal_seul = 1` | 0, 65, 1 | supposé |
| `bat_plancher` | Plancher | k€ par MW | 56, 72, 95, `normal_seul = 1` | 40, 120, 1 | supposé |
| `bat_agregateur` | Part de l'agrégateur | % | 20, 20, 20 | 10, 40, 1 | vendeur |
| `bat_garanti` | Revenu garanti, part déduite | k€ par MW et par an | 0, 0, 0 (0 : aucune offre) | 0, 250, 1 | toi |
| `bat_garanti_duree` | Pendant | ans | 7, 7, 7, `entier = 1` | 1, 15, 1 | toi |
| `bat_depart` | Marché au départ, 2026 | k€ par MW | 283, 283, 283 | 0, 600, 1 | supposé |
| `bat_entretien` | Entretien et assurance | % de l'achat par an | 2.2, 2.2, 2.2 | 0, 10, 0.1 | supposé |
| `bat_usure` | Usure | points par an | 2.2, 2.2, 2.2 | 0, 5, 0.1 | texte |
| `bat_fixe` | Retrait à prix fixe | k€ par MW | 7, 7, 7 | 0, 50, 1 | supposé |

| cle | source |
|---|---|
| `bat_hotes` | Sur les recettes, part de l'agrégateur déduite, puis divisée selon les kWh installés. Aucun taux français publié trouvé au 01/01/2027 : 10 % est notre choix. |
| `bat_rendement` | 8 % : coût de l'argent cité par Capstone pour la France, données 2025, lu en extrait. À remplacer par le vrai chiffre de l'investisseur. |
| `bat_groupe` | Achetées ensemble : chaque batterie paie le prix au kWh du groupe entier. À obtenir par devis. Choix de calcul, 01/01/2027. |
| `bat_prix` | Il remplace le barème pour tout le groupe. Barème estimé sur des prix de vendeurs et des offres allemandes, 04 à 05/2026 : 450 €/kWh à 100 kW, 380 à 250, 300 à partir de 1 000. |
| `bat_annee` | Supposé, 01/01/2027. |
| `bat_baisse` | Mesuré de 2025 à 2026 : 28 %. La Grande-Bretagne a perdu environ 65 % de 2022 à 2023, selon Modo. |
| `bat_plancher` | Ce qui reste quand la réserve ne paie plus. Calculé sur les prix de 2024 à 2026 : de 56 à 95. |
| `bat_agregateur` | De 15 à 35 % selon des vendeurs, lus le 01/01/2027. À remplacer par une vraie offre. |
| `bat_garanti` | k€ par MW et par an, pour tout le groupe, d'après une offre écrite et datée. |
| `bat_garanti_duree` | 7 ans : durée du contrat allemand cité par Aurora, 10/2025. Ensuite, l'estimation reprend. |
| `bat_depart` | Calculé sur les enchères de RTE et les prix de gros de 2026, à 90 % du meilleur score possible : notre choix. |
| `bat_entretien` | Supposé, 01/01/2027. Aucune source publiée trouvée. |
| `bat_usure` | Mesuré sur des batteries de maison. Nature Energy, 2024. |
| `bat_fixe` | Calculé sur les prix de 2024 à 2026 : ce que perd un site à prix fixe, même avec un opérateur. |

- [x] **Step 4: les voir passer**, puis commit « Batteries : réglages sourcés et nombre de compteurs ».

### Task 2: l'énergie, dans le moteur

**Files:** Modify `app/moteur.js`. Create `tests/test_batterie.py`.

**Interfaces:**
- Produces: `M.talon(v, centile = 10) -> kW` : valeur de rang ⌊n × centile / 100⌋ de la courbe triée, × 4 × `v.kwh_an`. Mémorisée par forme et par centile.
- Produces: `M.stocker(centrale, voisins, batteries, rendement = 85) -> { surplus_kwh, charge: [kWh], rendu: [kWh] }`. `batteries` : `[{ kw, kwh, voisin? }]`, `voisin` absent à la centrale. Les deux listes suivent l'ordre reçu.

- [x] **Step 1: tests qui échouent.** Moteur de test : formes `PLAT` (tout à 1) et `NUIT` (0,2 sur les 12 premiers quarts d'heure, 1 ensuite), soleil `MIDI` égal à 1 de 12 h à 13 h. Voisin `PLAT` de 350 400 kWh, soit 10 kWh par quart d'heure.

```python
def test_le_talon(brut):
    assert js("return [M.talon({ forme: 'PLAT', kwh_an: 350400 }), M.talon({ forme: 'NUIT', kwh_an: 350400 })];", brut) == approx([40, 8.8889], rel=1e-4)

@pytest.mark.parametrize("chez_voisin", [False, True])
def test_stocker_a_la_main(brut, chez_voisin):      # production 146 000 kWh, batterie 100 kW et 200 kWh
    # surplus_kwh 131 400, charge [36 500], rendu [31 025]

def test_deux_batteries_chargent_au_prorata(brut):  # production 43 800, 100 kW à la centrale et 50 kW chez le voisin
    # surplus_kwh 29 200, charge [19 466.67, 9 733.33], rendu [16 546.67, 8 273.33]

def test_chez_un_voisin_elle_ne_rend_pas_plus_que_sa_consommation(brut):
    # voisin a : 8 760 kWh (0,25 kWh par quart), voisin b : 341 640. Batterie de 100 kW chez a, production 146 000.
    # surplus_kwh 131 400, charge [10 066.34], rendu [8 383] ; la même batterie à la centrale : charge [36 500], rendu [31 025]
```

- [x] **Step 2: les voir échouer** : `uv run pytest tests/test_batterie.py -q`.
- [x] **Step 3: écrire.** L'algorithme, qui n'est pas déterminé par les tests :

```
E = √(rendement / 100) ; pour chaque batterie q = kw / 4, réserve s = 0 ; Q = Σ q
pour chacun des 35 040 quarts d'heure, nuit comprise : d = production − Σ consommations
  d > 0 : surplus += d ; part = min(1, d / Q) ; x = min(q × part, (kwh − s) / E) ; s += x × E ; charge += x
  sinon : manque = −d ; dans l'ordre, x = min(q, s × E, manque, et chez un voisin sa consommation) ; s −= x / E ; rendu += x ; manque −= x
```

La production passe par `soleil(lieu(centrale)).p` et `du(centrale)`, comme dans `partage`.

- [x] **Step 4: les voir passer**, puis commit « Batteries : puissance toujours consommée et simulation au quart d'heure ».

### Task 3: enregistrer les tailles

**Files:** Modify `app/affinage.js`, `app/projets.js`, `app/app.js`, `app/fiche.js` (`revenir` et création d'un projet), `app/carte-france.js` (création d'un projet). Test `tests/test_projets.py`, `tests/test_affinage.py`, `tests/test_depot.py`, `tests/test_onglets.py`.

**Interfaces:**
- Produces: `Affinage.ligne.taille(portee, hote) -> "h_<portee>_<hote>"` ; `Affinage.depuisLignes(…).tailles : { portee: { hote: kW } }` hors projet ; `projet.tailles : { hote: kW }`.
- Produces: `Projets.creer(id, infos, affinage, bp, repere, tailles = {})`.
- Produces: `app.tailles` (`{}` au départ), `app.taillesDe(c) -> { hote: kW }` : celles du projet ouvert, sinon de la centrale.

- [x] **Step 1: tests qui échouent**

```python
LIGNES = TRAVAIL | {"h_c1_a": {"valeur": 250}, "h_c1_c1": {"valeur": 0}, "b_c1_bat_hotes": {"valeur": 12}}

def test_une_taille_hors_projet():      # tailles == {"c1": {"a": 250, "c1": 0}} ; affinages n'a pas de nouvelle centrale si elle seule est écrite
def test_un_projet_copie_les_tailles_puis_garde_les_siennes():      # creer avec les tailles de c1, puis h_c1_a = 100 : le projet garde 250
def test_dupliquer_et_supprimer_un_projet_emportent_ses_tailles():      # h_P…_a copié, puis mis à null ; h_c1_a intact
def test_supprimer_une_centrale_ajoutee_emporte_ses_tailles():
@pytest.mark.parametrize("valeur", ["250", -10, None, 1e9, float("nan")])      # écrit null en json pour nan
def test_une_taille_abimee_est_ignoree(valeur):
```

Dans `tests/test_depot.py`, trois tests comparent l'objet entier de `depuisLignes` : y ajouter `"tailles": {}`. Dans `tests/test_onglets.py` : les deux appels à `Projets.creer`, dans `fiche.js` et `carte-france.js`, passent `app.tailles` ou `app.taillesDe`, sinon un projet perd les tailles sans erreur.

- [x] **Step 2: les voir échouer**, puis **Step 3: écrire.**
  - `FORME` : ajouter `h_[A-Za-z0-9]+_[A-Za-z0-9]+`. Valeur gardée : nombre fini de 0 à 1 000.
  - `depuisLignes` : ajouter `h` à `"jcpboe"`, `h: "tailles"` à la table et `tailles: {}` à l'objet de départ d'un projet (`bruts`), sinon la première taille plante ; hors projet, un cas à part avant le dernier `else`, qui planterait avec « h ».
  - `Projets.lire` et `Projets.lignes` : `tailles`, avec le même filtre de 0 à 1 000.
  - Les deux créations : `Projets.creer(…, app.taillesDe(c))` dans `fiche.js` ; dans `carte-france.js`, `Projets.creer(…, app.bp[l.id], undefined, app.tailles[l.id])`.
  - Ajouter `h` aux trois expressions qui effacent : `app/affinage.js` (`supprimer`), `app/projets.js` (`supprimer`), `app/fiche.js` (`revenir`, projet ouvert).
  - `app/app.js` : `tailles` dans la liste comparée par `change()`, puis `app.tailles = tailles` ; compléter le commentaire des clés dans `affinage.js`.
- [x] **Step 4: les voir passer**, `uv run pytest tests/test_projets.py tests/test_affinage.py tests/test_depot.py tests/test_onglets.py -q`, puis commit « Batteries : une taille par hôte, pour une centrale ou un projet ».

### Task 4: qui peut héberger

**Files:** Create `app/batterie.js`. Modify `app/index.html` (script après `moteur.js`). Test `tests/test_batterie.py`.

**Interfaces:**
- Consumes: `M.talon` (tâche 2), `Bp.valable(v, r)`, `[batterie]` (tâche 1).
- Produces: `Batterie.lire(cfg, corrections, id) -> { cle: [prudent, normal, optimiste] }`.
- Produces: `Batterie.contrat(x, annee) -> "possible" | "achat" | "demander"`, `x` : une centrale ou un producteur de `e.centrale.producteurs`.
- Produces: `Batterie.hotes({ e, moteur, cfg, annee, tailles, pris }) -> { possibles: [Hote], exclus: [Hote], total }`, `total` : nombre de voisins de la centrale.
  `Hote = { cle, centrale: bool, limite, propose, kw, ecrite: kW | null, reduite: bool, compteurs: n | null, averifier: bool, fixe: true | false | null, boucle: bool, pris: id | null, refus: null | "petit" | "achat" | "demander", kwh_an, source, secteur, confiance, courbe: bool }`. Les cinq derniers viennent du voisin, tels quels ; `null` et `false` pour une centrale.
- Produces: `Batterie.pris({ tailles, projets, centrales }) -> { hote: id de l'autre centrale }`, `centrales` : tous les producteurs de la boucle affichée ; `Batterie.aussi(cle, centrales, siennes) -> n` ; `Batterie.alertes(groupe, annee, cfg) -> { essai: bool, certificats: null | "avant" | "pendant", petits: bool }`.

- [x] **Step 1: tests qui échouent.** `v(cle, kw, **champs)` : voisin `PLAT` de `kw × 8760` kWh.

```python
def test_l_exemple(brut):      # centrale c1 de 2 365 kW avec complément, a 343,1 kW, b 160,6 kW, petit 93,99 kW
    assert [(h["cle"], h["limite"], h["propose"], h["kw"]) for h in r["possibles"]] == [("c1", 1000, 1000, 1000), ("a", 343, 250, 250), ("b", 160, 150, 150)]
    assert [(h["cle"], h["limite"], h["refus"]) for h in r["exclus"]] == [("petit", 93, "petit")] and r["total"] == 3

@pytest.mark.parametrize("kw, limite, possible", [(99.96, 99, False), (100, 100, True), (1500, 1000, True)])
def test_la_limite_s_arrondit_vers_le_bas(brut, kw, limite, possible):
def test_deux_compteurs_divisent_la_limite(brut):      # 343 kW, compteurs 2 -> limite 171, averifier ; compteurs 1 -> averifier faux ; absent ou null -> limite 343, averifier ; vraie courbe et compteurs 2 -> limite 343, averifier faux
def test_trois_voisins_au_depart_puis_retirer_n_en_ajoute_pas(brut):      # a, b, d, f possibles : f a kw 0 ; avec tailles {"a": 0}, a et f sont à 0
def test_une_taille_ecrite_trop_grande_est_ramenee(brut):      # {"a": 500} -> kw 340, reduite ; sous 100 kW de limite, refus "petit" et reduite
@pytest.mark.parametrize("ecrite, kw", [(0, 0), (40, 0), (60, 100), (155, 150), (250, 250)])      # de 10 en 10, 0 ou au moins 100
@pytest.mark.parametrize("etat, possible", [("accord", True), ("recruter", True), ("prix", True), ("optimum", True), ("refus", False), ("retire", False), ("loin", False), ("ailleurs", False)])
def test_ce_qu_il_faut_dire_a_cote_de_la_taille(brut):      # kwh_an, source, secteur, confiance et courbe du voisin ressortent dans Hote
def test_deja_une_batterie_ailleurs(brut):      # pris {"a": "c2"} -> a possible, kw 0 au départ, pris "c2"
def test_ce_qui_ne_prend_pas_un_site():      # Batterie.pris : taille 0, projet archivé, étape "abandonne", même centrale, autre producteur de la boucle
def test_plusieurs_producteurs(brut):      # une batterie par centrale possible, chacune selon son contrat
def test_lire():      # bat_baisse 40 pour tous et 30 pour c1 -> [65, 30, 15] ; bat_hotes 12 -> [12, 12, 12] ; 90 est hors bornes, ignoré

@pytest.mark.parametrize("x, attendu", [
    ({"contrat": "Appel d'offres probable", "plancher": {"complement": True, "origine": "appel d'offres"}}, "possible"),
    ({"contrat": "Vente libre", "plancher": {"complement": False}}, "possible"),
    ({"contrat": "Ancien contrat", "fin_loi": "2027-07-01", "plancher": {}}, "possible"),
    ({"contrat": "Ancien contrat", "fin_loi": "2028-07-01", "plancher": {}}, "achat"),
    ({"contrat": "Appel d'offres probable", "plancher": {"complement": False, "origine": "lauréat"}}, "demander"),
    ({"contrat": "S21 ou S17", "plancher": {"complement": False, "origine": "barème"}}, "achat"),
    ({"contrat": "S21 ou S17", "plancher": {"complement": False, "origine": "appel d'offres"}}, "demander"),
    ({"contrat": "S21 probable", "plancher": {"complement": False, "origine": "barème", "source": "Appel d'offres simplifié, période 1"}}, "demander"),
    ({"contrat": "Obligation d'achat", "plancher": {"complement": False, "origine": "appel d'offres"}}, "achat"),
    ({"contrat": "Contrat antérieur au S21", "plancher": {"complement": False}}, "demander"),
    ({"contrat": "Date de mise en service inconnue", "plancher": {}}, "demander")])
def test_le_contrat_de_la_centrale(x, attendu):      # annee 2028

def test_les_alertes():
    # centrale + voisin, 2028 -> essai, "avant" ; voisins seuls en 2027 -> essai faux, "pendant" ; centrale seule -> rien
    # centrale 150 + voisin 150 -> petits ; centrale 250 + voisin 150 -> pas petits ; voisins seuls -> pas petits
```

- [x] **Step 2: les voir échouer**, puis **Step 3: écrire.**
  - Voisins étudiés : `e.rangs` et `e.hors`, sauf les états `refus`, `retire`, `loin`, `ailleurs`. Limite : `⌊talon ÷ compteurs + 1e-6⌋`, 1 000 au plus ; pas de division si `v.courbe` existe. Centrale : `⌊kw⌋`, 1 000 au plus.
  - Ordre des `possibles` : centrales, puis voisins par limite décroissante, puis par `cle`. Au départ : chaque centrale possible et les `voisins_max` premiers voisins sans `pris`. Ce trio se calcule avant de lire les tailles écrites.
  - `fixe` : `v.signe.sorte === "fixe"`, `null` sans contrat connu, `false` pour une centrale. `boucle` : centrale, ou présent dans `e.gardes`.
  - Taille écrite au-dessus de la limite : la dizaine en dessous. Limite sous 100 kW : `refus: "petit"`, et `reduite` si une taille était écrite.
  - Contrat : les règles de la conception, dans l'ordre de son tableau. Un appel d'offres se reconnaît à `plancher.origine` (« appel d'offres », « lauréat ») ou à une `plancher.source` qui commence par « Appel d'offres simplifié », jamais au nom du contrat. `fin_loi` se compare au 1er janvier de `annee`.
- [x] **Step 4: les voir passer**, puis commit « Batteries : qui peut héberger, et de quelle taille ».

### Task 5: l'argent et les calculs à l'envers

**Files:** Modify `app/batterie.js`. Test `tests/test_batterie.py`.

**Interfaces:**
- Consumes: `Batterie.lire`, `Hote`, `Finance.tri(flux) -> % | null`, `M.stocker`, `M.partage(centrale, voisins).par`.
- Produces: `Batterie.cout(kw, cfg) -> €/kWh` ; `Batterie.flux(groupe, h, cfg, constant) -> { achat, investisseur: [16], recettes: [16] }`, `h` : une valeur par réglage, `constant` : revenu brut fixe en k€/MW, facultatif.
- Produces: `Batterie.etudier(groupe, hyp, cfg) -> null` si le groupe est vide, sinon :
  `{ kw, kwh, achat, prix: [€/kWh par hôte], prix_moyen, parts: [% par hôte], annee, scenarios: [{ nom, solde, tri, retour, hotes: [€/an] }] × 3, fixe: [solde] × 3 | null, un: { brut, agregateur, hotes, entretien, achat, reste }, courbe: [[année, k€]], part: [% | null] × 3, part_deux: [% | null] × 3, necessaire: { rembourser, viser }, offre, offre_groupe, prix_max, leviers: [{ cle, tri }] × 4, croise: bool }`.
- Produces: `Batterie.energie({ moteur, e, groupe, etude, cfg, entretien }) -> { gardes, tous }` :
  `gardes = null | { nombre, batteries, deja_mwh, surplus_mwh, plus_mwh, prix, vente, gain, cout_an }`, avec les voisins gardés et les seules batteries dans la boucle ; `tous = null | { nombre, deja_mwh, surplus_mwh, plus_mwh }`, avec tous les voisins du cercle et tout le groupe.

- [x] **Step 1: tests qui échouent.** `REF` : 1 000 kW à la centrale, 250 chez a, 150 chez b, contrats connus au prix du marché.

```python
def test_le_cas_de_reference():
    assert r["achat"] == 918_000 and r["prix_moyen"] == approx(327.86, abs=.01)
    assert [s["solde"] for s in r["scenarios"]] == approx([-30_800.2, 4_653.3, 49_983.8], abs=.1)
    assert [s["tri"] for s in r["scenarios"]] == approx([-8.861, 1.301, 11.794], abs=.001)
    assert [s["retour"] for s in r["scenarios"]] == [None, 2040, 2033]
    assert r["scenarios"][1]["hotes"] == approx([6_829.3, 1_707.3, 1_024.4], abs=.1)
    assert r["part"] == [None, None, 21.5] and r["part_deux"] == [7.5, 12.5, 22]
    assert r["necessaire"]["rembourser"] == approx(95.45, abs=.01) and r["necessaire"]["viser"] == approx(144.18, abs=.01)
    assert (r["offre"], r["offre_groupe"], r["prix_max"]) == (144, 130, 251)
    assert [l["tri"] for l in r["leviers"]] == approx([1.301, 3.443, 6.488, 8.835], abs=.001)
    assert [round(k) for _, k in r["courbe"]] == [283, 181, 151, 129, 101, 83, 73] and [a for a, _ in r["courbe"]] == [2026, 2028, 2029, 2030, 2032, 2035, 2042]
    assert r["un"] == approx({"brut": 253_935.4, "agregateur": 50_787.1, "hotes": 20_314.8, "entretien": 20_196, "achat": 61_200, "reste": 101_437.5}, abs=.1)

def test_a_prix_fixe():      # a et b inconnus -> fixe == [-32 505.7, 2 947.8, 48 278.3] ; tous connus -> fixe None
def test_stocker_contre_python(brut):      # 20 tirages (graine fixe) de tailles, de consommations et de production : talon et stocker réécrits en Python, à 1e-6 près
def test_contre_python():      # 50 tirages (graine fixe) de tailles et de réglages : flux JS == flux réécrit en Python d'après la conception, à 1e-6 près ; part, offre, prix_max et necessaire aussi, sur 10 de ces tirages
def test_une_offre_remplace_le_marche():      # 126 pendant 7 ans, normal : recettes 176 400 les années 1 à 7, puis 78 617.4 ; un.brut 176 400, un.agregateur 0 ; part == [None, 4.5, 14.5] ; necessaire, offre, prix_max et leviers inchangés
def test_le_devis_passe_avant_le_bareme():      # bat_prix 300 : achat 840 000, groupé ou non ; part == [None, None, 28], offre 130, necessaire.viser 131.93 ; prix_max et leviers inchangés
def test_un_achat_groupe():      # bat_groupe 1 : mêmes valeurs qu'avec un devis de 300
def test_reperdre_a_la_fin_n_est_pas_rembourse():
    # prudent avec garanti 190 sur 7 ans, plancher 10, baisse 90, entretien 6 : cumul positif dès l'année 5, -6 388 à la fin -> retour None. Hors des bornes des curseurs : passer les valeurs directement à etudier
def test_un_marche_hors_fourchette():      # baisse 0 et plancher 120 en normal -> croise vrai ; valeurs de départ -> faux
def test_tout_aux_hotes():      # bat_hotes 100 : tri None, aucun NaN dans la réponse
def test_cout():      # 100, 150, 250, 500, 1000, 1400 kW -> 450, 426.67, 380, 353.33, 300, 300
def test_groupe_vide():      # etudier([]) is None

def test_l_energie_face_au_cout(brut):      # le cas à la main de la tâche 2, batterie de 100 kW à la centrale
    # v gardé, 350 400 kWh, à 90 €/MWh ; w écarté pour son prix, 876 000 kWh ; la centrale vend 60 €/MWh
    # gardes : nombre 1, batteries 1, deja 14.6, surplus 131.4, plus 31.025, prix 90, vente 60, gain 602.25, cout_an 7 980
    # tous : nombre 2, deja 51.1, surplus 94.9, plus 31.025
def test_l_energie_sans_personne(brut):
    # aucun voisin gardé -> gardes None, tous rempli ; gardé mais aucune batterie dans la boucle -> gardes None
    # batterie chez w, écarté : absente de gardes, son achat aussi ; e.plancher None -> vente et gain None, jamais c.plancher.prix
```

- [x] **Step 2: les voir échouer**, puis **Step 3: écrire** les formules de la conception, partie 3, 4 et 5. Ce qu'elles ne disent pas :
  - `retour` : première année à partir de laquelle le cumul reste positif jusqu'à la quinzième, sinon `null`.
  - `part` : le plus grand pas de 0,5 de 0 à 100 dont la valeur actuelle au rendement visé est positive ou nulle. `offre` : le plus petit entier de 1 à 1 000, scénario prudent. `prix_max` : le plus grand entier de 1 à 2 000, scénario normal. `necessaire` : par moitiés, de 0 à 2 000. Introuvable : `null`.
  - Ce que chacun garde d'une offre, d'un devis ou d'« Ensemble » déjà saisis :

    | Champ | Offre garantie | Prix d'achat |
    |---|---|---|
    | `part`, `un`, `scenarios`, `fixe` | celle saisie | celui saisi |
    | `necessaire` | aucune | celui saisi |
    | `offre` | la remplace, sur la durée saisie | celui saisi |
    | `offre_groupe` | la remplace, sur la durée saisie | barème groupé |
    | `prix_max` | aucune | le remplace |
    | `leviers`, `part_deux` | aucune, ou `cfg.repere` | barème, séparé ou groupé |
    | `courbe` | aucune | sans objet |
  - `leviers`, en normal, sans devis : `seules`, `ensemble`, `garanti`, `deux`, avec `cfg.repere`. `part_deux` : groupé et garanti.
  - `courbe` : 2026, puis la mise en service et 1, 2, 4, 7 et 14 ans après. Marché seul, sans offre.
  - `un` : année 1, normal. Sous offre, `brut` est l'offre et `agregateur` vaut 0.
  - `croise` : le solde normal sort de l'intervalle prudent à optimiste.
  - `energie`. Batteries de `gardes` : les hôtes avec `boucle`. Voisins de `tous` : `e.rangs`, et ceux de `e.hors` à l'état `prix` ou `optimum`. `deja` : `M.partage(e.centrale, voisins)`. `plus` : rendu à la centrale et chargé chez les voisins. `prix` : moyenne de `haut[1]` des voisins gardés, pondérée par ce qu'ils reçoivent. `vente` : `e.plancher[1]`, `null` si la crête ou le prix de vente est inconnu. `gain` : rendu × `prix` − charge × `vente`. `cout_an` : achat de ces seules batteries, aux prix de `etude.prix`, ÷ 15, plus l'entretien.
- [x] **Step 4: les voir passer**, puis commit « Batteries : gain de l'investisseur, part des hôtes et prix à demander ».

### Task 6: les écrans

**Files:** Modify `app/schemas.js`, `app/index.html` (style du repère). Create `app/batterie-vue.js`, `tests/test_batterie_vue.py`. Test `tests/test_schemas.py`.

**Interfaces:**
- Consumes: `etudier`, `hotes`, `energie`, `alertes` (tâches 4 et 5), `Plan.versOnglet(onglet, texte, champ)`.
- Produces: `Schemas.mesures(l, max, repere)` : trait vertical `<u class="repere">` orange sur chaque barre, compté dans l'échelle. Sans `repere`, sortie identique à aujourd'hui.
- Produces: `BatterieVue.analyse(v)`, `.prospect(v)`, `.bp(v)`, `.parametres(v)`, `.resultat(v)` (le bloc du haut de Paramètres), `.lu(v, cle)` (la valeur écrite en face d'un curseur). Chacune rend du HTML, ou `""`. Chaque bloc est un `<div class="pan">` : `dire`, dans `fiche.js`, cherche le message d'erreur à partir de là.
- `v = { etude, possibles, exclus, total, groupe, hyp, cfg, energie, alertes, contrats: [{ cle, contrat }], nom: cle => texte, aussi: cle => n, centrale_de: id => texte, portee, id, propres: bool, ouvert: bool, tout: bool }`.
- Champs : curseur `<input type="range" data-bat="<cle>" data-f="bat-<cle sans bat_>">`, sa valeur dans `data-lu="<cle>"` ; taille `data-bat="h" data-hote="<cle>" data-f="bat-h-<cle>"`. Boutons : `data-fiche="batRegler"` (`data-cle`, `data-v`), `batPortee`, `batTout`, `batOuvrir`, `batDepart`. On ajoute ou retire un hôte par son curseur, dans Paramètres, et nulle part ailleurs.

**Textes exacts.** Ce tableau fait foi pour les textes, la maquette pour l'ordre et l'allure. `{…}` est remplacé. Un gain ou une perte passe par `Calculs.euro`, qui met un « + » : vert ou rouge. Un achat, un coût ou une recette passe par une aide privée `somme(v)`, arrondie pareil à la centaine, sans signe ni couleur ; ce qui se retire, dans BP 6, garde son « − », en gris. Au milieu d'une phrase, un montant positif s'écrit sans « + », sauf dans la phrase du prix fixe. Un seuil, une date ou un prix de `[batterie]` s'écrit toujours depuis `cfg`, jamais en dur : 100 kW, 250 kW, 01/10/2027, 126, 7 ans, 1 000 kW.

**Variantes.** Une seule batterie : « Une batterie », sans « pilotées comme une seule » ni la phrase sur Enedis. Un seul voisin hôte : pas de « Les mêmes questions valent pour… » ; aucun : le bloc « À demander » disparaît. Plus de deux : « Voisin B et Voisin C ». « 1 voisin sur 1 ». « pendant 1 an ». Un hôte au nom inconnu garde le nom que l'app lui donne déjà.

| Bloc | Contenu, dans l'ordre |
|---|---|
| Analyse 1, « Une batterie commune ? » | Phrase : « En normal, {1,3} % par an pour l'investisseur. Il faudrait {8} %. » ; s'il y arrive : « En normal, {9,2} % par an pour l'investisseur, au-dessus des {8} % visés. » ; jamais remboursé : « En normal, l'investisseur ne récupère pas sa mise. » Trois scénarios : solde, puis « {1,3} % par an » ou « Jamais remboursée ». « Solde par an pour l'investisseur, sur 15 ans, achat compris, {10} % des recettes laissés aux hôtes. {1 400} kW, {2 800} kWh, {918 000} €. Avant impôt, hors raccordement, estimé. » Alertes. « {Trois} batteries, pilotées comme une seule » : kW et part de chaque hôte ; « taille estimée » à côté, sauf pour la centrale et pour un voisin dont la vraie courbe est connue. « Une seule pour le marché. {Trois} pour Enedis : chacune reste derrière son compteur. » « Ce que touchent les hôtes, en normal ». « Un tiers investisseur paie tout. Les hôtes ne paient rien et se partagent {10} % des recettes, selon les kWh installés chez chacun. » Boutons « Voir le plan », « Changer la part » |
| Alertes | « Règle provisoire. » puis `essai` : « Réunir une centrale et des voisins en réserve est un essai de RTE. » ; `certificats` : « La réserve est ouverte aux voisins à titre d'essai : leurs certificats s'arrêtent au 01/10/2027, avant la mise en service. » ou « …, pendant l'étude. » ; `petits` : « Tous les sites font moins de 250 kW : la règle de RTE exclut ce groupe. » |
| Analyse 2, « Ce qui ferait entrer l'investisseur » | Quatre barres, repère au rendement visé : « Batteries achetées une par une », « Achetées ensemble, à {300} €/kWh », « {126} k€ par MW garantis {7} ans », « Les deux ». « Rendement par an, en normal, {10} % laissés aux hôtes. Ligne orange : {8} %, {notre repère de départ ou ton rendement visé}. » « {126} : {cfg.repere.source}. Aucun prix français trouvé : à demander à un agrégateur. » |
| Analyse 3, « Où la règle le permet » | « Chez les voisins » : « Elle se charge librement sur le réseau. La réserve s'ouvre par un agrégateur. » « À la centrale, si elle vend au marché » : « Complément de rémunération, vente libre ou ancien contrat arrêté. Possible avec un comptage séparé. Si elle se charge sur le réseau, ce qu'elle rend ne compte plus dans la boucle. » « À la centrale, en obligation d'achat » : « Charge au solaire seulement, donc hors du groupe : il ne reste que les voisins. » « C'est le cas ici. » sur la bonne ligne ; contrat `demander` : « Contrat à demander au producteur avant d'y poser une batterie. » « Sources : photovoltaique.info, 06/10/2026. CRE, 05/03/2026. Règles de RTE, 01/01/2026. » |
| Prospect 1, « Qui peut rejoindre la batterie commune » | « {2} voisins sur {17} ». « Il faut un site qui consomme au moins 100 kW presque tout le temps. Sinon la batterie renverrait du courant sur le réseau. » Par hôte : nom, « {4 990} MWh par an, {origine} », « Compteurs à vérifier » ou « {2} compteurs : limite divisée » (rien des deux si la vraie courbe est connue), « Hors de la boucle », batterie, ce qu'il touche. {origine} : « mesurés », « confirmés par toi », « mesurés sur sa courbe », « donnés par toi », « relevés sur un DPE » ou « estimés », d'après `source`, et sinon d'après `confiance`. Après le nom, son activité. « Possibles aussi » : ceux à 0. `pris` : « Une batterie est déjà prévue chez lui pour {centrale}. » `reduite` et `petit` : « Retiré : il ne consomme plus {100} kW 90 % du temps. » « Trop petits aujourd'hui » : le plus gros, sa limite et « trop petit », puis « Voir les {14} autres ». Bouton « Changer les tailles » vers Paramètres, curseur du premier hôte. « Par an, en normal, sans rien acheter : sa part des {10} % laissés aux hôtes, selon les kWh posés chez lui. La centrale touche {6 800} €. Estimé. » (la centrale seulement si elle est dans le groupe) Si l'un d'eux est à l'état `prix` : « Hors de la boucle : au prix du solaire actuel, il n'y gagne pas assez. Il peut quand même héberger une batterie. » ; à l'état `optimum` : « Hors de la boucle : l'optimum choisi ne le retient pas. Il peut quand même héberger une batterie. » « Aussi voisin de {N} autres centrales : une seule batterie possible par site. » |
| Prospect 2, « Ce que chaque site consomme 90 % du temps » | Barres, repère à 100. « Ligne orange : 100 kW, la taille minimum étudiée. Courbes types, pas leurs vraies courbes. », sauf ceux dont la vraie courbe est connue |
| Prospect 3, « À demander à {Voisin A} » | « S'il accepte d'héberger » : « {1 700} € par an en normal, de {1 000} à {2 600} € selon le marché. Il ne paie rien. » « Son accord écrit » : « RTE le demande pour mettre son site dans un groupe de réserve. » « Qui paie l'électricité de la batterie » : « La batterie passe par son compteur : sa facture change. L'investisseur doit la compenser, c'est à écrire au contrat. » « Son contrat d'électricité » : « À prix fixe, un opérateur peut quand même vendre ses décalages de consommation. À confirmer avec lui. » « Combien de compteurs à son adresse » : « La batterie se pose derrière un seul. Enedis ne publie que le total. » « Sa vraie courbe de consommation » : « Elle confirme les {343} kW, donc la taille de la batterie. » « Sa puissance souscrite » : « La recharge ne doit pas la dépasser. » « Une place dehors » : « 7 m entre deux blocs dans le projet de règle, pas encore paru. » « L'avis de son assureur » : « Aucun critère français publié trouvé. » « Les mêmes questions valent pour {Voisin B}. » Le voisin nommé : celui à la plus grosse batterie |
| BP 1, « L'investisseur, par an » | Comme Analyse 1, avec « remboursée en {2040} » et « départ en {2028} ». Si `fixe` : « Si les voisins paient un prix fixe : {−32 500}, {+2 900} et {+48 300} € par an. Il faut alors un opérateur qui vende leurs décalages. » |
| BP 2, « Les hôtes, par an » | « Ils ne paient rien. La part commune est divisée selon les kWh installés. » Par hôte : nom, kW, « {71} % de la part commune », trois scénarios. Bouton « Changer la part » |
| BP 3, « Combien peut-il laisser aux hôtes ? » | `part`, ou « Rien ». « La plus grande part qui lui laisse {8} % par an. « Rien » : il n'atteint pas {8} %, même sans rien laisser. Avec {126} k€ garantis {7} ans et un achat groupé : {7,5}, {12,5} et {22} %. » |
| BP 4, « Combien faut-il gagner ? » | « Pour se rembourser » et « Pour gagner {8} % » : « en moyenne, avant l'agrégateur ». « À demander, garanti {7} ans » : « net de l'agrégateur, pour {8} % ». « En k€ par MW et par an, {10} % laissés aux hôtes. » Si les deux derniers nombres sont égaux : « Les deux {144} sont égaux par hasard : le premier sur 15 ans, le second sur {7}. » « {144} garantis pendant {7} ans suffisent, même si le marché s'effondre ensuite. Avec un achat groupé : {130}. (sauf devis ou « Ensemble » déjà saisi) Autre voie, sans garantie : acheter à {251} €/kWh, au lieu de {328} en moyenne. » « Ce que le marché paierait, en normal » : `courbe`, repère à `viser`. « k€ par MW et par an. Ligne orange : {144}. » « La réserve baisse de {28} % par an, comme de 2025 à 2026, jusqu'au plancher de {72} : revente jour et nuit, plus la prime de capacité. » (« comme de 2025 à 2026 » seulement à 28) |
| BP 5, « Ce que le marché aurait payé en 2026 » | `cfg.marche`, repère à `viser`. « Milliers d'euros par MW et par an, avant la part de l'agrégateur. Ligne orange : {144}, la moyenne à tenir 15 ans pour que l'investisseur gagne {8} % par an. » « Calculé sur les enchères de RTE et les prix de gros, du 01/01 au 11/12/2026. On garde 90 % du meilleur score possible : c'est notre choix. » |
| BP 6, « La première année, en normal » | « Réserve et marché » (ou « Offre garantie »), « Part de l'agrégateur », « Part des hôtes », « Entretien et assurance », « Achat, étalé sur 15 ans », « Reste à l'investisseur ». « Ensuite le marché baisse et la batterie perd {2,2} points de capacité par an. » |
| BP 7, « Effet sur la boucle » | « En réserve » : « L'énergie partagée ne change pas ». `gardes` : « En solaire partagé seulement » : « +{541} MWh par an », « Sur {792} partagés aujourd'hui ». « Avec les {5} voisins de la boucle et {la seule batterie de la centrale}. Barre entière : {1 988} MWh de surplus par an. Les deux usages ne s'additionnent pas. » Hôtes hors de la boucle : « {Voisin A et Voisin B} n'y sont pas. » « Ce solaire se vendait déjà {62} €/MWh. Partagé, il rapporterait au plus {8 100} € par an, pour {53 200} € de coût : il ne paie pas la batterie. » (fin de phrase si c'est vrai ; `gain` négatif : « Partagé, il rapporterait moins que vendu. » ; `gain` inconnu : « Gain inconnu : il manque la puissance crête de la centrale. » si `crete_inconnue`, sinon « Gain inconnu : il manque son prix de vente. »). Surplus nul : « Tout le solaire est déjà partagé : une batterie n'ajouterait rien. », sans montant. « Estimé, année 2025. ». `gardes` absent : « Aucun voisin n'est dans la boucle au prix actuel : la batterie ne change rien au solaire partagé. » ou « Aucune de ces batteries n'est dans la boucle au prix actuel. ». Puis `tous`, s'il compte plus de voisins que `gardes` : « Si les {17} voisins entraient » : « {2 608} MWh partagés sans aucune batterie. Il ne resterait que {172} MWh de surplus : {les trois batteries} en rattraperaient {144}. » ; surplus nul : « {2 608} MWh partagés sans aucune batterie, et plus rien à rattraper. » |
| Paramètres 1, « L'investisseur » | `resultat` : trois scénarios, les hôtes en normal, la plus grande part. Sous la plus grande part : « Pour que l'investisseur garde {8} % par an. Sinon, offre à demander : {144} k€ par MW et par an, garantis {7} ans, part déduite. » Le vrai nombre, même au-delà du curseur. `croise` : « Ton marché normal sort de la fourchette prudent à optimiste. » |
| Paramètres 2, « Le partage » | « Ces réglages valent pour » : « Cette centrale » (« Ce projet »), « Toutes ». « Les tailles des batteries restent propres à cette centrale. » `bat_hotes`, `bat_rendement` |
| Paramètres 3, « Les batteries » | Un curseur par hôte possible, de 0 à sa limite, de 10 en 10. Centrale : « De 100 à {1 000} kW. 0 : pas de batterie ici. » Voisin : « {343} kW au plus, pour ne rien renvoyer sur le réseau. » `reduite` : « Ramenée à {340} kW : il consomme moins qu'avant. » ; sous 100 kW, une ligne sans curseur : « {Voisin A} : retiré, il ne consomme plus {100} kW 90 % du temps. » Achat du groupe. « Prix d'achat » : « Séparées », « Ensemble ». Champ `bat_prix`, vide : barème, sa moyenne en exemple dans le champ. Valeur refusée : « Écris un prix de 1 à 2 000 €/kWh. » dans le `<p class="err" role="alert">` du bloc. « Mise en service » : 2027, 2028, 2029 |
| Paramètres 4, « Le marché » | « Contrat des voisins : {inconnu, compté au prix du marché} ». `bat_baisse`, `bat_plancher`, `bat_agregateur`. Replié, « Autres hypothèses » : `bat_depart`, `bat_entretien`, `bat_usure`, `bat_fixe` |
| Paramètres 5, « Une offre d'agrégateur ? » | « Elle remplace l'estimation pendant la durée garantie. Laisse à 0 si tu n'en as pas. » `bat_garanti` (« Aucune offre » à 0), `bat_garanti_duree`. Bouton « Revenir aux valeurs de départ » |

Sous chaque curseur, son `source` de `config.toml`.

- [x] **Step 1: tests qui échouent.** Le cas de référence passe par les vraies fonctions de `batterie.js`.

```python
def test_le_repere():      # mesures([...], undefined, 100) : <u class="repere"> à 100 / max ; sans repère, sortie identique à un témoin écrit
def test_les_chiffres_de_reference():      # les quatre écrans contiennent, après espaces insécables remises en espaces, les nombres de la table ci-dessus
def test_les_variantes():      # une batterie ; un seul voisin hôte ; centrale seule ; trois voisins hôtes : aucun pluriel faux, aucun nom absent
def test_l_effet_sur_la_boucle():      # gardes null et tous rempli ; gain négatif ; gain null avec et sans crête ; aucune batterie dans la boucle ; surplus nul
def test_les_seuils_viennent_des_reglages():      # kw_min 120, groupe_min_kw 300, certificats_fin et repere changés : les textes suivent
def test_sans_signe():      # « 918 000 € » et « 53 200 € » sans « + », « +4 700 € » avec
def test_un_hote_sorti():      # reduite et petit : la phrase est dans Prospect et dans Paramètres
def test_estime_se_dit():      # confiance B, C ou D : « relevés sur un DPE », « estimés » ; « taille estimée » aussi en confiance A avec une courbe type, pas avec une vraie courbe
def test_pas_de_tiret_long_et_noms_echappes():      # voisin nommé "<b>A</b>" : jamais de balise
def test_aucun_hote():      # possibles [] -> analyse : une ligne « Aucun site assez gros pour une batterie » ; prospect, bp et parametres rendent ""
def test_tout_retire():      # possibles mais groupe [] -> « Aucune batterie choisie. » et le moyen d'en ajouter dans Analyse, Prospect et Paramètres ; bp "" ; aucun « NaN », « null », « undefined »
def test_part_rien():      # « Rien » en rouge pour null, « 0 % » interdit
def test_toutes_les_centrales():      # portee "tous" et propres -> « Cette centrale a ses propres réglages : ils passent avant. »
def test_sans_offre_possible():      # offre None, prix_max None -> « Aucun prix ne suffit. », pas de chiffre
```

- [x] **Step 2: les voir échouer**, **Step 3: écrire**, **Step 4: les voir passer**, puis commit « Batteries : les écrans ».

### Task 7: brancher la fiche

**Files:** Modify `app/fiche.js`, `app/app.js`, `app/index.html`. Test `tests/test_onglets.py`, `tests/test_batterie_vue.py`.

**Interfaces:**
- Consumes: tout ce qui précède.
- Produces: `app.batterie = p.batterie || null` dans `installer` ; quatre zones `bat-analyse`, `bat-prospect`, `bat-bp`, `bat-parametres` (classe `bat`), chacune en dernier dans son panneau.

- [x] **Step 1: tests qui échouent.** Dans `test_onglets.py` : les quatre zones existent, une seule fois, après les blocs actuels ; `batterie.js` vient après `moteur.js` et `finance.js`, `batterie-vue.js` après `schemas.js` et `plan.js`, les deux avant `fiche.js`. Dans `test_batterie_vue.py` : sans `cfg`, les quatre fonctions rendent `""`.
- [x] **Step 2: les voir échouer**, puis **Step 3: écrire.**
  - `direBatteries()` : appelée par `rafraichir` et `allerOnglet`. Sans `app.batterie`, sans moteur ou sans `e`, les zones restent cachées. Seule la zone de l'onglet ouvert se calcule ; l'énergie, seulement dans BP. Seuls les appels à `stocker` restent en mémoire, tant que le groupe et `e` ne changent pas : le coût et le gain se refont à chaque fois.
  - Réglages lus par `Batterie.lire(app.batterie, app.plan(c), c.id)`. En mode « Toutes » : les réglages communs seuls.
  - Écrire : `A.ligne.bp(ecrireSur(portee), cle)` et `A.ligne.taille(app.portee_ecriture(c), hote)`. Champ vide : `null`.
  - Pendant qu'on tire un curseur (`input`) : recalculer avec la valeur tenue, sans écrire, et ne changer que `data-lu` et `resultat`. Au relâché (`change`) : écrire. Même principe que `tirer`.
  - `batDepart` : par `effacer`, donc annulable. Efface les lignes `bat_` de la portée choisie, et les tailles si c'est cette centrale ou ce projet.
  - Un nouveau projet reçoit `app.taillesDe(c)` : sixième argument de `Projets.creer`.
  - L'état d'écran (`portee`, `ouvert`, `tout`) se vide aux deux endroits où `bpv` se vide : `remplir` et `changerProjet`.
  - `batDepart` est le seul geste qui efface les tailles hors projet. Hors projet, « Retour à l'estimation » ne touche pas à la batterie, comme il ne touche pas au business plan ; dans un projet, il efface tout ce qui est propre au projet, tailles comprises.
- [x] **Step 4: suite complète** : `uv run pytest -q`. Attendu : aucun nouvel échec. Un échec est connu sans les données : `test_preparer_estime_avec_toutes_les_mesures_puis_retire`.
- [x] **Step 5: commit** « Batteries : visibles dans les quatre onglets ».

### Task 8: contrôler sur de vraies données, et documenter

**Files:** Modify `CLAUDE.md`, `README.md` si une commande change, `docs/specs/2027-01-01-batteries.md` (écarts trouvés). Aucune donnée dans git.

- [x] **Step 1: données d'essai.** Chez Florent : `uv run python -m prospection.run --zone 240100883 preparer calculer exporter app`, puis `--zone 240100610`. Ailleurs : partir des fichiers de zone déjà publiés dans l'app et y ajouter `reglages.batterie` depuis `config.toml`, hors du dépôt.
- [x] **Step 2: comparer à la conception**, par un script jetable qui appelle `app/batterie.js` sur les 147 centrales, sans `compteurs` : 13 centrales avec voisins, 8 seules, 36 par leurs voisins, 90 sans site ; rendement normal médian 2,3, 3,4 et 1,4 % ; aucune à 8 %. Contrats : 21, 106, 20. Centrale d'exemple, `e` calculé comme dans l'app, gains minimums et durée compris (`installer`, `app/app.js`) : groupe 1 000, 250 et 150 kW ; `gardes` 5 voisins, 792, 1 988 et +541 MWh, gain 8 100 €, coût 53 200 € ; `tous` 17 voisins, 2 608, 172 et +144 MWh. Sur les 57 groupes : 52 sans voisin gardé. Tout écart s'explique avant de continuer.
- [x] **Step 3: à l'écran**, 1280 et 375 px, clair et sombre : les quatre onglets de la centrale d'exemple face à la maquette ; une centrale en obligation d'achat avec voisins ; une sans aucun site ; un projet à deux producteurs ; tirer chaque curseur, retirer puis remettre un hôte par son curseur, écrire un devis faux, changer de projet, annuler ; clavier seul. Aucune erreur dans la console, aucun débordement.
- [x] **Step 4: documenter.** `CLAUDE.md` : `app/batterie.js` et `app/batterie-vue.js`, les lignes `h_…` et `b_…_bat_…`, et la règle « réserve et solaire partagé jamais additionnés ».
- [x] **Step 5: suite complète**, commit « Batteries : contrôle sur les deux zones et documentation », puis relecture de toute la branche par un agent neuf.
