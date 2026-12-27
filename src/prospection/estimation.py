"""Consommation des établissements sans mesure : relevé DPE, sinon effectif et surface, plafonnés par Enedis."""
import json
import math
import statistics
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np
import shapely
from scipy.spatial import cKDTree

from . import config, courbes, http
from .consommateurs import Consommateur
from .localisation import l93

MINIMUM_NAF = 5  # en dessous, on prend la médiane du secteur


def secteur_de(naf2: str) -> str:
    numero = int(naf2) if naf2.isdigit() else 99
    return "AGRICULTURE" if numero <= 3 else "INDUSTRIE" if numero <= 43 else "TERTIAIRE"


@dataclass
class Ratios:
    """kWh par salarié ou par m², médian par activité, sinon par secteur."""
    naf: dict[str, float]
    secteur: dict[str, float]

    def kwh(self, naf2: str, secteur: str, taille: float) -> float | None:
        ratio = self.naf.get(naf2, self.secteur.get(secteur))
        return None if ratio is None or not taille else ratio * taille


def ratios(paires: list[tuple[str, str, float, float]]) -> Ratios:
    """paires : (naf2, secteur, effectif ou surface, kWh par an) de sites connus."""
    par_naf, par_secteur = {}, {}
    for naf2, secteur, taille, kwh in paires:
        if taille > 0 and kwh > 0:
            if naf2:
                par_naf.setdefault(naf2, []).append(kwh / taille)
            par_secteur.setdefault(secteur, []).append(kwh / taille)
    return Ratios({k: statistics.median(v) for k, v in par_naf.items() if len(v) >= MINIMUM_NAF},
                  {k: statistics.median(v) for k, v in par_secteur.items()})


def combiner(par_effectif: float | None, par_surface: float | None, q20: float, q80: float):
    """(central, bas, haut, confiance) à partir des deux méthodes, ou None si aucune ne répond."""
    valeurs = [v for v in (par_effectif, par_surface) if v]
    if not valeurs:
        return None
    central = math.prod(valeurs) ** (1 / len(valeurs))
    accord = len(valeurs) == 2 and max(valeurs) <= 3 * min(valeurs)
    return central, central * q20, central * q80, "C" if accord else "D"


def plafonner(estimes: list[Consommateur], mesures: list[Consommateur], totaux: dict[tuple[str, str], float]) -> None:
    """Mesuré + estimé ne dépasse pas le total Enedis de la commune et de l'activité (s'il est publié)."""
    mesure: dict[tuple[str, str], float] = {}
    for c in mesures:
        mesure[c.insee, c.naf2] = mesure.get((c.insee, c.naf2), 0) + c.kwh_an
    groupes: dict[tuple[str, str], list[Consommateur]] = {}
    for c in estimes:
        groupes.setdefault((c.insee, c.naf2), []).append(c)
    for cle, groupe in groupes.items():
        if cle not in totaux:
            continue
        reste = max(0.0, totaux[cle] - mesure.get(cle, 0))
        somme = sum(c.kwh_an for c in groupe)
        if somme > reste:
            facteur = reste / somme
            for c in groupe:
                c.kwh_an, c.kwh_bas, c.kwh_haut = c.kwh_an * facteur, c.kwh_bas * facteur, c.kwh_haut * facteur


def erreur_croisee(paires: list[tuple[str, str, float, float]]) -> dict:
    """Retire chaque site connu à son tour et compare l'estimation à sa mesure."""
    rapports = []
    for i, (naf2, secteur, taille, kwh) in enumerate(paires):
        estime = ratios(paires[:i] + paires[i + 1:]).kwh(naf2, secteur, taille)
        if estime:
            rapports.append(kwh / estime)
    if not rapports:
        return {"n": 0, "part_facteur_2": None, "q20": 0.5, "q80": 2.0}
    return {"n": len(rapports), "part_facteur_2": sum(0.5 <= r <= 2 for r in rapports) / len(rapports),
            "q20": float(np.quantile(rapports, 0.2)), "q80": float(np.quantile(rapports, 0.8))}


