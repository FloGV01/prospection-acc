# Batteries dans une boucle : règles, coûts, marchés, mesures

Recherche du 01/01/2027, avant tout code. But : savoir ce qu'une batterie de 100 kW à 1 MW change pour une boucle, chez le producteur ou chez un voisin.

**Statuts.** [S] lu à la source. [E] lu seulement en extrait de recherche, à relire avant de s'en servir. [C] calcul fait ici. Légifrance refuse les robots (403) : aucun texte de loi lu directement.

## À retenir
1. **L'autoconsommation collective ne paie pas une batterie.** Elle rapporte 3 à 5 €/kWh installé et par an, pour un coût d'environ 50 [C].
2. **Le revenu vient du marché, surtout de la réserve secondaire (aFRR).** Il est élevé en 2025 et 2026, et très instable.
3. **126 centrales sur 147 sont probablement sous obligation d'achat** [C]. Leur batterie ne peut se charger que sur leur solaire : les marchés leur sont presque fermés.
4. **Le meilleur emplacement est chez un voisin** : aucune limite de charge dans le texte d'Enedis, et un acteur français vend déjà la réserve secondaire derrière le compteur de sites industriels [E].
5. **La réserve secondaire a déjà perdu 28 % entre 2025 et 2026** [C sur CRE et RTE]. Au rythme mesuré, une batterie de 250 kW mise en service en 2028 se rembourse tout juste en 15 ans.
6. **Tout dépend du contrat d'électricité du voisin.** À prix fixe, les trois scénarios perdent de l'argent [C].
7. **La prévision se remplace par un prix à demander** : 146 k€/MW/an garantis 7 ans, part de l'agrégateur déduite, suffisent pour 250 kW [C]. Voir la partie 5.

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
- **S11, CRE4 sol** : rien trouvé. **S17** : attestation de charge solaire [E], ajout après mise en service non confirmé.
- **Appels d'offres** : charge sur le réseau possible si un comptage la sépare (schéma S9). Aucun schéma n'existe pour batterie + consommateur + production soutenue. [Note CRE, 05/03/2026](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/260305_Note_PV_Stockage.pdf), p. 13-14 [S]
- **Prix négatifs** : charger la batterie avec le solaire fait perdre la prime, sauf exceptions. Même note, p. 24-25 [S]

### Réseau, taxes, raccordement
- **Tarif injection-soutirage** : réservé au stockage seul. Toute batterie couplée à une production ou à une consommation en est exclue. [CRE 2025-78](https://www.cre.fr/fileadmin/Documents/Deliberations/2025/250313_2025-78_Post-CSE_TURPE_7_HTA-BT.pdf), p. 134 [S]
- **Charge sur le réseau** : 7 à 20 €/MWh en HTA, 15 à 43 en basse tension au-dessus de 36 kVA. Note CRE, p. 15 [S]
- **Puissance souscrite évitée** : 0 à 36 €/kW/an selon les plages vraiment effacées [C, grille [CRE 2026-105](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260521_2026-105_Evolution_TURPE_7_HTA-BT.pdf)].
- **Accise** : charge exonérée, restitution à un consommateur taxée. [BOFiP, 18/09/2024](https://bofip.impots.gouv.fr/bofip/14357-PGP.html/identifiant=BOI-RES-EAT-000164-20240918) [E]. Batterie chez un consommateur : cas non trouvé.
- **Seuil de 250 kVA en basse tension** : en couplage alternatif, on additionne solaire et batterie. [Seuils, 26/11/2026](https://www.photovoltaique.info/fr/realiser-une-installation/raccordement/bien-choisir-sa-puissance-de-raccordement/connaitre-les-seuils-techniques-et-reglementaires/) [S]. Or 83 centrales sur 147 font 100 à 250 kW [C].
- **Coût de raccordement d'une batterie ajoutée** : aucun montant type trouvé, devis Enedis nécessaire.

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
- Contrats : 126 centrales probablement en obligation d'achat (21 MW), 21 probablement en appel d'offres (76 MW).
- Voisins de plus de 250 MWh par an : 430 au total.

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
- **Il suppose un site qui achète au prix du marché.** À prix fixe, il ne reste qu'environ 17 : décalage d'hiver (8) et capacité (9).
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
- Site à prix fixe, 250 kW : solde négatif dans les trois scénarios (-13 500, -9 100 et -2 900 € par an).
- **Ce tableau remplace celui de la partie 3** : celui-ci oubliait que la baisse court déjà avant la mise en service.

### La question retournée [C]
| | 100 kW | 250 kW | 1 MW |
|---|---|---|---|
| Revenu moyen pour rembourser, k€/MW/an | 118 | 100 | 79 |
| Revenu moyen pour gagner 7 % | 170 | 143 | 113 |

Offre d'agrégateur à demander pour 250 kW, part déduite, qui donne 7 % même si le marché s'effondre ensuite (k€/MW/an) :

| Durée garantie | Site au prix du marché | Site à prix fixe |
|---|---|---|
| 5 ans | 179 | 210 |
| 7 ans | 146 | 162 |
| 10 ans | 121 | 127 |
| 15 ans | 101 | 101 |

## 6. Ce qui reste incertain
- Revenu réel d'une petite batterie chez une entreprise, et partage avec l'agrégateur : demander une offre.
- Contrat d'électricité du voisin, prix fixe ou prix du marché : il change le résultat du tout au tout.
- Ce qu'un agrégateur sait valoriser chez un site à prix fixe : non trouvé.
- Suite de l'expérimentation après le 01/10/2027.
- Date réelle de la nouvelle convention Enedis.
- Accise et puissance souscrite d'une batterie chez un voisin.
- Coût de raccordement et exigences de l'assureur : devis.
