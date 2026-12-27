# Recruter autour d'une centrale : spec de la refonte

Date : 25/12/2026. Statut : décisions Q1 à Q22 validées par Florent ; terrains dégradés ajoutés à sa demande.
Complète la spec du 23/12/2026. En cas de contradiction sur l'écran ou le parcours, celle-ci l'emporte.

## 1. Intention

**Choisir une centrale solaire, trouver quels consommateurs recruter autour d'elle, affiner avec ce qu'on apprend, et
analyser le tout avec Claude.**

Pourquoi : l'app actuelle est un classement de 103 centrales avec des fiches à lire. Florent voulait partir d'une centrale
et travailler dessus.

**Réussite du lot 1 :** sur 3 centrales choisies par Florent, il comprend le verdict, voit qui recruter en premier, corrige
un voisin, voit le résultat changer et retrouve sa correction le lendemain.

**Échec même si tout marche :** un chiffre estimé pris pour un chiffre mesuré, ou un outil qui se lit sans se manipuler.

## 2. Parcours

1. **Choisir** : une recherche (nom, commune) et la carte. Le classement passe derrière un bouton « Idées de centrales ».
2. **Voir** : une phrase de verdict, l'énergie partagée et le gain du producteur en grand, l'économie des voisins en petit.
3. **Recruter** : tous les voisins, dans l'ordre où les recruter (section 3).
4. **Affiner** : chaque correction refait aussitôt le calcul et l'ordre.
5. **Analyser** : un bouton demande à Claude qui recruter d'abord, pourquoi, et quoi vérifier avant.

## 2 bis. La carte à couches

Demande de Florent du 25/12/2026 : une carte avec des couches, un peu comme Géoportail. Un bouton « Couches » ouvre la liste.
Chaque couche s'affiche ou se masque, montre sa légende, son nombre d'objets, sa source et sa date. Un clic sur un objet dit ce
que c'est. Les couches choisies sont retenues d'une visite à l'autre.

| Groupe | Couches | Au départ | Lot |
|---|---|---|---|
| Fond | dessin de la zone, ou photo aérienne IGN avec réglage de transparence | dessin | 1 |
| Production | centrales existantes, colorées par verdict ; centrales à localiser | affichées | 1 |
| Consommateurs | voisins, taille selon la consommation, couleur selon l'origine | affichés autour de la centrale choisie | 1 |
| Futures centrales | parcelles du document-cadre, friches, parkings de plus de 1 500 m² | masquées | 1, à regarder seulement |
| Indices | emplacements solaires d'earthpv et d'OpenPVMapper | masqués | 2 |
| Règles | cercles de 2, 10 et 20 km | 2 km | 1, puis 3 |

Au lot 1, un terrain se consulte : surface, statut, source. L'analyse « qui recruter autour » vient au lot 4.

Limite : la page Claude ne peut pas appeler les fonds de Géoportail en direct. La photo est préparée sur le Mac. Toute la zone
(42 km sur 38) pèse environ 11 Mo à 5 m par pixel ; le détail à 1 m par pixel arrive au lot 2, là où il faut placer une centrale.

## 3. L'ordre de recrutement (nouveau)

Le premier voisin est celui qui absorbe le plus de solaire. Chaque suivant est celui qui en **ajoute** le plus à ceux
déjà choisis. L'écran montre pour chacun le gain ajouté, le total cumulé et son économie en euros, en fourchette.

Essai du 25/12/2026, au pas de 15 minutes, sur les 101 centrales qui ont au moins un voisin :

- **94 centrales sur 101 atteignent 80 % de leur potentiel avec 3 voisins ou moins.** La médiane est de 1.
- Parking STVA à Ambérieu est l'exception : 12 voisins sur 52 pour 80 %, 29 pour 95 %.
- Le calcul des 101 centrales prend moins d'une seconde sur le Mac.

Limites à afficher :
- Une adresse mesurée par Enedis peut regrouper plusieurs entreprises. Un « voisin » peut donc demander plusieurs accords.
- 303 voisins utiles sur 554 n'ont pas encore de nom.
- Un même voisin peut apparaître autour de plusieurs centrales. L'outil le signale.

## 4. Ce que Florent peut affiner

