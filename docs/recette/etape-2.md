# Recette de l'étape 2 : l'app

## Contrôles faits par Claude, 23/12/2026

- 202 tests passent. Les euros calculés dans la page sont comparés à ceux de Python.
- Les 105 fiches s'ouvrent sans valeur vide ni erreur, avec leur courbe.
- Écrans vus dans le navigateur intégré : 1280 × 800 clair et sombre, 375 × 812 clair, passage de l'un à l'autre.
- Relecture indépendante du code : 10 constats, tous corrigés.
- Le lien vers la photo aérienne passe par cartes.gouv.fr : le Géoportail a fermé.

## Défauts corrigés après relecture

- Des prix gardés dans le navigateur auraient remplacé ceux de `config.toml` après un nouveau calcul.
- Une production estimée pouvait se lire comme mesurée sous une note A : « estimée » est écrit dans la liste et la fiche.
- Une distance calculée depuis le centre d'une commune s'affichait sans « environ ».
- La consommation trop haute pour le graphe était coupée sans le dire.
- Des SIRET partaient dans les fichiers de la page sans servir à l'écran.

## Pas vérifié

- Un vrai iPhone, et un lecteur d'écran.
- `app/app.js` (les gestes) n'a pas de test automatique : il est contrôlé à la main dans le navigateur.

## Validation de Florent

Oui, sur ordinateur et iPhone, le 23/12/2026 (« Oui, étape 3 »).
