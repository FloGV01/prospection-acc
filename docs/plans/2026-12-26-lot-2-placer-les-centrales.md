# Placer et ajouter des centrales, lot 2. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** placer sur une photo récente les 66 centrales dont on ne connaît que la commune, en ajouter de nouvelles, et corriger
leur production et leur contrat.

**Architecture:** le Mac prépare les photos, les emplacements possibles et les barèmes. La page garde les corrections de centrale
dans le même dépôt que celles des voisins, les pose par-dessus la fiche de départ, puis refait voisins, prix et verdict.
Un seul module, `app/implantation.js`, fabrique la centrale corrigée ; le reste de l'app la reçoit comme avant.

**Tech Stack:** Python 3.12, shapely, duckdb, pytest ; JavaScript sans dépendance, testé par `node -e` ; artefact Claude (`db`, `sample`).

**Spec:** `docs/specs/2026-12-25-recruter-autour-d-une-centrale.md`, paragraphes 2 bis, 4, 7, 7 bis et 11.

**Statut :** à valider par Florent. Rien n'est construit.

## Pour Florent : ce que tu auras à la fin

1. Sur une centrale « à localiser », un bouton **« Placer sur la photo »** ouvre sa commune en photo **2026**.
2. Des repères numérotés montrent les emplacements possibles, le plus probable en premier, avec la raison en quelques mots.
3. Tu touches un repère, ou l'endroit que tu reconnais, puis **« C'est ici »**. Voisins, prix et verdict se recalculent. Tu peux annuler.
4. Tu peux **ajouter une centrale** : un lieu, une puissance. Le reste est estimé et écrit comme tel.
5. Tu peux corriger la puissance, la production réelle, la date et le contrat d'une centrale.

## Ce que les essais du 26/12/2026 ont montré

| Constat | Conséquence |
|---|---|
| La photo IGN actuelle date d'août 2024 dans l'Ain. Au mieux **21 centrales sur 66** existaient déjà | Elle ne suffit pas |
| L'IGN diffuse une photo « express » **2026** en couleur, présente sur les 24 communes. Des ombrières de Saint-Vulbas y sont nettes et manquent en 2024 | On prend celle de 2026 |
| 43 des 66 centrales datent d'avant 2026, 23 de 2026. Jour de prise de vue 2026 non trouvé | Certaines des 23 peuvent encore manquer |
| À 1 m par pixel, on voit les rangées de panneaux. À 0,5 m, l'image pèse 3,5 fois plus | On garde 1 m |
| Les 24 communes entières : 509 carrés de 1 km, environ 80 Mo. Ceux qui ont un toit de 500 m² ou une détection : **186 carrés, environ 33 Mo** | On livre les 186. Ailleurs, la photo à 5 m reste |
| Tri strict par taille et date : 45 centrales sans aucun candidat. Tri élargi : **55 sur 66 ont au moins un emplacement possible**, 11 n'en ont pas | Tri élargi, et clic libre pour les 11 |
| Quatre centrales de Saint-Vulbas (1 500 à 2 200 kW) ont chacune 3 candidats seulement, en partie les mêmes | Proposer, jamais attribuer seul |
| L'IGN floute la centrale nucléaire du Bugey. Un indice satellite de 12 100 m² s'y trouve, taille voisine de « CNPE BUGEY PARKING NORD » | L'app dit « zone floutée » et montre l'indice |

## Deux livraisons

- **2a, placer** : Tasks 1 à 5, puis 8. C'est le plus utile : 13 des 25 centrales « intéressantes » sont à localiser.
- **2b, ajouter et corriger** : Tasks 6 et 7, puis 8 de nouveau.

Florent teste entre les deux.

## Global Constraints

