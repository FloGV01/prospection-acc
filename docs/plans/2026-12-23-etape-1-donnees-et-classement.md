# Prospection ACC, étape 1 : données et classement. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** produire, pour la Plaine de l'Ain, un classement vérifiable de toutes les centrales de 36 kW et plus selon l'énergie partageable en ACC, calculée au pas de 15 minutes.

**Architecture:** un paquet Python lit des sources publiques mises en cache, calcule production et consommation sur les 35 040 quarts d'heure de 2025, puis écrit des CSV et JSON que l'app de l'étape 2 lira. Les modules solaire et courbes viennent de `gabrielkasmi/acc-simulator` (commit `19f382587307a5b8b2d48d0495bbec0190896835`), adaptés à 15 min.

**Tech Stack:** Python 3.12 avec `uv`, numpy, scipy, shapely, pyproj, duckdb, pytest.

**Spec:** `docs/specs/2026-12-23-prospection-acc-design.md`

## Pour Florent : ce que fait l'étape 1

1. Créer le projet et le calendrier au quart d'heure.
2. Calculer la production solaire.
3. Construire les courbes de charge types.
4. Lire les 105 centrales et leur contrat probable.
5. Localiser les centrales.
6. Lire les consommations mesurées et retrouver les entreprises.
7. Estimer les sites sans mesure.
8. Croiser les courbes dans le périmètre.
9. Classer, chiffrer, écrire le rapport.
10. **Contrôler avec toi** : 5 centrales que tu connais, les seuils et les prix.

**Il me faudra de toi, à la tâche 10 :** 5 centrales que tu connais dans la zone. Rien avant.

## Global Constraints

- Dossier : `~/dev/PROJETS/prospection-acc`. Année : 2025. Pas : 15 min, 35 040 valeurs. Heure de découpage : `Europe/Paris`.
- Zone : EPCI `240100883`. Centrales : filière Solaire, `nbinstallations = 1`, `puismaxinstallee >= 36`. Aucun plafond de taille.
- Unités internes : kWh par quart d'heure, kW, mètres en Lambert 93 (EPSG:2154). MWh et euros seulement en sortie.
- Tout texte affiché ou exporté est en français, sans tiret long. Une valeur estimée porte toujours son origine.
- Valeurs réglementaires, seuils et prix : dans `config.toml`, avec source et date, jamais dans le code.
- Aucune donnée d'une autre entreprise sans son accord. Aucun établissement SIRENE en diffusion restreinte. Aucun secret : toutes les sources sont ouvertes.
- N'utilise pas l'API gratuite d'Open-Meteo (réservée au non commercial). La météo vient de l'archive du simulateur (CC BY 4.0, à créditer).
- Licence MIT du simulateur conservée dans `LICENSE-acc-simulator`, avec mention en tête des modules repris.
- `donnees/brut`, `donnees/travail` et `donnees/sortie` ne sont jamais versionnés.
- Commits locaux en français, un par tâche, seulement les fichiers de la tâche. **Jamais de `git push`.**
- Une commande de test dure moins d'une minute. Les téléchargements sont séparés des calculs et reprennent où ils se sont arrêtés.

## Review Focus

1. **Consommation absente ou secrète chez Enedis** : la ligne est écartée et comptée dans le rapport, jamais lue comme 0 (tâche 6).
2. **Jours de changement d'heure** (92 et 100 quarts d'heure) : l'année garde 35 040 pas et l'énergie annuelle est exacte (tâches 1 et 3).
3. **Centrale récente ou énergie injectée nulle** : production modélisée et marquée « estimé », jamais 0 (tâche 4).
4. **Centrale en bord de zone** : les consommateurs des communes voisines hors EPCI comptent (tâches 6 et 8).
5. **Source en panne en cours de route** : arrêt avec un message clair, les anciennes sorties restent intactes (tâches 1 et 9).

## Structure des fichiers

