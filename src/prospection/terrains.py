"""Où une centrale pourrait venir un jour : document-cadre de l'Ain, friches, grands parkings.

À regarder seulement. Rien ici ne dit qu'un terrain est autorisé, et aucun propriétaire n'est exporté."""
import csv
import json
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, NamedTuple

import numpy as np
import shapely

from . import config, http, trace
from .localisation import l93

SURFACE_DOUTEUSE_M2 = 1_000_000      # 100 ha : une friche plus grande est sans doute une erreur de saisie
GRAND_PARKING_M2 = 10_000


class Parcelle(NamedTuple):
    insee: str
    section: str
    numero: str
    surface_m2: int


# Lecture

def lire_document_cadre(texte: str) -> list[Parcelle]:
    """Annexe de l'arrêté, en deux colonnes : code INSEE, section, numéro, surface."""
    motif = r"(\d{5})\s+([A-Z]{1,2}|\d[A-Z])\s+(\d{1,4})\s+(\d+)(?=\s|$)"
    return [Parcelle(i, s, n, int(m2)) for i, s, n, m2 in re.findall(motif, texte)]


def ecrire_csv(chemin: Path, parcelles: list[Parcelle]) -> None:
    with chemin.open("w", newline="", encoding="utf-8") as f:
        ecrire = csv.writer(f, lineterminator="\n")
        ecrire.writerow(Parcelle._fields)
        ecrire.writerows(sorted(parcelles))


def lire_csv(chemin: Path) -> list[Parcelle]:
    with chemin.open(encoding="utf-8") as f:
        return [Parcelle(l["insee"], l["section"], l["numero"], int(l["surface_m2"])) for l in csv.DictReader(f)]


def choisir(objets: list[dict], surface_m2: int):
    """Une commune fusionnée peut avoir plusieurs parcelles du même numéro : la surface départage."""
    if len(objets) == 1:
        return objets[0]["geometry"]
    return next((o["geometry"] for o in objets if o["properties"].get("contenance") == surface_m2), None)


def cadastre(p: Parcelle, cfg: dict) -> dict | None:
    """Contour de la parcelle, ou None si le cadastre ne la connaît plus."""
    question = urllib.parse.urlencode({"code_insee": p.insee, "section": p.section.zfill(2), "numero": p.numero.zfill(4)})
    objets = http.get_json(f"{cfg['sources']['cadastre']['url']}?{question}",
                           config.RACINE / cfg["chemins"]["brut"] / "cadastre")["features"]
    return choisir(objets, p.surface_m2)


# Mise en forme

def en_metres(forme):
    return shapely.transform(forme, lambda points: np.array([l93(y, x) for x, y in points]))


def _forme(geometrie: dict):
    return shapely.make_valid(shapely.force_2d(shapely.from_geojson(json.dumps(geometrie))))


def _polygones(forme) -> list:
    return [p for p in shapely.get_parts(forme) if p.geom_type == "Polygon"] or \
           [q for p in shapely.get_parts(forme) for q in shapely.get_parts(p) if q.geom_type == "Polygon"]


def _objet(sorte: str, nom: str, commune: str, surface: int | None, statut: str, origine, forme, vu: str | None = None,
           alertes: list[str] | None = None) -> dict:
    """forme : en longitude et latitude, un point ou des surfaces."""
    centre = forme if forme.geom_type == "Point" else shapely.point_on_surface(forme)
    x, y = trace.km(centre.x, centre.y, origine)
    d = "" if forme.geom_type == "Point" else "".join(trace.trace(p.exterior.coords, origine, True) for p in _polygones(forme))
    return {"type": sorte, "nom": nom, "commune": commune, "surface_m2": surface, "statut": statut, "vu": vu,
            "alertes": alertes or [], "lon": round(centre.x, 5), "lat": round(centre.y, 5), "x": x, "y": y, "d": d}


