"""Autres consommateurs autour d'une centrale : immeubles de logements et bornes de recharge publiques.

À regarder, jamais comptés d'office : un immeuble demande l'accord de chaque foyer, et la consommation
d'une borne n'est publiée nulle part."""
import hashlib
import math
import re
import urllib.parse
from collections import Counter, defaultdict

from shapely.geometry import Point

from . import config, consommateurs, courbes, http
from .consommateurs import PRECISION
from .trace import km

MEME_STATION_KM = 0.06      # la même station est souvent déclarée deux fois, par son exploitant et par sa plateforme
ABORDS_KM = 2.1
CHAMPS_BORNES = ("id_station_itinerance", "id_pdc_itinerance", "nom_station", "nom_operateur", "nom_amenageur", "telephone_operateur",
                 "adresse_station", "puissance_nominale", "consolidated_longitude", "consolidated_latitude")


def _cle(*morceaux) -> str:
    return hashlib.sha256("|".join(map(str, morceaux)).encode()).hexdigest()[:12]


def immeubles(lignes: list[dict], geocodes: dict) -> list[dict]:
    """Logements d'un même immeuble, dix au moins : Enedis ne publie rien en dessous."""
    trouves = []
    for l in lignes:
        g, mwh = geocodes.get((l["code_commune"], l["adresse"])) or {}, l.get("consommation_annuelle_totale_de_ladresse_mwh")
        if not mwh or g.get("result_type") not in PRECISION or not g.get("latitude"):
            continue
        trouves.append({"cle": _cle("immeuble", l["code_commune"], l["adresse"]), "type": "immeuble", "adresse": l["adresse"], "commune": l["nom_commune"],
                        "kwh_an": round(mwh * 1000), "logements": l["nombre_de_logements"], "lat": float(g["latitude"]), "lon": float(g["longitude"]),
                        "precision": PRECISION[g["result_type"]]})
    return trouves


def telephone(brut: str | None) -> str | None:
    chiffres = re.sub(r"\D", "", re.sub(r"^\s*(\+33|0033)", "0", brut or ""))
    return " ".join(re.findall("..", chiffres)) if re.fullmatch(r"0[1-9]\d{8}", chiffres) else None


def _place(p: dict) -> tuple[float, float] | None:
    """Certaines bornes ont leur latitude et leur longitude inversées. En France, la latitude est toujours la plus grande."""
    a, b = p.get("consolidated_longitude"), p.get("consolidated_latitude")
    return None if a is None or b is None else (min(a, b), max(a, b))


def _station(points: list[dict]) -> dict:
    """Une station, telle que son exploitant le plus complet la déclare."""
    par_operateur = defaultdict(dict)
    for p in points:
        par_operateur[p.get("nom_operateur")][p["id_pdc_itinerance"]] = p
    siens = max((list(d.values()) for d in par_operateur.values()), key=lambda l: (any(telephone(p.get("telephone_operateur")) for p in l), len(l)))
    p = siens[0]
    kw = [v / 1000 if v >= 1000 else v for v in (q.get("puissance_nominale") or 0 for q in siens)]
    nom = p.get("nom_station") or ""
    lon, lat = _place(p)
    return {"cle": _cle("borne", p["id_station_itinerance"]), "type": "borne", "nom": (p.get("nom_amenageur") if "/" in nom or not nom else nom) or "Station de recharge",
            "operateur": p.get("nom_operateur"), "tel": next((t for q in siens if (t := telephone(q.get("telephone_operateur")))), None),
            "adresse": p.get("adresse_station") or "", "points": max(len(d) for d in par_operateur.values()), "kw": round(sum(kw)), "lat": lat, "lon": lon}


def bornes(points: list[dict]) -> list[dict]:
    groupes: list[list[dict]] = []
    for p in sorted((p for p in points if _place(p)), key=lambda p: p["id_pdc_itinerance"] or ""):
        lon, lat = _place(p)
        for g in groupes:
            if math.dist(km(lon, lat, _place(g[0])), (0, 0)) < MEME_STATION_KM:
                g.append(p)
                break
        else:
            groupes.append([p])
    return [_station(g) for g in groupes]


def lire_immeubles(communes: list[str], cfg: dict) -> list[dict]:
    src, cache = cfg["sources"]["logements"], config.RACINE / cfg["chemins"]["brut"] / "logements"
    lignes = courbes.lignes(src["url"] + "?" + urllib.parse.urlencode(
        {"annee_eq": cfg["zone"]["annee"], "code_commune_in": ",".join(sorted(communes)), "size": 5000}), cache)
    lignes = [l for l in lignes if l.get("adresse")]
    return immeubles(lignes, consommateurs.geocoder(sorted({(l["code_commune"], l["adresse"]) for l in lignes}), cfg))


def lire_bornes(boite: tuple[float, float, float, float], cfg: dict) -> list[dict]:
    o, s, e, n = boite
    dans = lambda x, y: f"({x} > {o} and {x} < {e} and {y} > {s} and {y} < {n})"
    lon, lat = "consolidated_longitude", "consolidated_latitude"
    return bornes(http.get_json(cfg["sources"]["bornes"]["url"] + "?" + urllib.parse.urlencode(
        {"where": f"{dans(lon, lat)} or {dans(lat, lon)}", "select": ",".join(CHAMPS_BORNES)}), config.RACINE / cfg["chemins"]["brut"] / "bornes"))


def exporter(cfg: dict, communes: list[str], zone, origine: tuple[float, float], zone_km) -> list[dict]:
    """Ce que la page montre. zone : contour en degrés ; zone_km : le même sur la carte de l'écran."""
    marge = ABORDS_KM / 75
    o, s, e, n = zone.bounds
    boite = tuple(round(v, 3) for v in (o - marge, s - marge, e + marge, n + marge))
    abords, gardes = zone_km.buffer(ABORDS_KM), []
    for a in lire_immeubles(communes, cfg) + lire_bornes(boite, cfg):
        x, y = km(a.pop("lon"), a.pop("lat"), origine)
        if abords.contains(Point(x, y)):
            gardes.append(a | {"x": x, "y": y})
    if len({a["cle"] for a in gardes}) != len(gardes):
        raise ValueError("Deux consommateurs ont la même clé.")
    return gardes


def resume(liste: list[dict]) -> str:
    n = Counter(a["type"] for a in liste)
    return f"{n['immeuble']} immeubles, {sum(a.get('logements', 0) for a in liste)} logements, {n['borne']} stations de recharge"