def estimer_sites(etabs: list, couverts: set[str], par_effectif: Ratios, par_surface: Ratios,
                  surfaces: dict[str, float], releves: dict[str, float], erreur: dict):
    """Établissements sans mesure -> consommateurs estimés, et le compte de ceux qu'on ne sait pas estimer."""
    regles = config.charger()["estimation"]
    consos, ecartes = [], {}

    def ecarter(raison):
        ecartes[raison] = ecartes.get(raison, 0) + 1

    for e in etabs:
        if (e.siret in couverts or e.effectif is None or e.effectif < regles["effectif_min"]
                or e.naf2 in regles["naf2_exclus"]):
            continue
        if e.lat is None or e.lon is None:
            ecarter("position inconnue")
            continue
        secteur = secteur_de(e.naf2)
        if e.siret in releves:
            central = bas = haut = releves[e.siret]
            confiance, origine = "B", "relevé électrique d'un DPE à la même adresse"
        else:
            effectif = par_effectif.kwh(e.naf2, secteur, e.effectif)
            surface = par_surface.kwh(e.naf2, secteur, surfaces.get(e.siret, 0))
            resultat = combiner(effectif, surface, erreur["q20"], erreur["q80"])
            if resultat is None:
                ecarter("aucune méthode")
                continue
            central, bas, haut, confiance = resultat
            moyens = [nom for nom, v in (("l'effectif", effectif), ("la surface", surface)) if v]
            origine = "estimée d'après " + " et ".join(moyens)
        consos.append(Consommateur(
            id="e-" + e.siret, nom=e.enseigne or e.nom, mention_nom="identifiée", naf2=e.naf2, secteur=secteur,
            insee=e.insee, adresse=e.adresse, lat=e.lat, lon=e.lon, precision="numéro" if e.numero else "rue",
            kwh_an=central, kwh_bas=bas, kwh_haut=haut, confiance=confiance, origine=origine,
            cle_courbe=courbes.cle(e.naf2, secteur, central / 1000, 1), siret=e.siret))
    return consos, ecartes


def _cache(cfg: dict, nom: str):
    return config.RACINE / cfg["chemins"]["brut"] / nom


def lire_dpe(cfg: dict) -> list[dict]:
    """DPE tertiaires du département avec un relevé d'électricité : position, surface, kWh."""
    url = cfg["sources"]["dpe"]["url"] + "?" + urllib.parse.urlencode({
        "size": 1000, "qs": f'code_departement_ban:"{cfg["zone"]["departement"]}" AND type_energie_n1:"Électricité" '
                            "AND _exists_:annee_releve_conso_energie_n1",
        "select": "type_usage_energie_n1,conso_ef_energie_n1,_geopoint,surface_utile"})
    dpe = []
    for ligne in courbes.lignes(url, _cache(cfg, "dpe")):
        usage = (ligne.get("type_usage_energie_n1") or "").lower()
        kwh, point = ligne.get("conso_ef_energie_n1"), ligne.get("_geopoint")
        if not kwh or not point or not ("tous" in usage or "inconnu" in usage or not usage):
            continue
        lat, lon = (float(x) for x in point.split(","))
        dpe.append({"lat": lat, "lon": lon, "kwh": float(kwh), "surface": ligne.get("surface_utile") or 0})
    return dpe


def releves_proches(points: dict[str, tuple[float, float]], dpe: list[dict], rayon_m: float) -> dict[str, float]:
    if not dpe or not points:
        return {}
    arbre = cKDTree([l93(d["lat"], d["lon"]) for d in dpe])
    resultat = {}
    for cle, (lat, lon) in points.items():
        voisins = arbre.query_ball_point(l93(lat, lon), rayon_m)
        if voisins:
            resultat[cle] = max(dpe[i]["kwh"] for i in voisins)
    return resultat


def rattacher(batiments: list[dict], points: dict[str, tuple[float, float]], rayon_m: float) -> dict[str, float]:
    """Pour chaque point, la surface de plancher du plus grand bâtiment non résidentiel à moins de rayon_m."""
    surfaces: dict[str, float] = {}
    if not points:
        return surfaces
    cles, positions = list(points), shapely.points([l93(lat, lon) for lat, lon in points.values()])
    for f in batiments:
        if f["properties"].get("usage_1") == "Résidentiel":
            continue
        forme = shapely.transform(shapely.from_geojson(json.dumps(f["geometry"])),
                                  lambda xy: np.array([l93(y, x) for x, y in xy[:, :2]]))
        surface = forme.area * (f["properties"].get("nombre_d_etages") or 1)
        for k in np.flatnonzero(shapely.distance(forme, positions) <= rayon_m):
            surfaces[cles[k]] = max(surfaces.get(cles[k], 0), surface)
    return surfaces


PAQUET = 25  # points par demande : l'IGN refuse (429) une demande par adresse


