# Une batterie commune, payée par un tiers investisseur, 01/01/2027

**État : validé par Florent, 01/01/2027. Codé le 02/01/2027.** Ce qui a été précisé en codant est marqué *(en codant)* : à relire par Florent. Recherche et sources : `docs/recherches/2027-01-01-batteries.md`. Écrans : maquette « Maquette batterie, Prospection ACC » (artefact privé).

## Pourquoi
Florent, 01/01/2027 : montrer ce que changent des batteries posées à la centrale et chez les voisins, en analyse et en argent. Elles servent la boucle et surtout les marchés de flexibilité.
Mesuré sur la centrale d'exemple, avec les 5 voisins que l'app garde : une batterie de 1 000 kW partage 541 MWh de plus par an (792 aujourd'hui), mais cela rapporte au plus 8 100 € par an pour 53 200 € de coût. Le revenu vient de la réserve de RTE et de la revente jour et nuit.

## But
Pour une centrale et ses voisins, répondre à quatre questions :
1. Où peut-on poser une batterie, et de quelle taille ?
2. Combien gagne l'investisseur, et qu'est-ce qui le ferait entrer ?
3. Combien touche chaque hôte, sans rien payer ?
4. Quel prix garanti demander à un agrégateur ?

À ne jamais faire : montrer un gain sans dire qu'il dépend d'un marché instable et d'une règle provisoire ; cacher un investisseur qui perd ; additionner réserve et solaire partagé.

## Décidé par Florent
- Batteries de 100 kW à 1 MW, chez des entreprises. Étude sur 15 ans.
- Batterie de la centrale et batteries des voisins pilotées comme une seule. Valeur partagée selon la capacité installée chez chacun.
- **Un tiers investisseur paie.**
- Revenu du marché réglable, énergie simulée au quart d'heure.

## Approches
| | Ce que c'est | Pour | Contre |
|---|---|---|---|
| **A, retenue par Florent** | L'énergie est simulée au quart d'heure, le marché est un revenu réglable par an, calculé hors de l'app | Rapide, chaque hypothèse visible et modifiable | Le revenu du marché reste une hypothèse |
| B | Simuler aussi la réserve et les prix dans la page | Plus fin en apparence | Fausse précision : personne ne connaît les prix de 2030. Données lourdes |
| C | Un forfait par kW, sans simulation | Très court à faire | Ne dit rien de la boucle ni de la place |

## Le montage
- L'investisseur paie **toutes** les batteries, celle de la centrale comprise, puis l'entretien et l'assurance. *Interprétation de Claude : Florent a répondu « c'est le tiers investisseur » à une question sur les voisins.*
- La centrale et les voisins sont des **hôtes** : ils ne paient rien.
- Recettes nettes = revenu du marché moins la part de l'agrégateur.
- Part commune = recettes nettes × « part laissée aux hôtes ». Chaque hôte en reçoit sa part de kWh installés. Sur un même groupe, toutes les batteries durent 2 h : kW et kWh donnent le même partage.

## Comment (`app/batterie.js`, aucun écran)

### 1. Qui peut héberger
**Un voisin** peut héberger s'il consomme au moins 100 kW pendant 90 % de l'année : 10e centile de sa courbe, × 4, ÷ nombre de compteurs, arrondi au kW en dessous.
- **Nombre de compteurs** : une adresse mesurée par Enedis peut en réunir plusieurs, et la batterie se pose derrière un seul. `nombre_de_sites` est déjà lu par `src/prospection/consommateurs.py` : l'exporter (`compteurs`) et reconstruire les données. Plusieurs compteurs : limite divisée par leur nombre, et l'écran donne ce nombre *(en codant)*. Inconnu : 1, et « à vérifier ». Sa vraie courbe est connue : elle vient d'un seul compteur, donc pas de division.
- Étudiés : tous les voisins de la centrale, même écartés pour leur prix du solaire. Exclus : refus, retirés par Florent, trop loin, d'accord avec une autre centrale.
- **Un site, une batterie** : 26 gros sites seulement sont voisins de centrales, certains de 16 à la fois. L'écran dit « aussi voisin de N autres centrales ». Si une taille est déjà écrite pour lui ailleurs, il le dit et ne le prend pas au départ. Ne comptent pas : une taille à 0, un projet archivé ou abandonné, les autres producteurs de la même boucle, et un hôte parti *(en codant)*. Parti : pour cette centrale ou ce projet, il refuse, il est retiré du calcul, il a signé ailleurs, ou il n'est plus dans la boucle, voisin ou producteur. Sa taille reste écrite : s'il revient, elle réserve à nouveau. Un voisin écarté pour son prix du solaire n'est pas parti, il peut héberger. D'une centrale d'une autre zone, l'app ne lit que les réponses de Florent ; une centrale disparue des données ne réserve rien.

**Une centrale** selon son contrat, tel que l'app le connaît ou que Florent l'a corrigé :

| Contrat dans l'app, dans cet ordre | Batterie de la centrale |
|---|---|
| Complément de rémunération (`plancher.complement`), vente libre, ancien contrat arrêté avant la mise en service | Possible. Dire : comptage séparé, et l'énergie rendue ne compte plus dans la boucle |
| « Obligation d'achat » écrit par Florent, ancien contrat pas encore arrêté | Exclue : charge au solaire seulement |
| Appel d'offres sans complément connu, même lauréat, même simplifié : d'après `plancher.origine` et `plancher.source`, pas d'après le nom du contrat | Exclue pour l'instant : « contrat à demander » |
| Tous les S21, S21 ou S17 | Exclue : charge au solaire seulement |
| Contrat antérieur au S21, mise en service inconnue, tout le reste | Exclue pour l'instant : « contrat à demander » |

Une centrale de plus de 500 kW **dont le contrat est inconnu** compte donc comme possible : au-dessus de ce seuil, l'app suppose un complément. « Obligation d'achat » écrit par Florent, ou un ancien contrat pas encore arrêté, l'excluent quand même *(en codant)*.

Tant que Florent n'a pas écrit le contrat, ni dit que l'ancien s'arrête, Analyse ajoute « d'après un contrat supposé, à confirmer » *(en codant)*.

Être lauréat ne suffit pas : les appels d'offres de la CRE de 2016 à 2021 donnaient un contrat d'achat sous 500 kWc et un complément au-dessus. [Cahier des charges CRE4 bâtiment](https://www.nouvelle-aquitaine.developpement-durable.gouv.fr/IMG/pdf/cdc_modificatif_ao_cre4-bat_-_periode_13-4.pdf). Depuis l'appel d'offres simplifié de 2025, les 100 à 500 kWc ont un complément, mais l'app ne fait que supposer cet appel d'offres : elle demande. [CRE, 2025-206](https://www.cre.fr/fileadmin/Documents/Deliberations/2025/250729_2025-206_Avis_CDC_AOS.pdf).

Une consommation estimée (confiance B, C ou D) ou une courbe type se dit toujours à côté de la taille : « taille estimée », dans Analyse, BP et Paramètres *(en codant)*. Une consommation confirmée par Florent à une adresse de plusieurs compteurs reste divisée, et l'écran dit que la taille est calculée « pour un compteur sur 3 » *(en codant)*.

### 2. Quelle taille
- Tailles proposées : 100, 150, 250, 500, 750, 1 000 kW. La plus grande qui ne dépasse pas la limite du site : 10e centile pour un voisin, puissance de la centrale pour la centrale.
- Groupe de départ : la centrale si elle est possible, et les trois plus grosses batteries de voisins. Les autres s'ajoutent par leur curseur, dans Paramètres.
- Chaque taille se change de 10 en 10, de 100 kW à la limite du site, 1 000 kW au plus. 0 retire l'hôte ; aucun autre ne prend sa place tout seul. Un voisin qui refuse, que Florent retire du calcul, hors du cercle, qui signe ailleurs ou passe sous 100 kW laisse, lui, sa place au suivant dans le groupe de départ *(en codant)*. Au clavier, une flèche passe de 0 à 100 kW et retour. Une taille écrite au-dessus de la limite (consommation corrigée depuis) est ramenée à la dizaine sous la limite, et l'écran le dit. Limite passée sous 100 kW : l'hôte sort, et l'écran le dit.
- Alerte si une centrale et des voisins sont réunis et que tous les sites font moins de 250 kW : la règle de RTE l'exclut.
- Dans un projet à plusieurs producteurs, chaque centrale est un hôte possible, avec son propre contrat.
- Une centrale déjà hôte dans le projet d'une autre reste proposée au départ sur sa propre fiche. Analyse et Paramètres disent qu'une batterie y est déjà prévue, et pour quelle centrale *(en codant)*.

### 3. L'argent
Par an, de l'année 1 à 15, avant impôt, hors TVA, hors raccordement et hors frais de réseau (voir « Hors de ce lot ») :
- revenu brut (k€/MW) = plancher + (départ − plancher) × (1 − baisse)^(année − 2026) ;
- hôte à prix fixe : départ et plancher moins 7 k€/MW, chez lui seulement, toute l'étude. Son revenu brut ne descend jamais sous zéro, année par année *(en codant)*. Le contrat vient de ce que l'app sait déjà du voisin (`f_<voisin>_contrat`) ; indexé ou inconnu : prix du marché ;
- recettes nettes = brut × MW × (1 − part de l'agrégateur) × (1 − usure × (rang de l'année − 1)) ;
- avec une offre garantie, pendant sa durée : recettes nettes = offre × MW, sans part d'agrégateur ni usure ;
- investisseur = recettes nettes × (1 − part des hôtes) − entretien × achat. Année 0 : − achat ;
- achat = Σ kWh × prix au kWh. Le prix d'un devis s'il est écrit ; sinon le barème, à la taille du groupe entier si l'achat est groupé, à celle de chaque batterie sinon.

Rendu : solde moyen par an (somme des flux ÷ 15), rendement (`Finance.tri`), année de remboursement (celle à partir de laquelle le cumul reste positif jusqu'au bout), part de chaque hôte. Cette part est une moyenne sur 15 ans : le voisin de 250 kW touche 3 600 € la première année et 1 000 € la dernière, pour 1 700 € en moyenne. Chaque écran le dit *(en codant)*. Trois scénarios : prudent, normal, optimiste.

### 4. Les calculs à l'envers
- **Part maximale pour les hôtes** au rendement visé, par scénario, avec l'offre et le prix d'achat en cours. De 0,5 en 0,5. « Rien » a deux sens : il n'y arrive jamais, ou seulement s'il ne laisse rien. BP dit lequel ; Paramètres, qui montre aussi cette part, ne le dit pas *(en codant)*.
- **Revenu moyen nécessaire**, constant sur 15 ans, pour se rembourser et pour le rendement visé. C'est un revenu brut : avant la part de l'agrégateur, avant celle des hôtes. Une offre déjà écrite n'y compte pas. C'est un prix du marché : un hôte à prix fixe y perd aussi ses 7 k€/MW. Sur la centrale d'exemple, 146 au lieu de 144 si les deux voisins sont à prix fixe *(en codant)*.
- **Offre à demander** : le plus petit prix garanti, pendant la durée choisie, qui donne le rendement visé si le scénario prudent suit. Part de l'agrégateur déjà déduite, avant celle des hôtes. Elle remplace l'offre déjà écrite. Ce n'est pas une garantie contre tout : le prudent paie encore 56 k€/MW après l'offre. À 24, l'investisseur fait 5,3 %, pas 8 *(en codant)*.
- **Prix d'achat maximal**, en €/kWh pour tout le groupe, qui donne le rendement visé en normal : c'est la demande à faire à un vendeur de batteries. Sans offre garantie.
- **Deux bases** : l'offre à demander est calculée en prudent, tout le reste en normal. L'écran le dit à côté de chaque nombre. C'est pourquoi 126 et un achat groupé suffisent dans Analyse (8,8 %, en normal) alors que BP en demande 130 (en prudent). À 251 €/kWh sans offre, le prudent donne −3,9 % *(en codant)*.
- Un prix qui « donne le rendement visé » laisse aussi le total des 15 ans à zéro ou plus : une offre courte et haute, suivie de pertes, ne compte pas *(en codant)*.

### 5. L'énergie
Comparaison seulement, jamais ajoutée au revenu du marché. Sur les 35 040 quarts d'heure, deux fois :
- **avec les voisins gardés** du calcul affiché (`e.gardes`, le cas le plus prudent) et les seules batteries posées chez eux et à la centrale ;
- **si tous les voisins du cercle entraient**, même ceux que le prix écarte : en énergie seulement. C'est le cas le plus fréquent à l'écran : sur 57 groupes, 52 n'ont aucun voisin gardé.

Règles :
- surplus : chaque batterie charge au prorata de sa puissance ;
- manque : elles rendent, dans la limite de la puissance, de la réserve et, chez un voisin, de sa propre consommation ;
- rendement aller et retour 85 %, choix de Claude, moitié à la charge, moitié à la décharge. L'ADEME mesure 75 % auxiliaires compris ;
- énergie partagée en plus : ce qui est **chargé** chez un voisin, ce qui est **rendu** à la centrale ;
- argent : seulement un plafond, avec les voisins gardés. Énergie rendue × prix complet que paient les voisins, moins énergie chargée × prix de vente actuel du producteur (celui du calcul affiché, `e.plancher`) : ce solaire se vendait déjà. Ce prix ou la puissance crête manque, ou les voisins ne reçoivent aucun solaire : gain inconnu, et l'écran dit pourquoi. Réseau et pertes de contrat non déduits. Face au coût par an de ces batteries (achat ÷ 15, plus l'entretien). S'il est en dessous, l'écran dit que le solaire partagé ne paie pas la batterie ;
- l'écran compare aussi aux voisins : sur la centrale d'exemple, les 17 voisins partagent 2 608 MWh sans batterie, contre 1 333 pour 5 voisins et une batterie.

## Réglages (`[batterie]` de `config.toml`, avec source et date)
| Réglage | Prudent | Normal | Optimiste | Preuve |
|---|---|---|---|---|
| Départ 2026, k€/MW/an | 283 | 283 | 283 | calculé sur RTE et prix de gros, à 90 % du meilleur score, notre choix |
| Baisse par an, % | 65 | 28 | 15 | Grande-Bretagne, 2022 à 2023 ; mesuré en France 2025 à 2026 ; supposé |
| Plancher, k€/MW/an | 56 | 72 | 95 | calculé, prix 2024 à 2026 |
| Part de l'agrégateur, % | 20 | 20 | 20 | vendeurs, 15 à 35 |
| Part laissée aux hôtes, % | 10 | 10 | 10 | supposé, aucun chiffre publié trouvé |
| Rendement visé, % | 8 | 8 | 8 | Capstone, lu en extrait ; à remplacer par celui de l'investisseur |
| Entretien et assurance, % de l'achat | 2,2 | 2,2 | 2,2 | supposé, aucune source publiée |
| Usure, points par an | 2,2 | 2,2 | 2,2 | Nature Energy, 2024, sur des batteries de maison |
| Retrait à prix fixe, k€/MW/an | 7 | 7 | 7 | calculé |
| Première année | 2028 | 2028 | 2028 | supposé |
| Offre garantie, k€/MW/an et durée | 0, 7 ans | 0, 7 ans | 0, 7 ans | à saisir |
| Achat groupé | non | non | non | à saisir |
| Prix d'achat, €/kWh | vide : barème | vide | vide | à saisir, d'après un devis |

**Une valeur écrite par Florent** remplace les trois scénarios, comme dans le business plan, sauf pour la baisse et le plancher : elle ne change que « Normal ». Sinon les trois scénarios deviendraient identiques. Si « Normal » sort alors de l'intervalle prudent à optimiste, l'écran le dit. Le curseur du plancher descend à 20, pour tester le mauvais cas : environ 24 avant 2021 *(en codant)*.

Prix d'achat : 450 €/kWh jusqu'à 100 kW, 380 à 250 kW, 300 à 1 MW et plus, en ligne droite entre ces points. Si un contrat de voisin est inconnu, le résultat à prix fixe s'écrit dessous, sauf s'il ne change aucun des trois montants : une offre sur toute l'étude *(en codant)*.

## Écrans (`app/batterie-vue.js`)
| Onglet | Blocs |
|---|---|
| Analyse | « Une batterie commune ? » (une phrase, trois scénarios, règle provisoire, tailles, part des hôtes), « Ce qui ferait entrer l'investisseur », « Où la règle le permet » |
| Prospect | « Qui peut rejoindre la batterie commune », « Ce que chaque site consomme 90 % du temps », « À demander » |
| BP | L'investisseur, les hôtes, part maximale, revenu nécessaire, offre et prix d'achat à demander, marché 2026, première année, effet sur la boucle |
| Paramètres | Résultat, partage, batteries, marché, offre d'agrégateur |

- Les blocs viennent après ceux qui existent. Le haut de l'Analyse (`app/decision.js`) ne change pas : la batterie ne change pas le verdict de la centrale.
- Aucun hôte possible : un seul bloc dans Analyse, « Aucun site assez gros pour une batterie », et rien ailleurs. Seule exception *(en codant)* : Paramètres garde « Revenir aux valeurs de départ » tant qu'une taille ou un réglage est écrit pour cette centrale ou ce projet. Si la centrale est assez grosse mais bloquée par son contrat (69 centrales sur 147) : « Aucun voisin assez gros… », puis la raison. Si un voisin assez gros refuse, est retiré, hors du cercle ou d'accord ailleurs : « Aucun site disponible… », puis la raison *(en codant)*.
- Le résultat de l'investisseur n'est vert qu'à partir du rendement visé. En dessous, un gain reste neutre ; une perte est rouge *(en codant)*.
- Paramètres *(en codant)* : la carte de l'investisseur reste en haut de la zone batterie pendant qu'on règle. « Toutes » n'agit que dans Paramètres : on y voit et on y règle les valeurs communes, résultat compris. Les trois autres onglets gardent les réglages de la centrale ou du projet. « Effacer les choix du projet » se montre pour tout projet qui a ses propres choix.
- Tout graphique passe par `Schemas.mesures`, avec un repère vertical en plus.
- Alerte « Marché instable, règle provisoire », pour tout groupe, centrale seule comprise *(en codant)*. Marché instable : sauf si une offre garantie couvre toute l'étude. Règle provisoire : la réserve par batterie est elle-même un essai (RTE, chap. 4, 4.S.2), si la date des certificats (01/10/2027, dans `config.toml`) tombe avant la fin de l'étude ; l'essai des groupes mixtes, si une centrale et des voisins sont réunis. L'avis entier est dans Analyse ; BP, Prospect et Paramètres n'en gardent que les quatre mots, là où ils montrent un gain.
- Calcul fait seulement pour l'onglet ouvert.
- Rien n'apparaît tant que les données n'ont pas été refaites avec `[batterie]` : l'app marche comme avant.
- La maquette fait foi pour l'ordre des blocs et l'allure ; le plan, pour les textes et leurs variantes.

## Enregistrer
- Réglages : lignes `b_<portée>_bat_<réglage>`, comme ceux du business plan, pour une centrale, un projet ou toutes. Un réglage de la centrale ou du projet passe avant celui de toutes.
- Taille par hôte : une ligne `h_<portée>_<hôte>`, en kW, 0 pour le retirer. Hors projet, la portée est la centrale ; dans un projet, le projet. Forme des clés : `FORME`, dans `app/affinage.js`.
- Un projet copie les tailles et les réglages de sa centrale, puis garde les siens. Le supprimer, l'effacer ou le dupliquer les emporte.
- Une offre d'agrégateur reste dans la base de la page, jamais dans git.

## Contrôles
- `tests/test_batterie.py` recalcule en Python : tailles, flux, rendements, calculs à l'envers, simulation d'énergie. `tests/test_batterie_vue.py` : textes, états vides, aucun tiret long.
- Cas de référence, 1 000 + 250 + 150 kW, 10 % aux hôtes : achat 918 000 €. Investisseur −30 800, +4 700, +50 000 € par an ; 1,3 et 11,8 %. Hôtes en normal : 6 800, 1 700, 1 000 €. Offre 7 ans pour 8 % : 144, ou 130 en achat groupé. Revenu brut moyen nécessaire : 95 pour se rembourser, 144 pour 8 %. Prix d'achat maximal : 251 €/kWh, contre 328 en moyenne.
- Ces chiffres viennent de scripts jetables, puis ont été refaits par un relecteur à partir des seules formules ci-dessus : identiques. Cela vérifie le calcul, pas les hypothèses du marché.
- Contrôlé le 02/01/2027 par des scripts jetables, sur les vraies données des deux zones : les 147 centrales avec `app/batterie.js`, tableau ci-dessous retrouvé à l'identique ; un projet à deux producteurs, écran égal à un calcul à part ; les quatre onglets à 1280 et 375 px, clair et sombre ; chaque curseur, le clavier seul et un changement de zone. Chromium, doigt simulé : **aucun vrai téléphone**. La carte et les barèmes de la deuxième zone manquaient, ceux de la première les remplaçaient.

## Mesuré (estimé, chaque centrale seule, nombre de compteurs non compté)
| Groupe | Centrales | Rendement normal, médian | Optimiste, médian |
|---|---|---|---|
| Centrale et voisins | 13 | 2,3 % | 13,0 % |
| Centrale seule | 8 | 3,4 % | 14,4 % |
| Voisins seuls | 36 | 1,4 % | 11,9 % |
| Aucun site | 90 | | |

- **Ces groupes ne s'additionnent pas** : 49 centrales se partagent les mêmes 26 sites.
- Contrat : 21 centrales possibles, 106 en obligation d'achat, 20 à demander.
- Solaire partagé : avec les voisins gardés par l'app, aucune batterie ne se paie ainsi. Sur les 5 centrales qui en ont : gain au plus de 4 700 à 8 100 € par an pour 53 200 € de coût sur 3, gain inconnu sur une, faute de puissance crête, tout le solaire déjà partagé sur la dernière.
- Compteurs, déduits de la classe de puissance : sur 57 gros sites des deux zones, 23 ont un seul compteur, 3 en ont plusieurs, 31 restent à vérifier. Ces chiffres baisseront sans doute.

**Aucune centrale n'atteint 8 % en normal.** Le meilleur est à 3,4 %. L'outil sert donc d'abord à préparer deux demandes : un prix garanti à un agrégateur, un prix groupé à un vendeur de batteries.

## Choix de Claude, à corriger
1. L'investisseur paie aussi la batterie de la centrale.
2. 10 % des recettes aux hôtes, 8 % de rendement visé.
3. Trois voisins au plus au départ.
4. Un voisin écarté pour son prix du solaire peut héberger.
5. Un scénario prudent en plus des deux de l'app : ici l'investisseur peut tout perdre.
6. Une adresse à plusieurs compteurs : limite divisée par leur nombre.
7. L'impôt n'est pas compté : il dépend de la société de l'investisseur.

## Petits défauts connus, 02/01/2027
Trouvés par les relectures, laissés en l'état. Aucun ne fausse un montant.
- Marché de départ écrit sous 56, ou offre de 1 à 3 ans : « au moins X k€ par MW » est un peu optimiste (de 7,4 à 7,96 % au lieu de 8 pour une offre courte ; 6,8 % pour un départ à 40).
- Offre écrite plus basse que le marché qui suit : « plus au début, moins à la fin » peut cacher un pic au milieu.
- « Taille estimée. » se répète sous chaque curseur de Paramètres, long avec beaucoup de voisins.
- Centrale disparue qui n'a que des tailles de batterie écrites : aucun avis. Centrale supprimée sur un autre appareil et touchée pendant une saisie : aucun message.
- À 320 px, au clavier en arrière, la date de fin de contrat passe un peu sous la carte du bonus.
- Test de ce que rend `calculer` : pas de cas à deux producteurs ni de vraie courbe. Le cas à deux producteurs a été contrôlé à part, sur de vraies données.

## Hors de ce lot
- **Les frais de réseau ne sont pas comptés.** Le revenu du marché est « hors frais de réseau » : se charger sur le réseau coûte 7 à 20 €/MWh en HTA, 15 à 43 en basse tension au-dessus de 36 kVA ([note CRE, 05/03/2026](https://www.cre.fr/fileadmin/Documents/Rapports_et_etudes/2026/260305_Note_PV_Stockage.pdf), p. 15). L'écran le dit. **Florent choisira** s'il faut les retirer du revenu, et avec quelle valeur *(en codant)*.
- Excel, PDF du producteur, carte de France, tri de l'accueil par batterie, analyse et questions à Claude.
- Liste des 57 sites assez gros pour une batterie, avec ou sans centrale (environ 15 MW sur les deux zones, 31 ne sont voisins d'aucune centrale). **Sans doute le meilleur lot suivant** : la réserve ne dépend pas de la boucle.
- Puissance souscrite évitée, raccordement, emprunt, impôt.
- Contrats entre investisseur et hôtes, pilotage, suivi des recettes : hors du périmètre de l'outil.
