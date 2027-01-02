# Prospection ACC

Outil interne Green01 : trouver les centrales solaires autour desquelles une opération d'autoconsommation
collective a du sens. Une zone étudiée = une intercommunalité (`[[zones]]` de `config.toml`).

- Spec : `docs/specs/2026-12-23-prospection-acc-design.md`
- Plan : `docs/plans/`

## Périmètre (Florent, 26/12/2026)
- L'outil sert à prospecter : repérer une centrale, trouver et classer les voisins à recruter, estimer ce que chacun y gagne.
- Hors de l'outil : créer et gérer une boucle (personne morale organisatrice, convention Enedis, clés de répartition, facturation, suivi mensuel). L'outil propose un groupe, des prix et une clé (`app/optimum.js`, `docs/specs/2026-12-30-optimum.md`, Florent, 30/12/2026) ; il ne les gère pas.
- Les API d'Enedis restent au projet, y compris « Autoconsommation collective » (Florent, 26/12/2026) : pour lire des données utiles à la prospection, jamais pour gérer une boucle.

## Règles
- Année 2025, pas de 15 min (35 040 valeurs), heure de découpage `Europe/Paris`.
- Unités internes : kWh par quart d'heure, kW, mètres en Lambert 93. MWh et euros seulement en sortie.
- Texte affiché ou exporté : français, sans tiret long. Une valeur estimée porte toujours son origine.
- Valeurs réglementaires, seuils et règles de prix : dans `config.toml`. Tarifs officiels et lauréats : dans `tarifs.toml`. Toujours avec source et date.
- Aucune donnée d'une autre entreprise sans son accord. Aucun établissement SIRENE en diffusion restreinte. Aucun secret.
- Pas d'API gratuite Open-Meteo (réservée au non commercial). Météo : archive du simulateur (CC BY 4.0).
- Code repris de `gabrielkasmi/acc-simulator` : licence MIT, voir `LICENSE-acc-simulator`.
- `donnees/brut`, `travail`, `sortie` et `app/donnees` ne sont jamais versionnés.
- App : tout calcul et toute règle dans `app/calculs.js`, `app/moteur.js` (partage), `app/prix.js` (les 5 règles de prix, `docs/prix-2026-12.md`), `app/accueil.js` (la liste réunie de l'accueil : « Mes projets » en haut, les autres centrales dessous, Florent, 31/12/2026), `app/onglets.js` (les quatre onglets de l'accueil : Centrales, Batteries, Appels, Zone ; les quatre onglets de la fiche : Analyse, Prospect, BP, Paramètres ; lire dans BP, écrire dans Paramètres), `app/decision.js` (le haut de l'Analyse : une question ou une raison, seulement les chiffres qui font décider ; Prospect reprend la même raison. Tout graphique de valeurs passe par `Schemas.mesures`, une seule forme, Florent, 31/12/2026), `app/prix-vue.js` (les curseurs hiver et été d'un voisin), `app/bp.js` (business plan et règles des trois scénarios, `docs/bp-2026-12.md`), `app/finance.js` (plan complet de la centrale, `docs/bp-complet-2026-12.md`), `app/plan-complet.js` (son écran), `app/optimum.js` (voisins, prix et clé) et `app/optimum-vue.js` (son écran), `app/excel.js` et `app/bp-excel.js` (son Excel, avec formules), `app/profil.js` (journée, mois et week-end d'un voisin, dessinés), `app/contrat.js` (contrat probable d'un voisin, `docs/contrats-2026-12.md`), `app/affinage.js` (corrections), `app/liste.js` (CSV), `app/autres.js` (immeubles et bornes) et `app/document.js` (fiche PDF, écrite par `app/pdf.js`), `app/bp-pdf.js` (business plan en PDF pour le producteur : aucun voisin nommé, et sous trois voisins rien qui trahisse leur prix), testés contre Python. Claude ne calcule jamais : `app/analyse.js` retire ses chiffres absents de la fiche.
- Contacts : dans la base de la page (collection `contacts`, un document par centrale), jamais dans git. Chaque contact a une source en https et une date, sinon il n'est pas montré. Un propriétaire sans preuve reste « probable ». Rien n'est envoyé par l'app.
- Facture lue par Claude (`app/lecture.js`) : seulement avec l'accord écrit du voisin pour cette lecture, daté. Le fichier n'est jamais gardé, Claude recopie sans calculer, l'app vérifie quantité × prix = montant, Florent valide. Une courbe ne part jamais chez Claude.
- Noms : proposés avec leur preuve, jamais confirmés seuls. `src/prospection/icpe.py` (sites classés, BRGM) et `src/prospection/proprietaires.py` (cadastre des personnes morales, DGFiP) ne gardent que la zone, ni SIREN ni personne physique ne sort dans la page. Dans les pistes de position, une entreprise individuelle se montre sans son nom (`declarees.py`). L'exploitant d'une centrale lu au cadastre reste « probable » et suit la position de la centrale.
- Séance de noms (`app/seance.js`) : réponses `f_<voisin>_nom`, `q_<voisin>_ecartes` et `q_<voisin>_passe`. Un nom écarté disparaît partout, tout s'annule.
- Zones (`app/zones.js`, `docs/specs/2026-12-30-france.md`) : une seule chargée à la fois, changée sans recharger la page. Tout état propre à une zone se vide dans `installer` (`app/app.js`). Une saisie sans zone appartient à la Plaine de l'Ain. Une centrale ou un voisin absent d'ici n'est « disparu » que si aucune autre zone ne le connaît.
- Carte de France (`src/prospection/france.py`, `app/france.js` pour les règles, `app/carte-france.js` pour l'écran) : tri grossier, « estimé », jamais un euro. Une consommation non publiée reste inconnue, jamais zéro. « Hors Enedis, non étudiée », jamais « inéligible ». Un nom qui peut être celui d'un particulier ne sort pas (`nom_public`). Le dessin est posé sur la carte de la zone, qui reste chargée dessous ; `ouvrir` et `changerZone` le ferment.
- Boucles à plusieurs producteurs (`app/perimetre.js` pour la règle, `app/boucle.js` pour le partage et l'argent, `app/boucle-vue.js` pour l'écran) : seulement dans un projet, une ligne `e_<projet>_<centrale>` par producteur ajouté. Dans la fiche, `c` reste la centrale du projet et `e.centrale` la boucle réunie : tout calcul vu des voisins prend `e.centrale`. Un producteur ou un propriétaire qui perd se montre toujours, jamais le total seul. Ce qui décrit une centrale (dates, réglages propres) s'écrit sur elle ; le prix de vente, le complément et le propriétaire, dans le projet.
- Part dédiée, puissance crête, contrats de 2006 et 2010 : tout passe par `Implantation.finir` (`app/implantation.js`), appelé pour chaque centrale, corrigée ou non. `dedie_kwh` est l'énergie donnée à l'opération, `kwh_an` la production entière : le partage lit la première, le BP et les pourcentages la seconde. Le plafond se compare à la crête, strictement. La règle de la part dédiée vient de Florent, sans texte officiel trouvé : garder cette réserve à l'écran.
- Batterie commune (`app/batterie.js` pour les règles et l'argent, `app/batterie-vue.js` pour les textes, sans aucun calcul, `docs/specs/2027-01-01-batteries.md`) : un investisseur paie, les hôtes ne paient rien. Réglages dans `[batterie]` de `config.toml`, lignes `b_<portée>_bat_<réglage>` ; taille d'un hôte, ligne `h_<portée>_<hôte>` en kW, 0 pour le retirer. Une batterie a sa propre fiche (`app/batterie-fiche.js`) : celle d'une centrale ou d'un projet, ouverte par la carte « Et une batterie ? » de la fiche solaire, et un groupe par zone, composé dans l'onglet Batteries de l'accueil (`app/batterie-liste.js`), dont la portée est le code de l'intercommunalité. Un site ne porte qu'une batterie. Le raccordement d'un site (`b_<voisin>_bat_ligne`, en kW) est un fait sur lui, le même partout ; aucune batterie ne fait augmenter un raccordement (Florent, 02/01/2027). Réserve et solaire partagé ne s'additionnent jamais. Un investisseur qui perd se montre toujours. Aucune offre d'agrégateur dans git.
- L'écran suit la charte de Zénith (`centrales-green01/docs/charte-ui.md`).
- Commits locaux en français. Jamais de `git push` sans demande de Florent.

## Commandes
```bash
uv run pytest -q
```
