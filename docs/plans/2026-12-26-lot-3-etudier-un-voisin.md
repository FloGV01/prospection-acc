# Étudier un voisin, lot 3. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** remplacer, voisin par voisin, le prix et la courbe estimés par sa vraie facture et sa vraie courbe, puis en tirer un
business plan simple de l'opération.

**Architecture:** tout se calcule dans la page. `facture.js` et `courbe.js` transforment ce que Florent apporte en deux valeurs que
le moteur connaît déjà : un prix payé et une forme de courbe. `bp.js` prolonge le bilan de l'année sur plusieurs années.

**Tech Stack:** JavaScript sans dépendance, testé par `node -e` depuis pytest ; Python 3.12 ; artefact Claude (`db`, `sample`).

**Spec:** `docs/specs/2026-12-25-recruter-autour-d-une-centrale.md`, paragraphes 4, 6, 11 et 11 bis.

**Statut :** validé par Florent le 26/12/2026, avec les 4 choix proposés. Qualification et contrat ajoutés à sa demande le même jour.

## Pour Florent : ce que tu auras à la fin

1. **3a, la facture.** Tu recopies 1 à 4 prix de la facture d'un voisin. L'app en tire le prix qu'il paie **aux heures de soleil**.
2. **3b, la courbe et le contrat.** Tu déposes le fichier Enedis d'un voisin ou de la centrale. La vraie courbe remplace l'estimation, avec
   un graphique face au soleil. Tu notes aussi le contrat du voisin : signature, fin, prix fixe ou indexé, volume minimum.
3. **3c, la qualification et le business plan.** Après le premier contact : une liste « Il manque » par centrale, puis un vrai business plan,
   seulement avec de vraies valeurs. Une vue simple en graphiques, la vue complète à dérouler, tous les réglages financiers en main.

Demandé par Florent le 26/12/2026 : prospecter avec des estimations, qualifier avec du vrai. Le business plan lit les fichiers de courbe
complets sur l'appareil et ne garde que les résultats. Réglages, dont le tarif réseau (TURPE) : recherches en cours, la livraison 3c sera
réécrite avec elles avant d'être construite.

Tu testes entre chaque livraison.

## Ce que les essais du 26/12/2026 ont montré

