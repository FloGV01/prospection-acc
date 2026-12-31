# Chasse aux bugs et aux incohérences, 30/12/2026

**Lot 1 corrigé le 31/12/2026**, dans l'app d'essai. Les lots 2 à 5 ne sont pas commencés. Version contrôlée au départ : `0b2b74f`. 147 centrales, 2 zones. Réglages par défaut de l'app : taxe comptée comme payée, 7 plans avec au moins un voisin quand le complément est perdu.
Corrigé le jour même : les premiers comptes du lot 1 (69 plans, 38 plans, 3 centrales « Intéressant ») oubliaient ce réglage de taxe.
Contre-vérifié le 31/12/2026 par une seconde lecture : aucun défaut faux, 11 lignes corrigées, la ligne 1.8 ajoutée. Les lignes 3.3 et 3.4 (lois) n'ont pas été relues.
Vu : à l'écran ou recalculé deux fois. Reproduit : une seule fois, par un script. Lu : dans le code ou les textes seulement.

## Lot 1. Le verdict et le BP ne disent pas la même chose

| | Défaut | Ampleur | Preuve |
|---|---|---|---|
| 1.1 | Le BP fait partir des voisins avant la fin de leur engagement dans l'opération : la « durée ferme » de 3 ans n'est pas appliquée (`bp.js`) | 7 plans sur 7 | Vu |
| 1.2 | L'Analyse compte tous les voisins, un an, 3 000 € de frais. Le BP compte la moitié des voisins, 20 ans, et 1 500 € de frais fixes en plus | 1 centrale « Intéressant » sur 2 perd de l'argent dans le BP (Villebois) | Vu |
| 1.3 | Deux définitions de « y gagner » : 10 % d'économie dans le calcul normal, 300 € par an dans l'optimum | L'optimum passe « Intéressant », le BP écrit « Pas assez de marge » | Vu |
| 1.4 | Les cas prudent, central et favorable sont dans le mauvais ordre | 0 par défaut, 38 plans sur 69 si la taxe est réglée comme évitée | Vu |
| 1.5 | L'opération continue à perte pour un seul petit voisin | 0 par défaut, 1 plan si la taxe est réglée comme évitée | Vu |
| 1.6 | « Le marché devient moins cher que la centrale » est écrit alors qu'il reste de la marge (68,6 contre 62,8 €/MWh) | 4 plans | Vu |
| 1.7 | Complément gardé : l'Analyse compte le prix de marché du solaire à 42 €/MWh, le BP à 64 €/MWh la première année du plan, puis 30 dès 2030 | Toutes les centrales à complément | Lu et calculé |
| 1.8 | L'Analyse et l'optimum oublient les frais de vente au marché que l'énergie partagée évite (5 €/MWh). Seul le BP complet les compte (`finance.js:49`) | 13 000 €/an à Sainte-Julie, 2 400 € à Villebois, avec tous les voisins | Reproduit |
| 1.9 | Le prix payé par un voisin est pesé comme s'il était seul à recevoir le solaire. Une fois partagé, il en reçoit moins en hiver ou en été : le prix payé change, et le minimum de 10 % d'économie n'est plus toujours tenu (`contrat.js:26`, `facture.js:20`) | Sainte-Julie, sur 3 ans : prix payé moyen de 83,7 €/MWh au lieu de 85,8 avec complément, 86,3 au lieu de 87,3 sans. Économie de 8,7 % pour un voisin au prix normal | Calculé le 31/12/2026, non relu |

### Ce qui a été corrigé (31/12/2026)

- 1.1 à 1.9 : un seul calcul partout, règles dans `docs/bp-2026-12.md`.
- La baisse vient surtout de 1.9. Sainte-Julie sans complément, en normal : environ −900 € par an, 5 voisins. Avant 1.9 : environ +900 € par an, 8 voisins.
- Avec les réglages de départ, sur 147 centrales : 0 intéressante, 28 à creuser dont 7 au prix de vente inconnu, 119 pas intéressantes.

Trouvé par une relecture indépendante, puis corrigé, un test par défaut sauf mention :

- le prix d'un voisin d'accord bougeait avec la durée et les frais : il est maintenant figé au « D'accord » ;
- un optimum à 999,97 € restait « À creuser » pour un minimum de 1 000 € ;
- dans une boucle, la commission ne s'enregistrait pas quand un producteur ajouté était choisi (vérifié à l'écran, sans test) ;
- une ancienne durée (2 ou 7 ans) restait active sans se voir ;
- la fiche PDF plantait si aucun voisin n'était compté.

### Ce qui reste du lot 1

