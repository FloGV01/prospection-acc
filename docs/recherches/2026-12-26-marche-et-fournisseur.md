# Marché, fournisseur et heures de soleil

Recherche indépendante faite sans voir nos valeurs, 26/12/2026. Ce que l'outil en retient : `../bp-2026-12.md`, partie 6.

**Chiffrage indépendant, état au 26/12/2026.** « Calcul » signale mes calculs. Légifrance était inaccessible (erreur 403).

## À savoir avant les chiffres
1. **2026 est une année cassée en deux.** Le spot moyen est de 61,9 €/MWh au 1er semestre (RTE), puis de 123 en août et 212 en novembre (un acteur du stockage, vendeur). Ne prolonge pas 2027 sur dix ans.
2. **Hors de tes cinq points, mais décisif : l'accise.** Le budget 2027, adopté le 18/12, supprime le tarif nul d'accise sur l'électricité partagée via le réseau public, opérations en cours comprises. Il n'était pas promulgué dans les sources lues ([ECOinfos](https://www.les-energies-renouvelables.eu/article/actualites/reglementations/budget-2027-adopte-photovoltaique-s06-s10-2982/)). Le taux entreprises serait de 26,35 €/MWh, vu seulement dans un extrait de recherche.

## 1. Prix à terme, France, base
- Trois courtiers concordent (18/12, 23/12 ; le dernier affiché au 25/12, jour férié, date douteuse). Ce sont des vendeurs qui relaient tous EEX : le recoupement vérifie la recopie, pas la source. Je n'ai pas consulté EEX directement.
- **Pic récent :** 121,24 pour 2027 le 3/12 (un courtier).
- **Pièges écartés :**
  - 64,12 pour « CAL-27 » (TotalEnergies, 1/12) : c'est très probablement du gaz.
  - Environ 58 (article de mars 2026) : périmé, pas faux. La moyenne du 1er semestre était de 54,02 (RTE).
- **Divergence :** RTE projette 35 à 50 €/MWh en 2030 si la demande reste faible, environ 80 si l'électrification est forte (cité par le [Cérémé](https://cereme.fr/wp-content/uploads/2026/08/Bilan-previsionnel-2025-2035-lanalyse-du-Cereme-1.pdf), document non neutre).

## 2. Prix capté par le solaire
Deux mesures à ne pas mélanger :

| Année | Spot moyen | M0 PV (hors heures négatives) | Capté EDF OA (heures négatives incluses) |
|---|---|---|---|
| 2023 | environ 97 (calcul) | 85, soit 88 % | 80, soit 82 % |
| 2024 | 58 | 42, soit 73 % | 33, soit 57 % |
| 2025 | 61 | 40, soit 66 % | 29,3, soit 48 % (calcul) |

- La même note CRE donne aussi 43,6 pour le M0 2025, contre 63,9 pour le ruban sur les heures positives (68 %).
- **Chiffre piège :** « 6,34 €/MWh » pour le solaire 2025 (CRE, tableau 9). Il est faussé par les ventes à terme ; le bon est 29,29 (tableau 11).
- **2026 :** aucune valeur annuelle trouvée. Repères : 34,5 % au 2e trimestre (un acteur du stockage, vendeur) ; 72,82 €/MWh en août (un courtier), soit environ 59 % (calcul).
- **2030 et 2035 :** rien trouvé. Essayé : RTE (chapitre production), CRE, Cour des comptes, Trésor (403), Aurora, Montel, Afry. Les valeurs du tableau sont mes hypothèses.

## 3. Ce qu'ajoute le fournisseur
Référence : l'empilement des tarifs réglementés (CRE), pas une marge observée en offre de marché.

- **Frais commerciaux hors CEE :** 7,11 €/MWh (tarifs jaune et vert) ; 13,27 (bleu professionnel, calcul).
- **Marge :** 2,5 % du tarif hors taxes, soit 4,06 €/MWh en bleu non résidentiel.
- **CEE :** 6,98 (jaune et vert), 7,05 (bleu non résidentiel). Au prix du marché : 11,4 (calcul : coefficient 0,731, précarité 0,364, cours relevé chez un courtier en novembre).
- **Capacité :** 3,13 €/MWh en moyenne annuelle, pour l'hiver 2026-2027 seulement.
- **Écarts :** 0,50 €/MWh, soit 1 % du prix base. Environ 1,1 au prix 2027 (calcul).
- **Profil :** aucun chiffre séparé trouvé.

**Évités sur les kWh partagés ?**
- **Au tarif réglementé : oui, en facturation.** Le barème « autoconsommation collective » ne facture que le réseau sur les flux autoproduits ([CRE, annexe B](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260715_2026-147_TRVE_Annexe_B.pdf)). La prime fixe est en revanche un peu plus élevée.
- **CEE : probablement oui.** L'obligation porte sur les ventes aux ménages et au tertiaire éligible ([DGEC](https://www.ecologie.gouv.fr/sites/default/files/documents/Note%20de%20calcul%20des%20coefficients%20d%27obligation%20P6_D%C3%A9cretpubli%C3%A9_v2.pdf)). Les ventes à l'industrie n'y figurent pas.
- **Capacité : presque pas.** Elle dépend de la consommation d'hiver, de 7 h à 10 h et de 17 h à 20 h, sur 22 jours au plus. Le solaire y produit peu. Les [règles RTE](https://www.services-rte.com/files/live/sites/services-rte/files/R%C3%A8gles%20de%20fonctionnement%20du%20m%C3%A9canisme%20de%20capacit%C3%A9%20vPPS.pdf) ne mentionnent pas l'autoconsommation collective.
- **Marge et écarts : pas garanti en offre de marché.** Le fournisseur peut les reporter sur l'abonnement ou le complément. Lis le contrat de chaque participant.

## 4. Valeur aux heures de soleil
Tarif jaune de plus de 36 kVA, longue utilisation, août 2026, part énergie seule (calcul : prix du barème moins réseau) :

- Heures pleines hiver 127 €/MWh, creuses hiver 85, **pleines été 66**, creuses été 65.
- Moyenne pour une consommation plate : 85. Rapport pleines été / moyenne : **0,78** (0,82 en tarif vert).
- Pondéré par une production solaire supposée (27 % de novembre à mars) : environ 0,95. L'hiver remonte la moyenne.
- **Heures creuses d'après-midi :** passer de pleines à creuses en été ne retire qu'environ 2 % sur l'énergie de ce tarif. Phase 2 du 1/12/2026 à fin octobre 2027 ; professionnels au 2e semestre 2027 ([Enedis](https://www.enedis.fr/presse/heures-creuses-enedis-poursuit-la-modernisation-du-dispositif-en-ajoutant-la-saisonnalite)).
- **Le spot est bien plus dur :** au 1er semestre 2026, le prix de 14 h était négatif 37 % du temps (CRE). Un client indexé sur le spot gagne donc peu à acheter ton solaire.

## 5. Prix négatifs
- **Heures :** 361 en 2024 (CRE ; RTE dit 352), 513 en 2025, 568 au 8/10/2026. Les « 800 heures » d'un courtier incluent les prix nuls.
- **Obligation d'achat, moins de 1 MW :** pas d'arrêt imposé aujourd'hui. Le budget 2027 permet d'abaisser le seuil à **100 kW** par arrêté, au plus tard le 31/12/2027, avec 90 à 100 % de compensation ([L'Écho du Solaire](https://www.lechodusolaire.fr/budget-2027-le-gouvernement-veut-resilier-les-contrats-solaires-de-2006-a-2010-et-etendre-larret-en-prix-negatifs-des-100-kw/), [Tesla-mag](https://www.tesla-mag.com/budget-2027-adopte-installateurs-bornes-photovoltaique/)).
- **Complément de rémunération :** pas de complément sur ces heures, d'où l'arrêt. Productible moyen de 429 centrales : 1 230 h en 2022, 1 150 en 2023, 930 en 2024 (CRE).

## Tableau final

| Entrée | Bas | Central | Haut | Unité | Source | Date | Preuve |
|---|---|---|---|---|---|---|---|
| Base 2027 | 110,7 | 112,7 | 121,2 | €/MWh | Trois courtiers | 3 au 25/12/26 | vendeur (EEX) |
| Base 2028 | 69,1 | 74,0 | 74,6 | €/MWh | Un courtier et les mêmes | idem | vendeur (EEX) |
| Base 2029 | 61,2 | 65,5 | 65,9 | €/MWh | idem | idem | vendeur (EEX) |
| Base 2030, marché | 65,7 | 66,0 | 66,6 | €/MWh | idem | 18 au 25/12/26 | vendeur (EEX) |
| Base 2030, RTE | 35 | aucun | 80 | €/MWh | Cérémé citant RTE | 08/26 | étude, indirecte |
| Capture 2023 | 82 | 88 | 88 | % | [CRE, note PV](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/260305_Note_PV_Stockage.pdf) | 03/26 | étude CRE |
| Capture 2024 | 57 | 73 | 73 | % | idem | 03/26 | étude CRE |
| Capture 2025 | 48 | 66 | 68 | % | idem, [CRE, annexe 3](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260715_2026-149_CSPE_2026-2027_annexe_3.pdf) | 07/26 | officiel, 48 calculé |
| Spot 2024 / 2025 | | 58 / 61 | | €/MWh | [RTE](https://assets.rte-france.com/prod/public/2026-02/Bilan-electrique-2025-principaux-resultats.pdf) | 02/26 | étude RTE |
| Spot 2026, janvier à novembre | | environ 101 | | €/MWh | [RTE S1](https://assets.rte-france.com/prod/public/2026-07/2026-07-16-bilan-semestre1.pdf), un acteur du stockage | 12/26 | calcul |
| Capture 2026, année | | rien trouvé | | % | repères au point 2 | | aucune |
| Capture 2030 | 35 | 45 | 60 | % | mon hypothèse | | aucune |
| Capture 2035 | 30 | 45 | 60 | % | mon hypothèse | | aucune |
| Frais commerciaux hors CEE | 7,1 | 7,1 | 13,3 | €/MWh | [CRE 2026-06](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260114_2026-06_TRVE_2026.pdf) | 01/26 | officiel, haut calculé |
| Marge normale | 2,5 % du tarif | 4,06 | rien trouvé | €/MWh | [CRE 2026-147](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260715_2026-147_TRVE.pdf) | 07/26 | officiel |
| CEE | 6,4 (calcul) | 7,0 | 11,4 (calcul) | €/MWh | CRE 2026-06, [décret P6](https://images.connaissancedesenergies.org/articles/pdf-actualites/joe-20251104-0259-0021.pdf) | 01 à 11/26 | officiel et calcul |
| Capacité | 0,7 (calcul) | 3,13 | 5,7 (calcul) | €/MWh | CRE 2026-147, [CRE 2026-186](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260910_2026-186_Parametres_du_cout_unitaire_du_mecapa_PL_26-27.pdf) | 07 et 09/26 | officiel, bornes calculées |
| Écarts | 0,5 | 0,5 | 1,1 (calcul) | €/MWh | CRE 2026-06 | 01/26 | officiel |
| Profil | | rien trouvé | | €/MWh | | | aucune |
| Pleines été / moyenne | 0,76 | 0,78 | 0,82 | rapport | CRE, annexe B | 08/26 | calcul sur officiel |
| Heures négatives 2024 | 352 | 361 | 361 | h | RTE, [CRE](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/Eclairage_2_Prix-negatifs.pdf) | 10/26 | étude CRE |
| Heures négatives 2025 | 513 | 513 | 513 | h | RTE, CRE | 10/26 | étude CRE |
| Heures négatives 2026 | 568 | année incomplète | inconnu | h | CRE | 08/10/26 | étude CRE |

## Ce dont je ne suis pas sûr
- **Capture 2030 et 2035 :** ce sont mes hypothèses. Teste-les en sensibilité.
- **Capacité après mars 2027 :** le montant dépend des prochaines enchères. Les bornes sont de simples règles de trois sur le prix en €/MW.
- **Rapport 0,78 :** il vient des tarifs réglementés, réservés aux entreprises de moins de 10 salariés et 2 M€. Une offre de marché peut être très différente.
- **Report des coûts par les fournisseurs :** aucune source sur leur pratique réelle en autoconsommation collective.
- **Budget 2027 :** promulgation, avis du Conseil constitutionnel et arrêté sur le seuil de 100 kW à surveiller. Je n'ai lu que la presse, pas le texte.
- **Calendrier 1 à 5 MW en prix négatifs (1/03/2027) :** presse seulement.