def regrouper(parcelles: list[tuple], distance_m: float) -> list[list[tuple]]:
    """Parcelles d'une même commune à moins de distance_m l'une de l'autre : un seul terrain. Contours en mètres."""
    par_commune: dict[str, list[tuple]] = {}
    for p, contour in parcelles:
        par_commune.setdefault(p.insee, []).append((p, contour))
    groupes = []
    for membres in par_commune.values():
        larges = [c.buffer(distance_m / 2) for _, c in membres]
        reperes = [shapely.point_on_surface(large) for large in larges]
        for tache in shapely.get_parts(shapely.union_all(larges)):
            groupes.append([m for m, repere in zip(membres, reperes) if tache.intersects(repere)])
    return groupes


def document_cadre(parcelles: list[Parcelle], zone: dict[str, str], origine, contour: Callable[[Parcelle], dict | None],
                   distance_m: float = 20) -> tuple[list[dict], list[Parcelle]]:
    """zone : code INSEE -> nom. Rend les terrains et les parcelles que le cadastre ne connaît pas."""
    ici = [p for p in parcelles if p.insee in zone]
    with ThreadPoolExecutor(6) as pool:
        trouves = list(zip(ici, pool.map(contour, ici)))
    formes = {p: _forme(g) for p, g in trouves if g}
    objets = []
    for groupe in regrouper([(p, en_metres(f)) for p, f in formes.items()], distance_m):
        membres = [p for p, _ in groupe]
        n = len(membres)
        objets.append(_objet("cadre", "Terrain du document-cadre", zone[membres[0].insee], sum(p.surface_m2 for p in membres),
                             f"{n} parcelle{'s' if n > 1 else ''} : " + ", ".join(f"{p.section} {p.numero}" for p in membres[:6])
                             + ("…" if n > 6 else ""), origine, shapely.union_all([formes[p] for p in membres])))
    return sorted(objets, key=lambda o: -o["surface_m2"]), [p for p, g in trouves if not g]


LIEUX = re.compile(r"(anciens?|anciennes?|premier site|décharge|carrière|incinérateur|auberge|école|ecole|ilot|îlot|usine|abattoir|gare|moulin|caserne)\b", re.IGNORECASE)


def _nom_de_friche(l: dict, commune: str) -> str:
    """Le nom saisi est parfois celui du propriétaire : on ne le garde que s'il commence par un mot de lieu et ne reprend rien du propriétaire."""
    nom, genre = l["site_nom"].strip(), l["site_type"]
    mots = lambda t: {m for m in re.findall(r"\w{4,}", t.lower())}
    decrit = LIEUX.match(nom) and not mots(nom) & (mots(l["proprio_nom"]) - mots(commune))
    if decrit and l["proprio_personne"] == "personne morale":
        return nom[0].upper() + nom[1:]
    return genre[0].upper() + genre[1:] if genre.startswith("friche") else "Friche"


STATUTS = {"friche sans projet": "Sans projet connu", "friche avec projet": "Un projet existe déjà",
           "friche potentielle": "Friche possible, à confirmer"}


def friches(lignes: list[dict], zone: dict[str, str], origine) -> tuple[list[dict], int]:
    """Friches de Cartofriches encore disponibles. Rend aussi le nombre de friches sans position."""
    objets, sans_position = [], 0
    for l in lignes:
        if l["comm_insee"] not in zone or l["site_statut"] not in STATUTS:
            continue
        if not l["geompoint"].startswith("POINT"):
            sans_position += 1
            continue
        surface = int(float(l["unite_fonciere_surface"])) if l["unite_fonciere_surface"] not in ("", "NA") else None
        alertes = []
        if surface and surface > SURFACE_DOUTEUSE_M2:
            alertes.append("Surface à vérifier : elle paraît trop grande pour une friche.")
        if l["sol_pollution_existe"] == "pollution avérée":
            alertes.append("Pollution avérée du sol.")
        vu = next((l[k] for k in ("site_actu_date", "site_identif_date") if l[k] not in ("", "NA")), None)
        objets.append(_objet("friche", _nom_de_friche(l, zone[l["comm_insee"]]), zone[l["comm_insee"]], surface, STATUTS[l["site_statut"]], origine,
                             shapely.from_wkt(l["geompoint"]), vu, alertes))
    return sorted(objets, key=lambda o: -(o["surface_m2"] or 0)), sans_position