| | Reste | Effet |
|---|---|---|
| 1.10 | Le prix proposé laisse d'abord 10 % au voisin, puis coupe le reste en deux (`prix.js`, `proposer`), sans compter les 5 €/MWh de vente au marché que le producteur évite | Le voisin garde un peu plus que sa moitié : 57 % du gain, avant frais fixes. Une première note disait l'inverse, à tort. Florent, 31/12/2026 : le prix reste comme il est, il se règle voisin par voisin |
| 1.11 | « Un même prix pour tous » reste dans Paramètres, et l'optimiste le dépassait | Corrigé le 31/12/2026 : l'optimiste s'arrête à ce prix. Le réglage reste |
| 1.12 | Une centrale en service marquée « Neuve » : son prix de vente tapé était ignoré dans le gain (`finance.js`, `conditions`) | Corrigé le 31/12/2026 : le prix tapé compte |
| 1.13 | « À faire maintenant » lit la version de travail d'une centrale : il peut demander ce qu'un projet de cette centrale dit déjà, et ouvre la version de travail (`app.js`, `aFaire`) | Corrigé avec le lot 2 le 31/12/2026 : une centrale en projet se lit et s'ouvre dans son projet |

## Lot 2. Les textes de la fiche se contredisent

Corrigé le 31/12/2026, avec 1.13 (`app/decision.js`, `tests/test_decision.py`). Le haut de l'Analyse montre une question ou une raison, et des barres d'une seule forme. Une centrale au prix inconnu qu'aucun prix de vente ne sauve passe en « Pas intéressant » (accord de Florent, 31/12/2026).

| | Défaut | Ampleur | Preuve |
|---|---|---|---|
| 2.1 | L'en-tête dit « 0 MWh, aucun voisin » alors que tout dépend du complément de rémunération (`onglets.js:9`) | 14 centrales | Vu |
| 2.2 | « L'information à obtenir d'abord » manque sur ces mêmes centrales (`incertitude.js:7`) | 14 centrales | Reproduit |
| 2.3 | « Le producteur n'y gagne que s'il garde son complément », démenti par l'optimum (`affinage.js:258`) | 7 centrales sur 19 | Vu sur 1 |
| 2.4 | La fiche PDF met l'énergie d'un cas et le gain de l'autre (`document.js:39`) | 3 centrales | Reproduit |
| 2.5 | L'app redemande un prix de vente déjà saisi (`affinage.js:262`) | 28 centrales au plus (prix vers 60 €/MWh), 95 avec la même question dans la fiche (`fiche.js:325`) | Reproduit |
| 2.6 | Énergie affichée sans dire « estimé » alors que des voisins le sont (`app.js:285`) | 10 centrales | Reproduit |

## Lot 3. Les règles de l'autoconsommation collective

| | Défaut | Ampleur | Preuve |
|---|---|---|---|
| 3.1 | Une centrale de plus de 5 MW est calculée avec toute sa production, en tête de liste | 3 centrales | Vu |
| 3.2 | Le plafond se compte en puissance crête, l'app compare la puissance de raccordement. Blyes 3 : 4 250 kW raccordés, 5,14 MWc | 1 centrale sûre. En France, 384 centrales Enedis de 4 000 à moins de 5 000 kW à vérifier | Vu |
| 3.3 | Les contrats d'achat de 2006 et 2010 prennent fin en 2027 (loi de finances 2027, votée), l'app affiche encore 20 ans | 4 centrales dans la Plaine de l'Ain, au plus 7 433 en France | Presse, texte officiel non lu |
| 3.4 | La répartition de l'énergie change le 01/07/2027 (décret 2026-561), l'app ne le dit pas | Toutes | Lu |
| 3.5 | Exactement 5 000 kW : refusé sur la carte, accepté dans la fiche | 14 centrales en France, 0 ici | Lu |
| 3.6 | Les deux tranches d'une opération existante restent « étudiables » sur la carte de France | 2 centrales | Lu |

**Corrigé le 31/12/2026** (tests : `tests/test_regles_acc.py`).

- 3.1 et 3.2 : une centrale de 5 MWc ou plus ne donne qu'une part, 4 999 kWc au départ, réglable dans Paramètres. La crête vient des lauréats ; inconnue à partir de 5 000 kW raccordés, l'app la demande et n'annonce aucun gain. TQ 1 : 50 %, +22 100 €/an au lieu de +47 400 €.
- 3.3 : une centrale en service avant 2013 fait poser la question « Son contrat date-t-il de 2006 ou 2010 ? ».
- 3.4 : dit dans les limites. Le total partagé suit déjà cette règle.
- 3.5 : 5 000 kW pile compte partout comme 5 MW. 3.6 : les deux tranches ne sortent plus sur la carte de France.
- Relu par un agent neuf : 10 défauts, 9 corrigés avec un test ou à l'écran, le dixième noté en 5.11. Le plus grave : après « Oui », le BP strict comptait 0 €/MWh au lieu du marché.
- Trouvé en route : le curseur de prix du lot 1 écrasait la liste des pistes (même nom de style). Corrigé.

