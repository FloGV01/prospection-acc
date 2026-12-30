# Recette, France, livraison B : la carte de France (30/12/2026)

## Données
| Contrôle | Résultat |
|---|---|
| Registre du 13/10/2026, en service, dès 36 kW, une installation par ligne | 103 179, dont 2 124 en outre-mer, écartées |
| Centrales de métropole | 101 055, dont 93 141 sur Enedis, 7 808 sur un autre réseau de distribution, 106 sur RTE |
| Consommation autour inconnue (commune non publiée, et voisines insuffisantes) | 5 772 centrales sur Enedis |
| Aucune injection au registre depuis plus d'un an | 2 524 centrales : peut-être tout consommé sur place, donc sans potentiel affiché |
| Total autour incomplet qui limite le potentiel | 1 857 centrales, affichées « au moins » |
| 5 MW ou plus | 860 sur Enedis, masquées au départ par le filtre « Moins de 5 MW » |
| Production estimée faute d'une année injectée, ou impossible (plus de 2 500 kWh par kW, 92 centrales) | 21 027 |
| Fichiers | 97, 8,8 Mo en tout, 251 Ko au plus pour un département |

## Réglage du tri, contre l'étude détaillée
| Communes voisines comptées | Plaine de l'Ain, 20 premières en commun | Ordre (rang) | Côtière, 10 premières en commun |
|---|---|---|---|
| Aucune | 20 | 0,896 | 8 |
| **3 km** | **20** | **0,981** | **8** |
| 5 km | 20 | 0,950 | 8 |
| 8 km | 20 | 0,937 | 8 |

Limite : ces deux zones ont beaucoup d'industrie. Le tri y suit surtout la taille des centrales. Ailleurs, il n'est pas vérifié.

## Noms
Le registre contient des noms de particuliers. Un nom ne sort que s'il est celui d'une société, d'un lieu public ou de la commune. Jusqu'à 500 kW, « Durand Énergie » ne suffit pas : c'est souvent un particulier et sa toiture. 18 121 centrales sur 101 055 ont un nom affiché ; les autres s'appellent « Centrale à » et leur commune.

## Défauts trouvés et corrigés
- Une commune non publiée comptait pour zéro dès qu'une voisine l'était (Lavaur : 66 MWh). Elle est maintenant inconnue.
- Deux règles laissaient sortir un nom de particulier : « lieu-dit l'Hôpital » pris pour un hôpital, « auto-conso » pris pour un garage.
- Des sites qui consomment sans doute tout remontaient en tête de liste.
- 91 centrales sont enregistrées à une ancienne commune, fusionnée depuis : table `anciennes` de `config.toml`.
- « Étude demandée » s'affichait même sans enregistrement dans la base.

## Vérifié dans le navigateur
1280 et 375 px, clair et sombre : départements, filtre par commune et puissance, demande d'étude et annulation, fiche ouverte depuis la carte dans les deux zones, réseau coupé puis « Réessayer », deux choix rapides, Échap.