def parkings(objets: list[dict], communes: dict, origine, surface_min: float) -> list[dict]:
    """communes : nom -> contour, en longitude et latitude."""
    resultat = []
    for o in objets:
        forme = _forme(o["geometry"])
        milieu = shapely.point_on_surface(forme)
        commune = next((nom for nom, contour in communes.items() if contour.covers(milieu)), None)
        surface = round(en_metres(forme).area)
        if commune and surface > surface_min:
            alertes = ["Plus de 10 000 m² : obligation d'ombrières solaires possible, à vérifier au cas par cas."] \
                if surface > GRAND_PARKING_M2 else []
            resultat.append(_objet("parking", (o["properties"].get("toponyme") or "Parking"), commune, surface,
                                   "Ombrières possibles, à étudier", origine, forme, None, alertes))
    return sorted(resultat, key=lambda o: -o["surface_m2"])


# Téléchargement

def _parkings_ign(cfg: dict, boite: tuple[float, float, float, float]) -> list[dict]:
    question = lambda debut: urllib.parse.urlencode({
        "SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "OUTPUTFORMAT": "application/json",
        "TYPENAMES": "BDTOPO_V3:equipement_de_transport", "SRSNAME": "EPSG:4326", "SORTBY": "cleabs", "COUNT": 1000,
        "STARTINDEX": debut, "BBOX": ",".join(f"{v:.4f}" for v in boite) + ",CRS:84"})
    objets, debut = [], 0
    while True:
        page = http.get_json(f"{cfg['sources']['batiments']['url']}?{question(debut)}",
                             config.RACINE / cfg["chemins"]["brut"] / "parkings")["features"]
        objets += page
        if len(page) < 1000:
            return [o for o in objets if o["properties"].get("nature") == "Parking"]
        debut += 1000


def exporter(cfg: dict, communes: list[dict], origine) -> dict:
    """communes : telles que geo.api.gouv.fr les donne, avec code, nom et contour."""
    zone = {c["code"]: c["nom"] for c in communes}
    contours = {c["nom"]: _forme(c["contour"]) for c in communes}
    sources = dict(cfg["sources"]["terrains"])
    annexe = config.RACINE / "donnees" / f"document-cadre-{cfg['zone']['departement']}.csv"
    if not annexe.exists():
        sources.pop("cadre")
        print(f"Document-cadre du département {cfg['zone']['departement']} absent : ces terrains ne sont pas montrés.")
    cadre, introuvables = document_cadre(lire_csv(annexe) if annexe.exists() else [], zone, origine, lambda p: cadastre(p, cfg))
    fichier = http.telecharger(sources["friche"]["fichier"], config.RACINE / cfg["chemins"]["brut"] / "friches"
                               / sources["friche"]["fichier"].split("/")[-2] / "friches.csv")
    with fichier.open(encoding="utf-8") as f:
        liste, sans_position = friches(list(csv.DictReader(f, delimiter=";")), zone, origine)
    grands = parkings(_parkings_ign(cfg, shapely.union_all(list(contours.values())).bounds), contours, origine,
                      cfg["terrains"]["parking_min_m2"])
    manques = {"cadre": len(introuvables), "friche": sans_position, "parking": 0}
    return {"sources": {k: {"nom": s["nom"], "date": s["date"], "url": s["url"], "manquants": manques[k]}
                        for k, s in sources.items()}, "objets": cadre + liste + grands}
