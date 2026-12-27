# Mes projets. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** enregistrer plusieurs projets de boucle par centrale, les rouvrir, les dupliquer, les comparer et les exporter, sans rien garder d'utile sur le Mac.

**Architecture:** un projet est une vue posée sur une centrale. Ce que Florent apprend (vraie consommation, facture, accord, voisin ajouté,
position) reste commun ; ce qu'il choisit (voisins écartés, prix, réglages du business plan) est propre au projet. Tout passe par
`depot.js`, dans la collection `affinages`, avec des lignes portées par le projet au lieu de la centrale.

**Tech Stack:** JavaScript sans dépendance, testé par `node -e` depuis pytest ; artefact Claude (`db`, `downloads`).

**Spec:** `docs/specs/2026-12-25-recruter-autour-d-une-centrale.md`, et la demande de Florent du 27/12/2026 : « enregistrer des projets de boucles. Le tout sur le cloud ».

**Statut :** validé par Florent le 27/12/2026 (« Oui aux 3 »), avec trois idées en plus : barre des MWh, projets rangés par étape, « Et si ».

**Cible retenue :** les propriétaires de centrales déjà en service.

## Pour Florent : ce que tu auras

1. **Livraison A, enregistrer.** Un bouton « Enregistrer comme projet » dans la fiche. Une liste « Mes projets » à l'accueil : nom, centrale, étape,
   verdict, gain. Ouvrir, renommer, dupliquer, archiver, noter.
2. **Livraison B, comparer et sortir.** Deux ou trois projets côte à côte, et un fichier pour garder ou reprendre un projet ailleurs.

```
Mes projets                                    Lagnieu 2 405 kW
┌──────────────────────────────────────┐       ┌──────────────────────────────────────┐
│ Lagnieu, prudent                     │       │ Projet : Lagnieu, prudent         ▾  │
│ Lagnieu 2 405 kW, contact pris       │  ->   │ Contact pris, enregistré             │
│ ● À creuser            … € par an    │       │ [ Recruter ] [ Prix et BP ] [ Centr… │
└──────────────────────────────────────┘       └──────────────────────────────────────┘
```

## Les 4 choix de Florent

| | Proposé dans ce plan | L'autre voie |
|---|---|---|
| 1. Accords et vraies valeurs | Communs à tous les projets : un « oui » noté une fois vaut partout | Propres à chaque projet : liberté totale, mais tout est à ressaisir et deux projets peuvent se contredire |
| 2. Centrales par projet | Une seule. Le calcul actuel n'en partage qu'une à la fois | Plusieurs : plus proche de certaines boucles, mais le moteur de partage est à reprendre. Lot à part |
| 3. Étapes | Idée, contact pris, en qualification, prêt à présenter, abandonné | Une autre liste |
| 4. Hébergement | La base privée de l'app, sur les serveurs d'Anthropic | Un site Green01 hébergé en France ou en Europe : plus long, à faire si un client ou l'associé doit y entrer |

## Où sont les données

