"""La photo aérienne de l'IGN, découpée en dalles : une page Claude ne peut charger aucune image d'un autre site."""
import json
import math
import shutil
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import shape

from . import config, http, trace
from .localisation import l93


def dalles(zone, origine: tuple[float, float], pas_km: float) -> list[dict]:
    """Carrés de pas_km, bord à bord, qui touchent la zone (en longitude et latitude)."""
    en_km = shapely.transform(zone, lambda points: [trace.km(x, y, origine) for x, y in points])
    x0, y0, x1, y1 = en_km.bounds
    resultat = []
    for ligne in range(math.floor(y0 / pas_km), math.ceil(y1 / pas_km)):
        for colonne in range(math.floor(x0 / pas_km), math.ceil(x1 / pas_km)):
            x, y = colonne * pas_km, ligne * pas_km
            if en_km.intersects(shapely.box(x, y, x + pas_km, y + pas_km)):
                resultat.append({"fichier": f"{colonne}_{ligne}.jpg", "x0": x, "y0": y, "x1": x + pas_km, "y1": y + pas_km})
    return resultat


def cadre(d: dict, origine: tuple[float, float]) -> tuple[float, float, float, float]:
    """Ouest, sud, est, nord."""
    ouest, nord = trace.degres(d["x0"], d["y0"], origine)
    est, sud = trace.degres(d["x1"], d["y1"], origine)
    return ouest, sud, est, nord


def adresse(d: dict, origine: tuple[float, float], m_par_pixel: float, source: dict) -> str:
    cote = round((d["x1"] - d["x0"]) * 1000 / m_par_pixel)
    return source["url"] + "?" + urllib.parse.urlencode({
        "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap", "LAYERS": source["couche"], "STYLES": "",
        "FORMAT": "image/jpeg", "CRS": "CRS:84", "BBOX": ",".join(f"{v:.6f}" for v in cadre(d, origine)),
        "WIDTH": cote, "HEIGHT": cote})


def cle(source: dict, origine: tuple[float, float]) -> str:
    """Dossier du cache : une autre photo, une autre zone ou une autre finesse ne reprend pas ces images."""
    return f"{source['couche']}_{origine[0]:.4f}_{origine[1]:.4f}_{source['dalle_km']}_{source['m_par_pixel']}"


def utiles(liste: list[dict], points_km: list[tuple[float, float]]) -> list[dict]:
    """Les carrés qui contiennent au moins un point : un toit assez grand, une détection."""
    if not liste:
        return []
    pas = liste[0]["x1"] - liste[0]["x0"]
    dedans = {(math.floor(x / pas), math.floor(y / pas)) for x, y in points_km}
    return [d for d in liste if (round(d["x0"] / pas), round(d["y0"] / pas)) in dedans]


def par_commune(liste: list[dict], communes_km: dict[str, object]) -> dict[str, list[str]]:
    """Les carrés à charger quand on ouvre une commune."""
    boites = [(d["fichier"], shapely.box(d["x0"], d["y0"], d["x1"], d["y1"])) for d in liste]
    return {nom: [f for f, b in boites if shapely.intersection(b, forme).area > 0] for nom, forme in communes_km.items()}


OCTETS_PAR_PIXEL_MIN = 0.03      # une image blanche pèse 0,016 octet par pixel, une vraie photo 0,1 à 0,2


