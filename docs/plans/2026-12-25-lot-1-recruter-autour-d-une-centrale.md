# Recruter autour d'une centrale, lot 1. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** choisir une centrale, voir son potentiel, recruter ses voisins dans l'ordre, affiner avec ses informations et
analyser la centrale et la zone avec Claude.

**Architecture:** le Mac prépare les données et reste la référence. La page reçoit les courbes compactes et refait le partage au
pas de 15 minutes, dans un module pur comparé à Python par des tests. Les corrections sont des couches datées, posées
par-dessus l'estimation et jamais mélangées à elle.

**Tech Stack:** Python 3.12, numpy, pytest ; JavaScript sans dépendance, testé par `node -e` ; artefact Claude (`db`, `sample`).

**Spec:** `docs/specs/2026-12-25-recruter-autour-d-une-centrale.md`, complétée par celle du 23/12/2026.

## Pour Florent : ce que tu auras à la fin

1. L'app s'ouvre sur une recherche et une **carte à couches** : photo aérienne, centrales, consommateurs, terrains du
   document-cadre, friches, parkings. Le classement passe derrière « Idées de centrales ».
2. Une centrale montre son verdict, puis tous ses voisins dans l'ordre où les recruter.
3. Tu coches, retires, ajoutes ou corriges un voisin, et tu changes les prix : tout se recalcule. C'est enregistré.
4. Claude analyse la centrale, la zone, répond à tes questions et cherche un nom quand tu cliques.
5. Tu testes sur une **app d'essai privée**. L'app actuelle ne bouge pas avant ton accord.

## Deux livraisons (décision de Florent du 25/12/2026)

- **1a** : Tasks 1 à 5, puis 8, puis 10 (relecture, app d'essai, test). Sans couches ni analyse de zone.
- **1b** : Tasks 6, 7 et 9, puis 10 de nouveau. Avant la Task 6 : vérifier dans les textes si un compteur peut participer à plusieurs
  opérations.
- Les prix par défaut restent ceux de `config.toml`.

## Global Constraints

- 35 040 quarts d'heure, année 2025. La page et Python donnent la même énergie partagée à 0,1 % près.
- Claude ne calcule jamais un chiffre. Tout chiffre absent des résultats de l'app est retiré de sa réponse.
- Chaque valeur porte son origine : estimée, mesurée ou confirmée par Florent. L'estimation de départ n'est jamais écrasée.
- Aucun SIRET dans la page. Aucun établissement en diffusion restreinte. Aucune correction dans git.
- Euros en fourchette, avec « à confirmer ». Verdict : intéressant si gain central > 0 ; à creuser si seulement gain haut > 0 ;
  sinon pas intéressant.
- Prix et seuils dans `config.toml`. Français, tutoiement, sans tiret long. Pas de pastille à texte. Charte Zénith, clair et
  sombre, 1280×800 et 375×812.
- Commits locaux en français, jamais de `git push`.

## Review Focus

1. Tous les voisins retirés ou refusés : partage nul, « Aucun voisin retenu », aucune division par zéro.
2. Consommation corrigée vide, à 0, négative ou écrite « 1 250,5 » : refus clair ou lecture juste, jamais un `NaN` à l'écran.
3. Données régénérées après des corrections : elles se rattachent encore au bon voisin ; un voisin disparu est signalé.
4. Deux appareils corrigent en même temps, ou le réseau coupe : la correction la plus récente gagne et rien ne se perd.
5. Un nom ou une réponse du web contenant du HTML ou une consigne : affiché comme du texte, jamais exécuté ni suivi.

## Structure des fichiers

| Fichier | Rôle |
|---|---|
| `config.toml` | `effectif_min = 3`, `replie_mwh = 10` |
| `src/prospection/terrains.py` (nouveau) | document-cadre, friches, parkings : lecture, cadastre, export |
| `src/prospection/fonds.py` (nouveau) | photo IGN de la zone, découpée en dalles |
| `app/couches.js` (nouveau) | liste des couches, choix retenus, objet sous le doigt |
| `src/prospection/app.py` | exporte `voisins.json` et `moteur.json`, en plus des fichiers actuels |
| `app/moteur.js` (nouveau) | partage, ordre de recrutement, répartition de la zone ; aucun écran |
| `app/affinage.js` (nouveau) | applique les corrections, vérifie les saisies, verdict |
| `app/depot.js` (nouveau) | enregistrement daté et hors ligne, sorti de `garde.js` ; `garde.js` l'utilise |
| `app/analyse.js` | faits et consignes : centrale, zone, question libre, nom d'un voisin |
| `app/fiche.js` (nouveau) | écran de la fiche, sorti de `app.js` |
| `app/app.js`, `app/index.html` | entrée, carte, liste « Idées de centrales » |

---

### Task 1: Entreprises dès 3 salariés

**Files:** Modify `config.toml`, `src/prospection/run.py` (rapport) ; Test `tests/test_estimation.py`

**Interfaces:** Produces : consommateurs estimés de 3 à 9 salariés dans `donnees/sortie/consommateurs.json`.

- [ ] **Step 1: tests qui échouent.** `test_trois_salaries_suffisent` : un établissement de 4 salariés est estimé, un de 1,5 ne
  l'est pas. `test_effectif_inconnu_reste_ecarte`.
- [ ] **Step 2:** `uv run pytest tests/test_estimation.py -q`. Expected : le premier échoue, 4 salariés écarté.
- [ ] **Step 3:** `effectif_min = 3`, commentaire daté « décision de Florent du 25/12/2026 ». Le rapport donne le nombre
  d'entreprises de 3 à 9 salariés et leur note de confiance.
- [ ] **Step 4:** relancer la chaîne sans téléchargement. Expected : environ 446 entreprises de plus et 16,6 GWh ; aucune centrale
  sans voisin. Le plafond Enedis par commune et secteur reste respecté.
- [ ] **Step 5:** comparer les 20 premiers rangs avant et après, noter l'écart dans `docs/recette/`. Commit.

### Task 2: Données pour calculer dans la page

**Files:** Create `src/prospection/lieux.py`, `tests/test_lieux.py` ; Modify `src/prospection/app.py`, `src/prospection/run.py` ; Test
`tests/test_app.py`

**Interfaces:**
- `lieux.proposer(consos, objets) -> {id: [{nom, nature, distance_m}]}` : lieux nommés par l'IGN (BD TOPO,
  `zone_d_activite_ou_d_interet`) à 40 m au plus, 2 au maximum, pour les seuls consommateurs sans nom. Ils vont dans `candidats`.
