# Batteries dans une boucle : règles, coûts, marchés, mesures

Recherche du 01/01/2027, avant tout code. But : savoir ce qu'une batterie de 100 kW à 1 MW change pour une boucle, chez le producteur ou chez un voisin.

**Complément du 02/01/2027 : partie 9** (les sept marchés, frais de réseau, inflation, impôt, usure, projets GitHub). Elle remplace les chiffres de rendement des parties 3, 5, 6 et 7, gardés pour contrôle. **Partie 10 : raccordement et ligne partagée avec le solaire.** Elle remplace à son tour les rendements et les frais de réseau de la partie 9. « À retenir » est à jour.

**Statuts.** [S] lu à la source. [E] lu seulement en extrait de recherche, à relire avant de s'en servir. [C] calcul fait ici. Légifrance refuse les robots (403) : aucun texte de loi lu directement.

## À retenir
1. **L'autoconsommation collective ne paie pas une batterie.** Elle rapporte 3 à 5 €/kWh installé et par an, pour un coût d'environ 50 [C].
2. **Le revenu vient du marché, surtout de la réserve secondaire (aFRR).** Il est élevé en 2025 et 2026, et très instable.
3. **106 centrales sur 147 sont probablement sous obligation d'achat**, et 20 ont un contrat à demander [C]. Leur batterie ne peut se charger que sur leur solaire : les marchés leur sont presque fermés.
4. **Le meilleur emplacement est chez un voisin** : aucune puissance de plus à souscrire, aucune place à laisser au solaire (partie 10), aucune limite de charge dans le texte d'Enedis, et un acteur français vend déjà la réserve secondaire derrière le compteur de sites industriels [E].
5. **La réserve secondaire a déjà perdu 28 % entre 2025 et 2026** [C sur CRE et RTE]. Au rythme mesuré, une batterie de 250 kW mise en service en 2028 se rembourse tout juste en 15 ans si elle laisse 10 % à son hôte.
6. **Le contrat d'électricité du voisin compte, moins que prévu.** À prix fixe, un opérateur d'effacement peut vendre ses décalages (NEBCO) : on perd alors environ 7 k€/MW/an, pas tout [C]. Sans opérateur, les trois scénarios perdent. Cumul avec la réserve : aucune interdiction trouvée, à confirmer.
7. **La prévision se remplace par un prix à demander** : pour 250 kW chez un voisin, 218 k€/MW/an garantis 7 ans, part de l'agrégateur déduite, ou 246 en laissant 10 % à l'hôte [C]. Méthode : partie 5.
8. **Une batterie commune à la centrale et aux voisins est possible en réserve, à titre d'essai.** Le partage au prorata des kWh ne crée pas de valeur : il la répartit. À taille égale, tout poser à la centrale ne rapporte presque rien de plus (2,6 % contre 2,3 %, sans part aux hôtes) : les petites batteries coûtent plus cher, mais la centrale paie plus au réseau [C]. Voir les parties 6 et 10.
9. **Avec un tiers investisseur qui paie tout, le scénario normal ne suffit pas** : il gagne 0,0 % par an s'il laisse 10 % des recettes aux hôtes, 2,3 % s'il ne laisse rien [C]. Il lui faut un prix garanti par l'agrégateur, ou des batteries moins chères. Voir les parties 7, 9 et 10.

## 1. Règles