def livrer(source: dict, liste: list[dict], origine: tuple[float, float], cache: Path, dossier: Path) -> tuple[list[dict], list[dict]]:
    """Télécharge les dalles qui manquent, quatre à la fois, et les pose dans dossier. Rend les dalles livrées, puis les vides."""
    def prendre(d):
        image = http.telecharger(adresse(d, origine, source["m_par_pixel"], source), cache / d["fichier"])
        if image.read_bytes()[:2] != b"\xff\xd8":
            image.unlink()
            raise http.SourceIndisponible(f"La photo IGN {d['fichier']} n'est pas une image.")
        return image

    with ThreadPoolExecutor(4) as pool:
        images = list(pool.map(prendre, liste))
    pixels = (source["dalle_km"] * 1000 / source["m_par_pixel"]) ** 2
    pleine = [i.stat().st_size >= pixels * OCTETS_PAR_PIXEL_MIN for i in images]
    dossier.mkdir(parents=True, exist_ok=True)
    for image, ok in zip(images, pleine):
        if ok:
            shutil.copyfile(image, dossier / image.name)
    voulues = {d["fichier"] for d, ok in zip(liste, pleine) if ok}
    for vieille in dossier.glob("*.jpg"):
        if vieille.name not in voulues:
            vieille.unlink()
    return [d for d in liste if d["fichier"] in voulues], [d for d in liste if d["fichier"] not in voulues]


def exporter(cfg: dict, zone, origine: tuple[float, float], dossier: Path) -> dict:
    """La photo de toute la zone, à 5 m par point."""
    source = cfg["sources"]["photo"]
    cache = config.RACINE / cfg["chemins"]["brut"] / "fonds" / cle(source, origine)
    livrees, _ = livrer(source, dalles(zone, origine, source["dalle_km"]), origine, cache, dossier)
    return {"credit": source["credit"], "dalles": livrees}


def grands_toits(communes: list[dict], cfg: dict) -> list[tuple[float, float]]:
    """Longitude et latitude des bâtiments d'au moins toit_min_m2, d'après la BD TOPO de l'IGN."""
    def lire(c):
        cache = config.RACINE / cfg["chemins"]["brut"] / "toits" / f"{c['code']}.json"
        if not cache.exists():
            forme, trouves, debut = shape(c["contour"]), [], 0
            while True:
                page = json.loads(http.lire(cfg["sources"]["batiments"]["url"] + "?" + urllib.parse.urlencode({
                    "SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "TYPENAMES": "BDTOPO_V3:batiment",
                    "SRSNAME": "EPSG:4326", "OUTPUTFORMAT": "application/json", "SORTBY": "cleabs", "COUNT": 5000,
                    "STARTINDEX": debut, "BBOX": ",".join(map(str, forme.bounds)) + ",EPSG:4326"})))["features"]
                for b in page:
                    toit = shape(b["geometry"])
                    if forme.contains(toit.centroid):
                        m2 = shapely.transform(toit, lambda p: np.array([l93(y, x) for x, y in p])).area
                        trouves.append([round(m2), round(toit.centroid.x, 6), round(toit.centroid.y, 6)])
                if len(page) < 5000:
                    break
                debut += 5000
            http.ecrire(cache, json.dumps(trouves).encode())
        return json.loads(cache.read_bytes())

    with ThreadPoolExecutor(4) as pool:
        return [(lon, lat) for toits in pool.map(lire, communes) for m2, lon, lat in toits
                if m2 >= cfg["sources"]["photo_detail"]["toit_min_m2"]]


def exporter_detail(cfg: dict, communes: list[dict], points: list[tuple[float, float]], origine: tuple[float, float],
                    dossier: Path) -> tuple[dict, list[str]]:
    """La photo récente à 1 m par point, là où une centrale peut être. Rend aussi les communes où il manque une image."""
    source = cfg["sources"]["photo_detail"]
    en_km = {c["nom"]: shapely.transform(shape(c["contour"]), lambda p: [trace.km(x, y, origine) for x, y in p]) for c in communes}
    toutes = dalles(shapely.union_all([shape(c["contour"]) for c in communes]), origine, source["dalle_km"])
    voulues = utiles(toutes, [trace.km(x, y, origine) for x, y in [*grands_toits(communes, cfg), *points]])
    cache = config.RACINE / cfg["chemins"]["brut"] / "fonds" / cle(source, origine)
    livrees, vides = livrer(source, voulues, origine, cache, dossier)
    manque = [nom for nom, l in par_commune(vides, en_km).items() if l]
    return {"credit": source["credit"], "edition": source["edition"], "communes": par_commune(livrees, en_km),
            "dalles": livrees}, manque