- Produces `voisins.json`, liste de `{cle, nom, mention_nom, adresse, commune, naf2, secteur, kwh_an, confiance, precision,
  origine, forme, x, y, candidats}`. `cle` = 12 premiers caractères du SHA-256 de l'identifiant interne.
- Produces `moteur.json` : `{n: 35040, idx, formes: {nom: {max, v}}, productions: [{max, v}]}`. `v` et `idx` sont des entiers 16 bits
  petit-boutistes en base64. Une forme a 3 456 cases (12 mois × 3 types de jour × 96) et vaut 1 kWh sur l'année.
- Chaque centrale gagne `production` (rang dans `productions`) et `voisins` : `[{cle, distance_m}]`, **tous** ceux du cercle de 2 km.

- [ ] **Step 1: tests qui échouent.** `test_cle_stable_et_sans_siret` : même clé à deux exports, aucun nombre de 14 chiffres dans
  `voisins.json`. `test_courbes_relues` : décodées, elles rendent l'original à 1e-4 près et leur somme annuelle à 0,01 %.
  `test_tous_les_voisins` : la fiche en compte autant que `nb_consommateurs`.
- [ ] **Step 2:** `uv run pytest tests/test_app.py -q`. Expected : FAIL, fichiers absents.
- [ ] **Step 3:** `encoder(serie: np.ndarray) -> dict` et `cle_publique(ident: str) -> str` dans `app.py`. Une collision de clés
  lève `ValueError`.
- [ ] **Step 4: noms proposés.** `test_lieu_propose_jamais_confirme` : `nom` et `mention_nom` ne changent pas.
  `test_espace_public_ecarte` : une place, un quartier ou une zone industrielle n'est pas un occupant.
- [ ] **Step 5:** tests verts ; `app/donnees` reste sous 5 Mo, hors photos. Commit.

### Task 3: Moteur de calcul dans la page

**Files:** Create `app/moteur.js`, `tests/test_moteur.py`

