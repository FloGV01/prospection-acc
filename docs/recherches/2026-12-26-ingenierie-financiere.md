# Business plan d'une opération d'autoconsommation collective (ACC) autour d'une centrale solaire existante

> Recherche faite par un agent le 26/12/2026. Relu à la source par Claude : articles 68 et 165 de la loi de finances 2027, décret 2026-561. Le reste est à recouper avant de s'en servir devant un client.

Recherche arrêtée au 26/12/2026. Centrale déjà construite, de 36 kW à 9 MW, sous contrat d'achat, complément de rémunération (CR) ou appel d'offres (AO). Lecteur visé : le développeur ou l'organisateur de l'opération, pas la banque.

**Comment lire les niveaux de preuve**
- Sans mention : lu dans le document d'origine.
- **[AC]** : acteur commercial, chiffre de vendeur.
- **[NV]** : non vérifié à la source (extrait de recherche, page bloquée ou connaissance générale).
- **[REC]** : recommandation ou hypothèse de ma part, sans source qui l'impose.
- **[CALC]** : calcul fait ici à partir de chiffres sourcés ou d'hypothèses annoncées.

---

## 0. L'essentiel

1. **Le bon business plan est un écart** : monde « avec ACC » moins monde « sans ACC ». La construction, la dette d'origine, la maintenance et l'IFER existent dans les deux mondes et s'annulent.
2. **Le kWh vendu au voisin n'est pas gratuit** : il coûte au producteur le tarif de soutien ou le prix de marché qu'il aurait touché.
3. **Le TRI est trompeur** : la mise de départ est de quelques milliers d'euros, il affiche donc des centaines de pour cent sans rien dire de la valeur créée. Garder les euros par an, la VAN de l'écart, le délai de retour et les points morts.
4. **Trois effets contractuels peuvent annuler le gain** :
   - la prime pour prix négatifs perdue dans les nouveaux contrats d'AO dès qu'un voisin consomme ;
   - l'indemnité de résiliation, si l'on veut sortir du contrat ;
   - la rigidité : part fixe bloquée 2 ans, et deux changements au plus sur la vie du contrat dans les AO 2026.
5. **À partir du 1er juillet 2027, la répartition maximise l'énergie partagée**. On ne choisira plus kWh par kWh ce qui part au voisin. Les vrais leviers seront la part fixe et le choix des voisins.
6. **L'horizon crédible est celui des contrats signés avec les voisins, pas 20 ans.**

---

## 1. Structure du business plan

