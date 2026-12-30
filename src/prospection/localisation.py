"""Position des centrales : le registre ne donne que la commune."""
import csv
import json
import math
import re
from pathlib import Path

import duckdb
import numpy as np
from pyproj import Transformer
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from . import config, entreprises, http
from .centrales import Centrale
from .entreprises import Etablissement, normaliser

_VERS_L93 = Transformer.from_crs("EPSG:4326", "EPSG:2154", always_xy=True)


def l93(lat: float, lon: float) -> tuple[float, float]:
    """Coordonnées Lambert 93, en mètres."""
    return _VERS_L93.transform(lon, lat)


def degres(x: float, y: float) -> tuple[float, float]:
    """Longitude et latitude d'un point Lambert 93."""
    return _VERS_L93.transform(x, y, direction="INVERSE")


# Mots des noms du registre qui décrivent le lieu ou l'installation, pas le producteur.
_GENERIQUES = {"parking", "parc", "toiture", "centrale", "solaire", "photovoltaique", "ombriere", "ombrieres",
               "bat", "batiment", "hangar", "existant", "omb", "projet", "magasin", "tennis", "nord", "sud",
               "est", "ouest", "les", "des", "sur", "saint", "ain"}

# Mots de métier : ils ne suffisent pas, seuls, à reconnaître une entreprise.
_METIERS = {"paysage", "paysages", "energie", "energies", "service", "services", "industrie", "industries",
            "transport", "transports", "logistic", "logistique", "ventilation", "etancheite", "construction",
            "constructions", "garage", "boulangerie", "groupe", "groupement", "scolaire", "ecole", "ferme",
            "elevage", "domaine", "immobilier", "distribution", "atelier", "ateliers", "system", "systems"}


PROBABLE = "position probable"      # une preuve lue par Claude, à confirmer : donnees/reperes.csv
TOIT_PRIS_M = 100


def mots_utiles(nom: str, commune: str = "") -> list[str]:
    """Mots qui désignent le producteur dans « PARKING STVA AMBERIEU » ou « SAS DUPONT - 01150 »."""
    ignores = _GENERIQUES | set(normaliser(commune).split())
    mots = normaliser(re.sub(r"\s*-\s*\d{5}.*$", "", nom or "")).split()
    return [m for m in mots if len(m) > 2 and m not in ignores and not any(c.isdigit() for c in m)]


def _par_nom(centrale: Centrale, candidats: list[Etablissement]) -> Etablissement | None:
    voulu = set(mots_utiles(centrale.nom, centrale.commune))
    if not voulu:
        return None
    trouves = []
    for e in candidats:
        for nom in (e.nom, e.enseigne):
            mots = set(mots_utiles(nom, centrale.commune))
            if (mots & voulu) - _METIERS and (mots <= voulu or voulu <= mots) and e.lat is not None:
                trouves.append((len(mots & voulu), e))
                break
    if not trouves:
        return None
    meilleur = max(score for score, _ in trouves)
    meilleurs = [e for score, e in trouves if score == meilleur]
    # Une même entreprise avec deux SIRET au même endroit n'est pas une ambiguïté.
    return meilleurs[0] if len({(normaliser(e.nom), e.lat, e.lon) for e in meilleurs}) == 1 else None


def _compatible(centrale: Centrale, toit: dict) -> bool:
    # Des panneaux vus sur les photos plus d'un an avant la mise en service sont une autre installation.
    vu = toit.get("first_seen")
    if vu and centrale.date_service and vu < centrale.date_service.year - 1:
        return False
    return toit["insee"] == centrale.insee and 0.7 <= toit["kwp"] / centrale.kw <= 1.5


