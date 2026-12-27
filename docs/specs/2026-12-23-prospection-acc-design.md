# Prospection ACC : spec

Date : 23/12/2026. Statut : à valider par Florent.

## 1. Intention

Trouver, dans la Plaine de l'Ain, les centrales solaires autour desquelles une opération d'autoconsommation collective
(ACC) a du sens, et savoir qui appeler. L'outil sert à Green01 (Florent et son associé) pour vendre une étude
d'opportunité, puis le montage et la gestion.

**Réussite du pilote :** 20 prospects classés crédibles, dont 5 vraiment contactés.

**Échec même si l'outil marche :** un classement que Florent ne croit pas, ou un chiffre estimé présenté comme mesuré.

## 2. Périmètre

| Dans le pilote | Hors du pilote |
|---|---|
| Plaine de l'Ain (EPCI 240100883, 53 communes), puis l'Ain | Autres départements |
| Toutes les centrales individuelles de 36 kW et plus, grosses comprises (105 au registre) | Centrales sous 36 kW |
| Tous les producteurs, publics et privés | Projets de nouvelles centrales |
| Consommateurs professionnels mesurés, et estimés si la mesure manque | Logements |
| Fiche prospect, courbes, euros, contacts des retenus | Suivi commercial et lien avec Cockpit (plus tard) |

## 3. Décisions de Florent

1. Base : `gabrielkasmi/acc-simulator` (licence MIT), améliorée.
2. **Tout au pas de 15 minutes.**
3. Le Mac prépare les données et fait les calculs. Une app Claude en artefact privé les affiche.
4. Claude explique, compare et rédige. **Il ne calcule jamais un chiffre.**
5. Tri : énergie partageable, puis intérêt du contrat, puis confiance.
6. Règle de base : 2 km entre participants. Le gain à 10 ou 20 km s'affiche à côté.
7. Verdict bon, moyen ou faible par consommateur, en croisant les courbes sur un an. Seuils fixés sur les vrais résultats.
8. Centrales mal localisées : gardées dans le classement, marquées « à localiser ».
9. Euros en fourchette, avec des prix modifiables et la mention « ordre de grandeur, à confirmer par l'étude ».
10. Contacts seulement pour les 20 retenus : SIRENE, OpenStreetMap, annuaire du service public, Overture Maps
    (DuckDB accepté), site de l'entreprise. Un bouton ouvre Google Maps ; rien n'en est copié.
11. Trois étapes, avec validation entre chaque.

## 4. Approches envisagées

| Approche | Pour | Contre |
|---|---|---|
| Modifier le simulateur entier | Carte et écrans déjà faits | Conçu pour la France, fond de carte bloqué en artefact, code au pas de 30 min des deux côtés |
| **Reprendre ses modules de calcul dans un projet neuf (retenu)** | Calculs éprouvés, projet petit, un seul endroit qui calcule | Écran à refaire |
| Tout écrire | Liberté totale | Refaire un modèle solaire qui existe |

## 5. Le pas de 15 minutes

