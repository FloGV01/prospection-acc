# TURPE, taxes et mécanismes : entrées réglables d'un business plan d'autoconsommation collective (ACC)

> Recherche faite par un agent le 26/12/2026. Relu à la source par Claude : articles 68 et 165 de la loi de finances 2027, décret 2026-561. Le reste est à recouper avant de s'en servir devant un client.

Recherche arrêtée au 26/12/2026. Cas visé : centrale solaire existante (36 kW à 9 MW) qui vend une partie de sa production à des entreprises voisines, en France continentale. Prix hors taxes sauf mention.

**Statut des chiffres**
- Sans mention : lu dans le document d'origine.
- **[secondaire]** : lu seulement dans un article ou un site spécialisé.
- **[non vérifié]** : pas lu à la source.
- **[hypothèse]** : choix de modélisation, aucun texte ne le fixe.


---

## 0. Les cinq points qui changent le plan

1. **L'accise à 0 € disparaît pour l'ACC passant par le réseau public** dans la loi de finances 2027 (article 68). Adoptée le 18/12/2026, elle est devant le Conseil constitutionnel et n'est pas promulguée. Retenir l'accise pleine en central.
2. **Les contrats d'achat S06 et S10 sont résiliés en 2027** (article 165), dès le 01/02/2027 à partir de 500 kWc. C'est décisif pour une centrale existante. Même réserve constitutionnelle.
3. **Le voisin paie toujours son TURPE sur tous ses kWh**, partagés compris. L'ACC ne l'en dispense pas.
4. **La grille de soutirage ACC avantageuse n'existe qu'en BT**, et seulement si tous les points, producteur compris, sont derrière le même poste HTA/BT. Une centrale raccordée en HTA l'exclut pour tous.
5. **Le surcoût fixe ACC est faible** : 132,47 €/an par point HTA, 66,25 € par point BT > 36 kVA, 4,63 € par point BT ≤ 36 kVA.

---

## 1. TURPE 7 HTA-BT, grilles du 01/08/2026 au 31/07/2027

Source de toutes les grilles : [CRE, délibération 2026-105 du 21/05/2026](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260521_2026-105_Evolution_TURPE_7_HTA-BT.pdf), annexe 2, p. 21 à 31. Règles d'application : [brochure tarifaire Enedis](https://www.enedis.fr/sites/default/files/documents/pdf/brochure-tarifaire-turpe-7.pdf).

Lecture : HPH et HCH = heures pleines et creuses de saison haute (novembre à mars) ; HPB et HCB = saison basse (avril à octobre), notées aussi HPE et HCE. CU = courte utilisation, MU = moyenne, LU = longue.

### 1.1 Gestion (€/an par point, p. 21 à 23)

| Domaine | Normal, CARD | Normal, contrat unique | ACC, CARD | ACC, contrat unique | Surcoût ACC |
|---|---:|---:|---:|---:|---:|
| HTA | 509,75 | 445,09 | 642,22 | 577,56 | +132,47 |
| BT > 36 kVA | 254,87 | 222,53 | 321,11 | 288,78 | +66,24 / +66,25 |
| BT ≤ 36 kVA | 18,39 | 17,12 | 23,02 | 21,75 | +4,63 |

CARD = contrat d'accès signé directement avec Enedis. Contrat unique = le fournisseur s'en charge.

La gestion ACC s'applique à **toutes** les opérations, étendues et HTA comprises ([CRE 2025-78](https://www.cre.fr/fileadmin/Documents/Deliberations/2025/250313_2025-78_Post-CSE_TURPE_7_HTA-BT.pdf), § 4.4.2.1, à partir de la p. 137 ; brochure p. 6). Elle vise producteurs et consommateurs (note Enedis « Modalités de mise en œuvre », Enedis-OPE-CF_07E, p. 6).

### 1.2 Comptage (€/an, p. 24) : inchangé en ACC

| HTA | BT > 36 kVA | BT ≤ 36 kVA |
|---:|---:|---:|
| 387,84 | 291,88 | 22,67 |

### 1.3 Injection (p. 24)

**0 c€/MWh en HTA et en BT.**