| Constat | Conséquence |
|---|---|
| Un prix payé faux de 20 €/MWh, chez le premier voisin seul, change la marge du producteur de **32 %** (médiane) et le verdict de **25 centrales sur 96** | La facture passe avant la courbe |
| Une consommation fausse de 30 % : 4 % en médiane, 27 % ou plus pour une centrale sur dix | Déjà corrigeable depuis le lot 1 |
| Sur 250 courbes publiques, la courbe type du bon métier se trompe de **18 à 20 % ou plus** sur l'énergie partagée une fois sur dix, et jusqu'à 2,7 fois trop | La vraie courbe reste utile pour les voisins qui comptent |
| Un résumé de la courbe (mois, type de jour, quart d'heure) se trompe de **moins de 8,3 %** neuf fois sur dix, plutôt en trop ; pire cas 39 % | Le résumé suffit pour prospecter. L'écart se mesure à l'import et s'affiche |
| 27 % du solaire tombe de novembre à mars, 69 % entre 11 h et 17 h | Le prix moyen de la facture n'est pas le bon : il faut le peser par le soleil |
| Se tromper d'une demi-heure sur l'horodatage : 1 à 3 % | Pas bloquant |

Limites : ces 250 courbes publiques d'Enedis sont fictives, réalistes mais pas réelles. Aucune vraie facture ni vraie courbe n'a été lue.

## Ce que disent les textes

| Point | Source | Conséquence |
|---|---|---|
| Fichier R63, CSV à point-virgule, 13 colonnes, puissance moyenne en W, pas de 5 min au-dessus de 36 kVA, 10 à 60 min en dessous | [Guide Enedis R6X, v2.0, 29/11/2023](https://www.enedis.fr/media/3751/download) | Format lu en premier |
| Le client peut télécharger 24 mois au moins de sa courbe (sites de plus de 36 kVA) | [Enedis-NMO-CF_015E, v2](https://www.enedis.fr/media/2128/download) | On demande 12 mois complets |
| Le tarif réseau réduit n'existe que si **tous** les participants sont derrière le même poste HTA/BT | [Enedis-MOP-CF_081E, 15/09/2025](https://enedis.fr/media/2910/download) | Aucune économie de réseau comptée |
| Participer coûte un peu plus de gestion au voisin : 132 € par an en HTA, 66 € en BT au-dessus de 36 kVA, 5 € en dessous | [CRE, délibération 2026-105](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260521_2026-105_Evolution_TURPE_7_HTA-BT.pdf), écart entre les deux grilles de gestion, Rf inclus | À retirer de son économie |
| L'énergie partagée devient le minimum entre production et consommation, quelle que soit la clé | [CRE, avis 2026-88](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260416_2026-88_Avis_projet_decret_ACC.pdf) sur le projet ; décret du 26/06/2026 et date du 01/07/2027 pour toutes les opérations d'après [photovoltaique.info](https://www.photovoltaique.info/fr/actualites/detail/autoconsommation-collective-modification-de-la-convention-enedis/), texte final non lu | C'est déjà notre calcul. Une autre clé change qui reçoit, pas le total |

## Retiré du lot, avec la raison

- **Comparer les clés de répartition** : le total ne change pas. Utile au montage du contrat, pas pour prospecter.
- **Plus de courbes types par activité** : même avec le bon métier, l'écart reste de 18 à 20 % une fois sur dix.
- **Lire un fichier Excel, un PDF ou le JSON d'Enedis** : l'app demandera le CSV.

## Les 4 choix de Florent

| | Proposé dans ce plan | L'autre voie |
|---|---|---|
| 1. Garder la courbe | Le résumé seul. Le fichier reste sur l'appareil, le numéro de compteur n'est jamais gardé | La courbe entière : exacte, mais dit ce que l'entreprise consomme tel jour à telle heure |
| 2. Lire la facture | Florent recopie les prix | Claude lit une photo : plus rapide, mais la facture part chez Claude et un chiffre peut être mal lu |
| 3. Cercle de 2 km | Placer le cercle pour garder d'abord les voisins déjà d'accord | Garder la règle actuelle, le plus de consommation : meilleur potentiel, mais un accord obtenu peut sortir du cercle |
| 4. Business plan | À l'écran | Aussi en Excel : à envoyer, mais deux versions des chiffres à tenir |

Une autre réponse au choix 1 change la Task 5, au choix 2 ajoute une tâche, au choix 3 retire la Task 1, au choix 4 ajoute une tâche.

## Global Constraints

- **Aucune courbe sans accord écrit de son titulaire**, voisin ou producteur. L'import reste fermé tant que Florent n'a pas coché l'accord et mis sa date.
- Courbes et factures : dans la base privée de l'app, jamais dans git. Une courbe n'est jamais envoyée à Claude, il ne reçoit que les résultats. Une facture peut l'être depuis le 26/12/2026 (décision de Florent) : seulement si l'accord écrit du voisin prévoit cette lecture, et sans garder le fichier.
- Le numéro de compteur (PRM) n'est ni affiché en entier, ni gardé.
- Chaque valeur porte son origine : estimée, mesurée ou confirmée. L'estimation de départ reste visible et on y revient.
- Les 5 règles de prix de `docs/prix-2026-12.md` ne changent pas. Euros en fourchette. Claude ne calcule jamais un chiffre.
- Tarifs et seuils dans `config.toml`, avec source et date.
- Tests avec des fichiers inventés. Aucune donnée réelle.
- Français, tutoiement, sans tiret long. Pas de pastille à texte. Charte Zénith, clair et sombre, 1280×800 et 375×812.
- Commits locaux en français, jamais de `git push`.

## Review Focus

1. Production déposée chez un voisin, consommation chez la centrale, VAr, plusieurs compteurs : refus clair, ou choix du compteur. Jamais une addition cachée.
2. Changement d'heure, trous, points estimés, doublons, pas mélangés : l'énergie de l'année reste juste, les trous sont dits.
3. Facture en c€/kWh, €/kWh ou €/MWh, avec virgule : bonne lecture ou refus, jamais un prix 10 ou 1 000 fois faux.
4. Moins de 12 mois, ou courbe à zéro l'été : pas de « mesuré » sans un an complet.
5. Voisin partagé par plusieurs centrales, ou données régénérées : facture et courbe suivent le voisin ; s'il disparaît, c'est signalé.

## Structure des fichiers

| Fichier | Rôle |
|---|---|
| `app/facture.js` (nouveau) | prix payé aux heures de soleil ; aucun écran |
| `app/courbe.js` (nouveau) | lit le fichier, contrôle, résume ; aucun écran |
| `app/bp.js` (nouveau) | prolonge le bilan sur plusieurs années ; aucun écran |
| `app/moteur.js` | accepte la forme mesurée d'un voisin |
| `app/affinage.js`, `app/prix.js` | utilisent la facture, la courbe et les frais de gestion du voisin |
| `app/fiche.js`, `app/schemas.js`, `app/app.js`, `app/index.html` | saisie, graphiques, page du business plan |
| `app/analyse.js` | dit à Claude ce qui est mesuré |
| `app/implantation.js`, `src/prospection/perimetre.py` | cercle qui garde les accords |

---

## Livraison 3a : la facture

### Task 1: Le cercle garde les voisins d'accord

**Files:** Modify `app/implantation.js`, `src/prospection/perimetre.py`, `app/app.js` ; Test `tests/test_implantation.py`, `tests/test_perimetre.py`

**Interfaces:** Produces `cercle_2km(centrale, consos, accords=frozenset())` et son portage JS avec `accords: Set<cle>`. Sans accord, résultat inchangé.

- [x] Test : deux groupes de voisins opposés, le plus petit contient un accord ; le cercle retenu contient l'accord.
- [x] Test : deux accords incompatibles ; le cercle garde celui qui consomme le plus, l'autre est signalé par le message existant.
- [x] Test : sans accord, mêmes voisins qu'avant sur les 103 centrales, en Python et en JS.
- [x] Voir les tests échouer, coder (comparer d'abord la consommation d'accord, puis la consommation totale), voir passer, commit.

### Task 2: Le prix payé aux heures de soleil

**Files:** Create `app/facture.js` ; Modify `config.toml`, `src/prospection/app.py` ; Test `tests/test_facture.py`

**Interfaces:** Produces
- `Facture.lire(f) -> { prix: { unique } | { hph, hch, hpe, hce }, creuses: [[debut, fin]…], date } | null`, prix en €/MWh ;
- `Facture.auSoleil(M, centrale, voisin, facture) -> { paye, parts: { hph, hch, hpe, hce } }`, pesé par le minimum, à chaque quart d'heure, entre la production et la consommation de ce voisin seul.

Hiver : novembre à mars. Heures creuses : 22 h à 6 h par défaut, modifiables, y compris l'après-midi.

- [x] Test : quatre prix égaux à 100 donnent `paye` = 100 à 0,01 près, et `parts` fait 1.
- [x] Test : heures creuses de 12 h à 16 h, moins chères ; `paye` baisse par rapport à 22 h à 6 h.
- [x] Test : un seul prix donné, il est rendu tel quel. Prix absent, négatif ou au-dessus de `PRIX.paye` : `null`.
- [x] Voir échouer, coder, voir passer, commit.

### Task 3: La facture dans le calcul

**Files:** Modify `app/affinage.js`, `app/prix.js`, `config.toml` ; Test `tests/test_affinage.py`, `tests/test_prix.py`

**Interfaces:** Consumes `Facture.auSoleil`. Produces la ligne de dépôt `f_<cle>_facture`, `voisin.facture`, et `Prix.gestion(kwh_an, base) -> €/an` (5, 66 ou 132 selon la puissance estimée).

Une facture l'emporte sur le prix saisi à la main. La gestion se retire de l'économie du voisin, pas du gain du producteur.

- [x] Test : la même facture donne un `paye` différent pour deux centrales de production différente.
- [x] Test : effacer la facture ramène au prix saisi, puis à l'estimation.
- [x] Test : l'économie d'un voisin en HTA baisse de 132 € par an, le gain du producteur ne bouge pas.
- [x] Voir échouer, coder, voir passer, commit.

### Task 4: L'écran de la facture

**Files:** Modify `app/fiche.js`, `app/index.html`, `app/analyse.js` ; Test `tests/test_app.py`, `tests/test_analyse.py`

Dans la fiche du voisin, « J'ai sa facture » déplie : un prix ou quatre, l'unité lue sur la facture, les heures creuses, la date.
Dessous, une barre montre la part du solaire dans chaque tranche, puis le prix retenu.

- [x] Test : « 0,115 » en €/kWh, « 11,5 » en c€/kWh et « 115 » en €/MWh donnent le même prix.
- [x] Test : les faits remis à Claude disent « prix lu sur sa facture du … », sans les lignes de la facture.
- [x] Parcours écran : Chromium et WebKit, 1280 et 375, clair et sombre, sans erreur console. Commit, recette, app d'essai.

---

## Livraison 3b : la courbe

### Task 5: Lire et résumer un fichier Enedis

**Files:** Create `app/courbe.js`, `tests/fixtures/r63_*.csv` (inventés) ; Test `tests/test_courbe.py`

**Interfaces:** Produces
- `Courbe.lire(texte, attendu) -> { compteurs: [{ fin_prm, grandeur, points, unite }] } | { refus }`, `attendu` = `"CONS"` ou `"PROD"` ;
- `Courbe.etudier(points, unite) -> { quarts, debut, fin, kwh_an, manquants, estimes } | { refus }` ;
- `Courbe.resumer(etude, attendu) -> { forme, kwh_an, debut, fin, manquants, estimes }` : `forme` = 3 456 entiers de 16 bits en base64 pour
  une consommation (mois, type de jour, quart d'heure), 1 152 pour une production (mois, quart d'heure) ;
- `Courbe.aligner(etude, annee) -> Float64Array` : la courbe entière posée sur l'année du calcul, au même jour de la semaine.

Formats : R63 (13 colonnes de l'en-tête officiel) et CSV simple à deux colonnes, date et puissance, dont Florent confirme l'unité.
Les 12 mois jusqu'au dernier jour complet servent, donc un fichier « de date à date » passe. Un trou prend la moyenne de sa case. Au-delà de 5 % de points manquants, refus expliqué.

- [x] Test : pas de 5, 10, 15, 30 et 60 min d'une même puissance constante de 10 kW donnent 87 600 kWh par an.
- [x] Test : les jours de changement d'heure gardent 23 h et 25 h d'énergie.
- [x] Test : refus pour la mauvaise grandeur, `VAr`, moins de 12 mois, fichier vide, Excel renommé en CSV. Chaque refus dit quoi faire.
- [x] Test : deux compteurs dans le fichier donnent deux entrées ; aucune sortie ne contient un PRM entier.
- [x] Voir échouer, coder, voir passer, commit.

### Task 6: La courbe dans le calcul

**Files:** Modify `app/moteur.js`, `app/affinage.js`, `app/app.js` ; Test `tests/test_moteur.py`, `tests/test_affinage.py`, `tests/test_depot.py`

**Interfaces:** Consumes `Courbe.resumer`. Produces `M.ajouter(forme) -> clé de courbe`, et la ligne de dépôt `f_<voisin>_courbe` :
`{ forme, kwh_an, debut, fin, manquants, estimes, ecart, accord_le }`, environ 10 Ko, sous la limite de 256 Ko. Dans la collection des
corrections plutôt qu'à part : « Annuler », « Revenir à l'estimation » et l'enregistrement marchent déjà. Pour la centrale : `g_<centrale>_courbe`.
Sa courbe garde les nuages de l'année type et prend le profil et le total mesurés, mois par mois et quart d'heure par quart d'heure.

`ecart` compare, à l'import, l'énergie partagée avec la courbe entière et avec le résumé, pour la centrale ouverte.

- [x] Test : une courbe égale à une courbe type donne le même partage qu'elle, à 0,1 % près.
- [x] Test : la courbe change la forme et la consommation, avec la source « mesuré sur sa courbe », pour toutes les centrales à portée.
- [x] Test : la retirer écrase les valeurs dans la base et dans la copie du navigateur, puis l'estimation revient.
- [x] Test : un document abîmé est ignoré.
- [x] Test : la courbe de la centrale change sa production et son profil, sans toucher aux nuages. Commit.

### Task 7: L'écran de la courbe

**Files:** Modify `app/fiche.js`, `app/schemas.js`, `app/index.html`, `app/analyse.js` ; Test `tests/test_schemas.py`, `tests/test_analyse.py`

1. « J'ai son accord écrit », avec la date. 2. Déposer le fichier. 3. Vérifier période, consommation et trous. 4. « Utiliser cette courbe ».
Le graphique montre une journée type, été et hiver, sa consommation face au solaire. Un lien « Comment l'obtenir » donne les étapes Enedis.

- [x] Test : le bouton de dépôt reste désactivé sans accord ni date.
- [x] Test : les faits remis à Claude ne contiennent ni forme, ni PRM.
- [x] Parcours écran comme en Task 4, avec un fichier inventé de 105 120 points lu en moins de 2 secondes. Commit, recette, app d'essai.

### Task 7 bis: Le contrat du voisin

**Files:** Modify `app/contrat.js`, `app/affinage.js`, `app/schemas.js`, `app/fiche.js`, `app/analyse.js`, `config.toml` ; Test `tests/test_contrat.py`, `tests/test_affinage.py`

Ligne `f_<voisin>_contrat` : `{ signature, fin, sorte: "fixe" | "indexe", minimum: true | false }`, chaque champ facultatif.
Sans facture, une signature de 2025 prend le bas de la fourchette, une signature depuis octobre 2026 le haut. Sinon, rien ne change.

- [x] Test : signé en 2025, signé en décembre 2026, signé en 2023, sans date. La facture l'emporte toujours.
- [x] Test : une fin avant la signature est refusée. Commit.

---

## Livraison 3c : le vrai business plan

Fond et sources : `docs/bp-2026-12.md`. Fait le 26/12/2026 ; les réglages sont dans `bp.js` et `config.toml`, sans fichier `hypotheses.js`.

**Ce que Florent aura**
1. Sur la fiche d'une centrale, un bouton « Business plan ». Tant qu'une valeur manque, il montre la liste « Il manque ».
2. Une vue simple : une phrase, quatre chiffres, deux graphiques, trois points à confirmer.
3. « Tout voir » déroule la vue complète : réglages, année par année, chaque voisin, ce qui change tout, les scénarios.

### Task 8: Les réglages financiers

**Files:** Create `app/hypotheses.js` ; Modify `config.toml` (`[bp]`), `src/prospection/app.py`, `app/affinage.js`, `app/prix.js` ; Test `tests/test_hypotheses.py`

**Interfaces:** Produces
- `Hypotheses.LISTE -> [{ cle, groupe, nom, unite, bas, central, haut, source, date, preuve: "texte"|"vendeur"|"supposé", mauvais: "bas"|"haut" }]`
- `Hypotheses.lire(reglages, corrections, centrale_id) -> { cle: [bas, central, haut] }` : une valeur tapée par Florent remplace les trois.
- `Affinage.ligne.bp(id, cle) -> "b_" + id + "_" + cle` ; `id` = `tous` pour un réglage commun à toutes les centrales.

Groupes : Réseau et taxes (évolution du TURPE, marche de 2029, option ACC même poste, taxe sur les kWh partagés, évolution de la taxe) ;
Marché (prix 2027, 2028, 2029, 2030 et après, prix capté solaire) ; Contrats (prix ACC, indexation ACC, indexation du tarif, durée ferme) ;
Frais (montage, frais fixes, logiciel par compteur, gestion au kWh) ; Risques (départs, impayés, baisse de production) ; Finance (actualisation, horizon, impôt).
Valeurs : tableaux des § 6 et § 7 des deux recherches. Deux interrupteurs séparés, « article 68 » et « article 165 ».

- [ ] Test : article 68 allumé, la taxe évitée vaut 0 partout et le classement donne 2 / 21 / 80 ; éteint, 3 / 37 / 63.
- [ ] Test : une valeur tapée pour une centrale l'emporte sur la commune, qui l'emporte sur la source ; la vider revient en arrière.
- [ ] Test : chaque réglage a une source, une date et son niveau de preuve ; `bas <= central <= haut`.
- [ ] Voir échouer, coder, voir passer, commit.

### Task 9: « Il manque »

**Files:** Create `app/bp.js` ; Test `tests/test_bp.py`

**Interfaces:** Produces `Bp.manque(centrale, voisins) -> [{ qui, quoi, bloquant: bool }]`.

Bloquant, producteur : courbe de production, prix, indexation et fin de son contrat, écrit de l'acheteur sur la participation (et sur le complément gardé au-dessus de 500 kW).
Bloquant, chaque voisin d'accord : accord daté, facture, courbe, fin de contrat, volume minimum. Bloquant, opération : devis des frais de gestion.
Seuls les voisins « d'accord » entrent dans le business plan.

- [ ] Test : dossier complet, liste vide. Chaque valeur retirée une à une donne exactement une ligne.
- [ ] Test : aucun voisin d'accord, une seule ligne « Il faut au moins un voisin d'accord ».
- [ ] Test : un voisin « à recruter » avec toutes ses valeurs n'entre pas. Commit.

### Task 10: Le calcul, année par année

**Files:** Modify `app/bp.js` ; Test `tests/test_bp.py`

**Interfaces:** Consumes `Hypotheses.lire`, `Affinage.calculer`, `M.partage`, `M.poser`. Produces
`Bp.calculer(M, centrale, voisins, hypotheses) -> { annees: [{ annee, partage_kwh, sans, avec, frais, impayes, gain, cumul }], van: { ferme, dix }, retour_ans, plancher, plafond, minimum_voisins, voisins: [{ cle, avant, apres, gain }], bascules: [{ cle, bas, haut }] }`, euros en `[bas, central, haut]`.

Énergie avec les fichiers complets s'ils sont redéposés pendant la visite, sinon avec les résumés, et l'écart est dit.
Un voisin quitte son contrat à sa date de fin, puis suit le prix de marché. Même chose pour le producteur.

- [ ] Test : sans évolution ni départ, l'année 1 égale le bilan de la fiche au centime, et dix ans font dix fois l'année 1 moins le montage.
- [ ] Test : l'exemple du § 1.5 de la recherche (600 MWh, 95 contre 80 €/MWh, 8 000 € de montage, 12 voisins) donne 6 780 €/an, 15 765 € sur 4 ans et 43 105 € sur 10 ans.
- [ ] Test : ce que paient les voisins égale ce que touche le producteur, à chaque année.
- [ ] Test : le contrat du producteur finit la 4e année, son plancher change la 5e. Le plus gros voisin part en année 2 : l'énergie est recalculée, pas retranchée.
- [ ] Test : `bascules` est trié par effet et respecte le sens de `mauvais`. Commit.

### Task 11: La vue simple

**Files:** Modify `app/fiche.js`, `app/schemas.js`, `app/index.html` ; Test `tests/test_schemas.py`

Phrase, quatre chiffres (gain net par an, économie moyenne des voisins, retour du montage, nombre minimal de voisins), gain cumulé avec sa bande, barre plancher / prix / plafond, trois points à confirmer. Euros arrondis à la centaine.

- [ ] Test : la bande et la ligne ont la même échelle ; un gain négatif passe sous le trait de zéro.
- [ ] Test : plancher au-dessus du plafond, la phrase dit qu'il n'y a pas de prix possible. Commit.

### Task 12: La vue complète

**Files:** Modify `app/fiche.js`, `app/schemas.js`, `app/index.html` ; Test `tests/test_schemas.py`

Déroulée sous la vue simple : réglages par groupe avec bas, central, haut, source et niveau de preuve ; tableau année par année ; barres par voisin ; « ce qui change tout » (une barre par réglage, triées) ; scénarios départ du plus gros voisin, marché bas, articles 68 et 165.

- [ ] Test : changer un réglage recalcule sans fermer la vue ni perdre le curseur.
- [ ] Parcours écran, 1280 et 375, clair et sombre, Chromium et WebKit. Commit.

### Task 13: Claude, relecture et recette

**Files:** Modify `app/analyse.js`, `docs/recette/2026-12-lot-3.md` ; Test `tests/test_analyse.py`

- [ ] Test : Claude reçoit les totaux et les réglages, et tout chiffre absent des faits est retiré de sa réponse.
- [ ] Suite complète, relecture indépendante de tout le lot, recette, app d'essai.