Le partage ACC d'Enedis se fait au quart d'heure ([photovoltaique.info](https://www.photovoltaique.info/fr/tarifs-dachat-et-autoconsommation/autoconsommation/autoconsommation-collective/regles-et-cles-de-repartition-de-la-production/)).
Tous les calculs et toutes les courbes ont donc **35 040 pas pour 2025**. Mais les sources publiques n'ont pas toutes ce pas :

| Donnée | Pas publié | Passage à 15 min |
|---|---|---|
| Courbes par secteur et puissance, Auvergne-Rhône-Alpes (Enedis) | 30 min | Interpolation qui conserve l'énergie de chaque demi-heure |
| Courbes fictives par activité : NAF 10, 36.00, 47.11, 55, 70.10, 84.11 (Enedis) | 30 min | Idem |
| Météo ERA5 2025, livrée avec le simulateur | 1 h | Répartition selon la hauteur du soleil, énergie de l'heure conservée |

L'app l'écrit : « calcul au pas de 15 min, à partir de courbes types publiées à 30 min ». Une vraie courbe de charge à
15 min, fournie avec l'accord du client, remplacera l'estimation pendant l'étude.

Une météo native à 15 min existe chez Open-Meteo, mais son accès gratuit est [réservé au non commercial](https://open-meteo.com/en/terms).
Elle n'est pas utilisée. C'est une option payante, à décider plus tard.

## 6. Données

| Besoin | Source | Limite connue |
|---|---|---|
| Centrales, énergie injectée | Registre national (ODRÉ) | Commune seulement, pas d'adresse ; nom absent pour 37 sur 105 |
| Position des toits | OpenPVMapper 2027.01 | Pas de centrales au sol ; plus de la moitié des centrales datent de 2025 ou 2026 et peuvent manquer sur les photos |
| Consommation mesurée | Enedis, entreprises par adresse, 2025 | 709 adresses, 506 sans numéro de rue, activité en 2 chiffres |
| Entreprises, effectif | API Recherche d'entreprises (SIRENE) | Effectif en tranches |
| Surface, relevé d'énergie | DPE tertiaire ADEME | 2 281 relevés électriques dans l'Ain |
| Surface de bâtiment | IGN BD TOPO | Emprise et étages, pas l'usage exact |
| Plafond de contrôle | Enedis, consommation par commune et secteur | Certaines mailles secrètes |

## 7. Règles de calcul

**Production.** Forme : modèle solaire du simulateur (orientation détectée, sinon 30° plein sud). Volume : énergie injectée
du registre si la centrale a plus d'un an à la date du registre, sinon puissance × modèle, marqué « estimé ».

**Localisation**, dans cet ordre : correction à la main, nom retrouvé dans SIRENE sur la commune, toit détecté compatible,
sinon centre de la commune et « à localiser ».

**Contrat probable**, d'après la date et la puissance, toujours marqué « probable » :

| Cas | Libellé | ACC | Intérêt |
|---|---|---|---|
| Mise en service dès le 05/06/2026, 100 kW ou moins | S21 au tarif de juin 2026 possible | oui | 3 |
| Mise en service dès le 09/04/2023, 500 kW ou moins | S21 probable | oui | 1 |
| Du 09/10/2021 au 08/04/2023, 500 kW ou moins | S21 ou S17 | à vérifier | 1 |
| Avant le 09/10/2021, 500 kW ou moins | Contrat antérieur au S21 | à vérifier | 1 |
| Plus de 500 kW | Appel d'offres probable | à vérifier | 2 |

L'intérêt suit le gain du producteur aux prix validés : ordre corrigé avec Florent le 23/12/2026.

**Consommation, ordre des preuves et note de confiance :**

- **A** : mesurée par Enedis à l'adresse.
- **B** : relevé électrique d'un DPE.
- **C** : estimée par deux méthodes (activité × effectif, activité × surface) qui s'accordent à un facteur 3 près.
- **D** : estimée par une seule méthode, ou deux méthodes en désaccord.

Les ratios viennent des sites mesurés de la zone et des DPE de l'Ain, pas d'une moyenne nationale. La somme mesurée et estimée
ne dépasse jamais le total Enedis de la commune et du secteur. Le **nom** de l'entreprise a sa propre mention :
identifiée, probable ou inconnue.

**Périmètre.** Cercle de 2 km de diamètre contenant la centrale, placé où il capte le plus de consommation. Tous les
participants y sont donc à 2 km au plus les uns des autres. À 10 et 20 km, cercle centré sur la centrale, limité aux
communes admises (10 km : rurales et périurbaines ; 20 km : rurales), avec la mention « sur dérogation ».

**Puissance.** Plafond de 5 MW par opération ([règle en vigueur](https://www.photovoltaique.info/fr/tarifs-dachat-et-autoconsommation/autoconsommation/autoconsommation-collective/definition-et-perimetre-de-lautoconsommation-collective/)). Les 2 centrales au-dessus restent
classées, avec une alerte.

**Partage.** À chaque quart d'heure : énergie partagée = minimum entre production et somme des consommations, au prorata des
consommations (clé par défaut d'Enedis).

**Verdict d'un consommateur**, seul face à la centrale :

- `absorbe_kwh` : solaire consommé dans l'année ;
- `regularite` : part de la production couverte au pire moment (semaine, week-end, juillet et août), rapportée à la semaine.

**Classement.** Énergie partageable en 4 tranches (moins de 50 MWh, 50 à 150, 150 à 400, plus de 400), puis intérêt du
contrat, puis confiance, puis kWh. Sans tranches, deux centrales ne sont jamais à égalité et le contrat ne compterait jamais.

**Euros.** Gain producteur = énergie partagée × (prix ACC − prix de vente actuel) − frais de gestion. Économie consommateur
= énergie partagée × (prix évité − prix ACC). Le résultat peut être **négatif**, surtout pour un S21 à bon tarif : l'app le montre.
Prix validés par Florent le 23/12/2026, dans `config.toml` : ordre de grandeur.

## 8. App (étapes 2 et 3)

1. **Classement** : liste triable, points de couleur pour la confiance, libellé au survol.
2. **Carte** simplifiée : communes, routes principales, centrales, consommateurs. Pas de satellite, un lien ouvre la photo IGN.
3. **Fiche d'une page** : centrale, 5 meilleurs consommateurs avec verdict, énergie partageable et confiance, points à
   vérifier, prochaine action. Courbes de production et de charge au pas de 15 min, par saison, semaine et week-end.
4. **Prix** modifiables, recalcul immédiat des euros par le code.
5. **Tri** : à étudier, retenu, écarté (enregistré dans l'artefact).
6. **Analyse par Claude** à la demande, à partir des chiffres de la fiche.
7. **Contacts** des retenus, avec la source de chaque information.

Charte GREEN'01, clair et sombre, police système, mouvement façon Apple, pas de pastille à texte.

## 9. Données personnelles

- Établissements en diffusion restreinte (SIRENE) : exclus.
- Contact : nom, fonction, coordonnées professionnelles, source, date. Rien d'autre.
- Le premier message dit d'où vient le contact et permet de refuser la suite.
- Aucune courbe de charge identifiante sans accord écrit.
- App privée au départ. Toute personne qui y a accès lit toutes ses données, hébergées chez Anthropic.
- Aucune donnée d'une autre entreprise sans son accord.

## 10. Étapes

| Étape | Livré | Florent valide |
|---|---|---|
| 1. Données et classement | Classement en CSV, fiches de contrôle, rapport de qualité | Le classement sur 5 centrales qu'il connaît, les seuils du verdict, les prix |
| 2. App | Artefact privé : classement, carte, fiche, courbes, euros | L'app sur ordinateur et téléphone |
| 3. Contacts et Claude | Tri, contacts des 20 retenus, analyse, messages | 5 fiches prêtes à appeler |

## 11. Choix faits par Claude, à corriger si besoin

- Les tranches d'énergie, et la date du 09/04/2023 (18 mois après le début du S21) pour dire « S21 probable ».
- Le facteur 3 entre deux estimations pour la note C.
- Seuls les établissements de 10 salariés et plus sont estimés. Les plus petits comptent s'ils sont mesurés.
- BD TOPO remplace la BDNB, dont l'API n'a rendu que 10 bâtiments pour Ambérieu.
- Repère de qualité : 2 estimations sur 3 à un facteur 2 près. Ce n'est pas bloquant, mais le chiffre obtenu est affiché.