**La part dédiée est confirmée par Florent, aucun texte officiel ne le dit tel quel.** Ce qui a été lu : photovoltaique.info (16/03/2026) compte la puissance cumulée des installations participantes, sans parler d'une fraction. La question 809 de l'appel d'offres Sol, 9e période (20/07/2026) décrit ce cas : le ministère ne confirme ni ne dément le plafond, et parle de deux installations sous-comptées, sans contrat unique pour les deux. À faire écrire par Enedis ou le ministère avant de signer.

## Lot 4. Calculs faux dans des cas particuliers

| | Défaut | Ampleur | Preuve |
|---|---|---|---|
| 4.1 | Une boucle peut planter avec deux centrales jumelles (`affinage.js:130`) | Selon les essais : 5 sur 248, puis 32 sur 331. Il faut calculer les deux jumelles dans la même séance | Reproduit, cause vue |
| 4.2 | « Reste au propriétaire » oublie le prêt encore dû si l'étude est plus courte que le prêt (`finance.js:80`) | Toute centrale avec un prêt plus long que l'étude | Vu |
| 4.3 | Centrale neuve et complément gardé : gain dans la fiche, perte dans le BP (`finance.js:166`) | 21 sur 21, avec les boutons « Neuve » et « Gardé » | Reproduit |
| 4.4 | Consommation d'un voisin corrigée : sa courbe garde l'ancienne taille (`affinage.js:202`) | Seulement si la correction change sa classe de taille : environ 4 % d'écart, plus de 30 % au pire | Reproduit |
| 4.5 | « Il faut 4 voisins » alors qu'un seul suffit (`bp.js:115`) | 41 cas d'essai | Reproduit |
| 4.6 | L'Excel donne une année de remboursement, l'écran dit « Jamais » (`bp-excel.js:184`) | 0 aux réglages de départ. Centrale neuve, étude de 30 ans, construction à bas prix | Reproduit |

### Ce qui a été corrigé (31/12/2026)

- **4.1, 4.4, 4.5** : corrigés, un test chacun (`tests/test_cas_particuliers.py`).
- **4.2, 4.6** : disparus avec le prêt et l'apport.
- **4.3** : ne se reproduit plus, déjà réglé par le lot 1.

### BP de projet

Demande de Florent : « On reste en BP projet. Pas de Equity pour le moment. » Prêt, apport, DSCR, TRI de l'apport et « reste au propriétaire » sont retirés de l'écran, de l'Excel et des réglages. Centrale en service : seulement le bonus de l'ACC. Centrale neuve : le bonus, puis le projet entier.

Relu par un agent neuf : 7 défauts et des textes, tous corrigés avec un test. Le plus sérieux : changer la durée du contrat dans l'Excel faussait le bonus sans prévenir.

Un propriétaire avec une centrale neuve et une en service : le BP de la boucle montre le bonus et l'investissement, pas la VAN ni le TRI de la neuve. Ils se lisent sur sa propre fiche.

## Lot 5. Claude, carte de France et documents

| | Défaut | Ampleur | Preuve |
|---|---|---|---|
| 5.1 | L'analyse de zone par Claude reste affichée après « Retenue » ou « Écartée » (`dialogue.js:25`) | Toutes | Reproduit |
| 5.2 | Claude lit une position « connue » alors qu'elle est « probable » (`assistant.js:164`) | 48 centrales | Reproduit |
| 5.3 | Claude lit un risque de taxe qui ne concerne pas ces centrales (`affinage.js:218`) | 20 centrales | Reproduit |
| 5.4 | Claude lit deux nombres de propriétaires inconnus : 1 et 7 (`assistant.js:76`) | Plaine de l'Ain | Reproduit |
| 5.5 | Ain : 758 centrales dans le titre, 808 dans la liste. Le titre compte Enedis, 5 MW et plus compris ; la liste compte moins de 5 MW, hors Enedis compris | 90 départements sur 96 | Vu |
| 5.6 | La production estimée change entre la carte de France et la zone | +14 % et +11 % en moyenne, à méthode égale | Reproduit |
| 5.7 | Cas « pompiers » et « 10 MW public » codés, jamais proposés à l'écran | | Lu, déjà connu |
| 5.8 | Contrat public : « 4 ans au plus » dans les réglages, 10 à 15 ans dans la recherche | | Lu |
| 5.9 | Hausse haute du tarif réseau : 5,25 % dans les réglages, 4,45 % dans la documentation | | Lu |
| 5.10 | Trois documents périmés : `operations.py:4`, spec optimum ligne 56, `prix-2026-12.md:11` | | Lu |
| 5.11 | La taxe évitée « sous 1 MW » se lit sur le raccordement, pas sur la crête (`prix.js`, `petites`). Règle exacte à chercher | Aucun effet au départ : la taxe est comptée payée | Reproduit |

