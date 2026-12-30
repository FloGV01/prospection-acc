"""Courbes de charge types au quart d'heure : un jour type par mois × type de jour × quart, de moyenne 1.

Les courbes publiées par Enedis sont au pas de 30 min : chaque demi-heure est découpée en deux quarts d'heure
qui gardent son énergie. La méthode des jours types vient de gabrielkasmi/acc-simulator (licence MIT).

Clés : T:P1…T:P6 tertiaire, I:… industrie, G:… agriculture (agrégats Auvergne-Rhône-Alpes par plage de puissance),
NAF10, NAF3600, NAF4711, NAF55, NAF7010, NAF8411 (courbes fictives Enedis par activité, sites de plus de 36 kVA),
PRO3700, PRO5510, PRO5610, PRO7010, PRO8411, PRO8790 (les mêmes, sites de 36 kVA ou moins).
Pas de courbe à part pour les autres petits sites : la moyenne régionale 2025 place 2 % de l'énergie autrement que T:P1.
"""
import datetime as dt
import functools
import json
import tempfile
import urllib.parse
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

from . import config, http
from .calendrier import PARIS, Calendrier, holidays

PLAGES = ["P1", "P2", "P4", "P5", "P6"]
_PLAGES_ENEDIS = {"P1": "P1: ]36-120] kVA", "P2": "P2: ]120-250] kVA", "P4": "P4: ]250-1000] kVA",
                  "P5": "P5: ]1000-2000] kVA", "P6": "P6: > 2000 kVA"}
_SECTEURS = {"T": "S3: Tertiaire", "I": "S2: Industrie", "G": "S1: Agriculture"}
_TXT_SECTEUR = {"T": "tertiaires", "I": "industriels", "G": "agricoles"}
_TXT_PLAGE = {"P1": "de 36 à 120 kVA", "P2": "de 120 à 250 kVA", "P4": "de 250 à 1000 kVA",
              "P5": "de 1000 à 2000 kVA", "P6": "de plus de 2000 kVA"}
# Eaux usées et restaurants : Enedis ne publie que les petits sites, on les prend à toute taille. L'eau potable, publiée
# aux deux tailles, ne diffère que de 4 %. L'hébergement social (87) reste réservé aux petits : une maison de retraite n'est pas un foyer.
PAR_NAF = {"10": "NAF10", "36": "NAF3600", "37": "PRO3700", "47": "NAF4711", "55": "NAF55", "56": "PRO5610", "70": "NAF7010", "84": "NAF8411",
           "98": "RES"}      # 98, les ménages : un immeuble de logements ajouté à la main dans l'app
PETITS = {"55": "PRO5510", "70": "PRO7010", "84": "PRO8411", "87": "PRO8790"}      # 36 kVA ou moins : passe avant PAR_NAF

LIBELLES = {f"{s}:{p}": f"courbe moyenne 2025 des sites {_TXT_SECTEUR[s]} {_TXT_PLAGE[p]} en Auvergne-Rhône-Alpes (Enedis)"
            for s in _SECTEURS for p in PLAGES}
LIBELLES |= {
    "NAF10": "courbe type de l'industrie alimentaire (Enedis, NAF 10, courbes fictives)",
    "NAF3600": "courbe type de l'eau potable (Enedis, NAF 36.00, courbes fictives)",
    "NAF4711": "commerce alimentaire, par défaut pour le commerce de détail (Enedis, NAF 47.11, courbes fictives)",
    "NAF55": "courbe type de l'hébergement (Enedis, NAF 55, courbes fictives)",
    "NAF7010": "courbe type des sièges sociaux (Enedis, NAF 70.10, courbes fictives)",
    "NAF8411": "courbe type des administrations publiques (Enedis, NAF 84.11, courbes fictives)",
    "PRO3700": "courbe type des eaux usées (Enedis, NAF 37.00, courbes fictives de petits sites)",
    "PRO5510": "courbe type des petits hôtels (Enedis, NAF 55.10, courbes fictives)",
    "PRO5610": "courbe type de la restauration (Enedis, NAF 56.10, courbes fictives de petits sites)",
    "PRO7010": "courbe type des petits sièges sociaux (Enedis, NAF 70.10, courbes fictives)",
    "PRO8411": "courbe type des petites administrations (Enedis, NAF 84.11, courbes fictives)",
    "RES": "courbe moyenne 2025 des logements en Auvergne-Rhône-Alpes (Enedis)",
    "PRO8790": "courbe type des petits hébergements sociaux (Enedis, NAF 87.90, courbes fictives)",
}