- **Rien n'est enregistré sans un geste de Florent.** Une proposition reste une proposition, même quand elle est seule.
- Un emplacement satellite est « un indice, jamais une preuve ». Aucune détection n'ajoute de centrale.
- Chaque valeur porte son origine : estimée, registre ou confirmée par Florent. La fiche de départ reste visible et on y revient.
- Position mesurée à moins de 2 km : même règle que `perimetre.cercle_2km` (cercle de 2 km de diamètre, pas de 100 m).
- Les 5 règles de prix de `docs/prix-2026-12.md` ne changent pas. Claude ne calcule jamais un chiffre.
- Crédits visibles : « Photo © IGN, 2026 », OpenPVMapper (ODbL), earthpv (MIT, contours OpenStreetMap ODbL).
- Le flou des sites sensibles est laissé tel quel : aucune autre image n'est cherchée pour le lever.
- Aucun SIRET dans la page. Aucune correction, aucune photo dans git. Seuils dans `config.toml`.
- Français, tutoiement, sans tiret long. Pas de pastille à texte. Charte Zénith, clair et sombre, 1280×800 et 375×812.
- Tests JS par `node -e`. Tous les scripts partagent les mêmes noms : le test des noms en double doit rester vert.
- Commits locaux en français, jamais de `git push`.

## Review Focus

1. Position hors de la commune, ou hors de la zone : avertir dans le premier cas, refuser dans le second.
2. Centrale déplacée alors que des voisins étaient cochés : les choix restent, ceux qui sortent des 2 km sont signalés.
3. Puissance ou production vide, à 0, négative, écrite « 1 250,5 », ou 1 000 fois trop grande : refus clair ou lecture juste, jamais `NaN`.
4. Photo absente, réseau coupé ou zone floutée : le placement marche quand même sur le dessin de la carte.
5. Données régénérées après un placement : la position confirmée gagne ; une centrale sortie du registre est signalée.

## Structure des fichiers

| Fichier | Rôle |
|---|---|
| `config.toml` | source photo 2026, source earthpv, seuils des candidats |
| `src/prospection/fonds.py` | choisit les carrés utiles, télécharge à 1 m par pixel |
| `src/prospection/indices.py` (nouveau) | lit earthpv, réunit les sources, classe les emplacements possibles |
| `src/prospection/app.py` | exporte `detail.json`, `indices.json`, `baremes.json`, et tous les consommateurs de la zone |
| `app/implantation.js` (nouveau) | corrections de centrale, voisins à 2 km, centrale nouvelle ; aucun écran |
| `app/placer.js` (nouveau) | écran de placement |
| `app/affinage.js` | reconnaît les nouvelles lignes du dépôt |
| `app/couches.js`, `app/app.js`, `app/fiche.js` | couche « Indices », photo de détail, boutons |
| `app/analyse.js`, `app/zone.js` | Claude reçoit la centrale corrigée et l'origine de chaque valeur |

---

### Task 1: Les photos 2026 en détail

**Files:** Modify `config.toml`, `src/prospection/fonds.py`, `src/prospection/app.py` ; Test `tests/test_fonds.py`

**Interfaces:**
- Consumes `fonds.dalles(zone, origine, pas_km)`, `fonds.adresse(d, origine, m_par_pixel, source)`.
- Produces `fonds.utiles(dalles, points_km) -> list[dict]` : les carrés qui contiennent au moins un point.
- Produces `detail.json` : `{credit, edition, communes: {nom: [fichier…]}, dalles: [{fichier, x0, y0, x1, y1}]}` et `detail/{colonne}_{ligne}.jpg`.
- `config.toml` : `[sources.photo_detail]`, `couche = "ORTHOIMAGERY.ORTHOPHOTOS.RVB-EXPRESS.2026"`, `edition = 2026`, `dalle_km = 1`,
  `m_par_pixel = 1`, `toit_min_m2 = 500`.