def regrouper(detections: list[dict], distance_m: float) -> list[dict]:
    """Réunit les champs de panneaux proches les uns des autres : une centrale en compte souvent plusieurs."""
    if not detections:
        return []
    points = np.array([l93(d["lat"], d["lon"]) for d in detections])
    paires = cKDTree(points).query_pairs(distance_m, output_type="ndarray")
    n = len(detections)
    _, groupes = connected_components(
        coo_matrix((np.ones(len(paires)), (paires[:, 0], paires[:, 1])), shape=(n, n)), directed=False)
    membres: dict[int, list[dict]] = {}
    for detection, groupe in zip(detections, groupes):
        membres.setdefault(groupe, []).append(detection)
    sites = []
    for champs in membres.values():
        kwp = sum(c["kwp"] for c in champs)
        moyenne = lambda cle: sum(c[cle] * c["kwp"] for c in champs) / kwp
        orientes = [c for c in champs if not math.isnan(_ou(c["tilt"], math.nan))]
        poids = sum(c["kwp"] for c in orientes)
        tilt = sum(c["tilt"] * c["kwp"] for c in orientes) / poids if poids else math.nan
        caps = [(math.radians(c["azimuth"]), c["kwp"]) for c in champs
                if not math.isnan(_ou(c["azimuth"], math.nan))]
        azimut = (math.degrees(math.atan2(sum(math.sin(a) * w for a, w in caps),
                                          sum(math.cos(a) * w for a, w in caps))) % 360) if caps else math.nan
        dates = [c["first_seen"] for c in champs if c.get("first_seen")]
        sites.append({"insee": max(champs, key=lambda c: c["kwp"])["insee"], "kwp": kwp, "lat": moyenne("lat"),
                      "lon": moyenne("lon"), "tilt": tilt, "azimuth": azimut,
                      "first_seen": min(dates) if dates else None})
    return sites


def candidats_par_nom(centrales: list[Centrale], cfg: dict) -> dict[str, list[Etablissement]]:
    """Pour chaque centrale nommée, les établissements de sa commune qui répondent à son nom."""
    resultat = {}
    for c in centrales:
        mots = mots_utiles(c.nom, c.commune)
        if not mots:
            continue
        trouves = entreprises.chercher(" ".join(mots), c.insee, cfg)
        if not trouves and len(mots) > 1:
            trouves = entreprises.chercher(max(mots, key=len), c.insee, cfg)
        resultat[c.id] = trouves
    return resultat


def _ou(valeur, defaut: float) -> float:
    return defaut if valeur is None or math.isnan(valeur) else float(valeur)


def localiser(centrales: list[Centrale], candidats: dict[str, list[Etablissement]], toits: list[dict],
              communes: dict, corrections: dict[str, tuple[float, float] | None], probables: dict[str, tuple[float, float]] = {}) -> None:
    """Place chaque centrale : à la main, sinon à sa position probable, sinon par son nom, sinon sur un toit détecté, sinon à la commune."""
    restantes = []
    for c in centrales:
        if corrections.get(c.id):
            c.lat, c.lon = corrections[c.id]
            c.localisation = "placée à la main"
        elif c.id in probables:
            c.lat, c.lon = probables[c.id]
            c.localisation = PROBABLE
        elif c.id not in corrections and (etab := _par_nom(c, candidats.get(c.id, []))):
            c.lat, c.lon, c.localisation = etab.lat, etab.lon, "nom retrouvé"
        else:
            restantes.append(c)
    pris = [l93(c.lat, c.lon) for c in centrales if c.localisation == PROBABLE]
    libres = [i for i, t in enumerate(toits) if all(math.dist(l93(t["lat"], t["lon"]), p) > TOIT_PRIS_M for p in pris)]
    while True:
        options = {c.id: [i for i in libres if _compatible(c, toits[i])] for c in restantes}
        seuls = [ids[0] for ids in options.values() if len(ids) == 1]
        prises = [c for c in restantes if len(options[c.id]) == 1 and seuls.count(options[c.id][0]) == 1]
        if not prises:
            break
        for c in prises:
            toit = toits[options[c.id][0]]
            c.lat, c.lon, c.localisation = toit["lat"], toit["lon"], "toit détecté"
            c.inclinaison, c.azimut = _ou(toit["tilt"], 30.0), _ou(toit["azimuth"], 180.0)
            libres.remove(options[c.id][0])
        restantes = [c for c in restantes if c not in prises]
    for c in restantes:
        commune = communes[c.insee]
        c.lat, c.lon, c.localisation = commune["lat"], commune["lon"], "à localiser"


