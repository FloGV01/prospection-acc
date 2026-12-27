# Coûts et risques d'une opération

Recherche indépendante faite sans voir nos valeurs, 26/12/2026. Ce que l'outil en retient : `../bp-2026-12.md`, partie 6.

# Chiffrage indépendant des entrées du business plan ACC, au 26/12/2026

**Trois alertes d'abord**
- **Accise à 0 € en ACC** : la suppression est adoptée, mais pas encore promulguée.
- **Contrats S06 et S10** : la même loi les résilie, au plus tard le 1er février 2027 (500 kW et plus) ou le 1er juillet 2027 (100 à moins de 500 kW). Vérifie l'arrêté de la centrale visée.
- **Impayés et départs** : aucun taux publié pour l'ACC. Mes valeurs sont des approximations.

## 1. TURPE
- **Règle** : Z = IPC + X + k, au 1er août.
  - IPC = inflation hors tabac prévue par le projet de loi de finances (PLF) de l'année N, plus l'écart entre réalisé et prévu de N-1.
  - X = -0,35 %.
  - k apure le CRCP, plafonné à ±3 %.
- **Réel** : -1,92 % en août 2025, +3,04 % en août 2026 (0,39 - 0,35 + 3). Il aurait fallu k = 3,93 % : un reliquat subsiste.
- **2027 et 2028** : la CRE prévoyait +1,45 %/an hors CRCP.
  - Mon calcul pour 2027 donne environ +2,25 % hors k (inflation PLF de 2,1 % en 2026 et 1,8 % en 2027).
  - Avec k, la fourchette va de -0,75 à +5,25 %.
- **Fin** : « environ quatre ans » depuis le 1er août 2025, donc vers août 2029. Calendrier du TURPE 8 : rien trouvé (délibérations 2025-40 et 2026-105, recherche web).
- **Gestion** : un participant ACC paie la part gestion majorée de 50 %. Le surcoût est identique en contrat unique et en contrat direct (CARD). Je lis la règle comme valable aussi pour le point du producteur, puisqu'elle vise tout « utilisateur participant ».

| €/an par point, août 2026 | Ordinaire (unique / CARD) | ACC (unique / CARD) | Écart |
|---|---|---|---|
| HTA | 445,09 / 509,75 | 577,56 / 642,22 | +132,47 |
| BT > 36 kVA | 222,53 / 254,87 | 288,78 / 321,11 | +66,25 |
| BT ≤ 36 kVA | 17,12 / 18,39 | 21,75 / 23,02 | +4,63 |

## 2. Accise
- **Du 1er août 2026 au 31 janvier 2027** (donc au 1er janvier 2027) : 30,62 €/MWh pour les ménages et les professionnels ≤ 36 kVA. 26,35 €/MWh pour les PME et la haute puissance.
- **Au 1er février 2027** : environ 30,62 et 26,28 €/MWh avant indexation. C'est mon addition des socles déjà votés (24,38 et 20,04, sources secondaires) et de la majoration de 6,24 inscrite dans la loi 2027.
- **Indexation** : chaque 1er février, seulement sur la part du socle au-dessus de 18,84 €/MWh. La majoration pour les zones non interconnectées est recalculée à part.
- **ACC** : l'article 68 réserve le tarif nul à l'électricité consommée sur le site de production, sans passer par le réseau public.
  - Texte considéré comme adopté le 18/12/2026 (49.3), Conseil constitutionnel saisi le 21/12 (affaire 2026-919 DC).
  - Aucune décision ni promulgation trouvée.
  - L'article ne fixe ni date propre ni transition. Il s'appliquerait donc dès l'entrée en vigueur de la loi, début 2027.
  - Dans les saisines que j'ai pu lire, je n'ai pas vu cet article contesté.

**À retenir** : prends l'accise pleine en scénario central, et 0 € seulement en variante.