- [ ] **Step 1: tests qui échouent.** `test_carre_sans_toit_ni_detection_ecarte`. `test_carre_a_cheval_sur_deux_communes` : listé dans les deux,
  téléchargé une fois. `test_image_vide_refusee` : une réponse blanche de l'IGN (moins de 6 Ko) n'est pas livrée et la commune est signalée.
  `test_les_deux_photos_ne_melangent_pas_leur_cache` : le nom de couche entre dans la clé du cache.
- [ ] **Step 2:** `uv run pytest -q tests/test_fonds.py`. Expected : FAIL, `utiles` absent.
- [ ] **Step 3:** réaliser. Toits : BD TOPO par commune, par pages de 5 000, `BBOX` en longitude puis latitude (l'ordre inverse rend 0 bâtiment).
- [ ] **Step 4:** tests verts, puis `uv run python -m prospection.run app`. Expected : environ 186 carrés, 25 à 45 Mo, 24 communes. Commit.

### Task 2: Les emplacements possibles

**Files:** Create `src/prospection/indices.py` ; Modify `config.toml`, `src/prospection/app.py` ; Test `tests/test_indices.py`

**Interfaces:**
- Consumes `localisation.regrouper(detections, 60)`, `donnees/brut/panneaux_01.json`, earthpv
  `releases/download/pv-polygons-2026-11-11/france_pv_polygons.parquet` lu par duckdb.
- Produces `indices.proposer(centrale, sites, prises) -> list[dict]` : `[{lat, lon, x, y, source, raison, kwc}]`, 8 au plus, classés.
- Produces `indices.json` : `{sites: [{x, y, source, kwc, vu}], propositions: {id_centrale: […]}}`. `source` : `toit`, `satellite`, `repere`.

- [ ] **Step 1: tests qui échouent.** `test_rapport_de_taille` : gardé de 0,4 à 2,5 fois la puissance, écarté au-delà.
  `test_vu_trop_tot_ecarte` : panneaux vus plus d'un an avant la mise en service. `test_site_deja_pris` : montré en dernier, avec « déjà attribué à … ».
  `test_doublon_des_deux_sources` : même site à moins de 60 m, une seule ligne, les deux sources citées. `test_repere_en_premier`.
  `test_raison_sans_chiffre_presente_comme_mesure` : « surface vue par satellite, environ 1 800 kWc ». `test_autre_commune_ecartee`.
- [ ] **Step 2:** lancer. Expected : FAIL, module absent.
- [ ] **Step 3:** réaliser. Surface satellite vers puissance : 0,15 kWc par m², dans `config.toml`, écrit « environ ».
- [ ] **Step 4: repères A à J.** Retrouver les 10 sites de la planche du 24/12/2026 (Parc du Cheval, DEPOUM01, LTSP, Allouis, Sigedi, Intermarché de
  Meximieux, SAMB, ASE, PPA Blyes, sans nom de Pérouges) et les écrire dans `donnees/reperes.csv` : `id_centrale,lat,lon,surete,raison`.
  Un site qui n'est pas retrouvé avec certitude n'est pas écrit, il est signalé.
- [ ] **Step 5:** tests verts, export. Expected : au moins 55 centrales sur 66 avec une proposition. Commit.

### Task 3: La centrale corrigée

**Files:** Create `app/implantation.js` ; Modify `app/affinage.js`, `src/prospection/app.py` ; Test `tests/test_implantation.py`

**Interfaces:**
- Produces `Implantation.voisins(x, y, consommateurs) -> [[cle, distance_m]…]`, portage de `perimetre.cercle_2km`.
- Produces `Implantation.appliquer(centrale, corrections, contexte) -> centrale`, même forme que dans `centrales.json`, plus
  `depart` (valeurs d'origine) et `origines` (`{position, kw, kwh_an, contrat, date_service}`).
- Lignes du dépôt `affinages` : `g_<id>_<champ>`, `champ` parmi `position`, `kw`, `kwh_an`, `date_service`, `contrat` ; `n_<cle>` pour une
  centrale ajoutée. `Affinage.depuisLignes` rend aussi `{implantations, ajoutees}`.
- `voisins.json` contient tous les consommateurs à moins de 2 km d'un point de la zone, au lieu des 858 à portée d'une centrale. Les clés ne changent pas.

- [ ] **Step 1: tests qui échouent.** `test_memes_voisins_que_python` : sur les 103 centrales, mêmes voisins ; tout écart, dû à l'arrondi au mètre, est listé et
  change l'énergie partagée de moins de 1 %. `test_centrale_non_corrigee_inchangee` : résultat identique à aujourd'hui, au chiffre près.
  `test_retour_au_depart`. `test_choix_gardes_apres_deplacement`. `test_anciennes_lignes_toujours_lues` : les 4 préfixes actuels, `f_`, `c_`, `a_`, `p_`.
  `test_ligne_illisible_ignoree`. `test_aucun_siret`. `test_hors_zone_refuse`.
- [ ] **Step 2:** lancer. Expected : FAIL, module absent.
- [ ] **Step 3:** réaliser. Dérogations 10 et 20 km d'une centrale déplacée : « à recalculer » (lot 3), jamais l'ancien chiffre.
- [ ] **Step 4:** suite complète verte. Commit.

### Task 4: L'écran « Placer sur la photo »

**Files:** Create `app/placer.js` ; Modify `app/couches.js`, `app/app.js`, `app/fiche.js`, `app/index.html` ; Test `tests/test_placer.py`, `tests/test_couches.py`

**REQUIRED:** lire `~/.claude/regles/design.md`, puis le skill `apple-design`, avant d'écrire l'écran.

**Interfaces:** Consumes `Implantation`, `detail.json`, `indices.json`, `Depot`. Produces `Placer.ouvrir(centrale)`, `Placer.fermer()`.

- [ ] **Step 1: tests qui échouent.** `test_ouvrir_n_enregistre_rien`. `test_toucher_un_repere_n_enregistre_rien` : seul « C'est ici » écrit une ligne.
  `test_hors_commune_avertit`. `test_annuler_remet_l_ancienne_position`. `test_photo_absente_garde_la_carte`. `test_nom_avec_html_affiche_comme_texte`.
- [ ] **Step 2:** lancer. Expected : FAIL.
- [ ] **Step 3: écran.** Commune cadrée, photo de détail chargée pour cette commune seulement, repères numérotés, liste courte à côté : numéro, taille
  estimée, raison. Toucher la carte pose un repère libre qu'on peut glisser. Boutons « C'est ici », « Aucun ne convient », « Annuler ».
  En tête : nom, puissance, date de mise en service, commune, et « Photo IGN 2026 ». Centrale de 2026 : « peut manquer sur la photo ».
- [ ] **Step 4: après « C'est ici »,** la fiche s'ouvre avec « position confirmée par toi », les voisins et le verdict, et un bouton « Annuler ».
  Un bouton « Centrale suivante » enchaîne, les plus puissantes d'abord.
- [ ] **Step 5: couche « Indices »,** masquée au départ, avec nombre, source et date. Un clic dit « indice, pas une centrale confirmée ».
- [ ] **Step 6:** contrôle visuel, Chromium et WebKit, 375, 861 et 1280 px, clair et sombre, clavier compris. Aucune erreur en console. Commit.

### Task 5: Le reste de l'app suit

**Files:** Modify `app/app.js`, `app/analyse.js`, `app/zone.js`, `app/outils.js` ; Test `tests/test_analyse.py`, `tests/test_app.py`

- [ ] **Step 1: tests qui échouent.** `test_centrale_placee_entre_dans_le_classement`. `test_repartition_de_zone_avec_la_nouvelle_position`.
  `test_claude_lit_position_confirmee` : l'origine est dite. `test_centrale_a_localiser_reste_douteuse` dans les faits envoyés à Claude.
- [ ] **Step 2:** lancer. Expected : FAIL. **Step 3:** réaliser. **Step 4:** suite verte. Commit. **Fin de la livraison 2a : Task 8.**

### Task 6: Production et contrat

**Files:** Modify `src/prospection/plancher.py`, `src/prospection/app.py`, `app/implantation.js`, `app/fiche.js` ; Test `tests/test_plancher.py`, `tests/test_implantation.py`

**Interfaces:** Produces `baremes.json` : `{tranches: ["100", "500", "plus"], mois: {"AAAA-MM": [prix, prix, prix]}}`, écrit par
`plancher.estimer`. La page lit cette table, elle ne recopie aucune règle. Contrats : `achat`, `complement`, `libre`, `inconnu`.

- [ ] **Step 1: tests qui échouent.** `test_bareme_identique_a_estimer` : chaque mois et chaque tranche. `test_puissance_corrigee_change_le_plancher` : 90 vers 120 kW.
  `test_production_reelle_remplace_l_estimation`. `test_production_invraisemblable` : au-dessus de 1 400 kWh par kW, « à vérifier », sans blocage.
  `test_vente_libre_demande_le_prix`. `test_complement_garde_les_deux_cas`. `test_laureat_garde_son_prix` tant que la puissance ne change pas.
- [ ] **Step 2:** lancer. Expected : FAIL. **Step 3:** réaliser, un groupe « Centrale » replié dans la fiche. **Step 4:** tests et contrôle visuel. Commit.

### Task 7: Ajouter une centrale

**Files:** Modify `app/implantation.js`, `app/placer.js`, `app/app.js`, `src/prospection/app.py` ; Test `tests/test_implantation.py`, `tests/test_placer.py`

**Interfaces:** Produces `Implantation.nouvelle({x, y, kw, nom, mise_en_service}, contexte) -> centrale`, identifiant `N` suivi de 8 lettres ou chiffres.
`moteur.json` gagne `rendements: [{lat, lon, inclinaison, azimut, kwh_par_kw}]`, dans l'ordre de `productions`.

- [ ] **Step 1: tests qui échouent.** `test_nouvelle_plein_sud_30_degres` : courbe de la maille la plus proche. `test_moins_de_36_kw_refuse` et `test_plus_de_5_mw_avertit`.
  `test_tout_est_marque_estime`. `test_nouvelle_dans_la_repartition_de_zone`. `test_supprimer_une_centrale_ajoutee` avec annulation.
- [ ] **Step 2:** lancer. Expected : FAIL. **Step 3:** réaliser, bouton « Ajouter une centrale » sur la carte. **Step 4:** tests et contrôle visuel. Commit.

### Task 8: Relecture et recette (après 2a, puis après 2b)

**Files:** Create `docs/recette/2026-12-lot-2.md`

- [ ] **Step 1:** toute la suite. Expected : aucun échec.
- [ ] **Step 2:** relecture complète par l'agent `relecteur`, avec la section Review Focus. Défaut important : test qui échoue, puis correction.
- [ ] **Step 3:** app d'essai privée, « Prospection ACC, essai ». Vérifier que les photos passent (environ 33 Mo de plus, limite d'envoi de 64 Mo). L'app actuelle n'est pas touchée.
- [ ] **Step 4:** recette avec Florent : placer 3 centrales, dont SPI ENERGIES, puis en annuler une.
- [ ] **Step 5:** après son accord explicite, mise à jour de l'app actuelle à la même adresse. Ses corrections, contacts et tri sont vérifiés avant et après.

## Choix de Claude, à corriger si besoin

- Photo 2026 seule, sans comparaison avec 2024 : la comparaison doublerait le poids.
- Huit emplacements proposés au plus par centrale.
- Une position confirmée vaut « confirmée par toi », même sans panneaux visibles.

## Hors de ce lot

10 et 20 km (lot 3), analyse des terrains, friches et parkings (lot 4), courbe de charge réelle, orientation des panneaux.