def demi_heure_vers_quart(v: np.ndarray) -> np.ndarray:
    """Puissance au pas de 30 min (journée circulaire) -> pas de 15 min, moyenne de chaque demi-heure conservée."""
    v = np.asarray(v, float)
    d = (np.roll(v, -1, axis=-1) - np.roll(v, 1, axis=-1)) / 8
    d = np.clip(d, -v, v)
    return np.stack([v - d, v + d], axis=-1).reshape(*v.shape[:-1], -1)


@functools.cache
def _feries(annee: int):
    return holidays(annee)


def forme(series: list[tuple[str, float]]) -> np.ndarray:
    """[(horodate ISO avec fuseau, valeur)] -> jour type 12 mois × 3 types de jour × 96 quarts, de moyenne 1."""
    somme, nombre = np.zeros((12, 3, 48)), np.zeros((12, 3, 48))
    for horodate, valeur in series:
        local = dt.datetime.fromisoformat(horodate.replace("Z", "+00:00")).astimezone(PARIS)
        jour = local.date()
        type_jour = 2 if jour in _feries(jour.year) or jour.weekday() == 6 else int(jour.weekday() == 5)
        case = (local.month - 1, type_jour, local.hour * 2 + local.minute // 30)
        somme[case] += valeur
        nombre[case] += 1
    demi = somme / np.maximum(nombre, 1)
    # Ce qui manque (demi-heure sans donnée) prend la moyenne du même type de jour et même heure sur l'année,
    # puis, faute de mieux, la moyenne de l'heure tous jours confondus.
    for axes in ((0,), (0, 1)):
        repli = somme.sum(axis=axes, keepdims=True) / np.maximum(nombre.sum(axis=axes, keepdims=True), 1)
        demi = np.where((nombre > 0) | (demi > 0), demi, repli)
    q = demi_heure_vers_quart(demi)
    return q / q.mean()


def cle(naf2: str, secteur: str, mwh: float, nb_sites: int, plus_36: bool = False) -> str:
    """Courbe type d'un consommateur : par activité si elle existe, sinon par secteur et plage de puissance.
    plus_36 : on sait que le site dépasse 36 kVA, même s'il consomme peu."""
    if naf2 in PETITS and not plus_36 and mwh / max(1, nb_sites) < config.charger()["charge"]["petit_max_mwh"]:
        return PETITS[naf2]
    if naf2 in PAR_NAF:
        return PAR_NAF[naf2]
    charge_cfg = config.charger()["charge"]
    kva = mwh / max(1, nb_sites) * 1000 / 8760 / charge_cfg["facteur_charge"]
    plage = PLAGES[sum(kva > borne for borne in charge_cfg["bornes_kva"])]
    return f"{ {'INDUSTRIE': 'I', 'AGRICULTURE': 'G'}.get(secteur, 'T') }:{plage}"


def charge(cle: str, kwh_an: float, cal: Calendrier, formes: dict[str, np.ndarray] | None = None) -> np.ndarray:
    """Courbe de charge d'une année (kWh par quart d'heure) dont la somme vaut kwh_an."""
    formes = charger_formes() if formes is None else formes
    if cle not in formes:
        raise KeyError(f"Courbe type absente : {cle}. Relancer l'étape de préparation.")
    profil = formes[cle].reshape(-1)[cal.idx]
    return profil * (kwh_an / profil.sum())


def completer(formes: dict[str, np.ndarray]) -> list[str]:
    """Une plage secrète chez Enedis (trop peu de sites) reprend la courbe tertiaire de la même plage."""
    remplaces = [f"{s}:{p}" for s in ("I", "G", "T") for p in PLAGES if f"{s}:{p}" not in formes]
    for k in remplaces:
        plage = k.split(":")[1]
        source = f"T:{plage}" if f"T:{plage}" in formes else "T:P1"
        formes[k] = formes[source]
    return remplaces


def somme_par_horodate(lignes: list[dict]) -> list[tuple[str, float]]:
    """Additionne les profils Enedis d'un même horodate. Un horodate dont un profil est secret est écarté, pas mis à 0."""
    total: dict[str, float] = {}
    secrets = set()
    for ligne in lignes:
        valeur = ligne.get("total_energie_soutiree_wh")
        if valeur is None:
            secrets.add(ligne["horodate"])
        else:
            total[ligne["horodate"]] = total.get(ligne["horodate"], 0) + valeur
    return sorted((h, v) for h, v in total.items() if h not in secrets)


def lignes(url: str, cache: Path) -> list[dict]:
    """Toutes les lignes d'une requête data-fair, page après page."""
    resultat = []
    while url:
        page = http.get_json(url, cache)
        resultat += page["results"]
        url = page.get("next")
    return resultat


def _agregat(src: dict, cache: Path, annee: int, secteur: str, plage: str) -> np.ndarray | None:
    url = f"{src['base']}/{src['agregats']}/lines?" + urllib.parse.urlencode({
        "code_region_eq": src["region"], "secteur_activite_eq": _SECTEURS[secteur],
        "plage_de_puissance_souscrite_eq": _PLAGES_ENEDIS[plage],
        "horodate_gte": f"{annee}-01-01T00:00:00+01:00", "horodate_lte": f"{annee}-12-31T23:30:00+01:00",
        "select": "horodate,profil,total_energie_soutiree_wh", "sort": "horodate", "size": 10000})
    serie = somme_par_horodate(lignes(url, cache))
    complete = len(serie) > 0.95 * 48 * 365 and sum(v for _, v in serie) > 0
    return forme(serie) if complete else None


def logements(src: dict, cache: Path, annee: int) -> np.ndarray:
    """Tous les logements de la région, quel que soit leur tarif."""
    serie = somme_par_horodate(lignes(f"{src['base']}/{src['petits_sites']}/lines?" + urllib.parse.urlencode({
        "code_region_eq": src["region"], "profil_starts": "RES", "plage_de_puissance_souscrite_eq": "P0: Total <= 36 kVA",
        "horodate_gte": f"{annee}-01-01T00:00:00+01:00", "horodate_lte": f"{annee}-12-31T23:30:00+01:00",
        "select": "horodate,profil,total_energie_soutiree_wh", "sort": "horodate", "size": 10000}), cache))
    if not serie:
        raise http.SourceIndisponible("Aucune courbe de logements reçue d'Enedis.")
    return forme(serie)


def _par_naf(src: dict, cache: Path, code: str, nombre: int) -> np.ndarray:
    """Moyenne des plus grandes courbes fictives d'un code NAF, chacune ramenée à la moyenne 1."""
    url = f"{src['base']}/{src['catalogue_courbes']}/lines?" + urllib.parse.urlencode({
        "profil_eq": "ent", "code_naf_eq": f"]naf-{code} kVA]", "sort": "-consommation_annuelle_en_kwh",
        "size": nombre, "select": "id"})
    ids = [ligne["id"] for ligne in http.get_json(url, cache)["results"]]
    courbes: dict[str, list] = {}
    urls = [f"{src['base']}/{src['courbes'][code]}/lines?" + urllib.parse.urlencode({
        "id_in": ",".join(ids[debut:debut + 20]), "select": "id,horodate,valeur", "sort": "horodate",
        "size": 10000}) for debut in range(0, len(ids), 20)]
    with ThreadPoolExecutor(3) as pool:  # les paquets de 20 courbes sont indépendants
        for paquet in pool.map(lambda u: lignes(u, cache), urls):
            for ligne in paquet:
                courbes.setdefault(ligne["id"], []).append((ligne["horodate"], ligne["valeur"]))
    somme: dict[str, float] = {}
    compte: dict[str, int] = {}
    for serie in courbes.values():
        moyenne = np.mean([v or 0 for _, v in serie])
        if moyenne <= 0:
            continue
        for horodate, valeur in serie:
            if valeur is not None:
                somme[horodate] = somme.get(horodate, 0) + valeur / moyenne
                compte[horodate] = compte.get(horodate, 0) + 1
    if not somme:
        raise http.SourceIndisponible(f"Aucune courbe fictive reçue pour le code NAF {code} : {url}")
    return forme(sorted((h, somme[h] / compte[h]) for h in somme))


def profil_du_fichier(fichier: Path, nombre: int) -> np.ndarray:
    """Moyenne des plus grandes courbes d'un fichier Enedis (ID;Horodate;Valeur, zippé), chacune ramenée à la moyenne 1."""
    with tempfile.TemporaryDirectory() as dossier, zipfile.ZipFile(fichier) as z, duckdb.connect() as base:
        serie = base.execute("""
            with c as (select * from read_csv(?, delim=';', header=true, columns={'id': 'VARCHAR', 'h': 'VARCHAR', 'v': 'DOUBLE'})),
                 g as (select id, avg(coalesce(v, 0)) m from c group by id having m > 0 order by sum(v) desc, id limit ?)
            select h, avg(v / m) from c join g using (id) where v is not null group by h order by h""",
                             [z.extract(z.namelist()[0], dossier), nombre]).fetchall()
    if not serie:
        raise http.SourceIndisponible(f"Aucune courbe lisible dans {fichier}")
    return forme(serie)


def _par_fichier(src: dict, cache: Path, jeu: str, nombre: int) -> np.ndarray:
    return profil_du_fichier(http.telecharger(f"{src['base']}/{jeu}/raw", cache.parent / "courbes_fictives" / f"{jeu}.zip"), nombre)


def construire(cfg: dict) -> list[str]:
    """Télécharge les courbes, calcule les jours types et les enregistre. Renvoie les plages remplacées."""
    src, annee = cfg["sources"]["enedis"], cfg["zone"]["annee"]
    cache = config.RACINE / cfg["chemins"]["brut"] / "enedis"
    nombre = cfg["charge"]["courbes_par_naf"]
    with ThreadPoolExecutor(4) as pool:
        agregats = {f"{s}:{p}": pool.submit(_agregat, src, cache, annee, s, p) for s in _SECTEURS for p in PLAGES}
        par_naf = {PAR_NAF[c[:2]]: pool.submit(_par_naf, src, cache, c, nombre) for c in src["courbes"]}
        fichiers = {k: pool.submit(_par_fichier, src, cache, jeu, nombre) for k, jeu in src["fichiers"].items()}
        foyers = {"RES": pool.submit(logements, src, cache, annee)}
        formes = {k: f.result() for k, f in (agregats | par_naf | fichiers | foyers).items() if f.result() is not None}
    remplaces = completer(formes)
    dest = _fichier_formes(cfg)
    dest.parent.mkdir(parents=True, exist_ok=True)
    http.ecrire(_fichier_remplacees(cfg), json.dumps(remplaces).encode())
    partiel = dest.with_suffix(".part.npz")
    np.savez_compressed(partiel, **formes)
    partiel.replace(dest)      # en dernier : sa présence dit que tout est prêt
    _lire_formes.cache_clear()
    return remplaces


def _fichier_formes(cfg: dict) -> Path:
    """Commun aux zones d'une même région : les courbes publiées par Enedis sont régionales."""
    return config.RACINE / cfg["chemins"]["commun"] / f"formes-{cfg['sources']['enedis']['region']}-{cfg['zone']['annee']}.npz"


def _fichier_remplacees(cfg: dict) -> Path:
    f = _fichier_formes(cfg)
    return f.with_name(f.stem.replace("formes", "remplacees") + ".json")


def remplacees(cfg: dict) -> list[str]:
    """Les plages secrètes chez Enedis, qui ont pris la courbe tertiaire."""
    if not _fichier_remplacees(cfg).exists():
        raise FileNotFoundError("Lancer d'abord l'étape « telecharger ».")
    return json.loads(_fichier_remplacees(cfg).read_text())


def charger_formes(cfg: dict | None = None) -> dict[str, np.ndarray]:
    return _lire_formes(_fichier_formes(cfg or config.charger()))


@functools.cache
def _lire_formes(fichier: Path) -> dict[str, np.ndarray]:
    if not fichier.exists():
        raise FileNotFoundError(f"Courbes types absentes : {fichier}. Lancer l'étape de préparation.")
    with np.load(fichier) as z:
        return {k: z[k] for k in z.files}
