# Recette, France, livraison A : les zones (30/12/2026)

## Plaine de l'Ain, avant et après
Recalcul complet avec le nouveau code, comparé à l'app d'avant. 256 fichiers sur 260 identiques. Écarts : 15 explications de position et 2 rangs de piste (liste complète des sites classés), la date du calcul, un arrondi à la 17e décimale sur deux courbes types. En plus : `cles.json`.

## Côtière à Montluel (240100610)
| Contrôle | Résultat |
|---|---|
| Centrales | 44, comme au registre, 27,1 MW |
| Placées | 16 ; à localiser : 28, soit 24,3 MW |
| Consommations, zone et communes voisines | 753 GWh gardés + 104 écartés = 857, le total d'Enedis |
| Consommations, zone seule | **25 GWh gardés sur 58 (44 %)**, contre 86 % dans la Plaine de l'Ain |
| Opérations déjà en place | 4 participants d'une opération voisine retirés |
| SIRET dans la page | aucun |

Pourquoi si peu de consommations : Enedis publie sans adresse un site textile de Dagneux (11,3 GWh, le plus gros de la zone), et d'autres avec un lieu-dit introuvable. La règle est la même que dans la Plaine de l'Ain.
**À faire par Florent** : trouver ce site de Dagneux, il peut changer le verdict des centrales autour.

## Défauts trouvés et corrigés
- Sites classés lus en plusieurs pages : le serveur ne les range pas, un site sur cinq manquait. Une seule demande maintenant, et arrêt si la réponse est coupée.
- Photo fine, bilan et appels partagés de l'ancienne zone encore affichés après un changement.
- Archiver un projet d'une autre zone faisait changer de zone.
- Ouvrir une centrale pendant un chargement la refermait.
- Des noms d'entrepreneurs individuels sortaient dans les pistes de position (14 dans la Plaine de l'Ain, 1 dans la Côtière). Défaut plus ancien que ce lot.

## Vérifié dans le navigateur
Ordinateur et téléphone, clair et sombre : changement de zone, réseau coupé puis « Réessayer », deux changements rapides, projet et rappel d'une autre zone, accord vu d'une zone à l'autre, photo pour placer une centrale dans chaque zone.

## Limites
- Les voisins qui sont des entreprises individuelles (commerces surtout) gardent leur nom du registre, souvent celui de la personne : 14 dans la Plaine de l'Ain, 4 dans la Côtière. C'était déjà le cas avant ce lot. À décider par Florent.
- Une intercommunalité à cheval sur deux départements n'est couverte que pour son département principal (toits, propriétaires, diagnostics).
- 28 centrales sur 44 sont au centre de leur commune : leurs voisins sont sans doute faux tant qu'elles ne sont pas placées.
