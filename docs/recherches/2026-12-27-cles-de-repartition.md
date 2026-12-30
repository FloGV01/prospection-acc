# Clés de répartition et meilleur cercle, 27/12/2026

Question de Florent : des clés par client, et un cercle placé au mieux.

## Ce que disent les textes

Source principale : modèle de convention Enedis-MOP-CF_037E, version 2, qui applique le décret n° 2026-561 du 26 juin 2026
([PDF Enedis](https://www.enedis.fr/media/1881/download), lu le 27/12/2026).

- Quatre types de coefficients : statiques ; dynamiques simples ; dynamiques complets (tous trois fixés par la PMO) ; dynamiques par défaut (Enedis, au prorata de la consommation réelle).
- Convention signée après le 30/06/2026 : les coefficients dynamiques de la PMO doivent arriver **7 jours ouvrés avant** le jour concerné. Sans eux, Enedis applique le prorata.
- La part attribuée à un client au-delà de ce qu'il consomme **retourne au surplus du producteur** (annexe 7). Elle n'est pas redonnée aux autres.
- Un **ordre de priorité** entre clients est annoncé, seulement si le gestionnaire de réseau le met en place après étude ([photovoltaique.info](https://www.photovoltaique.info/fr/actualites/detail/autoconsommation-collective-modification-des-regles-daffectation-de-lelectricite/), page lue en résumé). Il n'est pas parmi les quatre types de la convention.
- Périmètre : la règle porte sur la distance entre les deux participants les plus éloignés (2 km), pas sur un cercle. Le cercle de l'outil est plus sévère que la règle.

## Mesuré (16 centrales ayant des voisins recrutables, prix estimés)

| Piste | Centrales avec plus de 200 € par an | Au mieux |
| --- | --- | --- |
| Autre cercle de 2 km contenant la centrale | 5 | + 2 300 € (Blyes) |
| Règle exacte des 2 km au lieu du cercle (essai incomplet) | 4 | environ + 900 € de plus |
| Clé fixe par client | 0 | jamais mieux que le prorata |
| Priorité aux clients qui paient le plus, prévisions parfaites | 14 | + 7 500 € (Lagnieu) |

La dernière ligne est un **plafond** : elle suppose de connaître la consommation réelle à chaque quart d'heure.
Avec des coefficients envoyés 7 jours à l'avance, le gain réel est plus faible et non mesuré (il faut de vraies courbes).

## Ce que propose l'outil (code final)

5 centrales sur 103 ont un cercle qui rapporte au moins 200 € de plus par an, aux prix estimés.

| Centrale | Gain du producteur, avant et après | Ce qu'il faut savoir |
| --- | --- | --- |
| Lagnieu 2 405 kW | complément perdu : −630 → +8 240 € | complément gardé : 28 560 → 24 840 € ; un seul voisin, au nom probable, porte 64 % |
| Blyes 3 168 kW | complément gardé : 55 940 → 58 240 € | |
| Saint-Vulbas 1 125 kW | complément gardé : 12 520 → 13 990 € | |
| Sainte-Julie 770 kW | complément gardé : 10 770 → 12 220 € | |
| Ambérieu 4 400 kW | complément gardé : 57 150 → 57 420 € | |

Le tableau « Mesuré » plus haut était un essai rapide ; celui-ci fait foi pour le cercle.

## Décisions

- Cercle : construit dans l'outil, appliqué sur un clic, propre au projet ouvert.
- Clés : revu le 30/12/2026, l'outil propose une clé sans la gérer (`docs/specs/2026-12-30-optimum.md`). Avant : rien dans l'outil pour l'instant, on attend qu'Enedis propose l'ordre de priorité (Florent, 27/12/2026). L'outil garde le partage au prorata des consommations. À rouvrir quand Enedis l'annonce.
- Règle exacte des 2 km : non retenue pour l'instant, le cercle reste.
