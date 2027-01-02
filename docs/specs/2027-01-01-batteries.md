# Une batterie commune, payée par un tiers investisseur, 01/01/2027

**État : validé par Florent, 01/01/2027. Codé le 02/01/2027.** Ce qui a été précisé en codant est marqué *(en codant)* : à relire par Florent. **Complété le 02/01/2027**, à sa demande (« ajoute tout ce qu'il manque ») : les sept marchés, les frais de réseau, l'inflation et l'impôt, marqués *(complété)*. Recherche et sources : `docs/recherches/2027-01-01-batteries.md`. Écrans : maquette « Maquette batterie, Prospection ACC » (artefact privé).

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
- Recettes nettes = revenu du marché moins la part de l'agrégateur et les frais de réseau.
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
- **Basse tension** : solaire et batterie réunis s'arrêtent à 250 kW (`seuil_bt_kw`). Une centrale de 250 kW ou moins héberge donc au plus 250 kW moins sa puissance : 120 kW pour 130, rien au-dessus de 150. L'écran donne cette raison, pas « trop petite ». Une centrale de plus de 250 kW est déjà en moyenne tension : pas cette limite *(raccordement)*.
- **Raccordement déjà en place** (Florent, 02/01/2027) : derrière le compteur, pas de raccordement neuf. C'est la batterie qui s'adapte *(derrière le compteur)*.
  - À la centrale : jamais plus que sa puissance, le solaire passe d'abord.
  - Chez un voisin : sa consommation aux heures chargées (95e centile, `pointe`) et la recharge tiennent ensemble dans son raccordement. Ce chiffre n'est pas public : Florent l'écrit sous le curseur du site, ligne `b_<voisin>_bat_ligne`, en kW. C'est un fait sur le site, le même pour toutes les centrales et tous les projets. Vide, rien n'est vérifié et l'écran le dit ; la question est dans « À demander ».
- Groupe de départ : la centrale si elle est possible, et les trois plus grosses batteries de voisins. Les autres s'ajoutent par leur curseur, dans Paramètres.
- Chaque taille se change de 10 en 10, de 100 kW à la limite du site, 1 000 kW au plus. 0 retire l'hôte ; aucun autre ne prend sa place tout seul. Un voisin qui refuse, que Florent retire du calcul, hors du cercle, qui signe ailleurs ou passe sous 100 kW laisse, lui, sa place au suivant dans le groupe de départ *(en codant)*. Au clavier, une flèche passe de 0 à 100 kW et retour. Une taille écrite au-dessus de la limite (consommation corrigée depuis) est ramenée à la dizaine sous la limite, et l'écran le dit. Limite passée sous 100 kW : l'hôte sort, et l'écran le dit.
- Alerte si une centrale et des voisins sont réunis et que tous les sites font moins de 250 kW : la règle de RTE l'exclut.
- Dans un projet à plusieurs producteurs, chaque centrale est un hôte possible, avec son propre contrat.
- Une centrale déjà hôte dans le projet d'une autre reste proposée au départ sur sa propre fiche. Analyse et Paramètres disent qu'une batterie y est déjà prévue, et pour quelle centrale *(en codant)*.

### 3. L'argent
Par an, de l'année 1 à 15, en euros de l'année, hors TVA *(complété, puis raccordement)*. « Hausse » = (1 + inflation)^(année − 2026) :
- revenu brut (k€/MW) = (plancher + (départ − plancher) × (1 − baisse)^(année − 2026)) × hausse. La baisse et le plancher sont en euros de 2026, l'inflation s'ajoute ;
- hôte à prix fixe : 7 k€/MW de moins, × hausse, chez lui seulement, toute l'étude. Le contrat vient de ce que l'app sait déjà du voisin (`f_<voisin>_contrat`) ; indexé ou inconnu : prix du marché ;
- usure : revenu et énergie × (1 − usure × (rang de l'année − 1)) ;
- **place laissée au solaire**, à la centrale seulement : la batterie passe par la ligne du solaire, sans dépasser la puissance déjà payée. Elle perd 7 % de ses recettes si la centrale fait sa taille, 5 % à 1,5 fois, 4 % à 2 fois, 3 % à 5 fois et plus, en ligne droite entre ces points (`partage`). Pas de perte sur une offre garantie : l'agrégateur paie ce qu'il promet *(raccordement)* ;
- **frais de réseau** = (énergie × tarif × usure + puissance souscrite) × hausse. Puissance souscrite : à la centrale seulement, en €/kW de batterie et par an ; un voisin en paie déjà assez pour sa consommation *(raccordement)*. Énergie rendue : 2 h × 1,15 charge par jour × 365, soit 840 MWh par MW et par an ; énergie chargée : 988, à 85 % de rendement. **À la centrale, 60 % de la charge vient du solaire sur place et ne paie rien au réseau (`charge_solaire`) : il reste 395 MWh. Chez un voisin, seulement les pertes : 148**, car la batterie baisse sa consommation quand elle rend. À 14 €/MWh et 7,5 €/kW : 13,0 et 2,1 k€ par MW, avant inflation ;
- recettes nettes d'un hôte = brut × (1 − place laissée au solaire) × (1 − part de l'agrégateur) − frais de réseau, jamais sous zéro, année par année : personne ne fait tourner une batterie à perte ;
- avec une offre garantie, pendant sa durée : recettes nettes = offre − frais de réseau. Ni part d'agrégateur, ni usure, ni inflation ;
- entretien = taux × prix des batteries × (1 + inflation)^(rang − 1). Le raccordement n'en demande pas ;
- **impôt** = taux × bénéfice. Bénéfice = recettes nettes × (1 − part des hôtes) − entretien − achat ÷ 15. Une perte se déduit des années suivantes ;
- investisseur = recettes nettes × (1 − part des hôtes) − entretien − impôt. Année 0 : − achat ;
- **raccordement** = réglage en €/kW × kW du groupe, payé une fois, l'année 0, avec les batteries, et amorti comme elles *(raccordement)*. À 0 en normal et en optimiste : rien de neuf derrière le compteur *(derrière le compteur)* ;
- achat = Σ kWh × prix au kWh, plus le raccordement. Batteries en euros de 2026, gardé tel quel jusqu'à la mise en service : les batteries baissent, mais rien ne le garantit. Monté de 4 % en deux ans, le rendement normal de l'exemple tombe de 0,0 à −0,9 % *(complété)*. Le prix d'un devis s'il est écrit ; sinon le barème, à la taille du groupe entier si l'achat est groupé, à celle de chaque batterie sinon.

Pourquoi l'inflation : les 8 % visés sont un taux en euros courants. Les comparer à des recettes sans inflation noircissait le résultat. Pourquoi l'impôt : le plan complet de la centrale le compte déjà (`app/finance.js`).

Rendu : solde moyen par an (somme des flux ÷ 15), rendement (`Finance.tri`), année de remboursement (celle à partir de laquelle le cumul reste positif jusqu'au bout), part de chaque hôte, avant son impôt. Cette part est une moyenne sur 15 ans : le voisin de 250 kW touche 4 000 € la première année et 1 100 € la dernière, pour 1 800 € en moyenne. Chaque écran le dit *(en codant)*. Trois scénarios : prudent, normal, optimiste.

### 4. Les calculs à l'envers
- **Part maximale pour les hôtes** au rendement visé, par scénario, avec l'offre et le prix d'achat en cours. De 0,5 en 0,5. « Rien » a deux sens : il n'y arrive jamais, ou seulement s'il ne laisse rien. BP dit lequel ; Paramètres, qui montre aussi cette part, ne le dit pas *(en codant)*.
- **Revenu moyen nécessaire**, constant sur 15 ans, pour se rembourser et pour le rendement visé. C'est un revenu brut : avant la part de l'agrégateur, avant celle des hôtes. Une offre déjà écrite n'y compte pas. C'est un prix du marché : un hôte à prix fixe y perd aussi ses 7 k€/MW. Constant en euros courants, comme la courbe du marché à côté. Sur la centrale d'exemple, 187 au lieu de 185 si les deux voisins sont à prix fixe *(en codant)*.
- **Offre à demander** : le plus petit prix garanti, pendant la durée choisie, qui donne le rendement visé si le scénario prudent suit. Part de l'agrégateur déjà déduite, avant celle des hôtes. Elle remplace l'offre déjà écrite. Ce n'est pas une garantie contre tout : le prudent paie encore 56 k€/MW après l'offre, plus l'inflation. À 24, l'investisseur fait 6,0 %, pas 8 *(en codant)*. Elle est comptée sans hausse avec l'inflation, et ce prix couvre les frais de réseau, que l'investisseur paie lui-même : l'écran le dit *(complété)*. Le curseur monte à 500 : pour une offre de deux ans, il en faudrait 664 ; pour un an, rien ne suffit sous 1 000.
- **Prix d'achat maximal**, en €/kWh pour tout le groupe, qui donne le rendement visé en normal : c'est la demande à faire à un vendeur de batteries. Sans offre garantie.
- **Deux bases** : l'offre à demander est calculée en prudent, tout le reste en normal. L'écran le dit à côté de chaque nombre. À 230 €/kWh sans offre, le normal donne 8 % mais le prudent −15,3 % *(en codant)*.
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
| Départ 2026, k€/MW/an | 349 | 349 | 349 | somme des sept marchés, voir plus bas *(complété)* |
| Baisse par an, %, hors inflation | 65 | 29 | 9 | Grande-Bretagne, 2022 à 2023 ; mesuré en France 2025 à 2026, 28 % en euros courants ; analystes cités par Solmeria, 70 à 80 % de moins de 2026 à 2040 *(complété)* |
| Plancher, k€/MW/an, euros de 2026 | 56 | 72 | 95 | calculé, prix 2024 à 2026 |
| Énergie prise au réseau, €/MWh | 27 | 14 | 14 | tarif d'Enedis du 01/08/2026 : 14 en moyenne tension aux heures que la batterie choisit, 27 en basse tension, calculé sur 2026 *(raccordement)* |
| Puissance souscrite, €/kW par an, à la centrale | 15 | 7,5 | 6 | même tarif : toute la puissance, la moitié, la moitié en été aux heures creuses *(raccordement)* |
| Travaux de raccordement, €/kW, une fois | 50 | 0 | 0 | Florent, 02/01/2027 : pas de raccordement neuf. Coffrets et câbles supposés compris dans le prix de la batterie ; étude d'Enedis, 464 à 3 418 €, non comptée. Prudent : ils sont en plus (recherche, partie 10) *(derrière le compteur)* |
| Inflation, % par an | 2 | 2 | 2 | cible de la Banque centrale européenne *(complété)* |
| Impôt, % du bénéfice | 25 | 25 | 25 | Code général des impôts, article 219 *(complété)* |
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

**Les sept marchés de 2026** *(complété)*, en k€ par MW et par an, avant la part de l'agrégateur. Réglage `marches`, listé dans BP :

| Marché | k€/MW | Origine |
|---|---|---|
| Réserve secondaire, puissance (aFRR) | 186 | calculé |
| Réserve secondaire, énergie appelée (aFRR) | 54 | Solmeria |
| Revente jour et nuit, veille (SPOT) | 54 | calculé |
| Réserve primaire (FCR) | 27 | calculé |
| Réserve tertiaire (mFRR) | 15 | calculé |
| Prime de capacité (MECAPA) | 9 | enchère de RTE |
| Revente le jour même (INTRADAY) | 4 | Solmeria |
| **Total** | **349** | |

- Calculé : les quatre marchés optimisés ensemble, à 80 % du meilleur score possible, comme Modo (90 % avant). Détail : recherche, partie 9.
- Les 58 k€ repris à Solmeria ne sont **pas vérifiés** par nous. Sans eux, le rendement normal de l'exemple passe de 0,0 à −1,5 %.

**Une valeur écrite par Florent** remplace les trois scénarios, comme dans le business plan, sauf pour la baisse et le plancher : elle ne change que « Normal ». Sinon les trois scénarios deviendraient identiques. Si « Normal » sort alors de l'intervalle prudent à optimiste, l'écran le dit. Le curseur du plancher descend à 20, pour tester le mauvais cas : environ 24 avant 2021 *(en codant)*.

Prix d'achat : 450 €/kWh jusqu'à 100 kW, 380 à 250 kW, 300 à 1 MW et plus, en ligne droite entre ces points. Si un contrat de voisin est inconnu, le résultat à prix fixe s'écrit dessous, sauf s'il ne change aucun des trois montants : une offre sur toute l'étude *(en codant)*.

## Écrans (`app/batterie-vue.js`)
Depuis le 02/01/2027, ces quatre onglets sont ceux de la fiche d'une batterie, et non plus ceux de la fiche solaire : voir « La partie Batteries à part ».

| Onglet | Blocs |
|---|---|
| Analyse | « Une batterie commune ? » (une phrase, trois scénarios, règle provisoire, tailles, part des hôtes), « Ce qui ferait entrer l'investisseur », « Où la règle le permet » |
| Prospect | « Qui peut rejoindre la batterie commune », « Ce que chaque site consomme 90 % du temps », « À demander » |
| BP | L'investisseur, les hôtes, part maximale, revenu nécessaire, offre et prix d'achat à demander, les sept marchés de 2026 puis les saisons, première année (place laissée au solaire, frais de réseau, raccordement et impôt compris), effet sur la boucle |
| Paramètres | Résultat, partage, batteries, marché, offre d'agrégateur |

- Le haut de l'Analyse d'une centrale (`app/decision.js`) ne change pas : la batterie ne change pas le verdict de la centrale.
- Aucun hôte possible : un seul bloc dans Analyse, « Aucun site assez gros pour une batterie », et rien ailleurs. Seule exception *(en codant)* : Paramètres garde « Revenir aux valeurs de départ » tant qu'une taille ou un réglage est écrit pour cette centrale ou ce projet. Si la centrale est assez grosse mais bloquée par son contrat (69 centrales sur 147) : « Aucun voisin assez gros… », puis la raison. Si un voisin assez gros refuse, est retiré, hors du cercle ou d'accord ailleurs : « Aucun site disponible… », puis la raison *(en codant)*.
- Le résultat de l'investisseur n'est vert qu'à partir du rendement visé. En dessous, un gain reste neutre ; une perte est rouge *(en codant)*.
- Paramètres *(en codant)* : la carte de l'investisseur reste en haut de la zone batterie pendant qu'on règle. « Toutes » n'agit que dans Paramètres : on y voit et on y règle les valeurs communes, résultat compris. Les trois autres onglets gardent les réglages de la centrale ou du projet. « Effacer les choix du projet » se montre pour tout projet qui a ses propres choix.
- Tout graphique passe par `Schemas.mesures`, avec un repère vertical en plus.
- Alerte « Marché instable, règle provisoire », pour tout groupe, centrale seule comprise *(en codant)*. Marché instable : sauf si une offre garantie couvre toute l'étude. Règle provisoire : la réserve par batterie est elle-même un essai (RTE, chap. 4, 4.S.2), si la date des certificats (01/10/2027, dans `config.toml`) tombe avant la fin de l'étude ; l'essai des groupes mixtes, si une centrale et des voisins sont réunis. L'avis entier est dans Analyse ; BP, Prospect et Paramètres n'en gardent que les quatre mots, là où ils montrent un gain.
- Calcul fait seulement pour l'onglet ouvert.
- Rien n'apparaît tant que les données n'ont pas été refaites avec `[batterie]` et ses sept marchés (`Batterie.reglages`) : l'app marche comme avant *(complété)*.
- La maquette fait foi pour l'ordre des blocs et l'allure ; les textes et leurs variantes sont ceux de `tests/test_batterie_vue.py`, plus récents que le plan *(complété)*.

## La partie « Batteries » à part, 02/01/2027
Accord de Florent sur la maquette, 02/01/2027. Raison : la réserve se vend sans boucle, et le bloc batterie allongeait les quatre onglets de la fiche solaire.

**1. L'accueil a un onglet « Batteries »** (`app/batterie-liste.js`), entre Centrales et Appels.
- En tête : combien de sites atteignent le rendement visé, combien finissent au-dessus de zéro, combien n'ont aucune centrale de la zone à côté (l'app ne connaît que la zone ouverte).
- La liste : tous les consommateurs assez gros de la zone et de ses alentours, avec ou sans centrale à côté, chacun avec sa taille et son rendement en normal, compté seul. Filtre : Tous, Près d'une centrale, Sans centrale.
- Dessous, les centrales qui peuvent héberger : une batterie commune peut réunir producteur et consommateurs. Celles qui ne peuvent pas sont comptées, avec la raison.
- « À revoir » *(relecture)* : un site choisi qui ne tient plus (contrat, consommation, raccordement) se décoche ici ; un raccordement écrit qui écarte un site s'efface ici.
- Le classement prend les réglages communs *(relecture)* : un prix obtenu pour tout le groupe ne vaut pas pour un site seul. La barre prend les réglages du groupe.
- Cocher un site l'ajoute au groupe de la zone. Une barre en bas donne la taille du groupe et son rendement, et l'ouvre.

**2. Une batterie a sa propre fiche** (`app/batterie-fiche.js`), avec les mêmes quatre onglets. Deux sortes :

| Batterie | S'ouvre depuis | Portée des lignes `b_` et `h_` |
|---|---|---|
| D'une centrale ou d'un projet | sa fiche solaire, « Ouvrir la batterie » | la centrale ou le projet, comme avant |
| Le groupe de la zone | l'onglet « Batteries » | le code de l'intercommunalité |

- La fiche d'une batterie se pose par-dessus celle de sa centrale, ou par-dessus l'accueil. Retour : là d'où on vient.
- Le groupe de la zone part vide : Florent choisit. Seuls ses sites se montrent dans sa fiche ; une taille à 0 y reste, décocher dans la liste l'enlève.
- Sans centrale, pas d'« Effet sur la boucle », et c'est dit.

**3. La fiche solaire ne garde qu'une carte**, « Et une batterie ? », dans l'Analyse, après le verdict et avant « Mon choix » *(en codant : au bas, elle ne se voyait pas)* : puissance possible, résultat en normal, bouton. Les trois autres onglets n'ont plus rien sur la batterie.

Règles :
- Un site, une batterie : le groupe de la zone et les fiches des centrales se voient l'un l'autre (« déjà prévue »).
- Les corrections de Florent (nom, consommation, activité, vraie courbe, contrat) comptent dans la liste comme dans une fiche : `Affinage.connaitre`.
- Un refus ou un accord pour une boucle solaire n'écarte pas un site de la liste : ce n'est pas la même question.
- Les voisins ajoutés à la main restent dans la batterie de leur centrale.
- Un même site peut être dans deux zones voisines (23 mesurés) : sa batterie se voit dans les deux, une seule est possible.
- Limite connue : un site sans centrale à côté n'a pas de fiche de voisin. Son raccordement s'écrit dans la batterie, mais ni sa consommation ni son contrat.
- Hors de ce lot : les sites de la liste mis en avant sur la carte, plusieurs groupes par zone.

## Enregistrer
- Réglages : lignes `b_<portée>_bat_<réglage>`, comme ceux du business plan, pour une centrale, un projet ou toutes. Un réglage de la centrale ou du projet passe avant celui de toutes.
- Taille par hôte : une ligne `h_<portée>_<hôte>`, en kW, 0 pour le retirer. Hors projet, la portée est la centrale ; dans un projet, le projet. Forme des clés : `FORME`, dans `app/affinage.js`.
- Un projet copie les tailles et les réglages de sa centrale, puis garde les siens. Le supprimer, l'effacer ou le dupliquer les emporte.
- Une offre d'agrégateur reste dans la base de la page, jamais dans git.

## Contrôles
- `tests/test_batterie.py` recalcule en Python : tailles, flux, rendements, simulation d'énergie. Chaque réponse à l'envers est essayée dans ces flux, puis la valeur d'à côté, qui ne doit plus convenir. `tests/test_batterie_vue.py` : textes, états vides, aucun tiret long.
- Cas de référence, 1 000 kW à une centrale de 2 365, 250 et 150 kW chez deux voisins, 10 % aux hôtes : 918 000 €. Investisseur −57 500, 0, +85 700 € par an ; jamais remboursé, 0,0 % et 17,1 %. Hôtes en normal : 7 100, 1 800, 1 100 €. Offre 7 ans pour 8 % : 221, ou 203 en achat groupé. Revenu brut moyen nécessaire : 121 pour se rembourser, 185 pour 8 %. Prix d'achat maximal : 230 €/kWh, contre 328 en moyenne.
- Raccordement, place laissée au solaire, frais de réseau, inflation et impôt à zéro, départ à 283, baisse de 28 et 15 : les anciens chiffres reviennent à l'euro près (−30 800, +4 700, +50 000 € ; 144, 130, 251). Un test le garde.
- Ces chiffres vérifient le calcul, pas les hypothèses du marché.
- Contrôlé le 02/01/2027 par des scripts jetables, sur les vraies données des deux zones : les 147 centrales avec `app/batterie.js`, ancien tableau retrouvé à l'identique, puis refait avec les nouveaux réglages ; un projet à deux producteurs, écran égal à un calcul à part ; les quatre onglets à 1280 et 375 px, clair et sombre ; chaque curseur, le clavier seul et un changement de zone. Chromium, doigt simulé : **aucun vrai téléphone**. La carte et les barèmes de la deuxième zone manquaient, ceux de la première les remplaçaient.

## Mesuré (estimé, chaque centrale seule, nombre de compteurs non compté)
| Groupe | Centrales | Rendement normal, médian | Optimiste, médian |
|---|---|---|---|
| Centrale et voisins | 13 | 2,5 % | 19,0 % |
| Centrale seule | 8 | 0,5 % | 18,8 % |
| Voisins seuls | 36 | 3,3 % | 19,0 % |
| Aucun site | 90 | | |

Refait le 02/01/2027 avec la puissance souscrite et la place laissée au solaire, sans travaux de raccordement en normal. Avant : 3,7, 3,9 et 3,6 % en normal. La centrale perd le plus : elle souscrit de la puissance et laisse passer son solaire. **Le meilleur emplacement est donc chez un voisin.**
- **Limite de 250 kW** : 62 centrales n'ont plus assez de place pour une batterie. Aucun groupe perdu : leur contrat les excluait déjà (56 en obligation d'achat, 6 à demander).
- **Ces groupes ne s'additionnent pas** : 49 centrales se partagent les mêmes 26 sites.
- Contrat : 21 centrales possibles, 106 en obligation d'achat, 20 à demander.
- Solaire partagé : avec les voisins gardés par l'app, aucune batterie ne se paie ainsi. Sur les 5 centrales qui en ont : gain au plus de 4 700 à 8 100 € par an pour 53 200 € de coût sur 3, gain inconnu sur une, faute de puissance crête, tout le solaire déjà partagé sur la dernière.
- Compteurs, déduits de la classe de puissance : sur 57 gros sites des deux zones, 23 ont un seul compteur, 3 en ont plusieurs, 31 restent à vérifier. Ces chiffres baisseront sans doute.

**Aucun groupe n'atteint 8 % en normal.** Le meilleur est à 5,2 %, et 41 groupes sur 57 finissent au-dessus de zéro. Même avec 126 k€ garantis 7 ans et un achat groupé, le meilleur s'arrête à 6,5 %. L'offre à demander : 170 k€ par MW garantis 7 ans au mieux, 186 à 217 en médiane selon le type de groupe. L'outil sert donc d'abord à préparer deux demandes : un prix garanti à un agrégateur, un prix groupé à un vendeur de batteries.

## Choix de Claude, à corriger
1. L'investisseur paie aussi la batterie de la centrale.
2. 10 % des recettes aux hôtes, 8 % de rendement visé.
3. Trois voisins au plus au départ.
4. Un voisin écarté pour son prix du solaire peut héberger.
5. Un scénario prudent en plus des deux de l'app : ici l'investisseur peut tout perdre.
6. Une adresse à plusieurs compteurs : limite divisée par leur nombre.
7. Impôt à 25 %, le taux normal. Le vrai dépend de la société de l'investisseur : 0 dans Paramètres donne le résultat avant impôt. Le calcul suppose qu'elle n'a aucun autre bénéfice : les pertes des dernières années ne lui servent à rien. Sinon le résultat serait un peu meilleur *(complété)*.
8. **Corrigé** *(raccordement)* : le premier calcul prenait 7 €/MWh, le tarif des heures les moins chères de l'année, et oubliait la puissance souscrite à la centrale. C'est elle qui pèse : le rendement normal de l'exemple passe de 2,6 à 0,7 %.
9. L'usure reste à 2,2 points par an. Le modèle public du NREL donne 1,1 à 1,6 : à 1,3, le rendement normal de l'exemple passe de 0,0 à 1,5 % *(complété)*.
10. La batterie ne souscrit que la moitié de sa puissance. Calcul sur les prix de 2026, batterie de 1 MW à une centrale de 2,4 MW : toute la puissance rapporte 260 k€ net, la moitié 261, rien du tout 251. Au plancher : 57, 63 et 62 *(raccordement)*.
11. Aucune augmentation de la puissance de raccordement, ni à la centrale ni chez un voisin : règle de Florent, 02/01/2027 *(derrière le compteur)*.
12. 95e centile pour les heures chargées d'un voisin. Au maximum de l'année, une seule pointe suffirait à l'écarter, alors que la batterie peut attendre l'heure d'après *(derrière le compteur)*.

## Petits défauts connus, 02/01/2027
Relecture indépendante de la partie à part : 4 défauts importants et 5 mineurs, tous corrigés, chacun avec son test ou rejoué dans la vraie app, sauf un : le clavier au retour vers une fiche solaire dont la carte n'a plus de bouton (corrigé, non essayé).

Trouvés par les relectures, laissés en l'état. Aucun ne fausse un montant.
- Marché de départ écrit sous 56, ou offre de 1 à 3 ans : « au moins X k€ par MW » est un peu optimiste (de 7,2 à 7,96 % au lieu de 8 pour une offre courte ; 6,5 % pour un départ à 40).
- Offre écrite plus basse que le marché qui suit : « plus au début, moins à la fin » peut cacher un pic au milieu.
- « Taille estimée. » se répète sous chaque curseur de Paramètres, long avec beaucoup de voisins.
- Centrale disparue qui n'a que des tailles de batterie écrites : aucun avis. Centrale supprimée sur un autre appareil et touchée pendant une saisie : aucun message.
- À 320 px, au clavier en arrière, la date de fin de contrat passe un peu sous la carte du bonus.
- Test de ce que rend `calculer` : pas de cas à deux producteurs ni de vraie courbe. Le cas à deux producteurs a été contrôlé à part, sur de vraies données.
- Une batterie arrêtée, car ses frais dépassent ce qu'elle rapporte, compte zéro sans que l'écran le dise. Cas extrêmes seulement : plancher et frais de réseau à 20, ou offre garantie à 7.

## Ce qui peut fausser un montant, 02/01/2027
- **Plancher et meilleur score** : les 72 viennent d'une revente parfaitement prévue, sans les 80 % appliqués au départ. En face, ce plancher compte zéro pour les réserves et pour le jour même. À 80 %, il serait de 59 au lieu de 72 : les 13 d'écart reviennent à supposer qu'il reste 13 k€ de réserve sur les 290 d'aujourd'hui, moins que ce qu'attendent les analystes en 2040 (20 à 30 %). Gardé. Avec 47, 59 et 78 au lieu de 56, 72 et 95, l'exemple donne jamais remboursé, −3,5 et 16,3 %.
- Hôte à prix fixe : ses 7 k€/MW de retrait contiennent déjà le réseau sur les pertes. Il est donc compté deux fois, pour environ 1 k€/MW.
- Accise sur les pertes chez un voisin : règle non trouvée, non comptée. Au plus 4 à 5 k€/MW par an, au tarif plein de 26 à 31 €/MWh.
- **Travaux de raccordement à 0** : supposé compris dans le prix de la batterie, à vérifier sur le devis. Chaque 50 €/kW enlève environ 1,1 point au rendement normal de l'exemple ; 150, avec un transformateur à changer, 3,1 points *(derrière le compteur)*.
- **Puissance souscrite d'un voisin** : non comptée. Mesuré sur les 57 sites, courbes types, en supposant qu'ils ont souscrit leur pointe de l'année : la moitié de la recharge tient dessous 78 % du temps, la totalité 47 %. Au-delà, chaque kW souscrit en plus coûte environ 15 € par an. Le raccordement, lui, est souvent plus large que la puissance souscrite : à demander *(derrière le compteur)*.
- Le prix des batteries peut déjà contenir une part du raccordement : un vendeur l'inclut, deux autres non. Demander ce que couvre le devis *(raccordement)*.
- Même tarif de réseau pour tous les sites : une centrale en basse tension paie plus que 14 €/MWh, et les 62 centrales de 150 à 250 kW n'hébergent rien. Le scénario prudent porte ce tarif de basse tension *(raccordement)*.
- Place laissée au solaire : calculée avec les prix de 2026 et une courbe solaire de 2025, la plus courante des deux zones, pas celle de chaque centrale. Au plus haut, 10 % au lieu de 7 pour une centrale de la taille de la batterie *(raccordement)*.
- Frais de gestion et de comptage du réseau : non comptés, quelques centaines d'euros par site *(raccordement)*.

## Hors de ce lot
- Excel, PDF du producteur, carte de France, tri de l'accueil par batterie, analyse et questions à Claude.
- ~~Liste des sites assez gros~~ : faite, voir « La partie Batteries à part ». Mesuré avant : 57 sites, avec ou sans centrale (environ 15 MW sur les deux zones, 23 sites communs aux deux, 31 ne sont voisins d'aucune centrale). Seuls, en normal : de −3,4 % par an pour 100 kW à 5,2 % pour 1 000 ; 28 finissent au-dessus de zéro, dont les 9 de 500 kW et plus.
- **Emprunt.** Il n'améliore le résultat que si la batterie rapporte plus qu'il ne coûte. En normal, l'exemple rend 0 % par an : tout intérêt serait une perte. À revoir avec une offre garantie.
- Puissance souscrite évitée chez un voisin, impôts locaux, ligne neuve ou transformateur neuf, batterie branchée avant l'onduleur (couplage continu) : sa puissance ne s'ajoute pas à celle du solaire, piste pour les centrales de 150 à 250 kW.
- Tarif de réseau « injection-soutirage » : réservé au stockage seul, pas aux batteries d'une boucle.
- Contrats entre investisseur et hôtes, pilotage, suivi des recettes : hors du périmètre de l'outil.
