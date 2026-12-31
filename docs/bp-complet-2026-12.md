# Le plan complet, décembre 2026

Les comptes de toute la centrale, sur 10 à 30 ans, sans puis avec l'opération. C'est un plan de projet : ni prêt ni apport (choix de Florent, 31/12/2026). L'opération est un bonus, elle ne change pas l'investissement de départ. Il sert à décider et à préparer un rendez-vous. Ce n'est pas un dossier de banque.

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
3. **Voisins et prix** : les trois scénarios de `docs/bp-2026-12.md`. Sans ACC, normal, optimiste.
4. **Durée** : l'opération s'arrête à la fin du contrat. Ensuite, la centrale vend comme sans elle.
5. **Frais** : 3 000 € par an et 15 € par MWh partagé, les mêmes dans tous les scénarios.
6. **Bonus** : vendu aux voisins, moins ce que la même énergie rapportait déjà, moins les frais. En moyenne par an sur la durée du contrat, avant impôt.
7. **Impôt** : 15 % puis 25 %. Les pertes se déduisent des bénéfices suivants.
8. **Valeur (VAN)** : flux du projet après impôt, au taux d'actualisation du plan.
9. **Prix minimum aux voisins** : le prix de la première année qui annule ce que l'opération coûte à la centrale, avant impôt.
10. **Centrale en service** : déjà payée. L'écran et l'Excel montrent seulement le bonus, sa VAN et le prix minimum aux voisins.
11. **Ce qui bloque le calcul** : un prix de vente inconnu, ou une centrale en service sans date. L'écran le réclame au lieu de donner un chiffre faux.
12. **VAN du projet, TRI, temps de retour et coût de production** : pour une centrale neuve seulement.

## Pas compté

TVA, taxe foncière, démontage, valeur de la centrale après l'étude, délais de paiement.

## L'Excel

Synthèse, Hypothèses, Voisins, Exploitation, Frais, Investissement (centrale neuve), Sans opération, Avec opération, Risques. Les cases bleues se changent, le reste est en formules. Trois limites :

- le partage au quart d'heure reste calculé par l'app ;
- la durée du contrat se change dans l'app, pas dans l'Excel ;
- la feuille Risques contient des valeurs écrites, sans formule.

Les voisins y sont nommés : le fichier ne part pas chez un tiers tel quel.

## Contrôles du 29/12/2026, avant les règles du 31/12/2026 (prêt compris, retiré depuis)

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

## Ce que ça montrait avant le 31/12/2026

Avec les prix de marché attendus (60 €/MWh dès 2030), les voisins finissent par payer moins cher ailleurs. Sur les centrales de la zone, au central, seules six ont des voisins retenus, et l'opération y ajoute peu. L'écart entre prudent et favorable est grand : le prix du marché et la part des voisins qui signent décident presque tout.

## Points faibles

- Construction, charges et taux : moyennes nationales, pas la centrale.
- Moitié des voisins comptée en normal : choix de Florent. Impayés : supposés, sans statistique publique.
- Quelques productions du registre sont presque nulles : l'écran le signale sous 600 heures par an.
