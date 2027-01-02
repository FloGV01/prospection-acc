# Prospection ACC

Voir `CLAUDE.md` et `docs/specs/`.

## Refaire le classement
```bash
uv run python -m prospection.run --zone 240100883 telecharger preparer calculer exporter app
```
`--zone` : le code de l'intercommunalité (Plaine de l'Ain 240100883, Côtière à Montluel 240100610). Sans lui, la première de `config.toml`.
Les résultats sont dans `donnees/sortie/<zone>/` (`classement.csv`, `rapport.md`), la version d'avant dans `donnees/sortie/<zone>.precedent/`.

**Batteries (02/01/2027)** : elles restent cachées dans une zone dont les données n'ont pas été refaites. Lancer la commande pour `--zone 240100883`, puis pour `--zone 240100610`,
et republier les fichiers de `app/`, avec les quatre nouveaux : `batterie.js`, `batterie-vue.js`, `batterie-liste.js` et `batterie-fiche.js`.

## La carte de France
```
uv run python -m prospection.run france
```
Environ 21 Mo au premier lancement (registre, communes, contours, consommations par commune), puis 10 secondes. Écrit `app/donnees/france/` : un sommaire et un fichier par département. Tri grossier, aucun euro : potentiel = le plus petit de la production et de la consommation des entreprises de la commune et de ses voisines à 3 km. Pour rafraîchir le registre, mettre `donnees/brut/france/` à la Corbeille et relancer.

« Créer un projet » marche sur toute centrale étudiable. Si sa zone n'est pas prête, le projet attend dans « Mes projets » : son intercommunalité est dans la ligne `j_<projet>_zone` de la base. La zone se prépare à la main, avec la partie suivante.

## Ajouter une zone
1. Dans `config.toml`, ajouter un bloc `[[zones]]` : code, nom, département, lignes de repère de la carte.
2. Lancer la commande ci-dessus avec son code. Compter 50 Mo de téléchargements au plus et une dizaine de minutes.
3. Contrôler `rapport.md` : nombre de centrales, consommations gardées et écartées **dans la zone elle-même** (le total compte aussi les communes voisines).

Dans `noms.csv`, `noms-probables.csv` et `operations.csv`, la colonne `zone` dit où le site doit être. S'il n'y est plus, le calcul de cette zone s'arrête.

## Corriger

- Retirer une opération qui existe déjà (centrales et participants) : ajouter ses lignes à `donnees/operations.csv`, avec la source, puis relancer `preparer calculer exporter app`.
- Donner son nom à un voisin mesuré, une fois confirmé par Florent : ajouter une ligne à `donnees/noms.csv`, avec la preuve, puis relancer `preparer calculer exporter app`.
- Placer une centrale à la main : ajouter une ligne à `donnees/corrections.csv`, puis relancer `preparer calculer exporter app`.
  Sans latitude ni longitude, la ligne refuse l'adresse trouvée par le nom (siège social sans panneaux).
- Changer une règle de prix : `config.toml`, section `[prix]`. Changer un tarif officiel ou un lauréat : `tarifs.toml`. Puis relancer `calculer exporter app`.
  Sources et règles : `docs/prix-2026-12.md`, contrats des voisins : `docs/contrats-2026-12.md`.
- Données sources : `donnees/brut` est un lien vers `~/Desktop/Prospection ACC/Données sources`, synchronisé par iCloud. Sur un autre Mac, recréer le lien : `ln -s "$HOME/Desktop/Prospection ACC/Données sources" donnees/brut`.
- Rafraîchir une source : mettre son dossier de `donnees/brut/` à la Corbeille, puis tout relancer. Garder `simulateur/` (météo).

## Plusieurs producteurs dans une boucle
Dans la fiche d'une centrale, créer un projet, puis « Ajouter un producteur ». L'app ne propose que les centrales
qui tiennent dans le périmètre et sous la puissance permise, et dit pourquoi les autres n'y entrent pas. Chaque producteur
montre son propre gain ; l'onglet BP a un plan par propriétaire et le total.

## L'app
`app/` : page web. `index.html` l'écran, `app.js` les gestes, et trois fichiers testés : `calculs.js` les règles, `prix.js` les 5 règles de prix,
`garde.js` le tri enregistré, `analyse.js` ce que Claude lit et le contrôle de ses chiffres,
`contacts.js` les contacts des retenues et le premier message.
L'étape `app` écrit ses données dans `app/donnees/zones/<zone>/` et la liste des zones dans `app/donnees/zones.json`, jamais versionnées. Elle doit être servie, pas ouverte en double-cliquant :
```bash
python3 -m http.server 5391 --bind 127.0.0.1 --directory app
```
Publication : artefact public « Prospection ACC » (<https://claude.ai/artifact/4CCEpsUXoEgcFPd58DC1bD>), republié à la main
après chaque calcul. Toute personne qui ouvre la page peut lire tous ses fichiers. Tri, projets, notes et contacts :
réservés au propriétaire par les règles de la base.

- Tri « retenue / écartée » : base de la page, collection `tri`, un document par centrale. Republier ne l'efface pas,
  supprimer l'artefact l'efface. En local, sans base, le tri reste dans le navigateur.
- Analyse par Claude : sur clic, avec le forfait de la personne connectée. Absente en local.

## Sources et licences
- Calculs repris de [acc-simulator](https://github.com/gabrielkasmi/acc-simulator), licence MIT.
- Données publiques : Enedis, ODRÉ, ADEME, IGN, INSEE, SIRENE, OpenPVMapper (ODbL), OpenStreetMap (ODbL), ERA5 (CC BY 4.0).