### Ce qui a été corrigé (31/12/2026)

- **5.1 à 5.4** : corrigés, un test chacun. Une réponse de Claude vieillit aussi quand une centrale est retenue ou écartée.
- **5.5** : les deux nombres comptent deux choses. La liste dit maintenant ce qu'elle compte, par exemple « de moins de 5 MW, dont 55 hors réseau Enedis ».
- **5.6** : la médiane par département écartait les meilleures centrales. Ain : 1 146 devient 1 245 kWh par kW. Écart médian avec la zone : de 16 % à 7 % (Plaine de l'Ain), de 11 % à 2 % (Côtière). Le reste vient du modèle solaire de la zone, plus précis.
- **5.7** : pompiers à l'écran (ci-dessous). « 10 MW public » : pas à l'écran, à décider avec Florent.
- **5.8** : pas de plafond de 4 ans en ACC (code de l'énergie, L. 331-5). Les 4 ans limitent les accords-cadres. Recherche corrigée.
- **5.9** : 4,45 % partout. 5,25 % est le plafond de la seule année 2027.
- **5.10** : documents mis à jour.
- **5.11** : le seuil se lit sur la puissance crête du site (CIBS, L. 312-87). Crête inconnue : sur le raccordement.

### Règles de périmètre relues dans les textes (31/12/2026)

| Cas | Distance | Puissance | Dans l'app |
|---|---|---|---|
| Normal | 2 km | moins de 5 MWc | oui |
| Rural et périurbain, sur dérogation | 10 km | moins de 5 MWc | oui |
| Rural, sur dérogation | 20 km | moins de 5 MWc | oui |
| Un service d'incendie et de secours participe | 20 km, sans dérogation | moins de 5 MWc | oui, bouton « SDIS » |
| Tous publics, dans la même intercommunalité, sur dérogation | celle de l'intercommunalité | moins de 10 MWc | calculé, pas à l'écran |

Sources : code de l'énergie, L. 315-2 (en vigueur depuis le 03/05/2025) ; arrêté du 21/11/2019 modifié le 21/02/2025 ; code de la sécurité intérieure, L. 722-1. Écart trouvé et corrigé : l'app ne vérifiait pas « dans la même intercommunalité ».

## Vérifié juste

- 106 calculs refaits à part, sans l'app : énergie partagée, gains, VAN, TRI, DSCR et prix minimum identiques.
- La somme des voisins égale le total sur les 147 centrales. Les minimums de l'optimum sont tenus.
- Distances de 2, 10 et 20 km, un site dans une seule opération, un seul gestionnaire de réseau, taxe comptée comme payée.

## Pas contrôlé

- L'enregistrement (projets, archives, annuler), l'import de factures et de courbes, les vraies réponses de Claude.
- Le CSV, et le PDF ou l'Excel d'une boucle.
- Le texte officiel du décret 2026-561 : lu par d'autres sources seulement.

## Autre chantier : la batterie

Florent, 31/12/2026 : la batterie (BESS) ne fait pas partie de ce chantier.

## Bricoles : ce qui manque aux données (31/12/2026)

- **Consommateur** : le nom est facultatif (« Consommateur non identifié »). « Placer sur la carte » donne sa distance. Hors du cercle, il ne compte pas ; s'il dit oui et qu'il est à 2 km au plus, le cercle se déplace pour le garder. Sa consommation reste à taper : l'outil n'en invente pas.
- **Producteur** : « Elle n'est pas dans la liste », sous « Ajouter un producteur », le crée et le met dans la boucle si la règle le permet. Le nom est facultatif, la puissance non.
- Un immeuble ou une borne ajouté arrive avec sa place.
- Relecture par un agent neuf : 8 défauts corrigés, chacun avec un test sauf ceux de la fiche. Les deux plus graves perdaient en silence l'accord d'un voisin posé, une fois écarté de la version de travail.
- Tests de vitesse du moteur et de la courbe : ils échouent quand la machine est chargée. Mesuré en temps processeur le 31/12/2026 : 2,0 s pour toute la zone, sous la limite de 3 s ; `moteur.js` et `courbe.js` n'ont pas changé.

## Relecture du lot 5 et des SDIS (31/12/2026)

Relu par un agent neuf : 6 défauts, tous corrigés avec un test ou à l'écran. Le plus grave : les prix réglés à la main auraient été perdus à la mise à jour. Les autres : une caserne nommée hors du cercle d'une boucle, une boucle permise refusée, la condition du périmètre absente des PDF, un texte faux sur la fiche d'une caserne, des réponses de Claude périmées à tort.