### Dans la boucle (convention Enedis, mise en oeuvre envisagée au 1er trimestre 2027)
[photovoltaique.info, 06/10/2026](https://www.photovoltaique.info/fr/actualites/detail/autoconsommation-collective-modification-de-la-convention-enedis/) [S]

| Batterie | Participe comme | Charge |
|---|---|---|
| Avec une production | producteur | seulement la production du site, avec attestation |
| Avec une consommation | consommateur | libre, peut prendre le solaire partagé |
| Avec les deux | au choix | même condition côté producteur |
| Seule | consommateur | libre |

### Contrat du producteur
- **Obligation d'achat** : un dispositif doit garantir une charge 100 % solaire. [photovoltaique.info, stockage](https://www.photovoltaique.info/fr/realiser-une-installation/raccordement/raccordement-36-kva/dispositif-de-stockage/) [S]
- **S21** : ajout possible après achèvement, avec demande à l'acheteur et nouvelle attestation. [Conditions de modification](https://www.photovoltaique.info/fr/tarifs-dachat-et-autoconsommation/tarifs-dachat/anciens_arretes_tarrifaires/arrete-du-6-octobre-2021-tarifs-100-500-kWc/conditions-de-modification/) [S]
- **Lauréat d'un appel d'offres** : ne suffit pas. CRE4 bâtiment (2016 à 2021) : contrat d'achat jusqu'à 500 kWc, complément de rémunération au-dessus. [photovoltaique.info, CRE 4](https://www.photovoltaique.info/fr/tarifs-dachat-et-autoconsommation/appels-doffres/anciens-appels-doffres-avant-2021/appels-doffres-2016-2021/appels-doffres-cre-4/), [cahier des charges, période 13](https://www.nouvelle-aquitaine.developpement-durable.gouv.fr/IMG/pdf/cdc_modificatif_ao_cre4-bat_-_periode_13-4.pdf) [S]. Appel d'offres simplifié, 100 à 500 kWc, depuis septembre 2025 : complément. [CRE 2025-206](https://www.cre.fr/fileadmin/Documents/Deliberations/2025/250729_2025-206_Avis_CDC_AOS.pdf) [S].
- **S11, CRE4 sol** : rien trouvé. **S17** : attestation de charge solaire [E], ajout après mise en service non confirmé.
- **Appels d'offres** : charge sur le réseau possible si un comptage la sépare (schéma S9). Aucun schéma n'existe pour batterie + consommateur + production soutenue. [Note CRE, 05/03/2026](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/260305_Note_PV_Stockage.pdf), p. 13-14 [S]
- **Prix négatifs** : charger la batterie avec le solaire fait perdre la prime, sauf exceptions. Même note, p. 24-25 [S]

### Réseau, taxes, raccordement
- **Tarif injection-soutirage** : réservé au stockage seul. Toute batterie couplée à une production ou à une consommation en est exclue. [CRE 2025-78](https://www.cre.fr/fileadmin/Documents/Deliberations/2025/250313_2025-78_Post-CSE_TURPE_7_HTA-BT.pdf), p. 134 [S]
- **Charge sur le réseau** : 7 à 20 €/MWh en HTA, 15 à 43 en basse tension au-dessus de 36 kVA. Note CRE, p. 15 [S]
- **Puissance souscrite évitée** : 0 à 36 €/kW/an selon les plages vraiment effacées [C, grille [CRE 2026-105](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260521_2026-105_Evolution_TURPE_7_HTA-BT.pdf)].
- **Accise** : charge exonérée, restitution à un consommateur taxée. [BOFiP, 18/09/2024](https://bofip.impots.gouv.fr/bofip/14357-PGP.html/identifiant=BOI-RES-EAT-000164-20240918) [E]. Batterie chez un consommateur : cas non trouvé.
- **Seuil de 250 kVA en basse tension** : en couplage alternatif, on additionne solaire et batterie. [Seuils, 26/11/2026](https://www.photovoltaique.info/fr/realiser-une-installation/raccordement/bien-choisir-sa-puissance-de-raccordement/connaitre-les-seuils-techniques-et-reglementaires/) [S]. Or 83 centrales sur 147 font 100 à 250 kW [C]. Détail : partie 10.
- **Coût de raccordement d'une batterie ajoutée** : aucun montant type trouvé, devis Enedis nécessaire. Règles, coûts évités et valeur retenue : partie 10.

### Sécurité
- **Site classé** : déclaration au-delà de 600 kW de charge cumulés (rubrique 2925-2). [AIDA](https://aida.ineris.fr/reglementation/2925-ateliers-charge-daccumulateurs-electriques) [E]
- **Distances** : projet d'arrêté à 7 m entre enceintes, 7 ou 12 m des limites, parution non trouvée. [Présentation, 03/07/2026](https://www.enerplan.asso.fr/wp-content/uploads/2026/07/491bd2ca-ae5f-42ec-9948-f399945c047d-20260703PrsentationAMPG2925-2.pdf) [E]
- **Assureur** : aucun critère français publié trouvé.

## 2. Coûts
Aucun prix français officiel ou indépendant trouvé. Valeurs retenues par jugement, à partir de vendeurs, d'une offre allemande et d'un organisme public allemand, toutes [E].

| Taille (2 h) | Bas | Central | Haut | Coût annuel central [C] |
|---|---|---|---|---|
| 100 kW / 200 kWh | 350 €/kWh | 450 | 700 | 119 k€/MW |
| 250 kW / 500 kWh | 280 | 380 | 500 | 100 k€/MW |
| 1 MW / 2 MWh | 220 | 300 | 400 | 79 k€/MW |

- Coût annuel : 15 ans, 7 %, entretien et assurance à 2,2 % par an. Hors raccordement, réseau et impôts.
- Repères : [Acie, 2026](https://www.aciebenergie.fr/guides/stockage-batterie-entreprise-guide-bess-2026/) (vendeur), [BESS-Kompass, 04/2026](https://bess-kompass.de/batteriespeicher-preise-echte-angebote/) (380 €/kWh pour 550 kWh), [chambre d'agriculture de Basse-Saxe, 05/2026](https://www.lwk-niedersachsen.de/lwk/news/36097_Batteriespeicher_Mit_Akkus_den_Eigenverbrauch_gezielt_steigern).
- **Rendement** : 85 % retenu en cyclage. L'[ADEME, 03/2026](https://librairie.ademe.fr/energies/9279-observatoire-des-batteries-stationnaires.html) mesure 75 % (à 12 points près), auxiliaires compris, sur des parcs d'au moins 1 MWh [E].
- **Usure** : environ 2,2 points par an, mesurés sur du résidentiel. [Nature Energy, 2024](https://www.nature.com/articles/s41560-024-01620-9) [E]. Garanties vues : 10 ans, 60 à 70 %.
- **Agrégateur** : 15 à 35 % des revenus selon des sources commerciales qui divergent [E].

## 3. Marchés

### Accès
- Offre minimale de 1 MW en réserve : sous ce seuil, un agrégateur est obligatoire. [RTE, règles chap. 4, 01/01/2026](https://www.services-rte.com/files/live/sites/services-rte/files/RM-4-FREQUENCY%20ANCILLARY%20SERVICES-V02-20260101.zip) [S]
- Capacité : agrégation obligatoire sous 1 MW. [Règles du mécanisme](https://www.services-rte.com/files/live/sites/services-rte/files/R%C3%A8gles%20de%20fonctionnement%20du%20m%C3%A9canisme%20de%20capacit%C3%A9%20vPPS.pdf) [S]
- **La réserve secondaire par batterie reste une expérimentation** : certificats valables jusqu'au 01/10/2027. Même chapitre 4, 4.S.2 [S]
- Un groupe qui mélange production, stockage et consommation ne peut pas réunir seulement des sites de moins de 250 kW de réglage, et exclut l'obligation d'achat. Même chapitre, 4.S.4 [S]
- Preuve de terrain : des batteries derrière le compteur de sites industriels vendent déjà de la réserve secondaire. [L'Echo du Solaire](https://www.lechodusolaire.fr/les-batteries-industrielles-de-storio-energy-desormais-integrees-a-la-reserve-secondaire-afrr/) (communication d'un vendeur) [E]. Un agrégateur annonce un seuil de 50 kW : [Flexus](https://www.flexus.app/) (vendeur) [E].

### Revenus
- **Prix de la réserve secondaire en 2025** : 46 €/MW/h en janvier, 96 en juillet, 25 en décembre. Moyenne 55, soit 482 k€/MW/an si un MW est retenu toutes les heures de l'année [C]. C'est un plafond théorique, pas le revenu d'une batterie. [CRE, surveillance 2025](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/Rapport_de_surveillance_2025.pdf), p. 101 [S]
- **Batterie de 2 h, sur le réseau** : 176 k€/MW/an en 2023, 256 en 2024 ([Linklaters](https://www.linklaters.com/en/knowledge/articles/alerts-newsletters-and-guides/2025/june/18/one-year-after-the-reopening-of-the-call-for-tenders-for-secondary-reserve-capacity-what-is-the-out)) ; 328 sur 12 mois à octobre 2026, dont 75 % de réserve secondaire ([Modo](https://modoenergy.com/research/it/french-bess-benchmark-afrr-revenue)) [E].
- **Instabilité** : indice Clean Horizon à 440 k€/MW/an en septembre 2026, 226 en octobre ([GreenUnivers](https://www.greenunivers.com/2026/11/la-reserve-secondaire-fait-plonger-les-revenus-en-octobre-observatoire-des-batteries-438957/)) [E].
- **Arbitrage seul** : environ 65 k€/MW/an brut en 2025, prévision parfaite et hors pertes [C sur extrait Modo]. Capacité : environ 9 k€/MW/an [C].
- **Saturation** : batteries certifiées en réserve secondaire de 100 à 340 MW en 2025 (CRE, p. 104 [S]), pour un besoin de 660 à 870 MW à l'automne 2026 [E]. RTE juge la viabilité « incertaine » hors services système. [Bilan prévisionnel](https://assets.rte-france.com/prod/public/2026-01/BP2025-chapitre-production.pdf) [S]
- **Flexibilités locales Enedis** : 95 lots sur 101 sans attributaire en juin 2026. [Résultats](https://www.enedis.fr/media/5334/download) [S]. À compter à 0.
- **Aucun revenu audité d'une petite batterie derrière compteur trouvé.**

### Rentabilité sur 15 ans [C]
Remplacée par les trois scénarios de la partie 5. Gardée pour contrôle des formules.

TRI avant impôt, agrégateur à 20 %, usure de 2,2 points par an, hors raccordement et réseau.

| Revenu de marché, k€/MW/an | 100 kW | 250 kW | 1 MW |
|---|---|---|---|
| 74, stable (arbitrage et capacité) | -8 % | -5 % | -1 % |
| 176, baisse de 5 % par an jusqu'à 74 | 2 % | 6 % | 12 % |
| 176, stable | 8 % | 11 % | 17 % |
| 328, baisse de 15 % par an jusqu'à 74 | 8 % | 14 % | 23 % |

## 4. Mesures sur les deux zones [C]
Données de l'application publiée, 147 centrales. Batterie à 50 % de la puissance, 2 h, rendement de 85 %, charge sur le surplus, décharge vers les voisins, chacun compté une fois.

- Production absorbée par les voisins : 64 % dans la Plaine de l'Ain, 35 % dans la Côtière.
- Gain médian du producteur, en € par kWh installé et par an, sur les centrales qui ont du surplus :

| Surplus payé aujourd'hui | Plaine de l'Ain | Côtière |
|---|---|---|
| au tarif actuel | -11 | -5 |
| 42 €/MWh | 4,5 | 3,4 |
| 0 €/MWh | 15 | 12 |

- Chez un voisin : charge sur le solaire partagé négative (réseau et taxe dus à la charge) ; heures creuses vers heures pleines, hiver seulement, 3 à 5 €.
- Contrats : 106 centrales probablement en obligation d'achat et 20 à demander (21 MW ensemble), 21 probablement en complément de rémunération (76 MW).
- Voisins de plus de 250 MWh par an : 347 sites distincts (les deux zones se recouvrent).

Limites : courbes types, prix estimés, contrat déduit de la date et de la puissance.

## 5. Prévoir les revenus
Aucune prévision française gratuite et chiffrée n'a été trouvée. Elles sont vendues (Modo, Aurora, Clean Horizon). D'où cette méthode : mesurer un plancher et une vitesse de baisse, puis retourner la question.

### Le plancher : revente jour et nuit, plus capacité [C]
Prix horaires français de 2015 à 2026 ([Ember](https://storage.googleapis.com/emb-prod-bkt-publicdata/public-downloads/price/outputs/european_wholesale_electricity_price_data_hourly.zip), CC BY). Batterie de 1 MW et 2 MWh, rendement de 85 %, hors frais de réseau. En k€/MW/an.

| Année | 1 cycle par jour | 2 cycles par jour | Plan de la veille rejoué |
|---|---|---|---|
| 2019 | 15 | 17 | 11 |
| 2020 | 15 | 17 | 11 |
| 2021 | 40 | 48 | 29 |
| 2022 | 90 | 105 | 57 |
| 2023 | 47 | 60 | 36 |
| 2024 | 47 | 60 | 36 |
| 2025 | 56 | 72 | 46 |
| 2026 | 86 | 101 | 74 |

- Plancher retenu, 1 cycle par jour plus 9 de capacité : 56 (2024), **72 (moyenne 2024 à 2026)**, 95 (2026).
- **Il suppose un site qui achète au prix du marché.** À prix fixe, sans opérateur, il ne reste qu'environ 17 : décalage d'hiver (8) et capacité (9).
- **À prix fixe avec un opérateur d'effacement** : les baisses et les hausses de consommation se vendent au prix du marché, le fournisseur est compensé. Restent les pertes de la batterie, payées au prix du contrat : 8,0 k€/MW/an en 2024, 8,2 en 2025, 5,6 en 2026 pour 90 €/MWh tout compris [C]. Retenu : 7 de moins. Règles : partie 6.
- Avant 2021, le plancher aurait été d'environ 24. Rien ne garantit les écarts de prix de 2024 à 2026.

### La réserve secondaire : prix mesurés
Résultats d'enchères de RTE, du 01/01 au 11/12/2026, pas de 15 minutes, lus dans une copie publique ([rte-balancing-forecast](https://github.com/pxsh78/rte-balancing-forecast), sans licence vue : pour l'analyse seulement). L'application devra les prendre chez RTE ([data.rte-france.com](https://data.rte-france.com), compte gratuit). Prix de 2025 : CRE, surveillance 2025, p. 101 [S].

| €/MW/h, hausse et baisse | 2025 | 2026 |
|---|---|---|
| Janvier à mars | 44 | 27 |
| Avril à juin | 67 | 44 |
| Juillet à septembre | 75 | 68 |
| Octobre | 45 | 31 |
| Novembre | 31 | 17 |
| Décembre | 25 | 12 (11 jours) |
| **Moyenne** | **55** | **40, soit -28 %** |

- Contrôles de la copie : juin 2024 redonne le prix régulé de 22,10 cité par la CRE ; les besoins de septembre et d'octobre (868 et 660 MW) sont ceux cités par GreenUnivers.
- L'été tient grâce aux heures où RTE doit faire démarrer des centrales thermiques (CRE, p. 101-102 [S]).
- Une seule baisse annuelle est mesurée : ce n'est pas une tendance établie.

### Ce qu'une batterie en aurait tiré en 2026 [C]
Réserve et marché de la veille optimisés ensemble, 2 h d'énergie gardées par MW offert, hors énergie d'activation.

- Prévision parfaite : 315 k€/MW/an, dont 231 de réserve et 83 de revente. Modo annonce 328 sur 12 mois à octobre [E].
- Retenu : 90 % de ce score, soit **283**. Ce 90 % est un choix, aucune mesure trouvée.
- Par période, à 90 % : 177 de janvier à mars, 381 d'avril à septembre, 207 en octobre, 138 en novembre et décembre.

### Trois scénarios [C]
La part au-dessus du plancher baisse chaque année depuis 2026. Mise en service en 2028.

| Scénario | Baisse par an | Plancher | 2028 | 2030 | 2035 | TRI 100 kW | TRI 250 kW | TRI 1 MW |
|---|---|---|---|---|---|---|---|---|
| Prudent | 65 % | 56 | 84 | 59 | 56 | négatif | négatif | négatif |
| Normal | 28 %, comme mesuré | 72 | 181 | 129 | 83 | négatif | 0,3 % | 6,1 % |
| Optimiste | 15 % | 95 | 231 | 193 | 139 | 6,2 % | 10,6 % | 17,7 % |

- La chute de 65 % est celle de la Grande-Bretagne entre 2022 et 2023, d'environ 156 à 53 k£/MW/an ([Modo](https://modoenergy.com/research/en/battery-energy-storage-revenues-evolution-gb)) [E].
- Site à prix fixe, 250 kW : -8 000, -1 000 et +8 000 € par an avec un opérateur d'effacement ; -13 500, -9 100 et -2 900 € sans.
- **Ce tableau remplace celui de la partie 3** : celui-ci oubliait que la baisse court déjà avant la mise en service.

### La question retournée [C]
| | 100 kW | 250 kW | 1 MW |
|---|---|---|---|
| Revenu moyen pour rembourser, k€/MW/an | 118 | 100 | 79 |
| Revenu moyen pour gagner 7 % | 170 | 143 | 113 |

Offre d'agrégateur à demander pour 250 kW, part déduite, qui donne 7 % même si le marché s'effondre ensuite (k€/MW/an) :

| Durée garantie | Site au prix du marché | Site à prix fixe, sans opérateur |
|---|---|---|
| 5 ans | 179 | 210 |
| 7 ans | 146 | 162 |
| 10 ans | 121 | 127 |
| 15 ans | 101 | 101 |

## 6. Une batterie commune : centrale et voisins
Idée étudiée : piloter la batterie de la centrale et celles des voisins comme une seule, puis partager la valeur au prorata de la capacité installée.

### Ce que les règles permettent
- **Groupe mixte en réserve** : un même groupe peut réunir injection, stockage et consommation. C'est un essai que RTE peut arrêter sans compensation. Conditions : pas seulement des sites de moins de 250 kW de réglage, production hors obligation d'achat, capacité impossible ou supérieure grâce au regroupement, clé de répartition de l'énergie par site. Si un site défaille, tout le groupe est touché. [RTE, chap. 4, 4.S.4](https://www.services-rte.com/files/live/sites/services-rte/files/RM-4-FREQUENCY%20ANCILLARY%20SERVICES-V02-20260101.zip) [S]
- **Voisins seuls** : réserve secondaire ouverte à titre d'essai aux sites de consommation du réseau de distribution, certificats jusqu'au 01/10/2027. Même chapitre, 4.S.1 [S]
- **Accord du voisin** : rattacher son site à un groupe de réserve demande son autorisation écrite. Règles RTE chap. 4, art. 4.F.2.4.1.1, cité par [AlphaTech](https://alphatech-energies.fr/en/aggregation-and-revenue/) (vendeur) [E]
- **Dans la boucle, les batteries restent séparées** : chacune suit la règle de son propre compteur (partie 1). Le code (D315-5) traite l'énergie stockée comme celle d'un consommateur et l'énergie rendue comme celle d'un producteur. En juillet 2026, 2 opérations seulement avaient une batterie. [Consultation Enedis, 07/2026](https://tecsol-quotidien.fr/wp-content/uploads/2026/07/ACC_Appel-a-contributions-Enedis-2026-VDef.pdf), p. 17-18 [S]. Sur la batterie seule, cette consultation acceptait aussi le rôle de producteur ; la version d'octobre (partie 1), plus récente, ne garde que le rôle de consommateur. Une batterie chez un voisin ne sert que lui. Une batterie de centrale chargée sur le réseau ne compte plus comme production partagée [S, lecture du tableau d'Enedis].
- **Revente jour et nuit à prix fixe (NEBCO)** : baisses et hausses vendues sur le marché de gros depuis le 01/09/2025. Seuil de 100 kW par entité, hausses au plus égales aux baisses sur 7 jours, un seul opérateur par site. [CRE 2025-199](https://www.cre.fr/fileadmin/Documents/Deliberations/2025/250723_2025-199_NEBCO.pdf), [règles RTE chap. 5](https://www.cre.fr/fileadmin/Documents/Deliberations/2025/250723_2025-199_NEBCO_annexe_2_RM_5_NF.pdf) [S]
- **Mesure** : compter la batterie à part du reste du site est encore un essai dans NEBCO. Le cumul avec l'ajustement est limité. [CRE, flexibilités, 27/11/2026](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/Rapport_2026_Flexibilites.pdf), partie 7.2.1 [S]
- **Cumul de la réserve et de NEBCO** : deux vendeurs le décrivent comme un choix créneau par créneau, la même puissance n'étant jamais vendue deux fois ([Tilt](https://tilt-energy.com/en/blogs-actualites/value-stacking-comment-une-batterie-empile-les-gains-en), [AlphaTech](https://alphatech-energies.fr/en/aggregation-and-revenue/)) [S pour leur texte, pas une confirmation de RTE]. C'est ce que suppose le calcul de la partie 5.
- **Prix fixe** : un vendeur confirme que les décalages NEBCO ne paient ni réseau ni taxes en plus, hors pertes. Programme à déclarer une heure avant, donc peu d'infrajournalier. [Nexen, 28/07/2026](https://nexen-tech.fr/en/blog/nebco-no-extra-turpe-or-taxes/) [S pour son texte]
- Aucune règle lue n'interdit NEBCO ou la réserve à un participant d'une autoconsommation collective. Aucune ne le confirme non plus.

### Le calcul [C]
Centrale d'exemple de 2 365 kW, appel d'offres probable. 1 000 kW à la centrale, 250 kW chez A, 150 kW chez B, 2 h partout. Achat 600 000, 190 000 et 128 000 €. Solde moyen par an sur 15 ans, achat compris, avant impôt, hors raccordement.

| Groupe de 1 400 kW | Prudent | Normal | Optimiste |
|---|---|---|---|
| Solde par an | -25 200 € | +14 200 € | +64 600 € |
| TRI | négatif | 3,9 % | 14,9 % |

Partage, scénario normal. Le total ne change pas :

| Montage | Centrale ou payeur | Voisin A | Voisin B |
|---|---|---|---|
| Chacun paie la sienne, recettes au prorata des kWh | +15 100 € | +200 € | -1 100 € |
| Caisse commune, achats et recettes au prorata | +10 200 € | +2 500 € | +1 500 € |
| Un seul paie, 20 % des recettes à l'hôte | +8 800 € | +3 400 € | +2 000 € |

- Le prorata des kWh redonne à chacun ce que sa batterie aurait gagné seule. Il n'est juste que si toutes ont la même durée : la réserve paie des kW, la revente paie des kWh.
- 20 % pour l'hôte est un choix : aucun taux français publié trouvé. Part fixe, part variable ou partage du revenu net existent côté agrégateur (AlphaTech, vendeur).

Autres emplacements, scénario normal :

| | Solde par an | TRI |
|---|---|---|
| 1 400 kW, tout à la centrale | +21 100 € | 6,1 % |
| 1 000 kW à la centrale, sans les voisins | +15 100 € | 6,1 % |
| Batterie commune sur trois sites | +14 200 € | 3,9 % |
| Batterie commune, toutes achetées à 300 €/kWh | +21 100 € | 6,1 % |
| Voisins A et B seuls | -900 € | négatif |
| Voisins A et B seuls, un tiers paie, 20 % à l'hôte | -6 300 € | négatif |
| 1 400 kW en solaire partagé seulement | -83 200 € | négatif |

Effet du solaire partagé seul, batterie par batterie : +144 MWh par an, sur 172 de surplus. Une première mesure comptait une seule batterie : +137.

**Correction du 01/01/2027** : ce +144 compte les 17 voisins du cercle. L'app n'en garde que 5 : 7 sortent à cause des prix sur la durée du contrat, 5 de plus avec les gains minimums (300 € par voisin, 1 000 € pour le producteur). Avec eux et la batterie de la centrale [C] : 792 MWh partagés aujourd'hui, 1 988 de surplus, +541 avec la batterie. Gain au plus 8 100 € par an, pour 53 200 € de coût : rendu × 88 €/MWh, prix complet des voisins, moins chargé × 62 €/MWh, prix de vente du producteur. Le constat reste : le solaire partagé ne paie pas la batterie. Et il reste bien plus d'énergie à partager en faisant entrer les 12 autres voisins (+1 816 MWh) qu'avec la batterie.

- L'écart entre « tout à la centrale » et « sur trois sites » vient seulement du prix d'achat supposé des petites batteries. Il peut se réduire si le raccordement coûte cher à la centrale, ou si les batteries évitent de la puissance souscrite chez les voisins (0 à 36 €/kW/an).
- **106 centrales sur 147 sont probablement en obligation d'achat : leur batterie ne peut pas entrer dans le groupe.** 20 autres ont un contrat à demander. Il ne reste alors que les voisins.
- Revenu moyen pour que le groupe gagne 7 % : 124 k€/MW/an. Offre garantie 7 ans, part d'agrégateur déduite : 123, ou 131 si 20 % vont aux hôtes.
- **Réserve primaire** : 42 €/MW par tranche de 4 h en 2025, soit au plus 92 k€/MW/an [C], contre 482 pour la réserve secondaire. [CRE, surveillance 2025](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/Rapport_de_surveillance_2025.pdf), p. 100 [S]

## 7. Un tiers investisseur paie tout
Décision de Florent, 01/01/2027. Interprétation de Claude, à confirmer : il paie aussi la batterie de la centrale. La centrale et les voisins sont alors des hôtes : ils ne paient rien et se partagent une part des recettes, selon les kWh installés.

### Le calcul [C]
Même groupe qu'en partie 6 : 1 400 kW, 918 000 €. Recettes nettes de la part de l'agrégateur. Solde et rendement de l'investisseur, avant impôt, hors raccordement.

| Part laissée aux hôtes | Prudent | Normal | Optimiste | Centrale, voisin A, voisin B, en normal |
|---|---|---|---|---|
| 0 % | -6,9 % | 3,9 % | 14,9 % | 0 |
| 5 % | -7,8 % | 2,6 % | 13,3 % | 3 400, 900, 500 € par an |
| 10 % | -8,9 % | 1,3 % | 11,8 % | 6 800, 1 700, 1 000 € |
| 20 % | -11,1 % | -1,4 % | 8,6 % | 13 700, 3 400, 2 000 € |

Ce qui change le résultat, 10 % laissés aux hôtes :

| | Prudent | Normal | Optimiste |
|---|---|---|---|
| Batteries achetées une par une | -8,9 % | 1,3 % | 11,8 % |
| Achetées ensemble, 300 €/kWh | -7,2 % | 3,4 % | 14,4 % |
| 126 k€/MW/an garantis 7 ans | 4,8 % | 6,5 % | 9,3 % |
| Les deux | 7,3 % | 8,8 % | 11,5 % |

- **Pour 8 %** : 144 k€/MW/an garantis 7 ans, part d'agrégateur déduite, même si le marché s'effondre ensuite. 130 avec un achat groupé, 180 sans la centrale.
- **Part la plus grande à laisser pour 8 %** : aucune en prudent et en normal, 21,5 % en optimiste. Avec les 126 garantis et l'achat groupé : 7,5, 12,5 et 22 %.
- **Sur les 147 centrales** : 57 peuvent avoir une batterie d'au moins 100 kW (13 centrale et voisins, 8 centrale seule, 36 voisins seuls), 90 aucune. En normal, le meilleur rendement est de 3,4 %. Règle : centrale en appel d'offres, et les trois plus gros voisins qui consomment cette puissance 90 % du temps, sur courbes types. Ces groupes ne s'additionnent pas : 49 centrales se partagent les mêmes 26 sites, certains voisins de 16 centrales.
- **Hors des boucles** : 57 sites distincts des deux zones consomment au moins 100 kW 90 % du temps, environ 15 MW, et 26 seulement sont voisins d'une centrale (8 MW). La réserve ne dépend pas de la boucle : un investisseur peut équiper les 31 autres sans centrale.
- **Plusieurs compteurs à une adresse** : Enedis publie un total par adresse. Sur ces 57 sites, 23 n'ont qu'un compteur, 3 en ont plusieurs, 31 sont à vérifier (déduit de la classe de puissance, 0,35 de facteur de charge). Une batterie se pose derrière un seul compteur : les tailles sont donc un plafond.

### Repères trouvés
- **Rendement attendu** : en France, 5 % de rendement pour 8 % de coût de l'argent ([Capstone](https://capstonedc.com/insights/europes-battery-storage-edge/), données 2025) [E]. Plus récent et contraire : au-delà de 10 % pour de grands projets de 2 h ([pilotable.fr citant pv magazine](https://pilotable.fr/stockage-bess-revenus-65-t1-2026/), 04/2026) [E].
- **Prix garanti** : 126 €/kW/an pour 7 ans en Allemagne, batterie de 2 h mise en service en 2026 ([Aurora](https://renewablestorageforum.gr/wp-content/uploads/2025/10/Gazis.pdf)) [E]. Aucun prix français trouvé ; les offres y varient de 35 k€/MW/an entre acheteurs ([Pexapark](https://pexapark.com/blog/france-bess-market-prices-point-to-falling-revenue-expectations-but-growing-consensus-on-long-term-value/)) [E]. Ce sont de grandes batteries : une offre pour des sites de 150 kW sera sans doute plus basse.
- **Part ou loyer de l'hôte** : aucun chiffre, ni en France ni en Europe. Des offres sans achat existent ([Idex](https://www.idex.fr/le-blog/bess-stockage-denergie-par-batterie-pour-les-entreprises), [Bnewable](https://www.bnewable.com/fr-be/solutions/batterie-en-tant-que-service)) [E, vendeurs], sans leur partage. Aux États-Unis, le loyer fixe domine ([Tactical Energy](https://tac-nrg.com/blog/battery-storage-host-agreement-commercial-industrial)) [E].
- **Propriété par un tiers** : le code (L.315-1) la prévoit pour une installation de production d'un autoproducteur, qui garde les contrats et la main sur l'installation ([photovoltaique.info, 27/11/2024](https://www.photovoltaique.info/fr/tarifs-dachat-et-autoconsommation/autoconsommation/autoconsommation-individuelle/conditions-dapplication-aux-operations-avec-tiers-investisseur/)) [S]. Le raccordement indirect est décrit pour une production de plus de 36 kVA chez un tiers, avec un compteur de décompte et une responsabilité solidaire ([photovoltaique.info, 06/01/2026](https://www.photovoltaique.info/fr/realiser-une-installation/raccordement/raccordement-36-kva/raccordement-indirect/principe-general/)) [S]. **Pour une batterie seule chez un consommateur, aucun texte lu ne le dit.**
- **Facture de l'hôte** : la batterie passe par son compteur. L'investisseur doit compenser ce que la charge ajoute et garder ce que la décharge retire [raisonnement, aucun modèle de contrat trouvé].

## 8. Ce qui reste incertain
- Revenu réel d'une petite batterie chez une entreprise, et partage avec l'agrégateur : demander une offre.
- Contrat d'électricité du voisin, prix fixe ou prix du marché : il change le résultat du tout au tout.
- Cumul, sur un même site, de la réserve, de NEBCO et de l'autoconsommation collective : à faire confirmer par un agrégateur.
- Part laissée à l'hôte d'une batterie payée par un autre : aucun chiffre trouvé.
- Batterie d'un tiers derrière le compteur d'un voisin : régime à faire confirmer par Enedis.
- Rendement que vise vraiment l'investisseur.
- Suite de l'expérimentation après le 01/10/2027.
- Date réelle de la nouvelle convention Enedis.
- Accise et puissance souscrite d'une batterie chez un voisin.
- Coût de raccordement et exigences de l'assureur : devis.

## 9. Complément du 02/01/2027
Demandé par Florent : compter l'aFRR, la mFRR, la prime de capacité et l'infrajournalier, puis tout ce qui manquait encore.

### Les sept marchés de 2026 [C]
Batterie de 2 h sur le réseau, en k€ par MW et par an, avant la part de l'agrégateur.

| Marché | Nous | Modo, 12 mois à octobre 2026 |
|---|---|---|
| Réserve secondaire, puissance (aFRR) | 186 | 192 |
| Réserve secondaire, énergie appelée | repris : 54 | 54 |
| Revente jour et nuit, veille | 54 | 54 |
| Réserve primaire (FCR) | 27 | 24 |
| Réserve tertiaire (mFRR) | 15 | non compté |
| Prime de capacité (MECAPA) | 9 | non compté |
| Revente le jour même (infrajournalier) | repris : 4 | 4 |
| **Total** | **349** | **328** |

- La colonne Modo est lue chez [Solmeria](https://solmeria.co/en/studies/standalone-bess-france-2026/france-bess-revenues-afrr), qui la cite. Page lue [S], étude d'origine non lue [E].
- **Règles du calcul**, celles que Modo publie pour la France : 1 h 15 d'énergie gardée par MW de réserve, hausse et baisse réunies au plus à 117 % de la puissance, réserve primaire au plus à 80 %, 1,5 charge complète par jour au plus, rendement de 85 %. Les marchés sont optimisés ensemble, jour par jour : la même puissance n'est jamais vendue deux fois.
- **80 % du meilleur score**, comme Modo. La première version prenait 90 %, sans mesure. Un projet indépendant mesure, pour la veille en France, 70 % avec une prévision simple et 79 à 83 % avec une meilleure ([battery-value-france](https://github.com/tianzhaowuu/battery-value-france), MIT) [S].
- Détail : aFRR hausse 148,3 et baisse 37,3 ; mFRR hausse 5,9 et baisse 9,4 ; FCR 27,2 ; veille 54,1. Total calculé 282.
- Par saison, marchés calculés seulement : 170 de janvier à mars, 329 d'avril à juin, 438 de juillet à septembre, 187 d'octobre à décembre.
- **mFRR à la hausse** : ouverte aux batteries dans nos prix depuis le 18/11/2026 seulement. Une année pleine pourrait payer plus, ou moins : six semaines ne disent rien.
- **Énergie appelée et infrajournalier : non mesurés par nous.** Le prix de l'énergie appelée existe chez ENTSO-E (compte gratuit). EPEX SPOT refuse la lecture automatique (403) : ses données se vendent.
- Une batterie fait 1,15 charge complète par jour dans ce calcul. Ce nombre sert aux frais de réseau.

### La baisse
- Aucune prévision française chiffrée et gratuite trouvée, comme en partie 5. Solmeria résume des analystes : 70 à 80 % de moins de revenus de réserve entre 2026 et 2040, soit environ 9 % par an. C'est le nouveau scénario optimiste (15 % avant). L'étude d'origine n'a pas été trouvée [E].
- Le rythme mesuré reste le scénario normal : 28 % en euros courants, soit **29 % hors inflation**. L'inflation s'ajoute à part : garder 28 la comptait deux fois et donnait 2,9 % au lieu de 2,4.

### Frais de réseau
- 7 à 20 €/MWh en moyenne tension pour se charger aux bonnes heures, 15 à 43 en basse tension. [Note CRE, 05/03/2026](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/260305_Note_PV_Stockage.pdf), p. 15 [S]. Elle dit aussi que cette part se paie sur l'énergie soutirée à un point de livraison.
- D'où la règle : à la centrale, toute la charge (988 MWh par MW et par an) ; chez un voisin, seulement les pertes (148), car la batterie baisse ce qu'il soutire quand elle rend [C]. Cohérent avec Nexen sur NEBCO (partie 6) : ni réseau ni taxes en plus, hors pertes.

### Inflation et impôt
- 2 % par an : cible de la Banque centrale européenne depuis 2021, confirmée en 2025 ([BCE](https://www.ecb.europa.eu/mopo/strategy/strategy-review/ecb.strategyreview202506_strategy_statement.fr.html)) [E]. Le rendement visé, 8 %, est un taux en euros courants.
- 25 % : taux normal depuis 2022, Code général des impôts, article 219 ([BOFiP](https://bofip.impots.gouv.fr/export/pdf/3296)) [E]. Achat amorti sur 15 ans, pertes reportées, comme dans le plan complet de la centrale.

### Usure
- [BLAST-Lite](https://pypi.org/project/BLAST-Lite/), modèle public du laboratoire américain NREL (licence BSD), lancé ici sur 15 ans, deux cellules LFP, 25 °C [C] : 1,1 à 1,4 point par an à 1,15 charge par jour, 1,5 à 1,6 à 1,5 charge par jour.
- Gardé : 2,2, mesuré sur de vraies batteries de maison. Le modèle ne compte ni l'électronique, ni la chaleur, ni les écarts entre cellules.

### Projets GitHub
| Projet | Ce qu'il apporte | Limite |
|---|---|---|
| [acc-simulator](https://github.com/gabrielkasmi/acc-simulator) | Déjà utilisé par l'app | Le stockage est « hors champ » |
| [BLAST-Lite](https://pypi.org/project/BLAST-Lite/) | Usure des batteries, utilisé plus haut | Cellule seule, pas le conteneur |
| [balancing-observatory](https://github.com/LuisJimenezRubia/balancing-observatory) | Montre quels flux ENTSO-E donnent l'énergie aFRR appelée en France | Ni données, ni licence. Il faut un jeton ENTSO-E gratuit |
| [battery-value-france](https://github.com/tianzhaowuu/battery-value-france) | 45 à 59 k€ par MW et par an sur la veille, 2023 à 2025, parfaitement prévus, et la part qu'on en capte vraiment (MIT) | Batterie seule sur le réseau |
| [ou-brancher-mon-entreprise](https://github.com/Elias-Ouafi/ou-brancher-mon-entreprise) | **Le coût minimal pour rejoindre la ligne moyenne tension d'Enedis**, d'après son tracé publié et le barème d'Enedis (V8, CRE 2026-160) (MIT) | Un minimum, pas un devis. Raccordement neuf, pas une batterie derrière un compteur qui suffit |
| [cer-dimensionnement-pv-stockage](https://github.com/hadrien-michel/cer-dimensionnement-pv-stockage) | Une communauté de 33 membres dans la Drôme : « ne pas installer de batterie », faute de surplus. Même constat que nous pour le solaire partagé | Sans licence, sans marché de réserve |
| [institutional-design-community-energy-storage](https://github.com/nali-delft/institutional-design-community-energy-storage) | Cinq montages comparés, dont une batterie payée par un tiers (MIT) | Suisse, 7 unités, sans réserve |
| [allocation-key-generation](https://github.com/OptimCE/allocation-key-generation) | Calcule des clés de répartition (Apache 2.0) | Belgique. L'app a déjà `app/optimum.js` |
| [rte-balancing-forecast](https://github.com/pxsh78/rte-balancing-forecast) | Copie des enchères de RTE, source des prix de réserve | Pas de licence : analyse seulement |

Aucun projet trouvé sur une boucle française avec une batterie en réserve, ni sur le tarif de réseau français d'une batterie.

### Ce que cela change, centrale d'exemple [C]
1 400 kW, 918 000 €, 10 % aux hôtes. Rendement de l'investisseur.

| | Prudent | Normal | Optimiste |
|---|---|---|---|
| Avant ce complément | -8,9 % | 1,3 % | 11,8 % |
| **Tout compté** | **-8,7 %** | **2,4 %** | **18,5 %** |
| Tout compté, sans impôt | -8,7 % | 4,1 % | 24,6 % |
| Tout compté, sans inflation | -11,0 % | 0,0 % | 15,8 % |
| Tout compté, frais de réseau à 20 €/MWh | -14,7 % | -0,6 % | 17,1 % |
| Tout compté, usure de 1,3 | -6,9 % | 3,6 % | 19,5 % |
| Achat groupé, 300 €/kWh | -7,0 % | 4,3 % | 21,0 % |
| Prix d'achat de 250 €/kWh | -3,5 % | 8,4 % | 26,9 % |
| 126 k€/MW/an garantis 7 ans | 1,3 % | 3,9 % | 9,6 % |
| Garantie et achat groupé | 3,4 % | 5,8 % | 11,1 % |

- **Le prix d'achat est le levier le plus fort** : 254 €/kWh suffisent en normal, contre 328 en moyenne aujourd'hui.
- **126 k€ garantis ne suffisent plus** : sans hausse avec l'inflation, avec les frais de réseau et l'impôt à payer. Il en faut 177, ou 159 avec un achat groupé.
- Une garantie basse protège du prudent et coûte cher en optimiste : 9,6 au lieu de 18,5 %.

## 10. Raccordement et ligne partagée avec le solaire, 02/01/2027
Demandé par Florent : ajouter le raccordement, en tenant compte du partage avec le solaire.

### Les règles
- **Une batterie s'ajoute au raccordement d'une centrale existante.** Le contrat type d'Enedis en moyenne tension le prévoit. Dès que la puissance installée dépasse la puissance de raccordement, un appareil de bridage est obligatoire : solaire et batterie ne sortent jamais ensemble plus que prévu. [Enedis, modèle du 25/08/2026](https://www.enedis.fr/media/1987/download) [S]
- **Basse tension : 250 kW au plus, solaire et batterie additionnés.** Au-delà, tout passe en moyenne tension. [Note CRE, 05/03/2026](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/260305_Note_PV_Stockage.pdf), p. 14-15 [S] ; [Enedis, PRO-RES_78E](https://www.enedis.fr/media/2177/download) [S]. La CRE envisage de changer ce seuil.
- Une batterie branchée avant l'onduleur du solaire ne s'additionne pas. [photovoltaique.info](https://www.photovoltaique.info/fr/realiser-une-installation/raccordement/raccordement-36-kva/dispositif-de-stockage/) [S]. Piste non étudiée.
- L'offre de raccordement à moindre prix, qui accepte des coupures, est interdite à une batterie ajoutée sur un point existant. [Enedis, NMO-RES_030E](https://www.enedis.fr/media/2173/download), § 11 [S]
- Sur nos 147 centrales, 62 font de 151 à 250 kW : plus assez de place pour 100 kW de batterie. Toutes étaient déjà exclues par leur contrat [C].

### Ce que le partage évite
- **Une ligne neuve** : 200 m en moyenne tension coûtent environ 39 000 €, sans le poste. Barème d'Enedis V8, [CRE 2026-160](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260728_2026-160_Bareme_de_raccordement_Enedis_Annexe.pdf), § 7.4 [S, C]
- Un poste de transformation neuf : 17 787 à 42 545 €, même barème, § 18.1 [S].
- Ajouter une batterie sur un site déjà raccordé se fait **sur devis**, même barème, § 14.4 [S]. Reprise d'étude : 464 à 3 418 €, § 14.6 [S].

### Ce qui reste à payer
Étude, coffrets, câbles, protection, comptage. **Aucun prix français trouvé pour une batterie ajoutée à une centrale.** Les prix les plus proches, lus le 02/01/2027 :

| Poste | Prix | Source |
|---|---|---|
| Raccordement, puis permis, batterie d'entreprise seule, États-Unis, dollars de 2019 | 46, puis 12 $/kW | [NREL, 2021](https://atb.nlr.gov/electricity/2021/commercial_battery_storage), tableau 2 [S] |
| Étude d'ingénierie, France | 5 000 à 15 000 € | [ACIE Énergie](https://www.aciebenergie.fr/guides/raccordement-electrique-professionnel-guide-2026/), courtier, 2026 [S] |
| Comptage, coupure et protection en moyenne tension, France | 10 000 à 25 000 € | même guide [S] |
| Transformateur seul, 800 à 2 500 kVA, France | 15 000 à 40 000 € | même guide [S] |
| Transformateur seul, 400 et 500 kVA, Allemagne | 29 744 et 36 850 € | [Green Contracting](https://contracting.green/trafostation), offres de 12/2026 [S] |
| Poste de transformation complet, 1 000 kVA, Allemagne | 206 175 à 343 700 € | même page [S] |
| Poste neuf ou ligne en moyenne tension, Autriche, TTC | 150 000 à 400 000 € | [innovare](https://www.innovare.at/batteriegrossspeicher/kosten), 10/2026 [S] |
| Raccordement complet neuf, 600 à 1 000 kVA, France | 80 000 à 200 000 € | ACIE Énergie, même guide [S] |

- Ce sont des vendeurs et un courtier, pas des sources indépendantes.
- Étude et protection : 15 000 à 40 000 €, soit 15 à 40 €/kW pour 1 000 kW, mais **60 à 160 pour 250 kW** [C]. Une petite batterie paie plus par kW ; notre réglage, lui, est le même pour tous.
- **Retenu le 02/01/2027, sur décision de Florent : 0 en normal et en optimiste, 50 en prudent.** Derrière le compteur, pas de raccordement neuf : la batterie s'adapte à la puissance en place. Avant, ce lot prenait 50, 20 et 150. Un transformateur à changer, environ 75 €/kVA, ou un **poste neuf**, 200 à 350 €/kW, se règlent dans Paramètres.
- **Risque de compter deux fois** : ACIE Énergie met l'installation et le raccordement, 50 à 100 €/kWh, dans ses [300 à 500 €/kWh](https://www.aciebenergie.fr/guides/stockage-batterie-entreprise-guide-bess-2026/) [S]. Pour le même prix, Green Contracting [exclut](https://contracting.green/grossspeicher) le raccordement, le poste, les fondations et l'étude [S]. Demander ce que couvre le devis.

### Ce que le partage coûte
- **La place.** Calcul demi-heure par demi-heure, prix réels de 2026 et courbe solaire de 2025 déjà dans l'app, solaire servi d'abord [C]. Part des recettes perdue par la batterie :

| Centrale, par rapport à la batterie | 1 fois | 1,5 fois | 2 fois | 5 fois |
|---|---|---|---|---|
| L'opérateur connaît le soleil du lendemain | 7,2 % | non calculé | 4,0 % | non calculé |
| Il réserve le plus fort soleil du mois | 10,4 % | 7,0 % | 5,8 % | 3,9 % |
| **Retenu** | **7 %** | **5 %** | **4 %** | **3 %** |

- **La puissance souscrite.** Une centrale n'en paie presque pas ; une batterie qui se charge au réseau, si. Tarif du 01/08/2026 : 14,85 €/kW par an en moyenne tension. [CRE 2026-105](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260521_2026-105_Evolution_TURPE_7_HTA-BT.pdf), p. 24-26 [S]
- La moitié suffit : 261 k€ net par MW, contre 260 pour toute la puissance et 251 sans rien [C].
- **L'énergie.** 56 à 80 % de la charge vient du solaire sur place, sans rien payer au réseau. Le reste, aux heures choisies par la batterie, coûte 14 €/MWh en moyenne [C]. Les 7 €/MWh de la partie 9 étaient le tarif des heures les moins chères de l'année : trop optimiste.
- Chez un voisin : ni l'un ni l'autre dans le calcul. **À vérifier site par site** : mesuré sur les 57 sites assez gros, courbes types, en supposant la puissance souscrite égale à leur pointe de l'année, la moitié de la recharge tient dessous 78 % du temps, la totalité 47 % [C].

### Ce que cela change, centrale d'exemple [C]
1 000 kW à une centrale de 2 365, 250 et 150 kW chez deux voisins, 10 % aux hôtes. Rendement de l'investisseur, en normal, chaque ligne ajoutée à la précédente.

| | Rendement | Par an |
|---|---|---|
| Partie 9 | 2,4 % | +9 100 € |
| Énergie au vrai tarif, solaire sur place déduit | 2,6 % | +9 900 € |
| Puissance souscrite, **oubliée en partie 9** | 0,7 % | +2 600 € |
| Place laissée au solaire | 0,0 % | 0 € |
| **Raccordement en place, rien de neuf** | **0,0 %** | **0 €** |

| | Prudent | Normal | Optimiste |
|---|---|---|---|
| **Tout compté** | **jamais** | **0,0 %** | **17,1 %** |
| Travaux à 50 €/kW | jamais | −1,1 % | 15,4 % |
| Travaux à 150 €/kW | jamais | −3,1 % | 12,6 % |
| Achat groupé, 300 €/kWh | jamais | 2,0 % | 19,6 % |
| Prix d'achat de 250 €/kWh | −17,7 % | 6,1 % | 25,2 % |
| 126 k€/MW/an garantis 7 ans | jamais | 2,2 % | 8,8 % |
| Garantie et achat groupé | jamais | 4,1 % | 10,3 % |
| 1 400 kW à la centrale, rien aux hôtes | jamais | 2,6 % | 21,6 % |
| Les deux voisins seuls, rien aux hôtes | −10,4 % | 1,4 % | 16,6 % |

- Pour 8 % en normal : 230 €/kWh, ou 221 k€/MW/an garantis 7 ans.
- Poste neuf, 300 €/kW : −5,5 % en normal, 9,4 % en optimiste.
- **À demander au vendeur : ce que couvre son prix.** Coffrets et câbles en plus, le résultat bascule sous zéro.
