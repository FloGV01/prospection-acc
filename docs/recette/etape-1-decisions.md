# Étape 1 : décisions prises en route et défauts mineurs

Repris tel quel du journal de travail, 23/12/2026. Chaque ligne : la décision, sa raison, son coût si elle est fausse.

## Décisions

- Ruling: dépôt neuf créé sur la branche etape-1, sans main ; « never on main » ; main pourra être créée à la validation ; coût nul.
- Task 3: Ruling: charge() reçoit les formes en option (défaut : donnees/travail/formes.npz) ; le test du plan ne pouvait pas passer sans données ; coût nul.
- Task 3: Ruling: horodates Enedis en UTC convertis à Paris (vérifié sur le jeu régional) ; sinon pointes décalées d'une heure.
- Task 3: Ruling: test « mois absent » écrit avec les deux demi-heures (la donnée de test initiale n'avait que les heures pleines) ; coût nul.
- Task 4: Ruling: centrale de moins d'un an qui a déjà injecté plus que le modèle : on garde la valeur du registre (mesurée) ; le modèle sous-estimerait ; coût : une année partielle affichée « registre ».
- Task 4: Ruling: puismaxinstallee est la puissance de raccordement, pas la puissance crête ; noté dans le module et le rapport.
- Task 4: Ruling: contrôle réel lancé par appel direct (run.py n'est créé qu'à la tâche 9) ; résultat : 105 centrales, 2 au-dessus de 5 MW, 37 sans nom.
- Task 5: Ruling: champs de panneaux à moins de 60 m réunis en un site ; une centrale est détectée en plusieurs morceaux ; coût : deux voisins fusionnés ne correspondent plus à une centrale.
- Task 5: Ruling: un site vu sur les photos plus d'un an avant la mise en service est écarté ; faux positifs sur les centrales récentes (photos jusqu'en 2024) ; coût : centrale dont la date au registre a été remise à jour, laissée à localiser.
- Task 5: Ruling: nom du registre nettoyé (commune, mots génériques) avant recherche et comparaison ; 24 noms retrouvés au lieu de 16.
- Task 5: Ruling: etablissements() garde tous les effectifs renvoyés ; le seuil de 10 salariés s'applique à l'estimation ; meilleurs noms.
- Task 6: Ruling: adresse introuvable au géocodeur -> rue sans le nom de zone, puis zone ou lieu-dit, puis entreprise du même nom ; précision "zone" signalée « position approximative » ; sans cela 139 GWh sur 310 de l'EPCI étaient perdus, dont 71 GWh sur un seul site ; coût si faux : un consommateur placé à plus de quelques centaines de mètres de sa vraie position (tout le parc industriel est mis au même point), donc un couple centrale/consommateur jugé à tort à moins de 2 km.
- Task 5: Ruling (cache): donnees/brut/toits_01.json remplacé par panneaux_01.json (détections brutes) ; ancien cache mis à la Corbeille.
- Task 7: Ruling: estimer(etabs, couverts, mesures, communes, cfg) renvoie (consommateurs, écartés, erreur) ; il faut les mesures pour les ratios et le plafond ; coût : aucun, run.py n'est pas encore écrit.
- Task 7: Ruling: bâtiments IGN demandés par paquets de 25 adresses, 3 à la fois ; l'IGN refuse (429) une demande par adresse ; coût : aucun sur les résultats.
- Task 5: Ruling: 13 grosses centrales placées par corrections.csv (8 par identifiant OpenStreetMap, 5 confirmées par Florent sur photo le 23/12/2026) ; 57 restent à localiser (54 % en nombre, 14,4 MW sur 76) et on continue quand même ; choix de Florent ; coût si faux : notes D nombreuses en bas de classement.
- Task 9: Ruling: consommateurs de même courbe type regroupés pour le partage ; même résultat au prorata, calcul en quelques secondes ; coût : aucun (recalcul indépendant : écart nul).
- Task 9: Ruling: alerte « position approximative des principaux consommateurs » si plus de la moitié de l'énergie va à des consommateurs placés au centre d'une zone ; la note A de la spec ne parle que de la consommation ; coût si faux : une alerte de trop.
- Task 9: Ruling: la version précédente des sorties est gardée dans donnees/sortie.precedent ; consigne « rien de définitif » ; coût : 5 Mo.
- Task 9: Ruling: les 5 meilleurs consommateurs sont triés par solaire absorbé seul ; le verdict de la spec porte là-dessus ; coût : ordre différent du partage réel.
- Final: Ruling: note plafonnée à C quand plus de la moitié de l'énergie va à des consommateurs placés au centre d'une zone ; leur place décide du résultat ; coût si faux : 10 centrales classées trop bas ; à valider par Florent.
- Final: Ruling: une rue n'est gardée que si un mot distinctif ressemble à celui de l'adresse ; 30 GWh étaient sur une autre rue ; coût : 147 GWh introuvables au lieu de 117 environ.
- Final: Ruling: points laissés de côté par le relecteur (prix, seuils du verdict, tranches, date du 09/04/2023) : Florent les valide à la tâche 10 ; règles juridiques non revérifiées ; plus de 5 MW classées avec alerte, consommateurs partagés entre voisines, surplus et modèle solaire : limites écrites dans le rapport ; coût si faux : classement à refaire, 14 s.
- Task 10: Ruling: 8 centrales placées par leur nom refusées (aucun panneau autour de l'adresse sur la photo IGN 2026 : Verchère, SPI ENERGIES, CNPE parking nord, DIXNEUF 4, LAPEJD 5, Rambaud, GRABIT, MIROCLO) ; le nom mène au siège social ; coût si faux : une centrale bien placée repasse « à localiser ». Test test_position_refusee RED→GREEN, suite 159/159. RD TWENTY-ONE (2) et SPURGIN restent à vérifier.
- Task 10: Ruling: « moyen » ne demande que les MWh ; aucune régularité réelle au-dessous de 0,29, un seuil n'aurait rien trié ; coût : nul. Nombre de « bons » ajouté au CSV.
- Task 10: Ruling: vente actuelle choisie selon la puissance (500 kW) et non selon le contrat ; le contrat est supposé ; coût : prix trop bas pour un petit contrat ancien mieux payé.
- Task 10: Ruling: intérêt du contrat inversé entre S21 (1) et plus de 500 kW (2), choisi par Florent ; aux prix validés les S21 perdent ; coût si faux : des contrats en vente totale en tête de liste. test_contrat RED→GREEN, suite 166/166.

## Défauts mineurs laissés de côté

- un même relevé DPE peut servir à plusieurs entreprises et échappe au plafond communal (1,3 GWh en tout).
- la moitié des estimations n'a pas de total Enedis publié pour les plafonner.
- la météo n'est pas téléchargée automatiquement : installation neuve impossible sans donnees/brut/simulateur.
- certaines erreurs affichent un message Python brut au lieu d'une phrase claire.
- preparer puis exporter sans calculer republie l'ancien calcul sans prévenir.
- centrale de moins d'un an gardée avec la valeur du registre : écrire « année partielle ».
