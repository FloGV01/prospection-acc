"""Où peut être une centrale dont on ne connaît que la commune : des emplacements possibles, classés, jamais attribués.

Trois sources : les toits vus sur photo (OpenPVMapper), les surfaces vues par satellite ou dessinées sur
OpenStreetMap (earthpv), et les repères montrés à Florent. Un indice n'est pas une preuve : lui seul confirme."""
import csv
import json
import math
from pathlib import Path

import duckdb
from shapely.geometry import Point

from . import config, http
from .centrales import Centrale
from .localisation import l93

SURETES = ("sûr", "probable")
VUES = {"toit": "sur photo", "satellite": "par satellite", "osm": "sur OpenStreetMap"}
SEULES = {"toit": "Panneaux vus sur photo", "satellite": "Surface vue par satellite", "osm": "Dessiné sur OpenStreetMap"}


def lire_earthpv(cfg: dict, boite: tuple[float, float, float, float]) -> list[dict]:
    """Surfaces solaires du fichier public earthpv dans un cadre (ouest, sud, est, nord), gardées en cache."""
    src = cfg["sources"]["earthpv"]
    brut = config.RACINE / cfg["chemins"]["brut"]
    cache = brut / f"earthpv_{src['date']}_{'_'.join(map(str, boite))}.json"
    if not cache.exists():
        base = duckdb.connect()
        base.execute(f"SET extension_directory='{brut / 'duckdb_ext'}'")
        base.execute("SET enable_progress_bar=false")
        ouest, sud, est, nord = boite
        try:
            base.execute("INSTALL httpfs")
            base.execute("LOAD httpfs")
            lignes = base.execute(
                "SELECT source, area_m2, (bbox.xmin + bbox.xmax) / 2, (bbox.ymin + bbox.ymax) / 2 FROM read_parquet(?) "
                "WHERE bbox.xmin BETWEEN ? AND ? AND bbox.ymin BETWEEN ? AND ? AND area_m2 >= ?",
                [src["url"], ouest, est, sud, nord, src["surface_min_m2"]]).fetchall()
        except duckdb.Error as erreur:
            raise http.SourceIndisponible(f"Base earthpv illisible : {src['url']} ({erreur})") from erreur
        partiel = cache.with_suffix(".part")
        partiel.write_text(json.dumps([dict(zip(("source", "m2", "lon", "lat"), l)) for l in lignes]))
        partiel.replace(cache)
    return json.loads(cache.read_text())


def satellites(surfaces: list[dict], contours: dict[str, object], kwc_par_m2: float) -> list[dict]:
    """Les surfaces earthpv, rattachées à leur commune (code INSEE -> contour)."""
    sites = []
    for s in surfaces:
        ici = next((insee for insee, forme in contours.items() if forme.contains(Point(s["lon"], s["lat"]))), None)
        if ici:
            source = "osm" if s["source"] == "osm" else "satellite"
            sites.append({"insee": ici, "lat": round(s["lat"], 6), "lon": round(s["lon"], 6), "sources": [source], "vu": None,
                          "kwc": {source: s["m2"] * kwc_par_m2}, "rayon_m": math.sqrt(s["m2"]) / 2})
    return sites


def toits(sites: list[dict]) -> list[dict]:
    """Les sites de localisation.lire_toits, dans la forme commune."""
    return [{"insee": s["insee"], "lat": round(s["lat"], 6), "lon": round(s["lon"], 6), "sources": ["toit"], "kwc": {"toit": s["kwp"]},
             "vu": s["first_seen"]} for s in sites]


def _ecart(a: dict, b: dict) -> float:
    return math.dist(l93(a["lat"], a["lon"]), l93(b["lat"], b["lon"]))


def reunir(sites: list[dict], autres: list[dict], meme_site_m: float) -> list[dict]:
    """Ajoute les autres aux sites. Un même endroit vu deux fois donne une ligne, avec les deux sources."""
    tous = [s | {"sources": list(s["sources"]), "kwc": dict(s["kwc"])} for s in sites]
    for a in sorted(autres, key=lambda a: -max(a["kwc"].values())):
        proches = [(e, i) for i, s in enumerate(tous) if s["insee"] == a["insee"]
                   and (e := _ecart(s, a)) < max(meme_site_m, a.get("rayon_m", 0), s.get("rayon_m", 0))]
        if not proches:
            tous.append(a | {"sources": list(a["sources"]), "kwc": dict(a["kwc"])})
            continue
        s = tous[min(proches)[1]]
        for source in a["sources"]:
            s["kwc"][source] = max(s["kwc"].get(source, 0), a["kwc"][source])      # deux morceaux ou deux relevés : le plus grand
            if source not in s["sources"]:
                s["sources"].append(source)
        s["vu"] = s["vu"] or a["vu"]
    return tous