### 1.4 Soutirage HTA (p. 25-26), part énergie en c€/kWh

| Version | Pointe | HPH | HCH | HPB | HCB |
|---|---:|---:|---:|---:|---:|
| CU pointe fixe | 5,91 | 4,36 | 2,05 | 1,04 | 0,71 |
| LU pointe fixe | 2,73 | 2,16 | 1,51 | 0,95 | 0,70 |
| CU pointe mobile | 7,22 | 4,17 | 2,05 | 1,04 | 0,71 |
| LU pointe mobile | 3,25 | 1,93 | 1,51 | 0,95 | 0,70 |

Part puissance (€/kW/an, même ordre) : CU 14,85 / 14,85 / 14,85 / 12,93 / 11,56 ; LU fixe 36,40 / 33,28 / 21,01 / 14,77 / 11,91 ; LU mobile 39,43 / 35,34 / 21,01 / 14,77 / 11,91.

**Il n'existe pas de grille de soutirage ACC en HTA.** Un voisin HTA garde sa grille normale.

### 1.5 Soutirage BT > 36 kVA (p. 27-28), part énergie en c€/kWh

| Version | HPH | HCH | HPB | HCB |
|---|---:|---:|---:|---:|
| Normale CU | 7,12 | 4,34 | 2,19 | 1,57 |
| Normale LU | 5,86 | 3,58 | 2,07 | 1,54 |
| ACC CU, autoproduit | 2,63 | 1,45 | 1,10 | 0,72 |
| ACC CU, alloproduit | 7,15 | 4,38 | 2,26 | 1,60 |
| ACC LU, autoproduit | 2,30 | 1,34 | 1,04 | 0,71 |
| ACC LU, alloproduit | 5,94 | 3,61 | 2,12 | 1,59 |

Part puissance (€/kVA/an), identique en ACC : CU 18,15 / 16,45 / 15,00 / 12,34 ; LU 31,08 / 21,82 / 17,15 / 12,75.

Autoproduit = kWh reçus de la centrale. Alloproduit = kWh du fournisseur habituel.

### 1.6 Soutirage BT ≤ 36 kVA (p. 29 à 31), part énergie en c€/kWh

| Version | Puissance (€/kVA/an) | HPH | HCH | HPB | HCB |
|---|---:|---:|---:|---:|---:|
| Normale CU, 4 plages | 10,42 | 7,72 | 4,09 | 1,71 | 1,20 |
| Normale MU, 4 plages | 12,49 | 7,21 | 3,84 | 1,66 | 1,14 |
| ACC CU, autoproduit | selon grille | 2,95 | 1,32 | 0,78 | 0,50 |
| ACC CU, alloproduit | selon grille | 7,75 | 4,15 | 1,78 | 1,25 |
| ACC MU, autoproduit | selon grille | 2,68 | 1,27 | 0,77 | 0,50 |
| ACC MU, alloproduit | selon grille | 7,25 | 3,87 | 1,66 | 1,18 |

LU, un seul prix : 95,96 €/kVA/an et 1,29 c€/kWh. Options dérogatoires sans compteur communicant : CU 11,41 €/kVA/an et 4,99 c€/kWh ; MU deux plages 13,90 €/kVA/an, HP 5,09 et HC 3,61 c€/kWh.

### 1.7 Condition d'accès, choix, payeur