```
config.toml                    zone, sources, seuils, prix, contrats
donnees/corrections.csv        positions placées à la main (versionné)
donnees/densite_communes.csv   grille de densité INSEE, 7 niveaux (versionné)
src/prospection/
  config.py  http.py           configuration ; requêtes avec cache et reprise
  calendrier.py                quarts d'heure de l'année
  solaire.py  courbes.py       formes de production ; formes de charge
  centrales.py localisation.py registre et contrat ; position
  consommateurs.py entreprises.py  Enedis et géocodage ; SIRENE et rapprochement
  estimation.py                consommation des sites non mesurés
  perimetre.py  bilan.py       cercles et règles ; partage et verdict
  classement.py euros.py       tri ; fourchettes
  run.py                       étapes : telecharger, preparer, calculer, exporter
tests/                         un fichier par module, jeux d'essai dans tests/fixtures/
```

---

### Task 1: Projet, cache et calendrier au quart d'heure

**Files:** Create `pyproject.toml`, `.gitignore`, `CLAUDE.md`, `README.md`, `LICENSE-acc-simulator`, `config.toml`, `src/prospection/{__init__,config,http,calendrier}.py`. Test `tests/test_calendrier.py`, `tests/test_http.py`.

**Interfaces, Produces:**
- `config.charger(chemin: Path | None = None) -> dict`
- `http.get_json(url: str, cache: Path, attente_s: float = 0.0) -> dict` ; `http.telecharger(url: str, dest: Path) -> Path` ; `class SourceIndisponible(RuntimeError)`
- `calendrier.Calendrier(annee: int)` avec `n: int`, `t0: int` (secondes Unix du 1er janvier 00:00 à Paris), et les tableaux de longueur `n` : `mois` (0 à 11), `type_jour` (0 semaine, 1 samedi, 2 dimanche ou férié), `quart` (0 à 95), `idx = mois*288 + type_jour*96 + quart`

- [ ] **Step 1:** `git init`, `uv init --package --python 3.12`, `uv add numpy scipy shapely pyproj duckdb`, `uv add --dev pytest`. `CLAUDE.md` : 30 lignes maximum, reprend les Global Constraints et renvoie à la spec.
- [ ] **Step 2: Tests du calendrier**

```python
def test_annee_2025():
    c = Calendrier(2025)
    assert c.n == 35040
    assert c.t0 == 1735686000                       # 2024-12-31T23:00Z
    assert c.idx[0] == 2 * 96                       # 1er janvier, férié, 00:00
    i = (1751364000 - c.t0) // 900                  # mardi 1er juillet 2025, 12:00 à Paris
    assert (c.mois[i], c.type_jour[i], c.quart[i]) == (6, 0, 48)

def test_changement_heure():
    c = Calendrier(2025)
    assert compte_quarts(c, "2025-03-30") == 92
    assert compte_quarts(c, "2025-10-26") == 100
```

`compte_quarts(cal, jour: str) -> int` est une aide du fichier de test, avec `zoneinfo`.

