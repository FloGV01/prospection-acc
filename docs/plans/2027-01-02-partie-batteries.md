# Plan : la partie « Batteries » à part, 02/01/2027

Conception : `docs/specs/2027-01-01-batteries.md`, « La partie Batteries à part ». Un commit et un envoi sur la branche après chaque étape.

## Ce qui ne change pas
- Aucun montant d'une batterie de centrale ou de projet, aucune ligne déjà enregistrée.
- Calculs dans `app/batterie.js`, textes dans `app/batterie-vue.js`, état et gestes dans les deux nouveaux modules.

## Étapes
1. **Règles**, testées contre Python.
   - `Affinage.connaitre(M, v, fait)` : un voisin avec ce que Florent sait de lui. `calculer` s'en sert aussi, mêmes résultats.
   - `Batterie.bref(groupe, hyp, cfg)` : `{ kw, solde, tri, retour }` en normal, égal au scénario normal d'`etudier`.
   - `Batterie.zone({ voisins, centrales, ... })` : les hôtes possibles d'une zone, groupe de départ vide. `Batterie.choisis(h)` : ceux dont la taille est écrite.
   - `Batterie.classer(possibles, hyp, cfg)` : chaque site compté seul, du meilleur rendement au moins bon.
   - Un site du groupe de la zone est pris pour les centrales, et l'inverse.
2. **Textes** : les quatre écrans disent « consommateurs » et non « voisins » pour un groupe de la zone ; la carte « Et une batterie ? » ; la liste.
3. **Fiche d'une batterie** : le code quitte `fiche.js` pour `batterie-fiche.js`. Retour, Échap, carte, changement de zone, champ en cours de saisie.
4. **Accueil** : quatrième onglet, liste, barre du groupe.
5. **Contrôle** : suite complète, vraie page à 1280 et 375 px, clair et sombre, clavier, relecture indépendante, `CLAUDE.md`.

## À surveiller
- Un champ en cours de saisie quand la fiche se ferme : il s'enregistre sur sa batterie, pas sur la suivante.
- Une centrale touchée sur la carte pendant qu'une batterie est ouverte.
- Une centrale supprimée sur un autre appareil alors que sa batterie est ouverte.
- Un site coché qui devient trop petit : il se montre encore, avec sa raison.
- Changer de zone : rien du groupe d'avant ne reste.