**Interfaces:**
- Consumes `moteur.json`, `voisins.json`.
- Produces `Moteur(brut)` avec :
  - `partage(centrale, voisins) -> {total_kwh, autoconsommation, par: {cle: kwh}}`, au prorata des consommations. La part des besoins
    d'un voisin couverte est `par[cle] / kwh_an` ;
  - `ordre(centrale, voisins) -> [{cle, ajout_kwh, cumul_kwh}]`. `voisins` : `[{cle, forme, kwh_an, accord}]`.

- [ ] **Step 1: tests qui échouent.** `test_meme_partage_que_python` : les 103 centrales à 0,1 % près de `partage_kwh`.
  `test_ordre_ajoute_le_plus` : à chaque rang, aucun voisin restant n'ajoute plus (contrôle direct en Python sur 5 centrales).
  `test_ordre_finit_au_partage_total`. `test_accords_en_tete` : un voisin d'accord passe devant.
  `test_aucun_voisin` : total 0 et liste vide. `test_meme_ordre_que_l_essai` : au parking STVA d'Ambérieu, 12 voisins pour
  80 % avec les données d'avant la Task 1, figées dans le test.
- [ ] **Step 2:** `uv run pytest tests/test_moteur.py -q`. Expected : FAIL, module absent.
- [ ] **Step 3:** réaliser. L'ajout d'un voisin ne peut que baisser quand la liste grandit : garder la dernière valeur connue
  comme borne et ne recalculer que le premier de la file. À égalité, la confiance, puis la clé.
- [ ] **Step 4:** tests verts, et moins de 200 ms pour la centrale qui a le plus de voisins. Commit.

### Task 4: Affiner et rendre un verdict

**Files:** Create `app/affinage.js`, `tests/test_affinage.py` ; Modify `app/calculs.js`

**Interfaces:**
- Produces :
  - `lireNombre(texte) -> number | null` ;
  - `appliquer(centrale, voisins, corrections) -> {centrale, voisins, prix, disparus}`. Chaque voisin garde `depart` et porte
    `source` : « estimé », « mesuré » ou « confirmé par toi » ;
  - `verdict([bas, central, haut]) -> "interessant" | "creuser" | "non"` ;
  - `economie(kwh, prix) -> [bas, central, haut]`.
- Forme des corrections : `{fait: {cle: {kwh_an, nom, naf2}}, choix: {cle: {garde, etat}}, ajoutes: [...], prix: {...}}`.
  `etat` : `recruter`, `accord` ou `refus`. Les **faits** valent pour toutes les centrales, les **choix** pour une seule.

- [ ] **Step 1: tests qui échouent.** `test_lire_nombre` : « 1 250,5 » vaut 1250,5 ; « », « abc », « -3 » et 50 001 MWh sont refusés.
  `test_refus_sort_du_calcul`. `test_fait_vaut_partout`. `test_retour_au_depart` rend exactement l'estimation.
  `test_voisin_disparu_signale`. `test_verdict` : (-1, 5, 9) intéressant ; (-9, 0, 4) à creuser ; (-9, -5, 0) non.
  `test_economies_somment_au_total`.
- [ ] **Step 2:** lancer. Expected : FAIL, module absent.
- [ ] **Step 3:** réaliser. `Calculs.euros` accepte un partage recalculé. Un voisin ajouté à la main suit la courbe de son activité
  et porte « distance à vérifier ».
- [ ] **Step 4:** tests verts, dont tous les anciens. Commit.

### Task 5: Enregistrer les corrections

**Files:** Create `app/depot.js`, `tests/test_depot.py` ; Modify `app/garde.js`

**Interfaces:**
- Produces `Depot({collection, valider, lire, garder, change, ...})` avec `tout()`, `ecrire(id, valeur)`, `etat(id)`, `brancher(db)`,
  `reessayer()`. Même comportement que `garde.js` aujourd'hui : chaque écriture est datée et la plus récente gagne.
- Collections : `tri` (inchangée), `faits` (un document par voisin), `affinages` (un par centrale : choix, ajoutés, prix).

- [ ] **Step 1: tests qui échouent.** Reprendre pour `Depot` les cas de `tests/test_garde.py` : hors ligne, deux appareils, horloge en
  retard, refus de la base. Ajouter `test_document_invalide_ignore`.
- [ ] **Step 2:** lancer. Expected : FAIL, module absent.
- [ ] **Step 3:** sortir la mécanique de `garde.js`, qui devient un usage de `Depot`. `tests/test_garde.py` reste **inchangé** et vert.
- [ ] **Step 4:** tests verts. Commit.