| Quoi | Lot |
|---|---|
| Voisin : garder, retirer, ajouter, corriger la consommation annuelle, le nom, l'activité | 1 |
| Voisin : à recruter, d'accord, refuse. Un refus sort du calcul | 1 |
| Prix de vente actuel, complément gardé ou perdu, prix payé par un voisin, un même prix pour tous, frais | 1 |
| Centrale : position, puissance, production réelle, type de contrat | 2 |
| Nouvelle centrale dans la zone : lieu et puissance ; le reste estimé (plein sud, 30°) | 2 |
| Périmètre : 2 km au départ, 10 ou 20 km si la commune y a droit, « sur dérogation » | 3 |

Chaque valeur porte son origine : estimée, mesurée ou confirmée par Florent. L'estimation de départ reste visible et on peut
y revenir. L'import d'une vraie courbe de charge viendra plus tard, avec l'accord écrit du voisin.

L'outil aide à trouver un nom (adresse, lien vers la carte, entreprises possibles). Il ne choisit jamais à la place de Florent.

## 5. Verdict

D'après le gain du producteur avec les voisins gardés, aux prix des 5 règles de `docs/prix-2026-12.md`, validées le 25/12/2026. Nombres refaits le 26/12/2026 avec le contrat probable (`docs/contrats-2026-12.md`) :

| Verdict | Règle | Centrales |
|---|---|---|
| Intéressant | gain positif au prix central, même sans complément de rémunération | 3 |
| À creuser | gain positif seulement au prix haut ou avec le complément, ou prix de vente inconnu | 37 |
| Pas intéressant | gain nul ou négatif, aux prix estimés des voisins | 63 |

« Intéressant » s'affiche toujours avec la fourchette et « à confirmer ». À vérifier d'abord au-dessus de 500 kW : le producteur
garde-t-il son complément sur l'énergie vendue aux voisins ? En dessous : son prix de vente actuel.

## 6. Claude, au centre de l'outil

Demande de Florent du 25/12/2026 : l'apport de Claude est essentiel, et il analyse aussi toute la zone.