def lire_corrections(chemin: Path) -> dict[str, tuple[float, float] | None]:
    """Positions données à la main. Sans coordonnées : l'adresse trouvée par le nom est refusée."""
    if not Path(chemin).exists():
        return {}
    with open(chemin, newline="", encoding="utf-8") as f:
        return {l["id_centrale"]: (float(l["lat"]), float(l["lon"])) if l["lat"] else None for l in csv.DictReader(f)}


def voisines(zone: dict, autres: dict, km: float) -> dict:
    """Communes hors zone dont le centre est à moins de km d'un centre de commune de la zone."""
    centres = [l93(c["lat"], c["lon"]) for c in zone.values()]
    return {insee: c for insee, c in autres.items()
            if insee not in zone and min(math.dist(l93(c["lat"], c["lon"]), p) for p in centres) < km * 1000}


def cadre(points: list[tuple[float, float]], marge: float) -> tuple[float, float, float, float]:
    """Ouest, sud, est, nord autour de points (lon, lat), au centième de degré, arrondi vers l'extérieur."""
    lons, lats = zip(*points)
    bas = lambda v: math.floor(round((v - marge) * 100, 6)) / 100
    haut = lambda v: math.ceil(round((v + marge) * 100, 6)) / 100
    return bas(min(lons)), bas(min(lats)), haut(max(lons)), haut(max(lats))


def communes_zone(cfg: dict) -> dict[str, dict]:
    """Communes de l'EPCI et communes proches : insee -> nom, lat, lon, population, epci (bool)."""
    geo = cfg["sources"]["geo"]
    cache = config.RACINE / cfg["chemins"]["brut"] / "geo"
    champs = "?fields=code,nom,centre,population&format=json"

    def lire(url, epci):
        return {c["code"]: {"nom": c["nom"], "lon": c["centre"]["coordinates"][0],
                            "lat": c["centre"]["coordinates"][1], "population": c.get("population", 0),
                            "epci": epci}
                for c in http.get_json(url, cache)}

    zone = lire(f"{geo['base']}/epcis/{cfg['zone']['epci']}/communes{champs}", True)
    autres = {}
    for departement in cfg["zone"]["departements_voisins"]:
        autres |= lire(f"{geo['base']}/departements/{departement}/communes{champs}", False)
    return zone | voisines(zone, autres, geo["voisinage_km"])


def lire_toits(cfg: dict) -> list[dict]:
    """Sites de panneaux détectés sur les toits et parkings du département (OpenPVMapper), gardés en cache."""
    src = cfg["sources"]["toits"]
    brut = config.RACINE / cfg["chemins"]["brut"]
    cache = brut / f"panneaux_{cfg['zone']['departement']}.json"
    if not cache.exists():
        base = duckdb.connect()
        base.execute(f"SET extension_directory='{brut / 'duckdb_ext'}'")
        base.execute("SET enable_progress_bar=false")
        try:
            lignes = base.execute(
                "SELECT insee, coalesce(nullif(kWp, 'nan'::float), surface / ?), centroid_lat, centroid_lon, tilt, "
                "azimuth, first_seen FROM read_parquet(?) WHERE dpt = ? AND validated IS DISTINCT FROM false",
                [float(src["m2_par_kwc"]), src["url"], cfg["zone"]["departement"]]).fetchall()
        except duckdb.Error as erreur:
            raise http.SourceIndisponible(f"Base des toits illisible : {src['url']} ({erreur})") from erreur
        champs = ("insee", "kwp", "lat", "lon", "tilt", "azimuth", "first_seen")
        cache.parent.mkdir(parents=True, exist_ok=True)
        partiel = cache.with_suffix(".part")
        partiel.write_text(json.dumps([dict(zip(champs, l)) for l in lignes if l[1] and l[1] > 0]))
        partiel.replace(cache)
    detections = [d | {k: math.nan if d[k] is None else d[k] for k in ("tilt", "azimuth")}
                  for d in json.loads(cache.read_text())]
    return [s for s in regrouper(detections, src["regroupement_m"]) if s["kwp"] >= 25]