def lire_reperes(chemin: Path) -> list[dict]:
    """Positions trouvées sur la photo et dans les sources publiques, avec leur preuve : proposées en premier, toujours à confirmer."""
    if not Path(chemin).exists():
        return []
    with open(chemin, newline="", encoding="utf-8") as f:
        lignes = [l | {"lat": float(l["lat"]), "lon": float(l["lon"])} for l in csv.DictReader(f)]
    if faux := [l["id_centrale"] for l in lignes if l["surete"] not in SURETES]:
        raise ValueError(f"{chemin} : sûreté attendue {' ou '.join(SURETES)}, à corriger pour {', '.join(faux)}")
    return lignes


def _environ(kwc: float) -> str:
    pas = 100 if kwc >= 1000 else 10
    return f"{round(kwc / pas) * pas:,}".replace(",", " ")


def _raison(site: dict, kwc: float) -> str:
    sources = site["sources"]
    vu = lambda s: f" dès {site['vu']}" if s == "toit" and site["vu"] else ""
    if len(sources) == 1:
        debut = SEULES[sources[0]] + vu(sources[0])
    else:
        *debuts, fin = [VUES[s] + vu(s) for s in sources]
        debut = f"Vu {', '.join(debuts)} et {fin}"
    return f"{debut}, environ {_environ(kwc)} kWc"


def proposer(centrale: Centrale, sites: list[dict], prises: list[dict], reperes: list[dict], regles: dict,
             declarees: list[dict] = ()) -> list[dict]:
    """Emplacements possibles : les repères, puis les panneaux vus là où un nom correspond, les autres panneaux libres (la taille
    la plus proche en tête), les noms seuls (declarees.pistes), et les panneaux déjà attribués."""
    distance = lambda kwc: abs(math.log(kwc / centrale.kw))
    trop_tot = lambda s: bool(s["vu"] and centrale.date_service and s["vu"] < centrale.date_service.year - 1)
    trouves, vus, dites, seules = [], [], set(), 0
    for r in reperes:
        if r["id_centrale"] != centrale.id:
            continue
        ici = [s for s in sites if _ecart(s, r) < regles["deja_pris_m"]]
        vus += [id(s) for s in ici]
        kwc = min((k for s in ici for k in s["kwc"].values()), key=distance, default=None)
        trouves.append((0, 0.0, {"lat": r["lat"], "lon": r["lon"], "source": "repere", "kwc": kwc and round(kwc),
                                 "raison": f"Position probable : {r['raison']}"}))
    for s in sites:
        if s["insee"] != centrale.insee or id(s) in vus or trop_tot(s):
            continue
        possibles = [k for k in s["kwc"].values() if regles["rapport_min"] <= k / centrale.kw <= regles["rapport_max"]]
        if not possibles:
            continue
        kwc = min(possibles, key=distance)
        pris = [p for p in prises if p["id"] != centrale.id and _ecart(s, p) < regles["deja_pris_m"]]
        raison, loue = _raison(s, kwc), {}
        proches = sorted((_ecart(s, d), i) for i, d in enumerate(declarees) if _ecart(s, d) < regles["accord_m"])
        proches.sort(key=lambda p: not declarees[p[1]].get("bail"))      # un bail au cadastre dit plus qu'une adresse
        if proches and not pris:
            metres, i = proches[0]
            dites |= {i for _, i in proches}
            raison += f". {declarees[i]['texte']}, à {round(metres, -1):.0f} m"
            loue = {"exploitant": declarees[i]["exploitant"]} if declarees[i].get("bail") else {}
        if pris:
            raison += f", déjà attribué à {pris[0]['nom'] or 'une centrale sans nom'}"
        trouves.append((4 if pris else 1 if proches else 2, distance(kwc), {"lat": s["lat"], "lon": s["lon"], "source": s["sources"][0],
                                                          "kwc": round(kwc), "raison": raison} | loue))
    for i, d in enumerate(declarees):
        if i in dites:
            continue
        if d.get("bail") and any(p["id"] != centrale.id and _ecart(d, p) < regles["deja_pris_m"] for p in prises):
            continue
        if not d["nom"] and not d.get("bail"):      # une société solaire sans lien de nom : pas là où une autre centrale est déjà placée, et quatre au plus
            if seules == regles["societes_max"] or any(p["id"] != centrale.id and _ecart(d, p) < regles["deja_pris_m"] for p in prises):
                continue
            seules += 1
        trouves.append((3 if d["nom"] or d.get("bail") else 3.5, i, {"lat": d["lat"], "lon": d["lon"], "source": "bail" if d.get("bail") else "nom", "kwc": None, "raison": d["texte"]}
                        | ({"exploitant": d["exploitant"]} if d.get("bail") else {})))
    return [t[2] for t in sorted(trouves, key=lambda t: t[:2])[:regles["maximum"]]]
