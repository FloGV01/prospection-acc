# Contrats d'électricité des voisins : ce que disent les sources, 26/12/2026

Demande de Florent du 26/12/2026 : chercher les prix des contrats selon l'activité et la taille, et les ajouter.
En €/MWh, fourniture seule, hors taxes, sauf mention. Valeurs dans `config.toml` (`[prix]`), calcul dans `app/contrat.js`, tests dans `tests/test_contrat.py`.

Prix jugés justes par Florent le 26/12/2026. Ils restent des estimations : aucune vraie facture lue.

## Pourquoi changer

L'ancien plafond venait des moyennes Eurostat par taille (72 à 128). Elles comptent l'abonnement et la nuit, que le solaire ne fait pas éviter.
Il fallait le prix du kilowattheure, aux heures de soleil, et séparer les types de contrat.

## Les quatre contrats

| Type | Consommation par an | Prix central |
|---|---|---|
| Petit site, 36 kVA au plus | moins de 50 MWh, et pas mesuré par Enedis | 91, un seul prix |
| Site moyen, 36 à 250 kVA | jusqu'à 767 MWh | hiver 127 et 85, été 66 et 65 (heures pleines, heures creuses) |
| Gros site, haute tension | 767 à 20 000 MWh | hiver 121 et 81, été 67 et 61 |
| Très gros site, haute tension | plus de 20 000 MWh | les mêmes, à 87 % |

- **Central** : tarif réglementé du 01/08/2026 pour un client en autoconsommation collective, prix de l'énergie moins prix du réseau. [CRE, délibération 2026-147, annexe B](https://www.cre.fr/fileadmin/Documents/Deliberations/2026/260715_2026-147_TRVE_Annexe_B.pdf).
  Proche des prix fermes payés en 2026 dans la [Somme](https://www.te80.fr/fileadmin///user_upload/BPU_PROXELIA_2025-2027_ELEC_ZONE_SICAE.pdf), signés en juillet 2024 : 90 pour un petit site ; 119, 91, 67 et 54 pour un site moyen.
- **Bas** : contrat signé en 2025, quand le marché était bas. [Ardèche, prix 2026](https://www.territoiredenergieardeche.com/sde07/uploads/2026/10/rapport-annuel-irve-2025.pdf) : 71 pour un petit site ; 92, 80, 40 et 68 pour un moyen, plus la capacité.
- **Haut** : contrat signé aujourd'hui, central × 1,44. [Offres relevées le 25/12/2026](https://www.data.gouv.fr/datasets/offres-de-fourniture-delectricite-relevees-chaque-semaine-particuliers-et-professionnels-jusqua-36-kva) : 38 offres pour professionnels, médiane 131.
  Cohérent avec le marché : 2027 à 110,70, 2028 à 73,33 (un courtier, 23/12/2026).

Le prix de chaque voisin est pesé avec ses propres heures de consommation : son activité joue par sa courbe type.
Autour des centrales placées : 81 à 95 pour un site moyen, 80 à 88 pour un gros.

## La taxe évitée (accise)

Seulement si la centrale fait moins de 1 MW. [Guide 2026 du ministère](https://www.ecologie.gouv.fr/sites/default/files/documents/Guide%202026%20sur%20fiscalit%C3%A9%20des%20%C3%A9nergies.pdf).

- 30,62 pour un petit site, 26,35 pour les autres.
- Industrie qui consomme plus de 0,222 kWh par euro de valeur ajoutée : 5,5, puis 3, puis 0,5. L'entreprise doit la demander.
- L'outil la suppose à 5,5 pour les sites en haute tension de huit industries au-dessus du seuil en moyenne (Eurostat 2024, électricité rapportée à la valeur ajoutée) :
  alimentaire 0,45, bois 0,51, papier 0,91, imprimerie 0,26, chimie 0,59, plastique 0,54, minéraux 0,64, métallurgie 2,78.

## Ce que la fiche signale en plus

- Tarif réglementé possible : moins de 10 salariés et 2 M€ de chiffre d'affaires au plus (art. L. 337-7 du code de l'énergie). L'outil ne connaît pas l'effectif : à demander.
- Achat groupé possible : le [SIEA](https://siea.fr/wp-content/uploads/2026/06/siea_ra-2025.pdf) compte 354 collectivités adhérentes à ses achats d'électricité. Ses prix ne sont pas publiés.
- À demander : prix fixe ou indexé, date de fin, volume minimum.

## Effet sur les centrales

| Contrats des voisins | Intéressantes | À creuser | Pas intéressantes |
|---|---|---|---|
| Anciennes moyennes Eurostat | 25 | 42 | 36 |
| Tous signés en 2025 | 0 | 21 | 82 |
| **Prix central, affiché** | **3** | **37** | **63** |
| Tous signés aujourd'hui | 46 | 38 | 19 |

- Sur les 103 centrales. Parmi les 37 placées : 12 intéressantes avant, 3 au prix central, 19 si tous signaient aujourd'hui.
- La date de signature du voisin change plus le résultat que son activité. C'est la première question à lui poser.
- Blyes, 9 000 kW : +6 600 € par an avant ; aucun voisin gagnant maintenant si le complément est perdu, +166 000 € par an s'il est gardé.

## Choix de Claude, à corriger si besoin

- Le tarif réglementé comme prix central pour tous, même pour les entreprises trop grandes pour y avoir droit : aucune source publique trouvée ne donne le prix moyen de l'énergie seule par type de contrat.
- Le × 1,44, mesuré sur les petits sites, appliqué à tous.
- Le contrat de 2025 des sites moyens, repris pour la haute tension faute de prix public.
- 87 % pour les très gros sites : 72 contre 83 en moyenne chez Eurostat.
- Un type de contrat déduit de la consommation, avec le même facteur de charge que la gestion.

## Limites

- Aucune vraie facture lue. La pointe d'hiver de la haute tension (181, quatre heures par jour) est comptée comme une heure pleine : prudent.
- Heures creuses supposées de 22 h à 6 h. Un contrat aux heures creuses de l'après-midi vaut moins au soleil.
- Les contrats au prix du marché heure par heure ne sont pas imités : à midi l'été, ils valent sans doute bien moins.