def _batiments_autour(points: list[tuple[float, float]], cfg: dict) -> list[dict]:
    rayon = cfg["estimation"]["rayon_releve_m"]
    filtre = " OR ".join(f"DWITHIN(geometrie,POINT({lat:.6f} {lon:.6f}),{rayon},meters)" for lat, lon in points)
    url = cfg["sources"]["batiments"]["url"] + "?" + urllib.parse.urlencode({
        "SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "TYPENAMES": "BDTOPO_V3:batiment",
        "OUTPUTFORMAT": "application/json", "SRSNAME": "EPSG:4326", "COUNT": 5000, "CQL_FILTER": filtre})
    return http.get_json(url, _cache(cfg, "batiments"))["features"]


def surfaces(points: dict[str, tuple[float, float]], cfg: dict) -> dict[str, float]:
    """Surface de plancher du bâtiment de chaque point (IGN BD TOPO)."""
    cles = sorted(points)
    paquets = [cles[k:k + PAQUET] for k in range(0, len(cles), PAQUET)]
    with ThreadPoolExecutor(3) as pool:
        recus = pool.map(lambda p: _batiments_autour([points[c] for c in p], cfg), paquets)
        resultat = {}
        for paquet, batiments in zip(paquets, recus):
            resultat |= rattacher(batiments, {c: points[c] for c in paquet}, cfg["estimation"]["rayon_releve_m"])
    return {c: v for c, v in resultat.items() if v > 20}


def lire_totaux(communes: set[str], cfg: dict) -> dict[tuple[str, str], float]:
    """Consommation totale (kWh) par commune et activité, quand Enedis la publie."""
    totaux, liste = {}, sorted(communes)
    for debut in range(0, len(liste), 50):
        url = cfg["sources"]["totaux"]["url"] + "?" + urllib.parse.urlencode({
            "annee_eq": cfg["zone"]["annee"], "code_commune_in": ",".join(liste[debut:debut + 50]), "size": 10000})
        for l in courbes.lignes(url, _cache(cfg, "totaux")):
            if l.get("conso_totale_mwh") is not None:
                cle = (l["code_commune"], l.get("code_secteur_naf2") or "")
                totaux[cle] = totaux.get(cle, 0) + l["conso_totale_mwh"] * 1000
    return totaux


def _connus(etabs: list, mesures: list[Consommateur]) -> list[tuple]:
    """Les consommateurs mesurés dont on connaît l'établissement."""
    par_siret = {e.siret: e for e in etabs}
    return [(c, par_siret[c.siret]) for c in mesures if c.siret in par_siret]


def _par_effectif(connus: list[tuple]) -> list[tuple]:
    return [(c.naf2, c.secteur, e.effectif or 0, c.kwh_an) for c, e in connus]


def ratios_effectif(etabs: list, mesures: list[Consommateur]) -> Ratios:
    """kWh par salarié et par activité, sur les sites mesurés et identifiés."""
    return ratios(_par_effectif(_connus(etabs, mesures)))


def estimer(etabs: list, couverts: set[str], mesures: list[Consommateur], communes: set[str], cfg: dict):
    """Estime les établissements des communes données. Renvoie (consommateurs, écartés, erreur croisée)."""
    regles = cfg["estimation"]
    connus = _connus(etabs, mesures)
    a_estimer = [e for e in etabs if e.insee in communes and e.siret not in couverts and e.lat is not None
                 and e.effectif is not None and e.effectif >= regles["effectif_min"]]
    points = {e.siret: (e.lat, e.lon) for e in a_estimer}
    points_connus = {c.id: (c.lat, c.lon) for c, _ in connus}
    plancher = surfaces(points | points_connus, cfg)
    dpe = lire_dpe(cfg)
    paires_effectif = _par_effectif(connus)
    paires_surface = [(c.naf2, c.secteur, plancher.get(c.id, 0), c.kwh_an) for c, _ in connus]
    paires_surface += [("", "TERTIAIRE", d["surface"], d["kwh"]) for d in dpe
                       if d["surface"] and 10 <= d["kwh"] / d["surface"] <= 1000]
    erreur = erreur_croisee([p for p in paires_effectif if p[2] > 0])
    consos, ecartes = estimer_sites(
        [e for e in etabs if e.insee in communes], couverts, ratios(paires_effectif), ratios(paires_surface),
        plancher, releves_proches(points, dpe, regles["rayon_releve_m"]), erreur)
    plafonner([c for c in consos if c.confiance != "B"], [c for c in mesures if c.insee in communes],
              lire_totaux(communes, cfg))
    return [c for c in consos if c.kwh_an > 0], ecartes, erreur
