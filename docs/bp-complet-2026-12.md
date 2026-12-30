# Le plan complet, décembre 2026

Les comptes de toute la centrale, sur 10 à 30 ans, sans puis avec l'opération. Il sert à décider et à préparer un rendez-vous. Ce n'est pas un dossier de banque.

Le business plan de `docs/bp-2026-12.md` reste la référence pour un vrai dossier : il ne se calcule qu'avec de vraies valeurs. Le plan complet se calcule aussi avec des estimations, et les nomme.

## Où c'est

| Fichier | Rôle |
|---|---|
| `config.toml`, `[finance]` | Réglages, bornes, sources, valeurs par taille et par support |
| `app/finance.js` | Le calcul. Le partage et le prix de chaque voisin viennent de `app/bp.js` |
| `app/plan-complet.js` | L'écran : résultats dans l'onglet BP, saisies dans l'onglet Paramètres |
| `app/excel.js`, `app/bp-excel.js` | Le classeur Excel, avec ses formules |

## Les règles

1. **Centrale** : production de l'année moyenne, moins l'usure. Prix du contrat jusqu'à sa fin, puis prix de marché aux heures de soleil.
2. **Charges** : entretien, assurance, loyer, onduleurs, comptabilité, accès au réseau, CFE, IFER. Le remplacement des onduleurs est mis de côté en parts égales, selon le nombre de changements pendant l'étude.
3. **Voisins** : un voisin d'accord compte en entier. Un voisin estimé compte pour la part « qui signe » (50 % au central).
4. **Prix revu** : avant de perdre un voisin, son prix baisse, tant que la centrale y gagne encore. Sinon il s'en va et ne revient pas.
5. **Organisateur** : devis de gestion, plus assurance, banque et comptabilité. Ce que les cotisations ne paient pas, la centrale le paie.
6. **Prêt** : remboursement constant. Le montage de l'opération est payé sans prêt.
7. **Impôt** : 15 % puis 25 %. Les pertes se déduisent des bénéfices suivants. Le rendement du projet est calculé avec l'impôt d'une centrale sans prêt.
8. **Valeur (VAN)** : flux du projet avant prêt, au taux d'actualisation du plan.
9. **Prix minimum aux voisins** : le prix de la première année qui annule ce que l'opération coûte à la centrale, avant impôt.
10. **Centrale en service** : l'investissement passé ne compte plus, donc pas de rendement. Le prêt restant est à demander ; il vaut 0 € par défaut.
11. **Ce qui bloque le calcul** : un prix de vente inconnu, une centrale en service sans date, ou un prêt restant sans durée. L'écran le réclame au lieu de donner un chiffre faux.
12. **Indicateurs de l'opération seule** : le montage au départ, puis l'écart entre avec et sans, après impôt et hors prêt. TRI affiché si ces flux changent une fois de sens, ou deux avec un gain total positif. ROI : temps pour récupérer le montage. Pour une centrale en service, son propre TRI reste inconnu.

## Pas compté

TVA, taxe foncière, démontage, valeur de la centrale après l'étude, délais de paiement.

## L'Excel

Neuf feuilles : Synthèse, Hypothèses, Voisins, Exploitation, Organisateur, Prêt, Sans opération, Avec opération, Risques. Les cases bleues se changent, le reste est en formules. Deux limites :

- le partage au quart d'heure et le départ des voisins restent calculés par l'app ;
- la feuille Risques contient des valeurs écrites, sans formule.

Les voisins y sont nommés : le fichier ne part pas chez un tiers tel quel.

## Contrôles du 29/12/2026

- `tests/tableur.py` relit et refait chaque formule du classeur : mêmes valeurs que l'app.
- Un outil libre de recalcul Excel : 4 056 formules, 0 écart.
- Un second calcul, écrit à part en Python : 400 plans tirés au hasard, 36 232 valeurs, 0 écart. Il reprend le partage entre voisins de `bp.js`.
- L'Excel s'ouvre et se recalcule chez Florent (30/12/2026).

## Croisement avec un autre tableur, 30/12/2026

Un tableur de centrale solaire écrit à part, sans prêt ni opération collective. Seule sa méthode est reprise : aucune valeur, aucun nom. Même centrale inventée des deux côtés (500 kW, 1 100 h, 100 €/MWh, 20 ans, sans prêt).

| Étape | TRI du projet |
|---|---|
| Notre calcul | 5,100 % |
| L'autre, ramené à nos conventions | 5,100 % |
| Onduleurs payés de l'année 11 à 13, sans hausse de prix | 5,180 % |
| Et trente jours de délai de paiement | 5,093 % |
| Et premier flux compté à 6 mois au lieu de 12 | 5,415 % |
| Et disponibilité de 99 % | 5,286 % |

Les écarts viennent des conventions, pas d'une erreur de calcul. Nos conventions donnent ici un rendement un peu plus bas.

## Ce que ça montre

Avec les prix de marché attendus (60 €/MWh dès 2030), les voisins finissent par payer moins cher ailleurs. Sur les centrales de la zone, au central, seules six ont des voisins retenus, et l'opération y ajoute peu. L'écart entre prudent et favorable est grand : le prix du marché et la part des voisins qui signent décident presque tout.

## Points faibles

- Construction, charges et taux : moyennes nationales, pas la centrale.
- Part des voisins qui signent, départs, impayés : supposés, sans statistique publique.
- Quelques productions du registre sont presque nulles : l'écran le signale sous 600 heures par an.
