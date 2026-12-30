# Recette, France, livraison C : plusieurs producteurs dans une boucle (30/12/2026)

## Calcul
| Contrôle | Résultat |
|---|---|
| Les 147 centrales seules, avant et après | Identiques, BP complet compris |
| Énergie de chaque producteur, somme | Égale à l'énergie partagée de la boucle |
| Total de la boucle | Égal à la somme des propriétaires |
| Excel, un par propriétaire, recalculé par un tableur | Mêmes chiffres que l'app |

## Essai dans le navigateur, deux vraies centrales de la zone
| Boucle | Énergie partagée | Producteur 1 | Producteur 2 |
|---|---|---|---|
| Producteur 1 seul, plus de 2 MW | environ 2 600 MWh | +17 000 € par an | |
| Avec le producteur 2, moins de 1 MW, prix supposés | environ 3 200 MWh | +22 000 € | -7 000 € : signalé partout |
| Prix de vente du producteur 2 saisi à 70 €/MWh | environ 3 200 MWh | +19 000 € | presque rien |
| Avec l'optimum, 9 voisins au lieu de 16 | environ 3 200 MWh | +27 000 € | +3 000 € |

Vérifié à 1280 px, clair et sombre, et à 375 px en sombre : ajouter, retirer, annuler, recharger la page, changer de zone,
régler le second producteur, même propriétaire, plan de chacun et de toute la boucle, optimum, supprimer puis remettre un projet.

## Défauts trouvés par la relecture indépendante, corrigés
- L'exemple du plan complet, ouvert dans une boucle, plantait dès que le prix manquant était saisi.
- Un lien vers un champ de la première centrale laissait ouverte la seconde : la valeur partait sur la mauvaise.
- « Même propriétaire que » une centrale rangée plus loin était ignoré.
- Trois centrales en triangle, qui tenaient dans le cercle, étaient parfois refusées.
- Le cas « complément gardé » de l'optimum oubliait les producteurs ajoutés.
- L'impôt du plan simple se comptait par centrale, et non par propriétaire.

## Limites
- Seul le périmètre courant est à l'écran : 2 km, ou 10 et 20 km sur dérogation, moins de 5 MW. Les cas particuliers (pompiers,
  ou uniquement des acteurs publics jusqu'à 10 MW) sont écrits et testés dans `app/perimetre.js`, pas encore proposés.
- Pas de fiche PDF ni de BP en PDF pour une boucle.
- Pas de recherche d'un meilleur cercle : le cercle est celui qui contient tous les producteurs.
- Une boucle à cheval sur deux intercommunalités s'arrête aux abords déjà préparés (12 km).