| Donnée | Lieu | Vérifié |
|---|---|---|
| Projets, tri, contacts, accords, factures recopiées, résumés de courbe | Base de l'app, privée, sur les serveurs d'Anthropic | 11 documents sur 25 000, 10 Ko sur 100 Mo (27/12/2026) |
| Pays de stockage | États-Unis pour les offres commerciales, [article du 15/06/2026](https://privacy.claude.com/en/articles/7996890-where-are-your-servers-located). **Non précisé pour les offres particulières** | Page lue le 27/12/2026 |
| Fichiers de courbe et de facture d'origine | Appareil de Florent, jamais gardés par l'app | Règle du lot 3 |
| Code, réglages, tarifs, noms confirmés | Mac, puis GitHub privé quand Florent le demande | 8,3 Mo, 104 commits, ni secret ni vraie coordonnée trouvés |
| Sources publiques et données préparées | Mac, jamais versionnées, à retélécharger avec `run.py` | `.gitignore` |

## Précisions prises en construisant

- La fin du contrat du producteur et l'accord de son acheteur sont des faits : ils restent communs. La date de démarrage est un choix : elle suit le projet.
- Le repère d'un projet suit les changements que Florent y fait. L'écart ne parle donc que de ce qui a bougé ailleurs : données, autre projet, prix généraux.
- Supprimer une centrale ajoutée garde ses projets : la liste dit que la centrale n'existe plus, « Annuler » la remet.

## Global Constraints

- L'outil prépare une boucle, il ne la gère pas : ni convention, ni clés de répartition, ni facturation, ni suivi mensuel.
- Rien n'est enregistré sans geste. Ce que Florent a déjà saisi reste valable et devient la « version de travail » de la centrale.
- On n'efface jamais une ligne : on écrit « plus rien » par-dessus (règle de `depot.js`). Un projet s'archive ou se supprime (demande de Florent, 27/12/2026) ; les deux s'annulent tant que la page reste ouverte.
- Un voisin ne peut être que dans une opération à la fois : seuls les accords communs comptent, jamais ceux déduits d'un projet.
- Chaque valeur garde son origine. Claude ne calcule jamais un chiffre.
- Ni numéro de compteur, ni courbe entière, dans la base comme dans le fichier exporté.
- Français, tutoiement, sans tiret long. Pas de pastille à texte. Charte Zénith, clair et sombre, 1280×800 et 375×812.
- Essai d'abord sur « Prospection ACC, essai ». L'app officielle seulement avec l'accord de Florent.

## Review Focus

- Un projet ouvert sur le téléphone et modifié sur le Mac : la dernière modification de chaque ligne gagne, l'autre appareil l'affiche.
- Les données publiques sont régénérées et un voisin du projet disparaît : le projet s'ouvre, le dit, et montre l'écart avec les chiffres enregistrés.
- Un voisin donne son accord après la création du projet : il y apparaît d'accord, sauf si le projet l'a écarté.
- Une base sans projet, ou injoignable : la liste le dit et la version de travail marche comme avant.
- Un fichier importé abîmé, trop gros ou d'une autre version : refusé avec une phrase claire, rien n'est écrit.

## Livraison A

### Task 1: `app/projets.js`, les règles sans écran

**Files:** Create `app/projets.js`, `tests/test_projets.py`. Modify `app/affinage.js` (`FORME`, `depuisLignes`), `tests/test_affinage.py`.

**Interfaces, produites :**
- Identifiant : `P` et 8 lettres ou chiffres. Lignes : `j_<projet>_<champ>` avec `nom|centrale|etape|note|archive|repere`, `c_<projet>_<voisin>` (« retire » seulement), `p_<projet>_<prix>`, `b_<projet>_<réglage>`.
- `Affinage.depuisLignes(lignes)` renvoie en plus `projets: { P…: { nom, centrale, etape, note, archive, repere, choix, prix, bp } }`. Aucune ligne de projet n'entre dans `affinages` ni `bp`.
- `Projets.creer(id, { nom, centrale }, affinage, bp, repere)` → lignes à écrire. `Projets.dupliquer(id, projet, nom)` → lignes.
- `Projets.vue(affinage, projet)` → `{ choix, ajoutes, prix }` pour `Affinage.calculer` : accords, refus et ajouts communs, puis écartés et prix du projet.
- `Projets.repere(e, jour)` → `{ le, verdict, kwh, gain: [bas, milieu, haut], voisins }`. `Projets.ecart(repere, e)` → `null` ou les champs qui ont changé.

- [ ] Tests d'abord, vus rouges :
  - `test_un_projet_ne_touche_pas_la_version_de_travail` : créer un projet, changer son prix de vente, `affinages[centrale]` est identique avant et après.
  - `test_un_accord_commun_apparait_dans_tous_les_projets` et `test_un_voisin_ecarte_du_projet_reste_d_accord_ailleurs`.
  - `test_un_projet_n_engage_personne` : `Affinage.engagements` ignore les projets.
  - `test_dupliquer_puis_changer_un_prix_laisse_l_original`.
  - `test_une_ligne_abimee_est_ignoree` : étape inconnue, nom vide ou de plus de 120 caractères, note de plus de 2 000 caractères.
  - `test_l_ecart_se_dit_quand_les_donnees_changent` : verdict ou gain différent du repère → champs listés ; identique → `null`.
- [ ] Code, tests verts, commit.

### Task 2: la fiche travaille sur le projet ouvert

**Files:** Modify `app/app.js`, `app/fiche.js`, `app/assistant.js`, `tests/test_projets.py`.

**Interfaces, produites :** `app.projet` (identifiant ouvert ou `null`), `app.affinage(c)` et `app.portee_ecriture(c)` : seules entrées pour lire l'affinage d'une centrale et savoir où écrire un choix, un prix ou un réglage.

- [ ] Test : plus aucun `app.affinages[c.id]` ni `ligne.prix(c.id` direct dans `fiche.js` (même contrôle de texte que `tests/test_onglets.py`).
- [ ] Remplacer les accès directs. « Accord » et « Refuse » écrivent toujours sur la centrale ; « Retiré », les prix et le business plan sur le projet ouvert.
- [ ] La liste et la carte gardent la version de travail. « Revenir au départ » n'efface que le projet quand il y en a un d'ouvert.
- [ ] Suite entière verte, commit.

### Task 3: l'écran

**Files:** Modify `app/index.html`, `app/fiche.js`, `app/app.js`. Test : parcours dans `S/bugs`, 1280×800 et 375×812, clair et sombre.

- [ ] En-tête de fiche : nom du projet ouvert, menu (enregistrer comme projet, changer, renommer, dupliquer, archiver, revenir à la version de travail).
- [ ] Accueil : vue « Mes projets », triée par date, étape et verdict en texte, archives repliées, état vide avec la marche à suivre.
- [ ] Quand les chiffres ont bougé depuis l'enregistrement : « Les données ont changé : 12 400 € devient 11 900 € », avec un bouton pour prendre les nouveaux.
- [ ] Parcours : créer, fermer, recharger, rouvrir, dupliquer, archiver, avec une base simulée. Commit.

### Task 3 bis: barre des MWh et « Et si »

**Files:** Modify `app/suivi.js`, `app/schemas.js`, `app/bp.js`, `app/plan.js`, `app/fiche.js`. Tests `tests/test_suivi.py`, `tests/test_bp.py`, `tests/test_plan.py`.

- [ ] `Suivi.avancement(e, suivis, auj)` → kWh `{ total, accord, relancer, discussion, refus, reste }`, chaque voisin compté une fois. Refus noté à un appel : dit à part.
- [ ] `Bp.essayer(d, hyp, { prix, marche })` : prix vendu en €/MWh de plus ou de moins, marché en %. À zéro, le résultat est exactement celui de l'étude.
- [ ] Deux curseurs dans le business plan, jamais enregistrés, et « Revenir à l'étude ». L'étude reste affichée à côté de l'essai.

### Task 4: essai en ligne

- [ ] Mettre à jour l'app d'essai, relire la base avec `db_list`, comparer à ce qui a été saisi.
- [ ] Florent ouvre le même projet sur son Mac et sur son téléphone. C'est le premier vrai essai entre deux appareils.
- [ ] Avec son accord : app officielle, contrôle des 11 documents déjà enregistrés.

## Livraison B

### Task 5: comparer

**Files:** Modify `app/projets.js`, `app/zone.js`, `app/schemas.js`. Tests `tests/test_projets.py`.

- [ ] `Projets.comparer(liste)` → lignes `{ libelle, valeurs, meilleur }` : verdict, énergie partagée, gain du producteur, gain des voisins, voisins d'accord, prix. Trois projets au plus.
- [ ] Skill `dataviz` avant le graphique des gains en fourchette. Commit.

### Task 6: exporter et reprendre un projet

**Files:** Modify `app/projets.js`, `app/fiche.js`. Tests `tests/test_projets.py`.

- [ ] `Projets.exporter(projet, contexte)` → texte JSON avec `version: 1`, lisible par un futur site. `Projets.importer(texte)` → `{ lignes }` ou `{ refus }`. Un import crée toujours un nouveau projet.
- [ ] Tests : aller et retour identiques ; compteur, courbe et téléphone absents du fichier ; fichier abîmé, de plus de 1 Mo ou d'une autre version refusé.
- [ ] Suite entière, essai en ligne, commit.

## Hors de ce lot

- Plusieurs centrales dans une boucle, partage avec un associé ou un client, site Green01 séparé.
