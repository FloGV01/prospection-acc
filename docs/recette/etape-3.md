# Recette de l'étape 3 : tri, analyse, contacts et premier message

## Partie 1, tri et analyse : contrôles faits par Claude, 23/12/2026

- 261 tests passent, dont 20 sur le tri (pannes, deux appareils, deux onglets) et 39 sur l'analyse.
- Les 2 484 faits exacts des 105 fiches passent le filtre : aucun n'est retiré à tort.
- Essais à l'écran avec une fausse base et un faux Claude : 1280 × 800 clair, 375 × 812 sombre, sans erreur.
- Page en ligne : elle s'affiche et lit la vraie base (ligne d'essai écrite, vue, puis retirée).
- Relecture indépendante : 9 constats, tous corrigés.

## Défauts corrigés après relecture

- Un vieux choix fait hors réseau écrasait un choix plus récent : chaque choix est daté au clic, le plus récent gagne.
- Un choix effacé pouvait revenir depuis un autre appareil : « À étudier » s'enregistre comme les autres.
- Après une coupure, rien ne repartait : la page se rebranche au retour du réseau.
- Une énergie calculée sur une production estimée était donnée à Claude sans le dire.
- Le filtre comparait des nombres sans leur unité : « 100 k€ » passait parce que « 100 €/MWh » existait.

## Pas vérifié

- Le passage du Mac à l'iPhone. (Le clic « Retenue » en ligne est confirmé : la première retenue de Florent est dans la base.)
- Une vraie réponse de Claude : seule une fausse réponse a été essayée.
- Le filtre contrôle les chiffres, pas le raisonnement : l'avis de Claude reste à relire.

## Partie 2, contacts et message : contrôles faits par Claude, 23/12/2026

- 301 tests passent, dont 40 sur les contacts et le message.
- Essais à l'écran avec une fausse base et un faux Claude : 1280 × 800 clair, 375 × 812 sombre, sans erreur.
- Relecture indépendante : 8 constats, tous corrigés. Les plus gênants : le « 01 » de GREEN'01 pris pour un chiffre inventé, le texte modifié perdu si Claude ne répondait pas, le « / » impossible à taper.
- Cinq centrales retenues par Florent, cinq fiches avec exploitant et contacts sourcés : rangs 1 et 2 (TotalEnergies Renouvelables France), 5 et 7 (engira group France), 13 devenu 11 (EDF power solutions, probable).

## Pas vérifié, partie 2

- Un vrai message rédigé par Claude dans la page en ligne.
- L'interlocuteur régional actuel chez l'exploitant probable : pas trouvé, le standard du siège est donné.
- Le filtre retire les chiffres inventés, les promesses et un exploitant affirmé à tort. Il ne juge pas le reste : relire avant d'envoyer.

## Reste à faire

- Critère de la spec, « 5 fiches prêtes à appeler » : 5 sur 5, validé par Florent.

## Correction Astrée Solar, 23/12/2026

Cette autoconsommation collective de 5,9 MWc, en deux tranches, alimente une vingtaine d'entreprises du parc industriel depuis avril 2026 (source : article public du 11 juin 2026). Florent a demandé de la retirer du calcul.

- Retirés, d'après `donnees/operations.csv` : 2 centrales (anciens rangs 11 et 12, très probablement cette opération) et 10 points de consommation attribués à ses participants, 23,2 GWh. Il reste 103 centrales classées.
- Deux de ces points sont des déductions, notées « supposé » : le compteur de 14,5 GWh attribué à Trédi (seule entreprise de cette activité à Saint-Vulbas) et celui de 1,6 GWh attribué à Soverglass (seule de son activité allée des Cèdres).
- Effet : l'ordre des autres centrales ne change pas. Rang 1 : 95 511 à 95 280 € par an. Rang 2 : 92 618 à 92 451 €. Rangs 5 et 7 : inchangés. L'ancien rang 13 devient le rang 11.
- Essai du pire cas, fait avant ces deux déductions : en retirant 17,7 GWh de plus, pris aux plus gros sites sans nom du parc, le rang 1 baisse d'environ 3 %. L'effet craint au départ était donc surestimé.
- Limite : 15 participants sur une vingtaine sont publiés, et six ne sont pas reconnus dans nos données : Actiserve, Speichim Processing, Astr'idm, Allée des Pins 2, Astr'immo, Lab GPO.
- Relecture indépendante : 6 constats, tous corrigés. Le plus gênant : le compteur principal de Trédi restait compté.
- Un point de livraison ne peut être que dans une opération à la fois : vérifié le 25/12/2026 dans la convention type Enedis-MOP-CF_037E, version 2 applicable au 01/10/2026, article 2, page 7. C'est une règle contractuelle d'Enedis ; aucun article de loi trouvé.

## Validation de Florent

Validée le 23/12/2026, avec les cinq fiches. Un vrai message de Claude en ligne n'avait pas encore été essayé.