- **Condition** : l'intégralité des points de soutirage et d'injection de l'opération est en aval d'un même poste HTA/BT (CRE 2025-78, § 4.4.2.2, p. 139 ; brochure p. 15 et 18). Un seul point ailleurs, ou une centrale raccordée en HTA, ferme l'option à tout le monde.
- **Optionnelle** pour le soutirage. La gestion majorée, elle, n'est pas optionnelle.
- **Qui choisit** : le consommateur la demande à son fournisseur, qui la souscrit (contrat unique) ; il la choisit lui-même en CARD (Enedis-OPE-CF_07E p. 6 ; Enedis-NOI-CF_110E p. 7).
- **Qui paie** : le consommateur, sur tous ses kWh soutirés. Le fournisseur facture le TURPE des kWh partagés aussi.
- **Frein réel** : dans son projet de décision, la CRE constate une option « très faiblement voire pas souscrite », tous les fournisseurs ne la proposant pas ([CRE 2025-40](https://www.cre.fr/fileadmin/Documents/Deliberations/2025/250204_2025-40_TURPE_7_HTA-BT.pdf), § 4.4.2.2, p. 140).
- **Sortie** : le participant qui quitte l'opération peut changer d'option sans attendre 12 mois.

**Ordre de grandeur (calcul)**, BT > 36 CU : un kWh solaire d'été en heures pleines passe de 2,19 à 1,10 c€, soit 10,9 €/MWh gagnés. En contrepartie, chaque kWh du fournisseur coûte un peu plus cher (2,26 contre 2,19).

---

## 2. Évolution du TURPE

### 2.1 Historique HTA-BT

| Date | Évolution moyenne | Source |
|---|---:|---|
| 01/08/2021 | +0,91 % | [Cour des comptes, S2024-1355](https://www.energiesdelamer.eu/wp-content/uploads/2024/12/19-12-024-TURPE-Cour-des-comptes-20241218-S2024-1355-Financement-cout-des-reseaux-publics-delectricite-par-les-usagers-TURPE.pdf), tableau 4 |
| 01/08/2022 | +2,26 % | [CRE 2022-158](https://www.cre.fr/content/download/25644/file/220609_2022-158_Evolution_TURPE_6_HTA-BT_1er_aout_2022.pdf) |
| 01/08/2023 | +6,51 % | [CRE 2023-137](https://www.cre.fr/content/download/27337/file/230531_2023-137_Evolution_TURPE_6_HTA-BT_1er_aout_2023.pdf) |
| 01/11/2024 | +4,81 % | Cour des comptes, tableau 4 ; report du 01/08 au 01/11 : CRE 2024-158, p. 5 |
| 01/02/2025 | +7,70 % | [CRE 2025-01](https://cre.fr/fileadmin/Documents/Deliberations/2025/250106_2025-01_Evolution_TURPE_6_HTA-BT.pdf), p. 4 |
| 01/08/2025 | -1,92 % | CRE 2025-78, p. 5 |
| 01/08/2026 | +3,04 % | CRE 2026-105, p. 1-2 |

**Cumul calculé** : +24,3 % entre le niveau du 01/08/2021 et celui du 01/08/2026, soit 4,4 %/an. Avec la hausse du 01/08/2021 elle-même : +25,4 %. La baisse de 2025 vient du transfert d'une charge (Facé) au budget de l'État, pas d'une baisse des coûts.

### 2.2 Formule jusqu'en 2028

Chaque 1er août : **Z = IPC + X + k**, avec X = -0,35 % et k borné à ±3 % (CRE 2025-78, p. 107 ; CRE 2026-105, p. 1-2, 5, 8-9).

- Trajectoire prévue par la CRE hors k : **+1,45 %/an** en 2026, 2027 et 2028 (inflation supposée 1,80 %, tableau 43, p. 107).
- Réalité 2026 : +3,04 %, car k a atteint son plafond de 3 %. Il aurait fallu 3,93 %. Le reliquat pousse à la hausse pour 2027.
- La CRE annonçait des évolutions « proches de l'inflation » : la première a déjà dépassé cette prévision.

### 2.3 Après 2028

- TURPE 7 est prévu pour environ quatre ans depuis le 01/08/2025. **TURPE 8 est donc attendu vers le 01/08/2029 (déduction).** Aucun calendrier officiel trouvé.
- Précédent : première consultation TURPE 7 en décembre 2023, décision en mars 2025, application en août 2025. Par analogie, consultations TURPE 8 fin 2027 ou en 2028.
- Prévision longue de la CRE : **inflation + 1 %/an jusqu'en 2040**, pour les clients **résidentiels** ([« Démêler le vrai du faux », septembre 2025](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2025/DemelerleVraiduFaux.pdf), p. 5). L'étendre aux entreprises est une hypothèse.
- Cour des comptes : près de **+10 €/MWh entre 2023 et 2030 (+21 %)** du fait des investissements (S2024-1355, p. 6). Elle précise que la hausse de la consommation devrait pour l'essentiel la neutraliser, sans certitude.

### 2.4 Heures creuses de l'après-midi

- Déploiement de l'automne 2025 à fin 2027. Heures creuses favorisées de 2 h à 6 h et de 11 h à 17 h en saison basse (CRE 2025-78, p. 5-6 et 119, tableau 47). Environ 11 millions de clients changent d'horaires. HTA et BT > 36 kVA sont concernés.
- Le nombre d'heures creuses pourrait augmenter avec TURPE 8 (p. 119-120).
- **Effet TURPE** : le kWh solaire d'été passe de HPB à HCB, soit 2,19 vers 1,57 c€ en BT > 36 CU et 1,04 vers 0,71 en HTA CU.
- **Effet sur le plan** : en ACC, le TURPE n'est pas évité, donc la baisse ne réduit pas l'économie du voisin. Le vrai risque est le **prix de fourniture** : si son contrat baisse à midi, l'économie sur ton kWh solaire diminue. Il faut une entrée « part de la production en heures creuses du voisin ».

### 2.5 Trajectoires proposées (nominal, par an)

| Scénario | Valeur | Construction | ×, sur 10 ans | ×, sur 20 ans |
|---|---:|---|---:|---:|
| Basse | 1,45 % | trajectoire CRE hors k | 1,15 | 1,33 |
| Centrale | 2,8 % | inflation 1,8 % + 1 % (CRE long terme, étendu aux entreprises) | 1,32 | 1,74 |
| Haute | 4,45 % | 1,80 - 0,35 + 3 (k au plafond), proche des 4,4 %/an observés depuis 2021 | 1,55 | 2,39 |

Le choix des trois scénarios est un jugement. La haute n'est pas extrême : c'est le rythme des cinq dernières années.

**Marche TURPE 8 en 2029 [hypothèse]** : 0 / +5 % / +10 %. Si tu l'actives, garde l'indexation basse ou centrale pour ne pas compter deux fois la hausse.

---

## 3. Côté producteur

| Poste | Sans ACC | En ACC | Écart |
|---|---:|---:|---:|
| Injection | 0 | 0 | 0 |
| Gestion HTA, CARD | 509,75 €/an | 642,22 €/an | +132,47 |
| Gestion BT > 36, CARD | 254,87 €/an | 321,11 €/an | +66,24 |
| Comptage HTA / BT > 36 | 387,84 / 291,88 | inchangé | 0 |
| **Total HTA** | **897,59** | **1 030,06** | +132,47 |
| **Total BT > 36** | **546,75** | **612,99** | +66,24 |

S'ajoute le soutirage des auxiliaires (onduleurs, veille).

- **Frais Enedis de l'opération** : aucun frais par opération trouvé. Les surcoûts de convention et de répartition « ne sont pas répercutés sur les seuls autoconsommateurs » (brochure p. 5). L'extraction cartographique de la zone d'un poste est « non facturée » (Enedis-OPE-CF_06E, annexe 5).
- **Coûts sans tarif public** ([page Enedis](https://www.enedis.fr/combien-coute-et-rapporte-lautoconsommation-collective)) : étude, budget de la personne morale organisatrice (PMO), frais de l'acheteur ou responsable d'équilibre pour le surplus. À obtenir par devis.
- **Coefficients de répartition** : pour les conventions conclues après le 30/06/2026, les coefficients dynamiques doivent arriver chez Enedis au plus tard 7 jours ouvrés avant le jour concerné (décret 2026-561 du 26/06/2026, repris dans le modèle de convention Enedis). Une optimisation après coup n'est plus possible.
- **Limite légale** : l'ACC ne peut pas être l'activité professionnelle ou commerciale **principale** d'un producteur qui n'est pas un ménage (code de l'énergie, L. 315-2). À vérifier avec un juriste si la centrale est logée dans une société dédiée qui vendrait surtout en ACC.
- **IFER** : majoration à 7,54 €/kW/an en 2027-2029 pour des installations mises en service avant 2021 sous anciens tarifs **[secondaire]** ([FNCCR](https://www.fnccr.asso.fr/actualites/projet-de-loi-de-finances-2027/)).

### Contrats d'achat existants (LF 2027, art. 165, p. 249-251 du texte transmis)

Résiliation de plein droit des contrats des arrêtés du 10/07/2006, 12/01/2010 et 31/08/2010, au plus tard :

| Puissance crête | Date |
|---|---|
| 500 kWc et plus | 01/02/2027 |
| 100 à moins de 500 kWc | 01/07/2027 |
| Moins de 100 kWc | 01/11/2027, nouveau contrat possible sous conditions |

Pour ces centrales, la référence n'est plus le tarif d'achat mais le prix de marché. L'intérêt de l'ACC s'en trouve transformé.

---

## 4. Accise, CTA, TVA

### 4.1 Accise (€/MWh)

| Période | Ménages et assimilés, ≤ 36 kVA | Entreprises, > 36 kVA | Statut |
|---|---:|---:|---|
| 08/2025 à 01/2026 | 29,98 | 25,79 | [Guide fiscalité des énergies 2026](https://www.ecologie.gouv.fr/sites/default/files/documents/Guide%202026%20sur%20fiscalit%C3%A9%20des%20%C3%A9nergies.pdf), II.1.d |
| 02 à 07/2026 | 30,85 | 26,58 | idem |
| **08/2026 à 01/2027** | **30,62** | **26,35** | idem ; socle 24,69 / 20,42 (CIBS L. 312-37) + 5,93 |
| 02 à 07/2027 | 30,62 | 26,28 | **estimé** : socle 24,38 / 20,04 [secondaire] + 6,24 |
| Après 08/2027 | à fixer | à fixer | majoration recalculée par arrêté |

- Majoration de 6,24 €/MWh du 01/02 au 31/07/2027 : LF 2027, p. 124 du [texte transmis au Conseil constitutionnel](https://www.conseil-constitutionnel.fr/sites/default/files/2026-12/2026_919_dc_saisine-pm.pdf).
- Indexation : la part du socle supérieure à 19,24 €/MWh suit l'inflation chaque 1er février (L. 312-37). L'indexation ne touche donc qu'une petite part ; l'aléa vient de la majoration et des lois de finances.
- Codes consultés sur le miroir [codes.droit.org](https://codes.droit.org/) (Légifrance inaccessible).

### 4.2 Exonération en ACC

1. **Droit en vigueur au 26/12/2026** : tarif nul si l'électricité est renouvelable, si la puissance crête du **site de production** est inférieure à 1 MW, et si elle est consommée par le producteur ou les participants à l'ACC (CIBS L. 312-87, loi 2025-127, art. 75).
2. **[Conseil d'État, 30/03/2026, n° 506355](https://www.conseil-etat.fr/fr/arianeweb/CE/decision/2026-03-30/506355)**, points 6-7 : le tarif nul vaut aussi pour l'ACC étendue. La doctrine contraire est annulée, puis [retirée du BOFiP le 13/05/2026](https://bofip.impots.gouv.fr/bofip/15085-PGP.html/ACTU-2026-00095).
3. **LF 2027, art. 68 (p. 89-90)** : le tarif nul exigerait une consommation « sur le site où elle a été produite, sans avoir transité par un réseau public de distribution ». **L'ACC entre voisins en sort.**

L'article ne prévoit pas de date d'effet propre : application attendue dès l'entrée en vigueur de la loi (déduction). Les saisines consultées ne visent pas l'article 68, mais le Conseil peut se saisir d'office.

Au-delà de 1 MWc, l'accise est pleine dans tous les cas.

**Qui la reverse** : le producteur, sur les kWh partagés **[secondaire]** (un acteur du marché), ce qui est cohérent avec le fait générateur (L. 312-13 : fourniture à celui qui consomme). Prévoir cette ligne sur ta facture et la démarche déclarative.

### 4.3 CTA

- **15 %** de la part fixe HT du TURPE en distribution depuis le 01/02/2026, contre 21,93 % avant ([CRE 2026-14](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260115_2026-14_Arrete_CTA.pdf)). Arrêté du 28/01/2026 [non vérifié].
- Aucun effet par kWh partagé. Seul effet ACC : la gestion majorée entre dans l'assiette, soit environ +9,94 €/an en BT > 36 et +19,87 €/an en HTA (calcul).

### 4.4 TVA

- **20 %** sur la fourniture, le TURPE et les taxes [secondaire, un acteur du marché] ; assiette incluant CTA et accise (brochure p. 20).
- **Vente au voisin** : le producteur assujetti facture 20 % sur le prix, accise comprise. Neutre pour une entreprise qui récupère la TVA, coût réel pour celle qui ne la récupère pas (certaines associations, professions de santé, collectivités).
- **Vente du surplus à un acheteur-revendeur** : lecture du CGI, art. 283, 2 quinquies et 258, III, b : l'acheteur identifié à la TVA autoliquide, même si le producteur est français. À faire confirmer par le comptable.
- **Franchise en base** : 85 000 € de chiffre d'affaires l'année précédente, 93 500 € l'année en cours (CGI, art. 293 B), si l'électricité est bien traitée comme une livraison de biens.

---

## 5. Capacité, nucléaire, garanties d'origine

### 5.1 Capacité (réforme de novembre 2026)

- Mécanisme centralisé, première livraison du 01/11/2026 au 31/03/2027. Enchère : 82 446,8 MW, prix d'équilibre 28 182,99 €/MW. Coût unitaire : **18 646,63 €/MW** ([CRE 2026-186](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260910_2026-186_Parametres_du_cout_unitaire_du_mecapa_PL_26-27.pdf)).
- Effet dans les tarifs réglementés au 01/08/2026 : **+3,42 €/MWh** en moyenne, **+3,13** pour les non résidentiels ([CRE 2026-147](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260715_2026-147_TRVE.pdf), p. 9-10).
- La taxe porte sur la puissance soutirée en **période de tension** (CIBS L. 322-6 et L. 322-13), donc l'hiver. Un kWh solaire d'été l'évite peu. Si le fournisseur lisse son coût sur tous les kWh, le voisin l'évite pourtant sur sa facture.
- **Point ouvert** : est redevable le titulaire de l'autorisation de fourniture (code de l'énergie L. 333-1) ou, à défaut, **le consommateur** pour les kWh non fournis par un titulaire (CIBS L. 322-8). Le L. 333-1 soumet à autorisation les producteurs en vente directe et ne mentionne aucune exception pour l'ACC. Le traitement des kWh partagés n'est pas tranché.

### 5.2 Nucléaire (VNU)

- Tarif de redistribution proposé **nul pour 2027** : revenus estimés 65,63 €/MWh, sous le seuil de 78 €/MWh ([CRE 2026-224](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/261119_2026-224_Proposition_TU_2027.pdf), p. 2-4). Arrêté ministériel non trouvé.
- S'il devenait positif, il réduirait le prix du **fournisseur** (code de l'énergie L. 337-3), donc l'écart avec ton prix ACC. C'est un risque pour toi en cas de prix de marché élevés, pas un gain.

### 5.3 Garanties d'origine (GO)

- **kWh partagés en ACC** : les GO sont annulées immédiatement et **ne peuvent pas être vendues** (code de l'énergie L. 311-20 ; L. 314-15 pour les centrales sous contrat). Valeur commerciale possible, recette de GO nulle.
- **Surplus** : GO vendables seulement hors obligation d'achat et complément de rémunération. Émettre une GO sous contrat d'achat entraîne en principe sa résiliation (L. 311-21).
- Prix : 1,75 €/MWh pour le solaire à l'enchère de l'État du 21/10/2026, prix de réserve 0,15, pic 5,90 fin 2022 **[secondaire]** (un courtier).

---

## 6. Entrées réglables

« Basse » et « haute » désignent la valeur de l'entrée, pas un bon ou un mauvais résultat.

| # | Entrée | Basse | Centrale | Haute | Base |
|---|---|---:|---:|---:|---|
| 1 | Indexation TURPE, %/an | 1,45 | 2,8 | 4,45 | § 2.5 |
| 2 | Marche TURPE 8 en 2029, % | 0 | 0 | +10 | hypothèse ; variante +5 |
| 3 | Option soutirage ACC (BT, même poste) | non | non | oui | § 1.7, à activer si Enedis confirme le poste et le fournisseur l'accepte |
| 4 | Accise sur kWh partagés, > 36 kVA, €/MWh | 0 | 26,28 | 28 | basse : art. 68 censuré ET < 1 MWc ; haute : hypothèse |
| 5 | Idem, ≤ 36 kVA, €/MWh | 0 | 30,62 | 32,5 | idem |
| 6 | Évolution de l'accise, %/an | 0 | 0,5 | 2 | hypothèse, seule une petite part est indexée |
| 7 | Surcoût gestion, €/an par point HTA | 132,47 | 132,47 | 132,47 | réglementé, indexé sur l'entrée 1 |
| 8 | Idem BT > 36 / BT ≤ 36 | 66,25 / 4,63 | 66,25 / 4,63 | 66,25 / 4,63 | idem |
| 9 | CTA, % de la part fixe | 15 | 15 | 21,93 | haute : ancien taux |
| 10 | TVA, % (récupérable oui/non par voisin) | 20 | 20 | 20 | § 4.4 |
| 11 | Capacité dans le prix du voisin, €/MWh | 0 | 3,13 | 6 | centrale : CRE 2026-147 ; bornes : hypothèse |
| 12 | Baisse VNU du prix du voisin, €/MWh | 0 | 0 | 5 | centrale : CRE 2026-224 ; haute : hypothèse |
| 13 | GO sur surplus hors contrat, €/MWh | 0,15 | 1,75 | 5 | § 5.3 [secondaire] |
| 14 | GO sur kWh partagés, €/MWh | 0 | 0 | 0 | interdiction de vente |
| 15 | Part de la production en heures creuses du voisin, % | à calculer | à calculer | à calculer | horaires réels du voisin |
| 16 | Frais PMO, étude, gestion du surplus | devis | devis | devis | aucun tarif public trouvé |
| 17 | Date de fin du contrat d'achat existant | contrat | selon § 3 | selon § 3 | LF 2027, art. 165 |

**Réglage par interrupteur** : prévoir « LF 2027 promulguée telle quelle : oui / non » qui pilote ensemble les entrées 4, 5 et 17. Attention, l'article 68 et l'article 165 peuvent recevoir des sorts différents : garder la possibilité de les séparer.

**Formule de l'économie du voisin par kWh partagé (HT)** : prix de fourniture évité (énergie, capacité, accise du fournisseur) + gain éventuel de l'option ACC - prix ACC - accise sur le kWh partagé. Le TURPE normal n'y figure pas. Retirer ensuite les frais fixes (gestion majorée, CTA associée, PMO).

---

## 7. Contradictions et points incertains

1. **Accise** : beaucoup de sources parlent encore d'exonération sous 1 MW. Vrai au 26/12/2026, plus vrai si la LF 2027 est promulguée telle quelle.
2. **Numérotation** : l'exclusion de l'ACC est « article 19 octies » dans les commentaires et article 68 dans le texte final. Même contenu.
3. **Majoration d'accise 2027** : une source professionnelle attend un arrêté fin janvier ; la loi fixe directement 6,24 €/MWh jusqu'au 31/07/2027.
4. **TURPE « proche de l'inflation »** : annoncé par la CRE, démenti par la hausse de 2026.
5. **« Inflation + 1 % jusqu'en 2040 »** ne vise que les résidentiels. Certains sites l'appliquent à tous.
6. **Capacité** : redevable des kWh partagés non identifié. Question à poser à la CRE ou à RTE.
7. **Non vérifiés à la source** : socle d'accise 2027 (24,38 / 20,04), majoration IFER, prix des GO, arrêté CTA, arrêté VNU 2027.
8. **Non trouvés** : calendrier TURPE 8, montant type des frais de PMO.
9. **Conseil constitutionnel** : décision attendue sous un mois à compter de la saisine (21/12/2026). **Refaire le point fin janvier 2027 avant de figer le plan.**