- [ ] **Step 3: Tests du cache** : `test_deuxieme_appel_sans_reseau` (un seul appel réseau pour deux `get_json`), `test_erreur_ne_laisse_pas_de_fichier` (après 3 échecs : `SourceIndisponible`, dont le message contient l'URL, et aucun fichier dans le cache).
- [ ] **Step 4:** `uv run pytest -q`. Attendu : échec, modules absents.
- [ ] **Step 5:** Implémenter. Jours fériés : reprendre `easter()` et `holidays()` de `shapes.py`. Écriture dans un fichier `.part` puis renommage. Clé de cache : SHA-1 de l'URL.
- [ ] **Step 6:** `uv run pytest -q`. Attendu : tout passe. Commit « Projet, cache et calendrier au quart d'heure ».

### Task 2: Production solaire à 15 min

**Files:** Create `src/prospection/solaire.py`. Test `tests/test_solaire.py`.

**Interfaces:**
- Consumes: `Calendrier`, `http.telecharger`
- Produces: `solaire.Meteo(chemin: Path, lat: float, lon: float, params: dict)` ; `Meteo.par_kwc(inclinaison: float, azimut: float) -> np.ndarray` (kWh par kWc et par quart d'heure, longueur 35 040, PR compris) ; `solaire.maille(lat, lon) -> tuple[float, float]` ; `solaire.repartir(energie_h: np.ndarray, cosz: np.ndarray) -> np.ndarray`

- [ ] **Step 1:** Télécharger `acc-simulator-data-2026-12-17.zip` (61 Mo, release `data-2026-12-17`) dans `donnees/brut/simulateur/` et en extraire `weather/` pour les mailles de 0,5° de la zone.
- [ ] **Step 2: Tests**

```python
def test_repartition_conserve_energie():
    cosz = np.array([[.1]*3 + [.2]*3 + [.3]*3 + [.4]*3])      # 12 sous-pas, 1 heure
    q = repartir(np.array([10.0]), cosz)
    np.testing.assert_allclose(q, [1, 2, 3, 4])

def test_nuit(): # cosz <= 0 toute l'heure : 4 zéros, aucun NaN
def test_annee(meteo_amberieu):
    p = meteo_amberieu.par_kwc(30, 180)
    assert p.shape == (35040,) and p.min() >= 0
    assert 1000 < p.sum() < 1500                              # kWh/kWc, contrôle de vraisemblance
def test_meteo_incomplete(): # moins de 8760 heures, ou première heure différente de t0 + 3600 : ValueError
```

- [ ] **Step 3:** Vérifier l'échec, puis porter `sun()`, `Params` et `Weather.per_kwp()` de `pvmodel.py`. Changement : 12 sous-pas par heure, 3 par quart d'heure ; `repartir` remplace `half_hours`.
- [ ] **Step 4: Contrôle croisé** : `test_identique_au_simulateur`, la somme annuelle de `par_kwc(30, 180)` égale celle du `pvmodel.py` d'origine à 0,1 % près (valeur figée dans `tests/fixtures/simulateur_30_180.json`).
- [ ] **Step 5:** Tests au vert, commit « Production solaire au quart d'heure ».

### Task 3: Courbes de charge types à 15 min

**Files:** Create `src/prospection/courbes.py`. Test `tests/test_courbes.py`.

**Interfaces:**
- Consumes: `Calendrier`, `http.get_json`
- Produces: `courbes.demi_heure_vers_quart(v: np.ndarray) -> np.ndarray` ; `courbes.forme(series: list[tuple[str, float]]) -> np.ndarray` (12×3×96, moyenne 1) ; `courbes.cle(naf2: str, secteur: str, mwh: float, nb_sites: int) -> str` ; `courbes.charge(cle: str, kwh_an: float, cal: Calendrier) -> np.ndarray` ; `courbes.LIBELLES: dict[str, str]`

Sources Enedis : agrégats Auvergne-Rhône-Alpes `42v9a682e2cotmu1x9zt45rd` (`code_region_eq=84`, secteurs S1 à S3, 5 plages de puissance) ; courbes fictives ENT des NAF 10, 3600, 4711, 55, 7010, 8411 (moyenne des 100 plus grandes, méthode de `step_curves` du simulateur).

- [ ] **Step 1: Tests**

```python
def test_interpolation_conserve_chaque_demi_heure():
    q = demi_heure_vers_quart(np.array([0., 8., 16., 8.]))    # journée circulaire
    np.testing.assert_allclose(q[2:4], [6, 10])
    np.testing.assert_allclose(q.reshape(-1, 2).mean(1), [0, 8, 16, 8])

def test_jamais_negatif(): # [0, 0, 100, 0] : min >= 0 et moyennes conservées
def test_energie_annuelle():
    assert charge("T:P1", 250_000, Calendrier(2025)).sum() == pytest.approx(250_000, rel=1e-9)

@pytest.mark.parametrize("naf2,secteur,attendu", [
    ("10", "INDUSTRIE", "NAF10"), ("36", "INDUSTRIE", "NAF3600"), ("55", "TERTIAIRE", "NAF55"),
    ("84", "TERTIAIRE", "NAF8411"), ("47", "TERTIAIRE", "NAF4711"), ("25", "INDUSTRIE", "I:P1")])
def test_cle(naf2, secteur, attendu): assert cle(naf2, secteur, 100, 1) == attendu
```

- [ ] **Step 2:** Vérifier l'échec, puis implémenter. Interpolation, avec voisins circulaires dans la journée :

```python
d = (np.roll(v, -1) - np.roll(v, 1)) / 8
d = np.clip(d, -v, v)
q = np.stack([v - d, v + d], axis=-1).ravel()
```

`charge` normalise sur les 35 040 pas réels, pas sur le jour type. Plages de puissance : `power_ranges_kva` et `load_factor = 0.35` du simulateur. NAF 47 garde `NAF4711` avec le libellé « commerce alimentaire, par défaut » ; NAF 70.10 n'est pas utilisé, car deux chiffres ne suffisent pas à le reconnaître.
- [ ] **Step 3:** Tests au vert, commit « Courbes de charge types au quart d'heure ».

### Task 4: Centrales, production annuelle et contrat probable

**Files:** Create `src/prospection/centrales.py`. Test `tests/test_centrales.py`, `tests/fixtures/registre.json` (6 lignes réelles).

**Interfaces, Produces:**
- `@dataclass Centrale` : `id, nom, insee, commune, kw, date_service, kwh_injecte, kwh_an, origine_production ("registre"|"estimé"), contrat, alertes: list[str], lat, lon, localisation, inclinaison, azimut`
- `@dataclass Contrat` : `libelle: str, acc: "oui"|"à vérifier", interet: int`
- `centrales.lire_registre(cfg) -> list[Centrale]` ; `centrales.contrat_probable(date: date, kw: float, cfg) -> Contrat` ; `centrales.production_annuelle(c: Centrale, kwh_par_kw: float, date_registre: date) -> tuple[float, str]`

Source : ODRÉ, `registre-national-installation-production-stockage-electricite-agrege`, filtre `codeepci="240100883" and filiere="Solaire" and nbinstallations=1 and puismaxinstallee>=36`.

- [ ] **Step 1: Tests**

```python
@pytest.mark.parametrize("jour,kw,libelle,acc,interet", [
    ("2026-06-05", 100, "S21 au tarif de juin 2026 possible", "oui", 3),
    ("2026-06-05", 101, "S21 probable", "oui", 2),
    ("2023-04-09", 500, "S21 probable", "oui", 2),
    ("2023-04-08", 500, "S21 ou S17", "à vérifier", 1),
    ("2021-10-08", 99, "Contrat antérieur au S21", "à vérifier", 1),
    ("2024-01-01", 500.1, "Appel d'offres probable", "à vérifier", 1)])

def test_production_registre():      # en service depuis plus de 365 jours, 250 000 kWh : (250000, "registre")
def test_production_recente():       # en service depuis 8 mois, 100 kW, 1200 kWh/kW : (120000, "estimé")
def test_production_nulle():         # plus d'un an mais 0 ou None : (kw * kwh_par_kw, "estimé")
def test_alerte_plafond():           # kw > 5000 : alerte "dépasse le plafond de 5 MW"
def test_alerte_surplus():           # plus d'un an et moins de 700 kWh/kW : alerte "autoconsommation probable, surplus seulement"
```

- [ ] **Step 2:** Vérifier l'échec, implémenter, avec les bornes du tableau de la spec dans `[contrats]` de `config.toml`. Un nom confidentiel ou vide donne `nom = None`.
- [ ] **Step 3: Contrôle réel** : `uv run python -m prospection.run telecharger --seulement registre`. Attendu : 105 centrales, à 5 près si le registre a changé, dont 2 au-dessus de 5 MW.
- [ ] **Step 4:** Commit « Centrales et contrat probable ».

### Task 5: Localisation des centrales

**Files:** Create `src/prospection/localisation.py`, `src/prospection/entreprises.py`, `donnees/corrections.csv` (`id_centrale,lat,lon,note`). Test `tests/test_localisation.py`, `tests/test_entreprises.py`.

**Interfaces:**
- Consumes: `Centrale`
- Produces: `@dataclass Etablissement` (`siret, nom, enseigne, naf, naf2, effectif: float | None, adresse, numero, voie, insee, lat, lon`) ; `entreprises.etablissements(insee: str, cfg) -> list[Etablissement]` (3 salariés et plus, et NAF 84 sans condition) ; `entreprises.chercher(nom: str, insee: str, cfg) -> list[Etablissement]` (tout effectif, pour retrouver une ferme ou une SCI) ; `entreprises.normaliser(texte: str) -> str` ; `localisation.localiser(centrales, candidats: dict[str, list[Etablissement]], toits, communes, corrections) -> None` (`candidats` : résultat de `chercher` par id de centrale), qui remplit `lat, lon, inclinaison, azimut, localisation` parmi `"placée à la main" | "nom retrouvé" | "toit détecté" | "à localiser"`

Sources : `recherche-entreprises.api.gouv.fr/search` par commune et tranche d'effectif, 25 par page, 5 requêtes par seconde au plus ; OpenPVMapper lu par DuckDB (`pv_release_url` du simulateur, `dpt = '01'`, `validated is distinct from false`) ; centres de communes par `geo.api.gouv.fr`.

- [ ] **Step 1: Tests**

```python
def test_ordre_des_preuves():        # correction, nom et toit disponibles : "placée à la main"
def test_nom_retrouve():             # "SAS DUPONT ENERGIE" et un seul établissement "DUPONT ENERGIE" dans la commune
def test_producteur_sans_salarie():  # SCI à effectif None trouvée par chercher : "nom retrouvé"
def test_nom_ambigu():               # deux établissements au même score : pas de "nom retrouvé"
def test_toit_unique():              # un seul toit avec 0.7 <= kWc/kW <= 1.5 : "toit détecté", orientation reprise
def test_deux_toits_possibles():     # "à localiser", au centre de la commune
def test_un_toit_une_centrale():     # deux centrales ne prennent jamais le même toit
def test_diffusion_restreinte():     # statut_diffusion_etablissement != "O" : établissement absent de la liste
def test_normaliser(): assert normaliser("S.A.S. Dupont-Énergie") == "dupont energie"
```

- [ ] **Step 2:** Vérifier l'échec, implémenter. Nom retrouvé : tous les mots de plus de 2 lettres du nom le plus court sont dans l'autre, formes juridiques retirées.
- [ ] **Step 3: Contrôle réel** : afficher le nombre de centrales par type de localisation. **Si plus de la moitié est « à localiser », s'arrêter et le dire à Florent** avant la tâche 8 : le classement serait trop incertain.
- [ ] **Step 4:** Commit « Localisation des centrales ».

### Task 6: Consommateurs mesurés et entreprises

**Files:** Create `src/prospection/consommateurs.py`. Modify `src/prospection/entreprises.py`. Test `tests/test_consommateurs.py`.

**Interfaces:**
- Consumes: `entreprises.etablissements`, `courbes.cle`
- Produces: `@dataclass Consommateur` (`id, nom, mention_nom ("identifiée"|"probable"|"inconnue"), candidats: list[str], naf2, secteur, insee, adresse, lat, lon, precision ("numéro"|"rue"|"lieu-dit"), kwh_an, kwh_bas, kwh_haut, confiance ("A"|"B"|"C"|"D"), origine, cle_courbe`) ; `consommateurs.lire_enedis(communes: set[str], cfg) -> tuple[list[Consommateur], dict[str, int]]` (le dictionnaire compte les lignes écartées par raison) ; `entreprises.rapprocher(consos, etabs) -> set[str]` (SIRET déjà couverts par une mesure)

Source : Enedis `consommation-annuelle-entreprise-par-adresse`, `annee:2025`, **sans seuil de consommation**. Communes : l'EPCI et toutes celles dont le centre est à moins de 12 km d'une commune de l'EPCI. Géocodage : lot CSV de l'IGN, comme `step_geocode` du simulateur.

- [ ] **Step 1: Tests**

```python
def test_conso_absente():            # valeur None : écartée, comptée sous "consommation absente"
def test_mesure_est_A():             # confiance "A", kwh_bas == kwh_an == kwh_haut
def test_geocodage_a_la_commune():   # écarté, compté sous "adresse introuvable"
def test_commune_voisine_presente(): # commune hors EPCI à moins de 12 km : présente
def test_identifiee():   # même numéro, même voie, même NAF 2 chiffres, un seul établissement
def test_probable():     # adresse sans numéro, un seul établissement de ce NAF dans la rue
def test_plusieurs():    # trois établissements : "inconnue", les trois noms dans candidats, les trois SIRET couverts
```

- [ ] **Step 2:** Vérifier l'échec, implémenter.
- [ ] **Step 3: Contrôle réel** : dans l'EPCI, environ 709 adresses et 330 GWh avant écarts. Afficher les écarts et la part de noms identifiés, probables et inconnus.
- [ ] **Step 4:** Commit « Consommateurs mesurés et entreprises ».

### Task 7: Estimation des sites sans mesure

**Files:** Create `src/prospection/estimation.py`. Test `tests/test_estimation.py`.

**Interfaces:**
- Consumes: `Consommateur`, `Etablissement`, l'ensemble des SIRET couverts
- Produces: `estimation.ratios(paires: list[tuple[str, str, float, float]]) -> Ratios` (`naf2, secteur, taille, kwh`) ; `Ratios.kwh(naf2, secteur, taille) -> float | None` ; `estimation.combiner(par_effectif, par_surface, q20, q80) -> tuple[float, float, float, str] | None` (central, bas, haut, confiance) ; `estimation.plafonner(estimes, mesures, totaux: dict[tuple[str, str], float]) -> None` ; `estimation.erreur_croisee(paires) -> dict` (`n, part_facteur_2, q20, q80`) ; `estimation.estimer(etabs, couverts, cfg) -> list[Consommateur]`

Sources : DPE tertiaire ADEME `dpe01tertiaire`, département 01, relevé électrique ; IGN `BDTOPO_V3:batiment` par WFS (emprise × étages, bâtiment à moins de 30 m) ; totaux Enedis par commune et NAF `j75xc8cglfk5cp800y9uwqx9`.

- [ ] **Step 1: Tests**

```python
def test_ratio_median():     # 5 sites du NAF 10 à 1, 2, 3, 4, 100 MWh par salarié : ratio 3
def test_repli_secteur():    # moins de 5 sites dans le NAF : médiane du secteur
def test_deux_methodes_accord():
    central, bas, haut, conf = combiner(100., 400/3, .5, 2.)
    assert central == pytest.approx(115.47, abs=.01) and conf == "C"
    assert (bas, haut) == pytest.approx((57.74, 230.94), abs=.01)
def test_desaccord():        # 100 et 301 : confiance "D"
def test_une_seule_methode(): # (100, None) : central 100, confiance "D"
def test_aucune_methode():   # None : l'établissement est compté, pas inventé
def test_plafond():          # total 1000, mesuré 700, estimés 200 et 400 : 100 et 200
def test_plafond_secret():   # total absent : aucun changement
def test_releve_dpe():       # relevé électrique dans un DPE à moins de 30 m : confiance "B", valeur du relevé
def test_deja_mesure():      # SIRET couvert : jamais estimé
```

- [ ] **Step 2:** Vérifier l'échec, implémenter. Établissements de l'EPCI avec 10 salariés et plus. Effectif : milieu de la tranche. Central : moyenne géométrique. Accord : rapport de 3 au plus. `plafonner` réduit aussi `kwh_bas` et `kwh_haut` dans la même proportion.
- [ ] **Step 3: Contrôle réel** : `erreur_croisee` retire chaque site mesuré à son tour. Écrire `part_facteur_2` dans le rapport. Repère : 2 sur 3. En dessous, continuer et l'écrire en tête du rapport.
- [ ] **Step 4:** Commit « Estimation des sites sans mesure ».

### Task 8: Périmètre, partage et verdict

**Files:** Create `src/prospection/perimetre.py`, `src/prospection/bilan.py`, `donnees/densite_communes.csv` (INSEE, `insee,niveau`). Test `tests/test_perimetre.py`, `tests/test_bilan.py`.

**Interfaces:**
- Consumes: `Centrale`, `Consommateur`, `Calendrier`, `Meteo`, `courbes.charge`
- Produces: `perimetre.cercle_2km(centrale, consos) -> list[Consommateur]` ; `perimetre.cercle_derogation(centrale, consos, km: Literal[10, 20], densite: dict[str, int]) -> list[Consommateur] | None` ; `bilan.partager(p: np.ndarray, charges: np.ndarray) -> Partage` (`total_kwh, par_conso: np.ndarray, autoconsommation, autoproduction`) ; `bilan.seul(p, c, cal) -> tuple[float, float]` (`absorbe_kwh, regularite`)

- [ ] **Step 1: Tests du bilan**

```python
P = np.array([10., 10., 0., 4.]); C = np.array([[2., 20., 5., 1.], [3., 0., 5., 1.]])
def test_partage():
    r = partager(P, C)
    assert r.total_kwh == 17
    np.testing.assert_allclose(r.par_conso, [13, 4])
    assert r.autoconsommation == pytest.approx(17/24) and r.autoproduction == pytest.approx(17/37)
def test_sans_consommateur():        # total 0, autoconsommation 0, autoproduction None
def test_regularite_constante():     # consommation toujours supérieure à la production : 1.0
def test_ferme_le_week_end():        # consommation nulle samedi et dimanche : 0.0
```

`regularite` = min(couverture du week-end, couverture de juillet et août) / couverture de la semaine hors juillet et août, limitée à 1 ; couverture = Σ min(P, C) / Σ P ; 0 si la semaine n'est pas couverte.

- [ ] **Step 2: Tests du périmètre**

```python
def test_deux_a_deux_2km():          # 200 tirages au hasard : centrale et retenus tous à 2000 m au plus deux à deux
def test_cercle_decale():            # gros site à 1800 m à l'est, rien ailleurs : retenu
def test_hors_epci():                # consommateur d'une commune voisine à 900 m : retenu
def test_derogation_centrale_urbaine():  # commune de niveau 2 : None pour 10 et 20 km
def test_derogation_10():            # niveaux 3 à 7 admis
def test_derogation_20():            # niveaux 5 à 7 admis
```

- [ ] **Step 3:** Vérifier l'échec, implémenter. `cercle_2km` : centres sur une grille de 100 m, à 1000 m au plus de la centrale, rayon 1000 m ; garder le centre qui maximise Σ `kwh_an`. Dérogation : rayon 5 ou 10 km autour de la centrale. Niveaux INSEE : 3 petites villes, 4 ceintures urbaines, 5 à 7 rural.
- [ ] **Step 4:** Tests au vert, commit « Périmètre, partage et verdict ».

### Task 9: Classement, euros et rapport

**Files:** Create `src/prospection/classement.py`, `src/prospection/euros.py`, `src/prospection/run.py`. Test `tests/test_classement.py`, `tests/test_euros.py`, `tests/test_run.py`.

**Interfaces, Produces:**
- `classement.confiance_centrale(centrale, retenus: list[tuple[Consommateur, float]]) -> str` ; `classement.trier(lignes: list[Ligne]) -> list[Ligne]`, où `Ligne` porte au moins `id, partage_kwh, interet, confiance`
- `euros.gain(partage_kwh: float, contrat: str, prix: dict) -> dict` (`producteur` et `consommateurs`, chacun `(bas, central, haut)` en euros par an)
- Sorties pour l'étape 2, dans `donnees/sortie/` : `classement.csv`, `centrales.json`, `consommateurs.json`, `courbes/<id>.json` (4 saisons × semaine et week-end × 96, centrale et 5 meilleurs consommateurs, en kW), `rapport.md`

- [ ] **Step 1: Tests**

```python
def test_tri():   # (kWh, intérêt, confiance)
    a, b, c, d = (160e3, 1, "A"), (390e3, 1, "A"), (155e3, 2, "C"), (410e3, 1, "D")
    assert ordre(a, b, c, d) == [d, c, b, a]
def test_confiance():     # note qui couvre au moins la moitié de l'énergie partagée, en partant de A ; "D" si "à localiser"
def test_gain_central():  # 100 MWh, ACC 100, vente 40, frais 3000, évité 150 : producteur 3000, consommateurs 5000
def test_gain_negatif():  # vente actuelle 110 : producteur -4000, non ramené à 0
def test_fourchette():    # bas <= central <= haut ; le bas prend ACC bas, vente haute et frais hauts
def test_sorties_intactes_si_echec():   # SourceIndisponible pendant le calcul : anciens fichiers inchangés, code retour 1
def test_run_mini():      # jeu d'essai de 2 centrales et 4 consommateurs, de bout en bout, moins de 10 s
```

`ordre()` est une aide du fichier de test.

- [ ] **Step 2:** Vérifier l'échec, implémenter. Écrire dans `donnees/sortie.nouveau`, puis échanger les dossiers à la fin. Prix de départ en €/MWh, marqués « hypothèse à valider » dans `config.toml` :

| Prix | Bas | Central | Haut | Origine |
|---|---|---|---|---|
| Prix évité par le consommateur | 130 | 150 | 170 | simulateur, ± 20 |
| Prix ACC | 80 | 100 | 120 | simulateur, ± 20 |
| Vente actuelle, S21 de juin 2026 | 11 | 11 | 11 | réponse ministérielle du 01/09/2026 |
| Vente actuelle, autres contrats | 40 | 80 | 120 | hypothèse de Claude |
| Frais de gestion, €/an | 2 000 | 3 000 | 5 000 | simulateur pour 3 000 |

- [ ] **Step 3:** `rapport.md`, une page : nombre de centrales par localisation et par confiance, lignes écartées avec leur raison, `part_facteur_2`, les 20 premières, les alertes, les sources avec date et licence.
- [ ] **Step 4: Exécution réelle** : `uv run python -m prospection.run telecharger`, puis `preparer`, `calculer`, `exporter`. Attendu : une ligne par centrale du registre, aucun NaN dans les JSON.
- [ ] **Step 5:** Commit « Classement, euros et rapport ».

### Task 10: Contrôle avec Florent

**Files:** Modify `config.toml` (`[verdict]`, `[prix]`), `donnees/corrections.csv`, `src/prospection/bilan.py`. Create `docs/recette/etape-1.md`. Test `tests/test_bilan.py`.

**Interfaces, Produces:** `bilan.verdict(absorbe_kwh: float, regularite: float, cfg) -> Literal["bon", "moyen", "faible"]`

- [ ] **Step 1:** Demander à Florent 5 centrales qu'il connaît. Pour chacune, comparer position, puissance, contrat et consommateurs voisins avec ce qu'il sait. Noter les écarts dans `docs/recette/etape-1.md`, corriger, relancer.
- [ ] **Step 2:** Montrer la répartition de `absorbe_kwh` et `regularite` et 6 consommateurs contrastés. Proposer les seuils ; **Florent les choisit**.
- [ ] **Step 3:** Tests aux bornes exactes des seuils choisis (la borne appartient au meilleur niveau), puis implémenter `verdict` et l'ajouter aux exports.
- [ ] **Step 4:** Faire valider les prix du tableau de la tâche 9.
- [ ] **Step 5:** Relancer, tests au vert, commit « Étape 1 contrôlée avec Florent ». **Arrêt : l'étape 2 attend son accord.**

---

## Étapes 2 et 3

Leur plan détaillé s'écrit après la validation de l'étape précédente : les seuils, la part de centrales localisées et la taille des fichiers changent les écrans.

**Étape 2, l'app** : maquette à valider d'abord, puis publication privée ; classement et tri ; carte vectorielle ; fiche d'une page ; courbes au pas de 15 min ; prix modifiables ; essais sur ordinateur et téléphone.

**Étape 3, contacts et Claude** : tri à étudier, retenu ou écarté (`db`) ; contacts des 20 retenus (SIRENE, OpenStreetMap, annuaire du service public, Overture, site de l'entreprise) ; lien Google Maps ; analyse et brouillon de message par Claude (`sample`), avec contrôle que chaque chiffre cité vient de la fiche ; mention RGPD dans le message.