## 3. Coûts d'une ACC (vendeurs uniquement)
- **Montage** : un prestataire affiche 3,0 k€ tout compris. Un acteur du marché donne 1,5 à 6 k€ d'étude, plus 0,5 à 10 k€ d'accompagnement.
- **Gestion** :
  - Un prestataire : 400 €/an, soit 150 de logiciel et 250 de personne morale déléguée (jusqu'à 10 participants).
  - ECOinfos (partenaire d'un éditeur) : 1 à 3 € HT par compteur et par mois, plus 400 à 500 € de mise en service.
  - Un prestataire : 100 à 5 000 €/an.
- **Assurance** : 60 à 100 €/an pour une petite association, donnée générale non propre à l'ACC.
- **Rien trouvé** : comptabilité, prix d'une convention Enedis, retour d'expérience ADEME chiffré. J'ai essayé ADEME, AMORCE, Énergie Partagée et l'ALTE 69.

## 4. Impayés et départs
- **Impayés d'électricité des professionnels** : rien trouvé (rapport CRE sur le marché de détail, délibération TRVE, Observatoire des délais de paiement).
- **Meilleure approximation** : Enedis prévoit 126,6 M€ d'impayés de TURPE en 2026. Rapporté à environ 17,4 Md€ de revenu autorisé 2025, cela fait 0,7 %, particuliers compris.
- **Défaillances** : 71 153 sur 12 mois à fin octobre 2026 (Banque de France). Rapporté au parc INSEE 2023, mon calcul donne 1,2 %, ou 1,8 % hors micro-entrepreneurs.
- **Cessations** : 11,7 % des entreprises sont sorties en 2022. Pour les seules sociétés, la survie à 3 ans (82,7 %) équivaut à 6 % de sorties par an.
- **Déménagements** : 4,5 % des établissements par an, mais en Île-de-France et sur 2009-2014. Pas de taux national récent trouvé.

**Proposition** : 0,7 % d'impayés et 10 % de départs par an (6 % de cessations et environ 4 % de déménagements).

## 5. Production
Mesures américaines (NREL) :
- **Perte de performance** : médiane de 0,75 %/an (2022), puis 0,5 à 0,75 %/an (2024). Cas défavorable (P90) : 1,9 %/an.
- **Disponibilité** : médiane de 99 %, P90 de 95 %, sur 1 128 systèmes.

Parc français équivalent : rien trouvé.

## 6. Indexation et contrats
- **Pratique ACC** : négociation libre. Un acteur du marché juge gagnante pour les deux parties une hausse de 0,4 à 2,5 %/an, et cite 1 % en exemple. La SEM d'Albret reprend le coefficient L du tarif d'achat.
- **Durée** : 1 à 3 ans pour les TPE et PME, 5 à 10 ans pour les industriels, 10 à 15 ans pour les acteurs publics (un acteur du marché).
- **Préavis** : 180 jours chez Albret, contrat de 12 mois reconductible 3 fois. C'est un seul exemple, pas une norme.

| Contrat | Part indexée | Effet calculé jusqu'à fin 2025 |
|---|---|---|
| S06 | 60 % (30 salaires, 30 prix industriels) | 1,5 %/an depuis 2009 |
| S10 | 20 % (10 + 10) | 0,5 %/an depuis 2010 |
| S11 | 20 %, formule non lue dans l'arrêté | 0,5 %/an depuis 2011 |
| S17 (≤ 100 kW, vente totale) | 20 % (10 + 10) | 0,7 %/an depuis 2017 |
| S21, raccordement demandé avant le 01/11/2022 | 20 % (10 + 10) | 0,8 %/an depuis 2021 |
| S21, demandé ensuite | 20 % (15 salaires + 5 prix) | 0,45 %/an depuis 2022 |
| S21, contrat demandé depuis le 05/06/2026 | 2 %/an fixe | sans objet |

Ces effets sont mes calculs, à partir des indices publiés par photovoltaique.info.

## 7. Actualisation et impôt
- **ADEME** : 5 % pour les toitures (2018 à 2022), dont 1 point de risque.
- **CRE (2019)** : 3,66 % sur 20 ans et 4,72 % sur 30 ans, avant impôt.
- **Impôt sur les sociétés** : 15 % jusqu'à 42 500 €, puis 25 %. Le relèvement à 49 000 € a été rejeté. Le taux réduit est soumis à conditions (chiffre d'affaires, détention du capital), à faire valider.

## Tableau de synthèse

| Entrée | Bas | Central | Haut | Unité | Source | Date | Preuve |
|---|---|---|---|---|---|---|---|
| TURPE août 2027 | -0,75 | +2,25 | +5,25 | % | [CRE 2026-105](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260521_2026-105_Evolution_TURPE_7_HTA-BT.pdf), [Trésor](https://www.tresor.economie.gouv.fr/Articles/2026/10/06/le-rapport-economique-social-et-financier-resf-2027-est-publie) | 05 et 10/2026 | Règle officielle, calcul de ma part |
| TURPE août 2028 | -1,55 | +1,45 | +4,45 | % | [CRE 2025-40](https://www.cre.fr/fileadmin/Documents/Deliberations/2025/250204_2025-40_TURPE_7_HTA-BT.pdf) | 02/2025 | Texte officiel, bornes = k ±3 |
| Surcoût gestion HTA | 132,47 | 132,47 | 132,47 | €/an/point | CRE 2026-105 | 08/2026 | Texte officiel |
| Surcoût gestion BT > 36 | 66,25 | 66,25 | 66,25 | €/an/point | idem | 08/2026 | Texte officiel |
| Surcoût gestion BT ≤ 36 | 4,63 | 4,63 | 4,63 | €/an/point | idem | 08/2026 | Texte officiel |
| Accise > 36 kVA, janvier 2027 | 26,35 | 26,35 | 26,35 | €/MWh | [Ministère, guide 2026](https://www.ecologie.gouv.fr/sites/default/files/documents/Guide%202026%20sur%20fiscalit%C3%A9%20des%20%C3%A9nergies%202026.pdf) | 2026 | Texte officiel |
| Accise ≤ 36 kVA, janvier 2027 | 30,62 | 30,62 | 30,62 | €/MWh | idem | 2026 | Texte officiel |
| Accise sur la part ACC, > 36 kVA, dès février 2027 | 0 (si censure) | 26,28 | 26,35 | €/MWh | [Loi, art. 68, texte transmis au Conseil](https://www.conseil-constitutionnel.fr/sites/default/files/2026-12/2026_919_dc_saisine-pm.pdf), socle 20,04 | 12/2026 | Texte officiel non promulgué, socle secondaire |
| Montage ACC | 2 000 | 3 000 | 16 000 | € | Deux prestataires | 2026 | Vendeur |
| Gestion annuelle | 100 | 400 | 5 000 | €/an | Deux prestataires | page non datée | Vendeur |
| Logiciel seul | 12 | 24 | 36 | € HT/compteur/an | [ECOinfos](https://www.les-energies-renouvelables.eu/conseils/autoconsommation/autoconsommation-collective-energie-panneau-solaire-photovoltaique/logiciel-autoconsommation-collective/) | 2026 | Vendeur |
| Comptabilité | - | rien trouvé | - | €/an | - | - | Aucune |
| Impayés | 0,3 | 0,7 | 1,8 | % des ventes | CRE 2025-40 et 2026-105 | 2025-2026 | Approximation de ma part |
| Défaillances | 1,2 | 1,8 | - | %/an | [Banque de France](https://www.banque-france.fr/fr/statistiques/entreprises/defaillances-dentreprises-2026-10), [INSEE](https://www.insee.fr/fr/statistiques/8966966) | 10/2026, parc 2023 | Officiel, ratio calculé |
| Départ de participants | 6 | 10 | 18 | %/an | INSEE, [INSEE Île-de-France](https://www.insee.fr/fr/statistiques/2559327) | 2020-2023, 2009-2014 | Officiel, transposition de ma part |
| Dégradation | 0,5 | 0,75 | 1,9 | %/an | [NREL 2022](https://nrel.gov/docs/fy22osti/81314.pdf), [NREL 2024](https://www.nrel.gov/docs/fy24osti/88769.pdf) | 2022, 2024 | Étude, États-Unis |
| Pertes par pannes | n.d. | 1 | 5 | % | [OSTI/NREL](https://www.osti.gov/biblio/2320238) | 03/2024 | Étude, États-Unis |
| Indexation du prix ACC | 0 | 1 | 2,5 | %/an | Un acteur du marché | 2026 | Vendeur (0 = prix fixe) |
| Durée ferme, PME | 1 | 2 | 3 | ans | Un acteur du marché | 2026 | Vendeur |
| Préavis | - | 180 | - | jours | [SEM d'Albret](https://www.albretcommunaute.fr/images/2-Collectivite/Les_decisions/Les_deliberations/DE_005_2025_Autoconso_Elec_SEM_ALBRET_Contrat_CGV_20250129_20241231_PROJETDELIB_annexe_3.pdf) | 01/2025 | Un seul contrat |
| Coefficient L (hors S06) | 0,45 | 0,5 | 0,85 | %/an | [CRE, FAQ PV](https://cre.fr/fileadmin/Documents/Autres/FAQ_PV.pdf), [arrêté 31/08/2010](https://aida.ineris.fr/node/27678), [arrêté S17](https://aida.ineris.fr/reglementation/arrete-090517-fixant-conditions-dachat-lelectricite-produite-installations), [indices](https://www.photovoltaique.info/fr/exploiter-une-installation/facturation/vente-de-lelectricite/indexation-du-tarif-dachat/) | 11/2025 | Officiel, calcul de ma part |
| Coefficient L S06 | - | 1,5 | - | %/an | [Hespul](https://www.photovoltaique.info/media/filer_public/30/e7/30e7a817-f3d7-4613-af92-697477968d29/s06_facturation_pv_2_tranches_1_contrat_v120830hespul.pdf) | 2012, indices 2025 | Guide, calcul de ma part |
| Taux d'actualisation | 3,66 | 5 | 6 | % | [CRE 2019](https://www.cre.fr/content/download/20543/261330), [ADEME](https://www.connaissancedesenergies.org/sites/connaissancedesenergies.org/files/pdf-actualites/evolution-cout-energies-renouvelables-et-recuperation-entre-2012-2022-rapport-final_web.pdf) | 2019, données 2022 | Étude |
| Impôt sur les sociétés | 15 | 15 puis 25 | 25 | %, seuil 42 500 € | [NosParlementaires](https://nosparlementaires.fr/actualites/budget-2027-pme-ce-qui-change) | 12/2026 | Source secondaire |

## Ce dont je ne suis pas sûr
1. **Accise en ACC** : la décision du Conseil constitutionnel peut tomber d'un jour à l'autre. Une des saisines, déposée le 23/12, n'a pas pu être lue.
2. **TURPE 2027** : le k dépend du CRCP de fin 2026, inconnu. Il peut devenir négatif une fois la dette apurée. L'inflation utilisée n'est pas confirmée « hors tabac ».
3. **TURPE 2028** : la prévision vient de la délibération de février 2025. Je n'ai pas ouvert la version définitive (2025-78).
4. **Taux de départ** : l'Île-de-France est plus mobile que la moyenne, et les données sont anciennes. Des participants bien choisis partiront sans doute moins.
5. **Gestion à 400 €/an** : c'est le prix d'un seul vendeur, hors temps passé, relances et comptabilité. Demande deux ou trois devis.
6. **Dégradation NREL** : ces valeurs viennent des résumés de recherche, je n'ai pas pu ouvrir les PDF.
7. **Taux d'actualisation** : les données s'arrêtent à 2022, avant la hausse des taux. 5 % est peut-être trop bas pour 2027.
8. **IFER** : un article annonce un passage de 8,62 à 16,16 €/kW de 2027 à 2029 pour les centrales de 100 kW et plus mises en service avre 2021. Je ne l'ai pas retrouvé dans le texte de loi. À vérifier, car l'effet serait direct sur ton plan.
9. **Légifrance** a bloqué mes accès : les arrêtés ont été lus via AIDA (Ineris), la CRE ou Hespul.

## Points demandés
- **Faits** : 1, 2, 5, 6 et 7, avec les réserves ci-dessus.
- **Partiels** : 3 (ni comptabilité, ni retour d'expérience public chiffré) et 4 (pas de taux d'impayés des professionnels ; seulement le nombre de défaillances Altares, 18 986 au 1er trimestre 2026).
