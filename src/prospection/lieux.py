"""Noms proposés pour les consommateurs sans nom : lieux nommés par l'IGN tout près. Rien n'est confirmé ici."""
import json
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import shapely

from . import config, http
from .localisation import l93
from .trace import km

RAYON_M = 40
MAXIMUM = 2
NON_OCCUPANTS = {"Espace public", "Quartier", "Zone industrielle", "Divers commercial"}  # un endroit, pas un occupant
PAGE, PAGES = 1000, 8
CASERNE = "Caserne de pompiers"


def telecharger(cfg: dict, communes: dict[str, dict]) -> list[dict]:
    """Zones d'activité ou d'intérêt (IGN BD TOPO) autour de la zone, gardées sur le disque."""
    lats, lons = [c["lat"] for c in communes.values()], [c["lon"] for c in communes.values()]
    marge = 0.06  # environ 5 km : une commune déborde de son centre
    boite = f"{min(lons) - marge:.4f},{min(lats) - marge:.4f},{max(lons) + marge:.4f},{max(lats) + marge:.4f},CRS:84"

    def page(debut):
        question = urllib.parse.urlencode({
            "SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "OUTPUTFORMAT": "application/json",
            "TYPENAMES": "BDTOPO_V3:zone_d_activite_ou_d_interet", "SRSNAME": "EPSG:4326", "SORTBY": "cleabs",
            "COUNT": PAGE, "STARTINDEX": debut, "BBOX": boite})
        return http.get_json(f"{cfg['sources']['batiments']['url']}?{question}",
                             config.RACINE / cfg["chemins"]["brut"] / "lieux")["features"]

    with ThreadPoolExecutor(3) as pool:
        pages = list(pool.map(page, range(0, PAGE * PAGES, PAGE)))
    if len(pages[-1]) == PAGE:
        raise http.SourceIndisponible(f"Plus de {PAGE * PAGES} lieux IGN : augmenter PAGES dans lieux.py")
    return [f for p in pages for f in p]


def proposer(consos: list[dict], objets: list[dict]) -> dict[str, list[dict]]:
    """id du consommateur sans nom -> lieux nommés à 40 m au plus, du plus proche au plus lointain, deux au maximum."""
    sans_nom = [c for c in consos if c["mention_nom"] == "inconnue"]
    nommes = [f["properties"] for f in objets if _occupant(f)]
    if not sans_nom or not nommes:
        return {}
    formes = [shapely.transform(shapely.from_geojson(json.dumps(f["geometry"])),
                                lambda xy: np.array([l93(y, x) for x, y in xy[:, :2]])) for f in objets if _occupant(f)]
    arbre = shapely.STRtree(formes)
    resultat = {}
    for c in sans_nom:
        point = shapely.Point(l93(c["lat"], c["lon"]))
        proches = sorted((round(float(formes[i].distance(point))), i)
                         for i in arbre.query(point, predicate="dwithin", distance=RAYON_M))
        if proches:
            resultat[c["id"]] = [{"nom": nommes[i]["toponyme"], "nature": nommes[i]["nature"], "distance_m": d}
                                 for d, i in proches[:MAXIMUM]]
    return resultat


def court(nom: str) -> str:
    """« Centre de Secours de Montluel » : Montluel."""
    reste = re.sub(r"^(centre de (première intervention|secours)( communal| intercommunal)?|caserne de pompiers)\s*(de (?=la |l['’])|des |du |de |d['’])?", "", nom, flags=re.I)
    return reste[:1].upper() + reste[1:]


def casernes(objets: list[dict], origine) -> list[dict]:
    """Services d'incendie et de secours, départementaux ou communaux : un seul dans une boucle permet 20 km sans dérogation.
    Article L. 315-2 du code de l'énergie, et L. 722-1 du code de la sécurité intérieure pour les services locaux."""
    trouvees = {}
    for f in objets:
        p = f["properties"]
        if p.get("nature") != CASERNE:
            continue
        lieu = shapely.from_geojson(json.dumps(f["geometry"])).centroid
        x, y = km(lieu.x, lieu.y, origine)
        nom = p.get("toponyme") or CASERNE
        trouvees[(nom, x, y)] = {"nom": nom, "court": court(nom), "x": x, "y": y, "lat": round(lieu.y, 5), "lon": round(lieu.x, 5), "approx": bool(p.get("fictif"))}
    return list(trouvees.values())


def _occupant(f: dict) -> bool:
    return bool(f["properties"].get("toponyme")) and f["properties"].get("nature") not in NON_OCCUPANTS