### Task 6: Répartir les voisins dans la zone

**Files:** Modify `app/moteur.js`, `tests/test_moteur.py`

**Interfaces:** Produces `repartir(centrales, voisinsPar, verdicts) -> {par: {id: {total_kwh, voisins}}, attribue: {cle: id},
disputes: [{cle, centrales}]}`.

- [ ] **Step 1: tests qui échouent.** `test_un_voisin_une_centrale`. `test_accord_respecte` : un voisin d'accord avec une centrale n'est
  pas donné à une autre. `test_total_sous_la_somme` : le total de la zone ne dépasse jamais la somme des centrales seules.
  `test_verdict_avant_energie` : les centrales intéressantes sont servies avant les autres.
- [ ] **Step 2:** lancer. Expected : FAIL, fonction absente.
- [ ] **Step 3:** réaliser : accords d'abord, puis verdict, puis le couple centrale et voisin qui ajoute le plus.
- [ ] **Step 4:** tests verts, moins de 3 secondes sur les 103 centrales, sans figer la page (par morceaux). Commit.

### Task 7: Couches de la carte

**Files:** Create `src/prospection/terrains.py`, `src/prospection/fonds.py`, `app/couches.js`, `tests/test_terrains.py`,
`tests/test_fonds.py`, `tests/test_couches.py`, `donnees/document-cadre-01.csv` ; Modify `config.toml`, `src/prospection/run.py`,
`app/app.js`, `app/index.html`

**Interfaces:**
- `terrains.lire_document_cadre(texte: str) -> list[Parcelle]` (`insee, section, numero, surface_m2`), à partir du texte de l'arrêté.
- `terrains.regrouper(parcelles, distance_m=10) -> list[Terrain]` ; `terrains.friches(...)`, `terrains.parkings(...)`.
- Produces `terrains.json` : `[{type, nom, commune, surface_m2, statut, source, vu, d, x, y}]`, `type` : `cadre`, `friche`, `parking`.
- Produces `fonds/{colonne}-{ligne}.jpg` et `fonds.json` : `{pas_km, dalles: [{fichier, x0, y0, x1, y1}]}`.
- Produces `Couches({lire, garder})` avec `liste()`, `basculer(nom)`, `visible(nom)`, `opacite(v)`, `sous(x, y, objets)`.

- [ ] **Step 1: tests qui échouent.** `test_annexe_en_deux_colonnes` : 1 216 parcelles dans l'Ain, 185 dans la zone, 69,8 ha.
  `test_voisines_reunies`. `test_parcelle_introuvable_signalee` : 3 sur 185 aujourd'hui, comptées dans le rapport, jamais cachées.
  `test_surface_de_friche_invraisemblable` : au-dessus de 100 ha, « surface à vérifier ». `test_proprietaire_jamais_exporte`.
  `test_dalles_couvrent_la_zone` sans trou ni recouvrement. `test_couches_retenues`. `test_clic_prend_l_objet_du_dessus`.
- [ ] **Step 2:** lancer. Expected : FAIL, modules absents.
- [ ] **Step 3:** réaliser. Annexe enregistrée une fois en CSV, avec la référence de l'arrêté et sa date. Dalles de 5 km à 5 m par
  pixel, environ 70 fichiers et 11 Mo, téléchargées 4 à la fois et gardées sur le disque. La page ne charge que les dalles visibles.
- [ ] **Step 4: écran.** Bouton « Couches », groupes de la spec, légende, nombre, source et date. Curseur de transparence pour la photo.
  Mention « © IGN » visible quand la photo est affichée. Contraste des points contrôlé sur la photo, en clair et en sombre.
- [ ] **Step 5:** contrôle dans le navigateur local : déplacement fluide avec toutes les couches, aucune dalle manquante. Commit.

### Task 8: L'écran, choisir, voir, recruter, affiner

**Files:** Create `app/fiche.js` ; Modify `app/app.js`, `app/index.html` ; Test `tests/test_app.py`

**REQUIRED:** lire `~/.claude/regles/design.md`, puis le skill `apple-design`, avant d'écrire l'écran.

**Interfaces:** Consumes `Moteur`, `Affinage`, `Depot`. Produces `Fiche.ouvrir(centrale)` et `Fiche.rafraichir()`.