1. **La zone entière** : quelles centrales travailler d'abord, lesquelles se disputent les mêmes voisins, quels manques
   freinent le plus. **485 voisins sur 554 sont à portée de plusieurs centrales** (jusqu'à 20) : les potentiels des centrales
   ne s'additionnent donc pas. Le code répartit chaque voisin sur une seule centrale, Claude explique et compare.
2. **Une centrale** : qui recruter d'abord et pourquoi, ce qui joue contre, quoi vérifier avant d'aller les voir.
3. **Une question libre** : Claude choisit le calcul à lancer, l'app le fait, Claude commente le résultat.
4. **Retrouver le nom d'un voisin sur le web**, quand Florent clique : sources affichées, Florent confirme. Seule l'adresse part.

Claude lit les fiches telles que Florent les a corrigées, avec l'origine de chaque valeur. Il ne calcule jamais un chiffre :
tout chiffre absent des résultats de l'app est retiré, comme aujourd'hui.

## 7. Photos aériennes (lot 2)

Les photos IGN sont en open data et se téléchargent sans clé. Mais une page Claude ne peut charger aucune image venue d'un
autre site. Le Mac les télécharge donc et elles sont livrées avec l'app, commune par commune. 24 communes ont une centrale à
placer. Seule la commune ouverte se charge. La source IGN est affichée.

Vérifié le 26/12/2026 : la photo habituelle date d'août 2024, avant 45 des 66 centrales à placer. L'IGN diffuse aussi une photo
« express » 2026 sur les 24 communes : c'est elle qui sert. À 1 m par pixel, 186 carrés de 1 km suffisent, environ 33 Mo.

Les positions A à J et celles d'earthpv y sont proposées. Rien n'est enregistré sans un geste de Florent.

## 7 bis. Repérer plus de centrales et de consommateurs

Recherche GitHub et open data, puis essais sur la zone, le 25/12/2026.

| Source | Apport mesuré | Limite |
|---|---|---|
| Sirene, code NAF, effectif et surface, **dès 3 salariés** au lieu de 10 | 446 entreprises de plus, toutes nommées, 16,6 GWh estimés ; 84 au-dessus de 50 MWh ; plus aucune centrale sans voisin | Tout est estimé, 185 sur 446 en confiance D ; médiane de 22 MWh par an |
| `open-energy-transition/earthpv` (MIT ; contours d'OpenStreetMap en ODbL), images satellite | 8 emplacements absents d'OpenPVMapper, dont 12 100 m² à Saint-Vulbas ; centrales au sol comprises | Logiciel en version alpha, revoit 19 des 37 centrales placées ; un indice, jamais une preuve |
| OpenStreetMap | 87 objets solaires dans la zone, dont 2 emplacements nouveaux | Saisie bénévole, incomplète |
| Parkings de l'IGN | 50 parkings de plus de 1 500 m², dont 11 de plus de 10 000 m² : futures ombrières possibles | Projets, pas des centrales ; obligation à vérifier au cas par cas |
| Déclarations tertiaires de l'ADEME (OPERAT) | Consommation au m² par activité | Toutes énergies mélangées : contrôle seulement, pas une estimation d'électricité |

Le registre national liste déjà les centrales raccordées de 36 kW et plus. Le manque porte surtout sur leur **position** (66 sur
103). Les détections servent donc à proposer une position, pas à ajouter une centrale sans contrôle.

Décisions : entreprises dès 3 salariés au lot 1, celles sous 10 MWh par an repliées mais comptées ; earthpv au lot 2 pour
proposer des positions ; parkings au lot 4.

### Idées examinées le 25/12/2026

| Idée | Mesuré sur la zone | Décision |
|---|---|---|
| Nommer les sites avec l'IGN et OpenStreetMap | 121 consommateurs sans nom sur 1 349 ont un lieu nommé par l'IGN à moins de 40 m (gymnase, collège, maison de retraite, camping) | Lot 1 : noms **proposés**, Florent confirme. Certains sont faux, comme « Place du Puits » |
| Part des besoins couverte, au même instant | Déjà calculable avec le moteur du lot 1 | Lot 1 : une ligne de plus par voisin, utile pour le convaincre |
| Entrer par le consommateur | 9 sites publics de la zone, déjà tous dans nos données | À décider par Florent, pas dans le lot 1 |
| Production heure par heure, prévue et réalisée | Sans effet sur le recrutement | Écarté |

La base OpenPVMapper est sous licence ODbL et déjà utilisée ici, en version 2027.01. Ses lignes écartées, dont les centrales au sol, ont été vérifiées : 41 dans
l'Ain, 2 dans la zone, de 1 et 4 kWc. Rien à récupérer.

Une veille mensuelle suit les nouvelles versions : `docs/veille-openpvmapper.md`.

## 7 ter. Futures centrales : terrains dégradés et compatibles (lot 4)

Demande de Florent du 25/12/2026. Trois notions différentes, à ne pas confondre dans l'outil :

| Notion | Qui décide | Ce que ça ouvre |
|---|---|---|
| **Document-cadre de l'Ain**, [arrêté du 05/09/2025](https://www.ain.gouv.fr/contenu/telechargement/33610/234765/file/AP_Document-cadre.pdf) | Préfète, sur proposition de la chambre d'agriculture ; suivi par la DDT | Le photovoltaïque au sol en zone naturelle, agricole ou forestière. Hors de ces surfaces, il est interdit (l'agrivoltaïsme a ses propres règles) |
| **Terrains inclus d'office**, article R. 111-58 du code de l'urbanisme : friches industrielles, sites pollués, anciennes carrières, mines et décharges, plans d'eau, etc. | Au porteur de projet de le justifier dans son dossier | La même chose, sans figurer dans la liste des parcelles |
| **Certificat d'éligibilité du terrain** (CETI) | DREAL, à la demande du candidat | La candidature aux appels d'offres de la CRE, avec un avantage pour un terrain dégradé |

Affichés sur la carte dès le lot 1 (section 2 bis), analysés au lot 4. Mesuré sur la zone le 25/12/2026 :

- Document-cadre : **185 parcelles, 69,8 ha, 28 communes**. 182 retrouvées au cadastre, soit 67 sites une fois les voisines
  réunies, dont 25 d'au moins 1 ha.
- Exemple à regarder : **Blyes, 2,8 ha, 40 consommateurs à moins d'1 km pour 9,7 GWh par an.** À l'inverse, le plus grand site
  (Ambérieu, 5,3 ha) n'en a aucun à moins d'1 km.
- [Cartofriches](https://www.data.gouv.fr/datasets/sites-references-dans-cartofriches) (Cerema) : 43 friches, dont 38 sans projet
  connu. Certaines surfaces sont invraisemblables (384 ha pour une décharge) : à contrôler une par une.

L'outil les montre comme des **futures centrales**, jamais mêlées aux centrales existantes : surface, statut du terrain, qui
recruter autour, points à vérifier (raccordement, risques, biodiversité, propriétaire). Il ne dit jamais qu'un terrain est
autorisé : être dans le document-cadre ne préjuge pas de l'autorisation, l'arrêté le dit.

## 8. Approches

| Approche | Pour | Contre |
|---|---|---|
| **Calculer dans la page (retenu)** | Résultat immédiat, marche sur téléphone et pour une centrale ajoutée | Le calcul existe en deux langages : les deux sont comparés par des tests |
| Recalculer sur le Mac à chaque correction | Un seul calcul | Pas de résultat immédiat, Mac obligatoire |
| Tout préparer d'avance | Rien à calculer dans la page | Impossible : trop de combinaisons de voisins |

Le calcul de la page reste au pas de 15 minutes, sur un an. Il réutilise les 16 courbes types et les 13 formes de production
déjà en place. Un test compare la page et Python sur toutes les centrales, à 0,1 % près.

## 9. Ce qui ne change pas

- Sources, prix, notes de confiance A à D, règles de la spec du 23/12/2026.
- Lot 1 validé le 26/12/2026 : l'app d'essai, privée, devient l'app officielle à sa propre adresse (voir `README.md`). L'ancienne a été supprimée le même jour.
- Les 5 centrales retenues et leurs contacts sont gardés, les contacts du producteur repliés en bas de fiche.
- Corrections enregistrées dans la base privée de l'app, jamais dans git.
- Charte Zénith, clair et sombre, pas de pastille à texte. Ordinateur d'abord.

## 10. Hors périmètre

Autres zones, relances et agenda, envoi de messages, lien avec Cockpit, logements.

## 11. Lots

1. **Carte à couches, choisir, voir, recruter, affiner les voisins et les prix, enregistrer, analyser une centrale et la zone avec Claude.**
2. Placer ou ajouter une centrale, photos, production et contrat.
3. Étudier un voisin : sa vraie courbe de charge, sa vraie facture (décision du 26/12/2026, voir 11 bis). Se fait après la 2b.
4. Version téléphone soignée (10 et 20 km faits le 26/12/2026, avec le lot 3a).
5. Futures centrales : terrains du document-cadre, friches, grands parkings.
6. Données réelles des compteurs par Enedis, production et consommation, comme dans Zénith (demande du 26/12/2026, voir 11 ter). Dans un second temps.

Florent valide entre chaque lot. Avant le 26/12/2026, « lot 3 » désignait les 10 et 20 km, et « lot 4 » les futures centrales :
les textes plus anciens gardent ces numéros.

## 11 bis. Étudier un voisin (lot 3, à cadrer)

Décidé par Florent le 26/12/2026 : ce lot vient après la 2b. Rien n'est construit, le contenu ci-dessous est proposé.
Plan et essais : `docs/plans/2026-12-26-lot-3-etudier-un-voisin.md`, à valider. Il propose de retirer les deux derniers points et d'ajouter un business plan simple.

- Importer la courbe de charge d'un voisin, avec son accord écrit. Où la garder reste à décider : jamais dans git.
- Lire sa facture : heures pleines et creuses, acheminement, taxes. Aujourd'hui, l'outil ne compte que la fourniture.
- Ajouter des courbes types par activité, depuis les données publiques d'Enedis.
- Comparer d'autres clés de répartition que le prorata.

## 11 ter. Compteurs Enedis (lot 6, en cours)

Demandé par Florent le 26/12/2026. Fait : dépôt des fichiers du portail SGE, courbe (R63) et contrat (C68), en `.zip`. Reste : l'API.

- L'API de Zénith (Data Connect) ne lit que les compteurs Linky de 36 kVA au plus, dont le titulaire a un espace particulier. Pour une société, l'accord n'est pas vérifié.
- Au-dessus de 36 kVA, donc pour presque toute l'énergie visée ici : contrat SGE Tiers avec Enedis, validé le 22/12/2026. Le portail marche sans autre démarche ; l'API demande une homologation, à demander par Florent. Procédure dans `docs/specs/ENEDIS.md` de Zénith.
- Une page Claude ne peut pas garder le secret d'Enedis : la relève se fait ailleurs (Zénith proposé), la page ne reçoit que le résumé de la courbe, sans numéro de compteur.
- Toujours avec l'accord écrit du titulaire. L'import de fichier du lot 3b reste la base : mêmes données, sans attendre Enedis.

## 12. Choix de Claude, à corriger si besoin

- L'ordre de recrutement et sa règle « celui qui ajoute le plus ».
- Les trois états d'un voisin. Ils servent au calcul, ce n'est pas un suivi commercial.
- L'analyse par Claude avancée du lot 3 au lot 1, après la remarque de Florent du 25/12/2026.