### 1.1 Le raisonnement en écart

    Gain annuel du producteur
      = kWh partagés x (prix ACC - recette unitaire perdue)
        - frais ACC à sa charge - impayés
        +/- effets de contrat (prime prix négatifs, plafond d'heures, indemnité)

Recette unitaire perdue, selon le régime :

| Régime | Ce que le producteur perd par kWh partagé | Point d'attention |
|---|---|---|
| Contrat d'achat (S11, S17, S21) | Le tarif d'achat indexé du contrat | Au-delà du plafond d'heures, seulement le tarif réduit. Il faut donc suivre l'heure à laquelle le plafond est atteint |
| Complément de rémunération | Environ le tarif de référence T : prix de marché + (T - prix de référence M0), corrigé de l'écart entre son profil et M0 et des frais d'agrégateur | Aux heures négatives, la recette perdue est faible, mais la prime peut être perdue (voir 5.3) |
| Vente au marché, après contrat | Prix capté solaire moins frais d'agrégateur | C'est là que l'ACC a le plus de valeur |

La règle « volumes nets » est confirmée dans les textes récents. L'arrêté S21 applique le tarif à l'injecté net des volumes ACC ([arrêté du 6/10/2021](https://www.legifrance.gouv.fr/loda/id/LEGITEXT000044174796), Légifrance, lu le 26/12/2026). Le cahier des charges de l'AO simplifié P2 2026 déduit aussi l'énergie ACC du volume bénéficiant du CR.

**Ce qui s'annule et doit sortir du calcul de décision** : construction, amortissement, dette d'origine, maintenance courante, loyer, IFER, assurance de base. Ils figurent dans une vue « santé de la centrale », séparée.

**Ce qui ne s'annule pas** : frais de montage, abonnement PMO et logiciel, facturation, impayés, assurance ou avenants supplémentaires, temps passé, frais d'agrégateur si le contrat est renégocié, impôt sur le gain.

### 1.2 Trois points de vue

| Acteur | Sa question | Son résultat | Son seuil |
|---|---|---|---|
| Producteur | « Est-ce que je gagne plus qu'avec mon contrat seul ? » | Gain net annuel, VAN de l'écart | **Prix plancher** |
| Chaque voisin | « Est-ce que ma facture baisse, et de combien si le marché baisse ? » | Économie en euros et en % de la facture | **Prix plafond** |
| PMO | « Est-ce que mes comptes s'équilibrent ? » | Budget à l'équilibre | Cotisation minimale |
| Prestataire | « Est-ce que mon temps est payé ? » | Marge par opération et par heure | Honoraire minimal |

La PMO et le prestataire doivent rester séparés, même si la même personne fait les deux métiers.

    Prix plancher producteur = recette unitaire perdue + frais ACC par kWh + provision impayés + marge minimale
    Prix plafond voisin      = coût variable évité chez son fournisseur
                               +/- écart de TURPE - frais ACC facturés - décote exigée

- Si le plancher dépasse le plafond, il n'y a pas d'opération. C'est le **premier test** à afficher.
- Le prix ACC ne crée pas de valeur : il la partage. Le gain total ne dépend que de l'écart entre coût évité par le voisin et recette perdue par le producteur, moins les frais et taxes.

### 1.3 Ordre des tableaux recommandé [REC]

1. **Synthèse** : une phrase de verdict, quatre chiffres, un graphique.
2. **Hypothèses** : toutes les entrées, avec basse, centrale, haute, source, date.
3. **Énergie** au pas de 15 ou 30 minutes : production, consommation de chaque voisin, partagé, surplus.
4. **Référence sans ACC** : recettes de la centrale, année par année, jusqu'à la fin du contrat puis après.
5. **Avec ACC** : mêmes lignes, volumes nets.
6. **Écart du producteur**.
7. **Voisins** : une ligne par entreprise, facture avant et après.
8. **Organisateur** : budget PMO, puis compte du prestataire.
9. **Consolidation et partage du gain** : contrôle que les transferts internes s'annulent.
10. **Flux annuels** : gain net, cumul, trésorerie, TVA à part.
11. **Compte de résultat** de la centrale (vue secondaire).
12. **Dette** (option) : vérifier que le DSCR ne se dégrade pas.
13. **Sensibilités**.
14. **Scénarios et risques** : départ d'un voisin, impayé, prix bas, changement de règle.
15. **Sources et version des règles**.

### 1.4 Dix pièges à bloquer dans l'outil

1. Compter la recette ACC sans retirer la recette perdue.
2. Compter le prix ACC comme gain chez le producteur **et** comme économie chez le voisin dans le total.
3. Prolonger le prix élevé de 2027 sur 10 ans (voir 4.3).
4. Comparer le prix ACC au prix TTC du voisin. Une entreprise récupère en général la TVA : raisonner hors taxes.
5. Oublier que le voisin paie toujours le réseau sur les kWh partagés.
6. Calculer l'énergie partagée en moyenne annuelle ou mensuelle au lieu du pas de mesure.
7. Appliquer l'accise nulle à toutes les centrales, alors qu'il y a un seuil de puissance (voir 5.4).
8. Donner la même indexation au tarif de soutien et au prix ACC.
9. Ignorer la date de fin du contrat de soutien.
10. Supposer les voisins fidèles 20 ans.

### 1.5 Exemple fictif [CALC]

Hypothèses inventées : 600 MWh partagés, prix ACC 95 €/MWh, recette perdue 80 €/MWh, montage 8 000 €, frais fixes 1 500 €/an, 12 voisins à 60 €/an chacun. Aucune indexation, avant impôt.

| Résultat | Valeur |
|---|---|
| Gain brut | 9 000 €/an |
| Gain net | 6 780 €/an |
| Retour des frais de montage | 1,2 an |
| VAN à 5,5 %, sur 4 ans | 15 765 € |
| VAN à 5,5 %, sur 10 ans | 43 105 € |
| Prix plancher, montage étalé sur 4 ans | 87,0 €/MWh |
| Point mort (voisins de 50 MWh/an, montage étalé sur 4 ans) | 5,1, donc 6 voisins |
| TRI sur 10 ans | 85 % |
| TRI si le montage ne coûte que 1 000 € | 678 %, avec une VAN de seulement 50 105 € |

Le TRI est multiplié par 8 quand la VAN n'augmente que de 16 %. C'est la preuve chiffrée qu'il ne faut pas le mettre en avant.

---

## 2. Indicateurs

### 2.1 Tri

| Indicateur | Verdict | Pourquoi |
|---|---|---|
| Gain net annuel et cumulé | **Garder, en premier** | Compris par tous |
| VAN de l'écart | **Garder** | Mesure la valeur créée et tient compte du temps |
| Délai de retour des frais de montage | **Garder** | Risque réel de l'organisateur |
| Prix plancher et prix plafond | **Garder** | Dit si l'accord est possible et où négocier |
| Point mort en voisins **et** en MWh | **Garder les deux** | Un gros consommateur de jour vaut plus que dix petits |
| Économie par voisin, en euros et en % | **Garder** | Argument de signature |
| Taux d'autoproduction et part de production partagée | **Garder** en appui | Expliquent le gain, ne le mesurent pas |
| Marge du prestataire par opération et par heure | **Garder**, vue privée | Ton propre modèle économique |
| TRI | **Écarter de la synthèse** | Mise minuscule, résultat absurde |
| LCOE | **Écarter de la décision** | Coût passé, irrécupérable. Utile seulement pour informer ou pour comparer l'après-contrat au coût d'exploitation restant |
| DSCR | **Seulement s'il reste une dette** | Vérifier qu'il ne baisse pas et si l'accord du prêteur est requis |
| Seuil de rentabilité comptable | **Remplacer** par le point mort | Même idée, plus parlant |

Le DSCR est la trésorerie disponible divisée par l'échéance de dette. Sous 1,0, une échéance au moins ne peut pas être honorée ([guide solaire de l'IFC, chapitre 15](https://documents1.worldbank.org/curated/en/269661484651089911/pdf/99396-FRENCH-IFC-Solar-Report-PUBLIC.pdf)).

Formule du point mort :

    N voisins = (frais fixes annuels + montage / durée retenue)
                / (MWh partagés par voisin x marge par MWh - frais annuels par voisin)

Elle n'est qu'une approximation : les MWh par voisin baissent quand la production est déjà bien absorbée. L'outil doit recalculer l'énergie en ajoutant les voisins un par un.

### 2.2 Taux d'actualisation

| Repère | Valeur | Source |
|---|---|---|
| Coût moyen du capital retenu, sol | 4 % (un tableau du même rapport affiche 5 %) | [ADEME, Coûts des EnR, éd. 2024, données 2022](https://www.connaissancedesenergies.org/sites/connaissancedesenergies.org/files/pdf-actualites/evolution-cout-energies-renouvelables-et-recuperation-entre-2012-2022-rapport-final_web.pdf) |
| Idem, toitures petites, moyennes et grandes | 5 % | Même rapport |
| TRI projet avant impôt, 20 ans, dossiers PPE2 : sol | 4,5 % | [CRE, rapport 2026-02, 15/01/2026](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/Rapport_Evaluation_Regime_AO_CE.pdf) |
| Idem, bâtiment | 4,4 % | Même rapport |
| Idem, autoconsommation | 7,7 % | Même rapport. La CRE l'explique par des économies de facture plus incertaines |
| Taux d'emprunt, 1er semestre 2025 | 3 à 4 % | [CRE, rapport 2026-01, 15/01/2026](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/Rapport_Maj_BILAN_AO_2025.pdf) |

**Proposition [REC]** : 4 % bas, **5,5 % central**, 8 % haut, en valeur nominale avant impôt. Le gain ACC dépend de contrats courts et de prix de marché : il est plus risqué que le tarif garanti, d'où un central au-dessus de 4 à 5 %.

- Petit solaire : partir de 5 à 6 %. Grand solaire : 4,5 à 5,5 %. L'écart entre tailles est faible dans les sources.
- Je n'ai trouvé **aucune source** donnant un taux propre à l'ACC sur centrale existante.
- Sur 4 ans, le taux compte peu : dans l'exemple, la VAN va de 16 611 € (4 %) à 14 456 € (8 %). Le volume, le prix et la fidélité des voisins pèsent davantage.

---

## 3. Coûts

### 3.1 Coûts propres à l'ACC

| Poste | Ordre de grandeur | Source |
|---|---|---|
| Étude d'opportunité / faisabilité | 600 € / 1 900 € | Un prestataire [AC], HT ou TTC à confirmer |
| Total de la première réunion à la mise en service | 3 000 €, puis 400 €/an | Un prestataire [AC] |
| PMO déléguée | +250 €/an jusqu'à 10 participants, puis 15 € par participant, 10 € au-delà de 50 | Un prestataire [AC] |
| Mise en service | 400 € HT | Un prestataire [AC] |
| Logiciel | 2 € HT/compteur/mois en autonomie, 3 € avec PMO déléguée | Un prestataire [AC] |
| Logiciel, marché | 1 à 3 € HT/compteur/mois, 7 à 30 € HT par consommateur selon service | [ECOinfos, 4/12/2026](https://www.les-energies-renouvelables.eu/conseils/autoconsommation/autoconsommation-collective-energie-panneau-solaire-photovoltaique/logiciel-autoconsommation-collective/) [AC] |
| Simulateur professionnel | 1 990 € HT/an | ECOinfos [AC] |
| Gestion déléguée | 1 à 2 c€/kWh | ECOinfos [AC] ; même fourchette dans les premiers retours de [photovoltaique.info](https://www.photovoltaique.info/fr/tarifs-dachat-et-autoconsommation/autoconsommation/autoconsommation-collective/modele-economique/) |
| Adhésion à une PMO mutualisée | 100 € | [SDEE Lozère, délibération 25.05.04, 2025](https://sdee-lozere.fr/wp-content/uploads/2025/10/99_DE-DE.25.05.04-ENR-Adhesion-LaPMO-autoconso-collective.pdf) |
| Entrée / incident de paiement | 40 € / 25 € | Un prestataire, 09/2026 [AC] |
| Offre complète avec facturation, ancienne | environ 50 000 € de mise en place, jugée inadaptée à une petite opération | [Étude PEGASUS, 33 consommateurs, vers 2019](https://www.auvergnerhonealpes-ee.fr/fileadmin/migration/mediatheque/enr/Documents/Reseaux/PEGASUS/Etude_economique_PEGASUS_final.pdf) |
| Frais Enedis par opération | 86 €/an | CRE 2018 [NV], à revérifier dans le TURPE actuel |
| Juridique (statuts, contrats, relecture) | 1 500 / 4 000 / 10 000 € | **[REC], aucune source trouvée** |
| Assurance responsabilité civile de la PMO | 200 / 500 / 1 500 €/an | **[REC], aucune source trouvée** |

**Attention à l'unité.** 1 à 2 c€/kWh, c'est 10 à 20 €/MWh, soit 6 000 à 12 000 €/an pour 600 MWh [CALC]. Dans l'exemple du 1.5, cela consomme les deux tiers du gain ou davantage. Un forfait par compteur est bien moins cher quand les voisins consomment beaucoup.

### 3.2 Comment les coûts montent avec le nombre

- **Fixes** : étude, statuts, convention, assurance.
- **Par participant** : recrutement, contrat, compteur dans le logiciel, facture, relance.
- **Par paliers** : comptabilité et support, quand on dépasse ce qu'une personne suit.
- **Par kWh** : seulement avec certains prestataires.

À fin septembre 2026 : 2 620 opérations et 29 757 participants (un prestataire citant Enedis, source secondaire), soit **11,4 participants par opération** [CALC]. L'opération type est donc petite : les frais fixes y pèsent lourd.

### 3.3 Impayés

Aucun taux propre à l'ACC trouvé. **[REC]** : 0,5 % / 1,5 % / 4 % des ventes, plus un test « le plus gros voisin ne paie pas pendant 3 mois ». Ce test est plus utile qu'un pourcentage moyen, car une dizaine de clients ne font pas une statistique.

### 3.4 Exploitation de la centrale (vue secondaire)

Repères CRE du [rapport du 28/02/2019](https://cre.fr/content/download/20543/261330), en €/kWc/an :

| Segment | Exploitation | Fiscalité |
|---|---|---|
| Bâtiment 100 à 500 kWc | 16,5 | 8,2 |
| Bâtiment 0,5 à 2,5 MWc | 15,1 | 8,0 |
| Bâtiment 2,5 à 8 MWc | 14,8 | 8,0 |
| Sol 0,5 à 2,5 MWc | 18,4 | 8,5 |
| Sol 2,5 à 10 MWc | 15,2 | 8,4 |
| Ombrières (trois tranches) | 20,5 à 23,3 | 8,4 à 8,9 |

- **Mise à jour** : exploitation de 20 à 25 €/kWc/an. De 2021 à 2025, +20 % sur bâtiment et +25 % au sol, dont assurances +103 % et loyers +56 % (CRE, rapport 2026-01).
- **ADEME, données 2022** : environ 17 € HT/kWc/an.
- **Maintenance préventive** : 5 à 8 € HT/kWc/an de 36 à 500 kWc, 3 à 5 € pour les grands sols ([photovoltaique.info](https://www.photovoltaique.info/fr/preparer-un-projet/quel-modele-economique/connaitre-les-couts-et-evaluer-la-rentabilite/couts-de-fonctionnement/)).
- **Assurance** : 0,5 à 0,8 % du montant des travaux par an (même page).
- **Onduleurs** : remplacement vers 10 ans, environ 0,1 €/Wc en grande puissance, 0,3 €/Wc en résidentiel (même page).
- **Moins de 100 kWc** : pas de repère CRE dans ce tableau. Demander les factures réelles.

**IFER** ([CGI, art. 1519 F](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000054356142), version du 1/09/2026), à partir de 100 kW :

| Cas | Tarif |
|---|---|
| Mise en service après le 1/01/2021, pendant 20 ans | 3,588 €/kW |
| Autres centrales | 8,62 €/kW |
| Autres centrales, de 2027 à 2029 (majoration de 7,54 €) | **16,16 €/kW** |

Pour 1 MW ancien, cela fait 16 160 €/an [CALC]. Neutre pour décider de l'ACC, mais important pour la santé de la centrale.

**CFE** : 0,6 €/kWc en moyenne (CRE 2019). **Taxe foncière** : quasi nulle en toiture, due au sol et sur ombrières. Demander les avis d'imposition.

---

## 4. Long terme

### 4.1 Production

- **Dégradation** : médiane de 0,5 %/an dans une étude bibliographique, environ 0,75 %/an sur 1 700 sites américains, et 0,66 %/an mesuré sur 31 ans sur la première centrale raccordée en France ([photovoltaique.info, durée de vie](https://www.photovoltaique.info/fr/realiser-une-installation/choix-du-materiel/caracteristiques-des-panneaux-photovoltaiques/performance-des-modules-photovoltaiques/duree-de-vie-des-modules/)). Proposition : 0,3 / 0,5 / 0,75 %. Effet après 10 ans : -3 / -5 / -7 % [CALC].
- **Partir de la production mesurée**, pas de l'étude d'origine.
- **Disponibilité** : 97 / 98,5 / 99,5 % [REC]. Le modèle de contrat de l'IFC propose 99 % à titre d'exemple. Ne pas l'appliquer deux fois si la production mesurée contient déjà les pannes.
- **Durée de vie** : 25 ans (ADEME), 30 ans avec deux renouvellements d'onduleurs (photovoltaique.info).

### 4.2 Prix capté et prix négatifs

| Donnée | Valeur | Source |
|---|---|---|
| Spot moyen 2025 | 61 €/MWh | [RTE, Bilan prévisionnel, analyse économique, 15/07/2026](https://assets.rte-france.com/prod/public/2026-07/2026-07-15-bilan-previsionnel-analyse-economique.pdf) |
| Prix capté solaire 2025 | 40 €/MWh | Même document |
| Décote du solaire en heures positives | -32 % | [CRE, note PV et stockage, 5/03/2026](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/260305_Note_PV_Stockage.pdf) |
| Valorisation OA solaire à court terme | 33 €/MWh en 2024, 32 € de janvier à mai 2025 | Même note |
| Heures à prix négatif | 352 en 2024, 513 en 2025 | CRE, rapport 2026-07 sur les marchés de gros, 17/06/2026 ([communiqué](https://www.cre.fr/fileadmin/Documents/Communiques_de_presse/2026/260625_CP_Rapport_surveillance_marches_de_gros.pdf)) |

RTE précise que plus de la moitié de ces épisodes sont très faiblement négatifs, entre 0 et -0,1 €/MWh. Ce détail est important pour la prime (voir 5.3).

### 4.3 Prix de marché

| Échéance, base | €/MWh |
|---|---|
| 2027 | 113,67 |
| 2028 | 74,59 |
| 2029 | 65,85 |
| 2030 | 66,56 |

Source : note d'un courtier du 21/12/2026 [AC]. À recouper avec EEX avant tout devis.

- **2027 est un pic.** Utiliser une valeur par année, jamais un prix unique indexé.
- **Tendance basse** : RTE projette 35 à 50 €/MWh (euros 2024) en 2030 si la consommation stagne, contre environ 80 € en forte électrification. RTE précise que ce ne sont pas des prévisions.
- **Proposition pour 2030 et après** : 40 / 60 / 80 €/MWh. Le central s'appuie sur le terme 2030 arrondi vers le bas.
- Pour un voisin, partir de **son contrat réel** jusqu'à son échéance, puis de ces trajectoires.

**Corrélation à respecter** : un marché bas réduit le prix plafond du voisin, mais pas le tarif garanti du producteur. L'opération se ferme alors par le côté du voisin. Une fois le contrat de soutien terminé, les deux baissent ensemble.

### 4.4 Indexation

- **S11 et S17** : L = 0,8 + 0,1 travail + 0,1 prix industriels ([arrêté du 9/05/2017](https://www.legifrance.gouv.fr/loda/id/LEGITEXT000034792563) et arrêté du 4/03/2011).
- **AO sol P9, 2026** : 0,8 + 0,15 travail + 0,05 prix industriels.
- Dans les deux cas, **20 % seulement est indexé** : 2 % d'inflation donne environ +0,4 %/an [CALC], même ordre de grandeur que celui publié par un acteur du marché [AC].
- **Prix ACC** : 0 / 1 / 2 %/an [REC]. Un acteur du marché cite 0,4 à 2,5 % [AC].

### 4.5 Prix de vente et durée des contrats

- **Prix observés** : 8 à 11 c€/kWh HT sur une centaine de projets en 2026 (un acteur du marché) [AC]. Un autre cas va de 6 à 12 c€ selon la saison, après une révision due à la baisse du marché (un acteur du marché, six retours) [AC].
- **Durées** : 1 à 15 ans (un acteur du marché) [AC] ; 5 à 10 ans pour une opération de 20 industriels et 6 MWc [AC].
- **Contrat public type** (un exemple, pas la règle : l'article L. 331-5 du code de l'énergie permet un contrat plus long en ACC, selon l'amortissement ; 4 ans ne limite que les accords-cadres, L. 2125-1 de la commande publique, lus le 31/12/2026) : 12 mois, trois reconductions, 4 ans au plus, préavis de 180 jours, sortie libre dans le mois suivant un changement de prix ([SEM Albret, 2025, projet annexé à une délibération](https://www.albretcommunaute.fr/images/2-Collectivite/Les_decisions/Les_deliberations/DE_005_2025_Autoconso_Elec_SEM_ALBRET_Contrat_CGV_20250129_20241231_PROJETDELIB_annexe_3.pdf)).

**Horizon recommandé [REC]** : VAN principale sur la durée ferme des contrats, VAN secondaire sur 10 ans ou jusqu'à la fin du soutien. Toujours afficher les deux.

**Départs** : 2 / 7 / 15 % du volume par an [REC, aucune statistique trouvée], plus un test « le plus gros voisin part en année 2 ».

---

## 5. Règles et fiscalité

### 5.1 Répartition de l'énergie

- **Texte** : [décret 2026-561 du 26/06/2026](https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000054341099) et son rectificatif du 5/07/2026.
- **D.315-4, au 1er juillet 2027** : l'énergie partagée devient le maximum possible à chaque pas, soit le plus petit des deux totaux, production ou consommation. Certains articles de presse annoncent cette règle dès l'été 2026 : c'est inexact pour ce point.
- **D.315-9** : une part fixe de production peut rester hors de l'opération. Elle est constante et modifiable au plus tôt après 2 ans.
- **D.315-6** : pour les contrats PMO conclus après le 1/07/2026, les coefficients sont transmis avant la clôture du marché de la veille.
- **Contentieux** : deux demandes de suspension rejetées en 2026 pour défaut d'urgence, le fond reste à juger ([décision du 9/09](https://www.seban-associes.avocat.fr/?p=130314), [décision du 12/10](https://www.seban-associes.avocat.fr/?p=130563)).

L'outil doit donc avoir **deux moteurs de répartition**, avant et après le 1/07/2027.

### 5.2 Participer en gardant son contrat

| Contrat | ACC possible ? | Niveau de preuve |
|---|---|---|
| S21 | Oui, y compris en vente avec injection en totalité | Arrêté lu |
| AO sol P9 et AO simplifié P2 (2026) | Oui, sur information du cocontractant | Cahiers des charges lus |
| S11 et S17 | L'arrêté lu ne traite pas l'ACC | **À demander à l'acheteur, par écrit** |
| AO bâtiment 2021 et 2024 | Autoconsommation individuelle plafonnée seulement, pas d'ACC trouvée | [CDC 2021](https://www.cre.fr/fileadmin/Documents/Appels_d_offres/2021/CDC_Modificatif_AO_PPE2_PV_Bat_-_Periode_1.pdf) et [CDC 2024](https://www.cre.fr/fileadmin/Documents/Appels_d_offres/2024/CDC_PV_Bat_PPE2.pdf) ; recherche ciblée, pas lecture intégrale. Vérifier les avenants |

**Dans les AO 2026, deux changements au plus** sur la durée du contrat, à 2 ans d'intervalle au moins. Changer d'opération ACC compte comme un changement ([CDC sol P9, version avril 2026](https://www.cre.fr/fileadmin/Documents/Appels_d_offres/2026/CDC_PPE2_Sol_P9.pdf), art. 5.2.8 ; [CDC AO simplifié P2](https://www.cre.fr/fileadmin/Documents/Appels_d_offres/2026/CDC_AOS_P2.pdf)). Entrer puis sortir consomme donc les deux droits.

### 5.3 Prix négatifs : le piège des nouveaux contrats d'AO

Prime du CDC sol P9 : `0,5 x Pmax x T x nombre d'heures ouvrant droit`, au-delà de 15 heures par an et sous plafond.

- Heures très faiblement négatives (entre 0 et -0,1 €/MWh) : la prime suppose qu'**aucune production ne soit autoconsommée en ACC**. Même condition quand un prix infra-journalier est positif.
- Heures nettement négatives : la centrale doit injecter moins de 1 % de sa puissance.

**Conséquence** : un seul petit voisin qui consomme peut faire perdre la prime de toute la centrale sur ces pas de temps. Pour 4 MW à 80 €/MWh, l'enjeu est de 160 € par heure, soit 16 000 € pour 100 heures [CALC]. C'est plus que le gain brut de l'exemple du 1.5.

À lire dans **chaque** contrat : la clause change selon les générations. L'outil doit avoir une ligne « prime perdue ».

### 5.4 Accise

Tarif nul seulement si la puissance installée sur le site est **inférieure à 1 MWc** (CIBS, L.312-79 et L.312-87, versions lues le 26/12/2026). De 1 à 9 MW, compter l'accise normale du voisin sur les kWh partagés.

### 5.5 Sortir du contrat

- **S17 et S21** : préavis de 3 mois ; indemnité égale aux aides nettes perçues, actualisées, payée sous 60 jours. Exception : arrêt définitif avec démantèlement.
- **AO** : même logique, actualisation au taux de l'OAT 10 ans, sans remboursement en faveur du producteur.
- **[Décret 2026-997 du 26/10/2026](https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000055020182)**, en vigueur le 29/10/2026 : l'indemnité peut suivre le surcoût passé ou le manque à gagner futur de l'État, avec un **plancher de 10 000 €/MWc**. Règle allégée possible sous 36 kWc.
- **Application aux contrats déjà signés** : à faire confirmer par l'acheteur ou un avocat.

**[REC]** : par défaut, le modèle garde le contrat et n'enlève que les volumes partagés. La sortie est un scénario à part, avec devis d'indemnité obligatoire.

### 5.6 TVA, impôt, statut

- **TVA** : hors compte de résultat, mais visible en trésorerie. Pour l'acheteur obligé, la facture porte l'autoliquidation ([photovoltaique.info, facturation](https://www.photovoltaique.info/fr/exploiter-une-installation/facturation/vente-de-lelectricite/fonctionnement/)). Pour un voisin consommateur final, l'hypothèse de travail est une facture avec TVA à 20 % **[NV, à valider avec un expert-comptable]**.
- **Impôt sur les sociétés** : 25 %, et 15 % jusqu'à 42 500 € de bénéfice pour les sociétés sous 10 M€ de chiffre d'affaires qui remplissent les conditions ([CGI, art. 219](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000053542939)). Appliquer le **taux marginal** au gain.
- **Statut du voisin** : l'autoconsommation ne peut pas être l'activité professionnelle principale d'un participant qui n'est pas un ménage (Code de l'énergie, L.315-2).
- **Autorisation de fourniture** : la CRE distingue nettement la vente directe de l'ACC, et a recommandé d'exclure explicitement l'ACC de la première ([délibération 2024-03 du 18/01/2024](https://www.cre.fr/fileadmin/Documents/Deliberations/import/240118_2024-03_Autorisation_de_fourniture_PPA.pdf)). Point à surveiller si le prestataire **achète pour revendre** : ce n'est plus le même métier.

---

## 6. Présentation

Je n'ai pas trouvé de norme de présentation pour l'ACC. Le guide de l'IFC recommande une analyse de sensibilité ; le reste est **[REC]**.

### 6.1 Vue simple, une page

1. **Verdict en une phrase** : « Avec ces 12 voisins, la centrale gagne environ X € de plus par an, entre Y et Z. »
2. **Quatre chiffres** : gain net annuel, économie moyenne des voisins, retour des frais, nombre minimal de voisins.
3. **La cascade** : recette sans ACC, moins tarif perdu, plus ventes ACC, moins frais, moins impayés, égal recette avec ACC.
4. **Une barre plancher / prix proposé / plafond**.
5. **Trois points à confirmer**, par exemple « accord écrit de l'acheteur ».

### 6.2 Vue complète

| Graphique | Question à laquelle il répond |
|---|---|
| Cumul du gain, avec bande basse à haute | Quand est-ce remboursé ? |
| Tornade | Quelle hypothèse change tout ? |
| Gain selon le nombre de voisins | Quand faut-il arrêter de recruter ? |
| Semaine type d'été et d'hiver | D'où vient l'énergie partagée ? |
| Barres par voisin | Qui gagne, qui ne gagne presque rien ? |
| Carte prix ACC x volume, colorée par le gain | Où négocier ? |

### 6.3 Dire l'incertitude

- Afficher **une fourchette**, pas un chiffre à l'euro près. Arrondir à la centaine.
- **Tornade** : une entrée à la fois, de sa valeur basse à sa valeur haute, triée par effet.
- **Scénarios** : combiner des entrées cohérentes. Ne pas additionner tous les pires cas en les présentant comme probables.
- **Pas de P50/P90** sur le gain total : on n'a pas les lois de probabilité des départs et des prix. Le réserver à la production.
- Chaque chiffre porte son état : mesuré, contrat, source publique, hypothèse.

---

## 7. Entrées réglables

| Entrée | Basse | Centrale | Haute | Source |
|---|---|---|---|---|
| Taux d'actualisation | 4 % | 5,5 % | 8 % | ADEME 2024, CRE 2026-02, arrondi [REC] |
| Horizon | contrat ferme (4 ans) | 10 ans | fin du soutien | SEM Albret 2025, un acteur du marché [AC], [REC] |
| Prix ACC, HT | 80 €/MWh | 95 €/MWh | 110 €/MWh | Un acteur du marché 2026 [AC] |
| Indexation du prix ACC | 0 % | 1 % | 2 % | [REC], un acteur du marché [AC] |
| Indexation du soutien | 0,2 % | 0,4 % | 0,6 % | Coefficient L, inflation 1 / 2 / 3 % [CALC] |
| Prix de marché 2027 / 2028 / 2029 | -20 % | 114 / 75 / 66 €/MWh | +20 % | Un courtier 21/12/2026 [AC], marge [REC] |
| Prix de marché 2030 et après | 40 | 60 | 80 €/MWh | RTE 07/2026, terme 2030 |
| Prix capté solaire | 25 | 40 | 50 €/MWh | RTE et CRE 2026 ; haut [REC] |
| Heures négatives par an | 350 | 510 | 700 | CRE 2026-07 ; haut [REC] |
| Dégradation | 0,3 % | 0,5 % | 0,75 %/an | photovoltaique.info ; bas [REC] |
| Disponibilité | 97 % | 98,5 % | 99,5 % | [REC] |
| Frais de montage, hors temps interne | 1 000 € | 5 000 € | 15 000 € | deux prestataires [AC], juridique [REC] |
| Logiciel, par compteur et par mois | 1 € | 2 € | 3 € HT | ECOinfos, un prestataire [AC] |
| Gestion déléguée au kWh, **à la place** du forfait | 0 | 10 | 20 €/MWh | photovoltaique.info, ECOinfos [AC] |
| Frais fixes PMO | 400 € | 1 500 € | 4 000 €/an | Un prestataire [AC], assurance et comptabilité [REC] |
| Impayés | 0,5 % | 1,5 % | 4 % des ventes | [REC] |
| Départs | 2 % | 7 % | 15 % du volume/an | [REC] |
| Exploitation de la centrale | 15 | 20 | 25 €/kWc/an | CRE 2019 et 2026-01 |
| IFER | 3,588 | 8,62 | 16,16 €/kW | CGI 1519 F : **c'est un cas, pas une fourchette** |
| Accise nulle | | selon seuil 1 MWc | | CIBS L.312-79 |
| Part fixe hors opération | 0 % | 0 % | 100 % | D.315-9 |
| Impôt | 15 % | 25 % | 25 % | CGI 219 |

« Basse » et « haute » désignent la **valeur**, pas le scénario défavorable. L'outil doit savoir dans quel sens chaque entrée fait mal.

---

## 8. Points incertains, par ordre d'importance

1. **S11, S17 et anciens AO** : droit de participer en gardant le contrat, non confirmé. Conditions générales EDF OA inaccessibles (accès refusé au téléchargement automatique).
2. **Prime prix négatifs** : lue dans les CDC 2026 seulement. Effet sur les contrats plus anciens non vérifié.
3. **Indemnité du décret 2026-997** : application aux contrats en cours à confirmer.
4. **TVA sur la vente au voisin** : à valider avec un expert-comptable.
5. **Coûts réels de gestion** : presque tous viennent de vendeurs. Aucun retour public récent et complet trouvé.
6. **Impayés, départs, juridique, assurance de la PMO** : aucune source, valeurs de ma part.
7. **Prix à terme** : un seul relevé, commercial. À recouper.
8. **Accord du prêteur et de l'agrégateur** : dépend de chaque contrat.
9. **TURPE des participants** : volontairement non traité ici. Le prix plafond du voisin en dépend.
10. **Recours au fond contre le décret 2026-561** : pendant à la date des décisions citées.

**Documents non lus** (téléchargement en échec) : conditions générales EDF OA, bulletin Banque de France sur les défaillances, documentation NREL SAM.

---

## 9. Points de la demande

- [x] Structure, trois points de vue, méthode en écart et pièges
- [x] Indicateurs à garder et à écarter, taux d'actualisation sourcés
- [x] Coûts ACC et coûts d'exploitation. **Partiel** : juridique, assurance de la PMO et impayés sans source
- [x] Long terme. **Partiel** : départs sans statistique publique
- [x] Fiscalité et règles. **Partiel** : TVA voisin et contrats S11, S17 à confirmer
- [x] Présentation. Surtout des recommandations, pas de norme trouvée