- [ ] **Step 1: entrée.** La recherche et la carte en premier. « Idées de centrales » ouvre le classement actuel. Une recherche sans
  résultat le dit et propose d'effacer.
- [ ] **Step 2: haut de fiche.** Phrase de verdict, énergie partagée et gain du producteur en grand, économie des voisins en petit,
  écart depuis l'estimation de départ, nombre de voisins confirmés.
- [ ] **Step 3: « Qui recruter ».** Une ligne par voisin, dans l'ordre : nom ou adresse, énergie ajoutée, part du potentiel atteinte,
  économie, part de ses besoins couverte, origine, état. Une ligne ouverte permet de corriger. Repère visible à 80 % du potentiel. Voisins sous 10 MWh repliés
  mais comptés. Mention « aussi à portée de N centrales ».
- [ ] **Step 4: ajouter un voisin, prix de cette centrale, revenir au départ** (avec annulation).
- [ ] **Step 5: le reste de la fiche,** en dessous : courbes, contrat, alertes, contacts du producteur repliés.
- [ ] **Step 6: contrôle dans le navigateur local,** 1280×800 clair et 375×812 sombre : corriger une consommation, refuser le premier
  voisin, tout retirer, recharger la page. Aucune erreur en console, clavier utilisable partout. Commit.

### Task 9: Claude, centrale et zone

**Files:** Modify `app/analyse.js`, `app/fiche.js`, `app/app.js` ; Test `tests/test_analyse.py`

**Interfaces:**
- Produces `faitsCentrale(etat)`, `faitsZone(repartition, centrales)`, `outils(app)` et `consigneNom(adresse, commune)`.
- Outils offerts à Claude pour une question libre : `voir_centrale(id)`, `simuler(id, {retirer, consommations, prix})`,
  `comparer(ids)`, `voir_zone()`. Ils lisent et simulent. **Aucun n'enregistre.**

- [ ] **Step 1: tests qui échouent.** `test_faits_corriges` : une consommation confirmée paraît comme telle.
  `test_chiffre_d_outil_accepte` : un chiffre rendu par un outil est gardé, un chiffre inventé est retiré.
  `test_simuler_n_enregistre_rien`. `test_nom_web` : sans source en https, la proposition est écartée ; le HTML reste du texte.
  `test_recherche_n_envoie_que_l_adresse`.
- [ ] **Step 2:** lancer. Expected : FAIL.
- [ ] **Step 3: centrale.** Réponse : qui recruter d'abord, pourquoi, ce qui joue contre, quoi vérifier avant d'y aller.
- [ ] **Step 4: zone.** Réponse : 5 centrales à travailler d'abord, voisins disputés, manques qui bloquent le plus, ordre conseillé.
- [ ] **Step 5: question libre,** avec les outils. La réponse montre les calculs lancés.
- [ ] **Step 6: nom d'un voisin,** avec `webSearch: true`, sans outils (les deux ne vont pas ensemble). Bouton caché si la recherche
  n'est pas disponible.
- [ ] **Step 7:** tests verts. Commit.

### Task 10: Relecture, app d'essai et recette

**Files:** Create `docs/recette/2026-12-lot-1.md`

- [ ] **Step 1:** toute la suite, fichiers lancés en parallèle. Expected : aucun échec.
- [ ] **Step 2:** relecture complète par l'agent `relecteur`, avec la section Review Focus. Chaque défaut important : test qui échoue,
  puis correction.
- [ ] **Step 3:** créer une **app d'essai privée**, « Prospection ACC, essai », avec `{db:{}, sample:{webSearch:true}}`. Y copier les 5
  centrales retenues et leurs contacts. L'app actuelle n'est pas touchée.
- [ ] **Step 4:** contrôler l'affichage en ligne. Claude ne peut pas cliquer sur cette page : la vraie réponse de Claude et la
  synchronisation entre deux appareils sont vérifiées par Florent.
- [ ] **Step 5:** recette avec Florent sur 3 centrales de son choix, d'après la réussite écrite dans la spec.
- [ ] **Step 6:** après son accord explicite, la nouvelle version remplace l'app actuelle à la même adresse.

## Hors de ce lot

Photo fine et positions (lot 2), 10 et 20 km (lot 3), analyse des terrains, friches et parkings (lot 4).
