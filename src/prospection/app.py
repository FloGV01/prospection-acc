"""Données de l'app, zone par zone : lit donnees/sortie/<epci> et la carte publique, écrit app/donnees/zones/<epci>."""
import base64
import hashlib
import json
import math
import re
import urllib.parse
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np
from shapely import transform
from shapely.geometry import LineString, Point, box, shape
from shapely.ops import linemerge, unary_union

from . import autres, config, courbes, declarees, fonds, http, indices, lieux, localisation, noms, perimetre, plancher, postes, proprietaires, terrains
from .centrales import Centrale
from .calendrier import Calendrier
from .trace import KM_PAR_DEGRE, km as _km, trace as _trace

PORTEE_KM = {2: 2.1, 10: 5.1, 20: 10.1}      # distance maximale entre une centrale et un voisin selon le périmètre, avec un peu de marge
INCERTAINES = ("à localiser", localisation.PROBABLE)      # la photo récente et les pistes restent proposées
LIGNES = ("fleuves", "riviere", "autoroute", "routes")      # ce que la page sait dessiner
MARGE_KM = 25                 # fleuves et routes dessinés autour des communes
CENTRALE = ("rang", "id", "nom", "commune", "kw", "date_service", "contrat", "acc", "kwh_an", "origine_production",
            "localisation", "interet", "confiance", "partage_kwh", "autoconsommation", "nb_consommateurs", "bons_consommateurs",
            "alertes", "derogations", "lat", "lon", "production", "plancher")
VOISIN = ("mention_nom", "naf2", "secteur", "confiance", "precision", "origine", "candidats", "annees", "compteurs")


def origine(communes: list[dict]) -> tuple[float, float]:
    ouest, sud, est, nord = unary_union([shape(c["contour"]) for c in communes]).bounds
    return (ouest + est) / 2, (sud + nord) / 2


def _lignes(objets: list[dict], cadre, origine) -> str:
    morceaux = []
    for objet in objets:
        g = shape(objet["geometry"]).intersection(cadre)
        lignes = [l for l in getattr(g, "geoms", [g]) if isinstance(l, LineString) and not l.is_empty]
        if lignes:
            g = (linemerge(lignes) if len(lignes) > 1 else lignes[0]).simplify(0.0004)
            morceaux += list(getattr(g, "geoms", [g]))
    return "".join(_trace(l.coords, origine, False) for l in morceaux)


def carte(communes: list[dict], traces: dict[str, list[dict]], origine: tuple[float, float],
          densite: dict[str, int] | None = None) -> dict:
    """Contours et lignes simplifiés, en tracés SVG dont l'unité est le kilomètre."""
    surfaces = []
    for c in communes:
        g = shape(c["contour"]).simplify(0.0006)
        surfaces.append({"nom": c["nom"], "pop": c["population"], "p": _km(*c["centre"]["coordinates"], origine),
                         "d": "".join(_trace(p.exterior.coords, origine, True) for p in getattr(g, "geoms", [g])),
                         "jusqua": perimetre.jusqua((densite or {}).get(c.get("code")))})
    marge = MARGE_KM / KM_PAR_DEGRE
    ouest, sud, est, nord = unary_union([shape(c["contour"]) for c in communes]).bounds
    cadre = box(ouest - marge, sud - marge, est + marge, nord + marge)
    return {"communes": surfaces} | {nom: _lignes(objets, cadre, origine) for nom, objets in traces.items()}


def telecharger_carte(cfg: dict) -> tuple[list[dict], dict[str, list[dict]]]:
    """Contours des communes (geo.api.gouv.fr) et lignes choisies dans config.toml (IGN BD TOPO), gardés sur le disque."""
    cache = config.RACINE / cfg["chemins"]["brut"] / "carte"
    communes = http.get_json(f"{cfg['sources']['geo']['base']}/epcis/{cfg['zone']['epci']}/communes"
                             "?fields=code,nom,population,centre,contour&format=json", cache)
    source = cfg["sources"]["carte"]
    traces = {nom: [] for nom in LIGNES}
    for nom, (couche, champ, valeurs) in cfg["zone"].get("lignes", {}).items():
        filtre = f"{champ} IN (" + ",".join("'" + v.replace("'", "''") + "'" for v in valeurs) + ")"
        question = urllib.parse.urlencode({
            "SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "TYPENAMES": couche, "COUNT": 200,
            "OUTPUTFORMAT": "application/json", "SRSNAME": "EPSG:4326", "CQL_FILTER": filtre})
        traces[nom] = http.get_json(f"{source['url']}?{question}", cache)["features"]
    return communes, traces


def cle_publique(ident: str) -> str:
    """Clé d'un consommateur dans la page. L'identifiant interne contient parfois un SIRET : il n'y va jamais."""
    return hashlib.sha256(ident.encode()).hexdigest()[:12]


def encoder(serie: np.ndarray) -> dict:
    """Série positive -> entiers 16 bits petit-boutistes en base64. Valeur = entier × max / 65535."""
    haut = float(serie.max()) or 1.0
    return {"max": haut, "v": base64.b64encode(np.round(serie / haut * 65535).astype("<u2").tobytes()).decode()}


def moteur(cal: Calendrier, formes: dict[str, np.ndarray], productions: list[np.ndarray]) -> dict:
    """Tout ce qu'il faut à la page pour refaire le partage : courbes ramenées à 1 kWh par an, et règles de choix."""
    charge = config.charger()["charge"]
    return {
        "n": cal.n, "annee": cal.annee, "idx": base64.b64encode(cal.idx.astype("<u2").tobytes()).decode(),
        "formes": {k: encoder(f.reshape(-1) / f.reshape(-1)[cal.idx].sum()) for k, f in formes.items()},
        "productions": [encoder(p / p.sum()) for p in productions],
        "activites": courbes.PAR_NAF, "petits": courbes.PETITS, "petit_max_mwh": charge["petit_max_mwh"],
        "plages": courbes.PLAGES, "bornes_kva": charge["bornes_kva"],
        "facteur_charge": charge["facteur_charge"]}


def _sans_siret(texte: str | None) -> str | None:
    return re.sub(r"\s*\b\d{14}\b", "", texte) if texte else texte


def donnees(sortie: Path, prix: dict, origine: tuple[float, float], communes: dict[str, str],
            proposes: dict[str, list[dict]], zone_km=None, densite: dict[str, int] | None = None) -> dict:
    """Seulement ce que l'app utilise : toute personne qui ouvre la page peut lire ces fichiers en entier."""
    lire = lambda nom: json.loads((sortie / nom).read_text(encoding="utf-8"))
    consos = {c["id"]: c for c in lire("consommateurs.json")}
    droit = lambda c: perimetre.jusqua((densite or {}).get(c["insee"]))
    metres = {}

    def position(ident):
        if ident not in metres:
            metres[ident] = localisation.l93(consos[ident]["lat"], consos[ident]["lon"])
        return metres[ident]

    fiches, autour = [], {}
    for c in sorted(lire("centrales.json"), key=lambda c: c["rang"]):
        x, y = _km(c["lon"], c["lat"], origine)
        ici = localisation.l93(c["lat"], c["lon"])
        voisins = []
        for r in c["retenus"]:
            cle = autour.setdefault(r["id"], cle_publique(r["id"]))
            voisins.append([cle, round(math.dist(ici, position(r["id"])))])
        fiches.append({k: c[k] for k in CENTRALE} | {"x": x, "y": y, "voisins": voisins})
    if zone_km is not None:      # une centrale peut être déplacée partout dans la zone : tous ceux qu'elle pourrait servir
        abords = {km: zone_km.buffer(portee) for km, portee in PORTEE_KM.items()}
        for ident, c in consos.items():
            if ident not in autour and abords[droit(c)].contains(Point(_km(c["lon"], c["lat"], origine))):
                autour[ident] = cle_publique(ident)
    if len(set(autour.values())) != len(autour):
        raise ValueError("Deux consommateurs ont la même clé publique : allonger cle_publique.")
    voisins = []
    for ident, cle in autour.items():
        c = consos[ident]
        x, y = _km(c["lon"], c["lat"], origine)
        voisins.append({"cle": cle, "nom": None if c["mention_nom"] == "inconnue" else _sans_siret(c["nom"]),
                        "adresse": _sans_siret(c["adresse"]), "commune": communes.get(c["insee"], ""),
                        "kwh_an": round(c["kwh_an"]), "forme": c["cle_courbe"], "x": x, "y": y,
                        "jusqua": droit(c), "lieux": proposes.get(ident, [])} | {k: c[k] for k in VOISIN if k in c}
                       | ({"pistes": [p | {"nom": _sans_siret(p["nom"])} for p in c["pistes"]]} if c.get("pistes") else {}))
    return {"centrales": fiches, "voisins": voisins, "moteur": lire("moteur.json"),
            "reglages": lire("infos.json") | {"prix": prix, "origine": list(origine)}}


def ecrire(dossier: Path, contenus: dict) -> None:
    """Un fichier par contenu ; une liste s'écrit avec une fiche par ligne."""
    dossier.mkdir(parents=True, exist_ok=True)
    court = lambda o: json.dumps(o, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    for nom, contenu in contenus.items():
        texte = "[\n" + ",\n".join(map(court, contenu)) + "\n]" if isinstance(contenu, list) else court(contenu)
        (dossier / f"{nom}.json").write_text(texte, encoding="utf-8")


def _coins(formes) -> list[tuple[float, float]]:
    ouest, sud, est, nord = unary_union(list(formes)).bounds
    return [(ouest, sud), (est, nord)]


def cles(contenus: dict) -> dict:
    """Ce que contient la zone, sans rien d'autre : les autres zones y reconnaissent une centrale ou un voisin commun."""
    return {"centrales": [c["id"] for c in contenus["centrales"]], "voisins": [v["cle"] for v in contenus["voisins"]]}


def sommaire(dossier: Path, zones: list[dict]) -> list[dict]:
    """Les zones prêtes, dans l'ordre de config.toml : ce que la page propose au choix."""
    lire = lambda epci, nom: json.loads((dossier / epci / f"{nom}.json").read_text(encoding="utf-8"))
    return [{"epci": z["epci"], "nom": z["nom"], "departement": z["departement"], "communes": len(lire(z["epci"], "carte")["communes"]),
             "centrales": len(lire(z["epci"], "centrales")), "calcule_le": lire(z["epci"], "reglages")["calcule_le"]}
            for z in zones if (dossier / z["epci"] / "carte.json").exists()]


def emplacements(cfg: dict, communes: list[dict], fiches: list[dict], origine: tuple[float, float], objets: list[dict], loues: list[dict] = ()) -> dict:
    """Les panneaux repérés dans la zone, et pour chaque centrale les endroits où elle peut être."""
    regles, contours = cfg["indices"], {c["code"]: shape(c["contour"]) for c in communes}
    codes = {c["nom"]: c["code"] for c in communes}
    toits = [s for s in indices.toits(localisation.lire_toits(cfg)) if s["insee"] in contours]
    sites = indices.reunir(toits, indices.satellites(indices.lire_earthpv(cfg, localisation.cadre(_coins(contours.values()), 0)), contours, regles["kwc_par_m2"]), regles["meme_site_m"])
    prises = [{k: f[k] for k in ("id", "nom", "lat", "lon")} for f in fiches if f["localisation"] != "à localiser"]
    reperes = indices.lire_reperes(config.RACINE / "donnees" / "reperes.csv")
    en_km = lambda o: dict(zip("xy", _km(o["lon"], o["lat"], origine)))
    centrales = [Centrale(f["id"], f["nom"], codes[f["commune"]], f["commune"], f["kw"], f["date_service"] and date.fromisoformat(f["date_service"]), None)
                 for f in fiches]
    perdues = {f["id"] for f in fiches if f["localisation"] in INCERTAINES}
    noms = localisation.candidats_par_nom([c for c in centrales if c.id in perdues], cfg)
    societes = {insee: declarees.solaires(insee, cfg) for insee in {c.insee for c in centrales if c.id in perdues}}
    nommes = declarees.lire_lieux(objets, contours)
    refusees = {i for i, position in localisation.lire_corrections(config.RACINE / "donnees" / "corrections.csv").items() if position is None}
    propositions = {}
    for c in centrales:
        dites = []
        if c.id in perdues:
            faux = localisation._par_nom(c, noms.get(c.id, [])) if c.id in refusees else None      # adresse déjà regardée : aucun panneau
            dites = declarees.pistes(c, noms.get(c.id, []), societes[c.insee], nommes, regles, faux and (faux.lat, faux.lon)) + [b for b in loues if b["insee"] == c.insee]
        if trouves := indices.proposer(c, sites, prises, reperes, regles, dites):
            propositions[c.id] = [p | en_km(p) for p in trouves]
    return {"sites": [en_km(s) | {"lat": round(s["lat"], 5), "lon": round(s["lon"], 5), "sources": s["sources"], "vu": s["vu"],
                                  "kwc": round(max(s["kwc"].values()))} for s in sites if max(s["kwc"].values()) >= regles["couche_kwc_min"]],
            "source": f"{cfg['sources']['earthpv']['nom']} ; OpenPVMapper (ODbL)", "date": cfg["sources"]["earthpv"]["date"],
            "propositions": propositions}


def exploitants(cfg: dict, fiches: list[dict], droits: list[dict]) -> dict[str, dict]:
    """L'exploitant probable des centrales placées et sans nom, d'après la parcelle où elles sont."""
    par_parcelle = {}
    for d in droits:
        par_parcelle.setdefault((d["insee"], d["section"], d["numero"]), []).append(d)
    ici = {f["id"]: par_parcelle.get(proprietaires.parcelle(f["lat"], f["lon"], cfg), []) for f in fiches if not f["nom"] and f["localisation"] != "à localiser"}
    connues = proprietaires.entites({d["siren"] for l in ici.values() for d in l}, cfg)
    trouves = {i: proprietaires.exploitant(l, connues, cfg["sources"]["proprietaires"]["edition"]) for i, l in ici.items()}
    return {i: e for i, e in trouves.items() if e}


def terrains_loues(cfg: dict, droits: list[dict]) -> list[dict]:
    """Les terrains loués par un producteur d'électricité, dans la forme des pistes de declarees."""
    edition = cfg["sources"]["proprietaires"]["edition"]
    loues = []
    for b in proprietaires.baux(droits, proprietaires.entites({d["siren"] for d in droits if d["droit"] in proprietaires.LOCATAIRES}, cfg)):
        if milieu := proprietaires.centre(b["insee"], b["section"], b["numero"], cfg):
            groupe = f", groupe {b['mere']}" if b["mere"] else ""
            loues.append({"insee": b["insee"], "lat": round(milieu[0], 6), "lon": round(milieu[1], 6), "nom": False, "bail": True,
                          "texte": f"Terrain loué par {b['nom']}{groupe}, bail de longue durée (DGFiP {edition})",
                          "exploitant": proprietaires.fiche(b["nom"], True, b["mere"], edition)})
    return loues


def exporter(cfg: dict) -> None:
    sortie = config.RACINE / cfg["chemins"]["sortie"]
    if not (sortie / "infos.json").exists():
        raise FileNotFoundError("Lancer d'abord l'étape « exporter ».")
    communes, traces = telecharger_carte(cfg)
    centre = origine(communes)
    toutes = localisation.communes_zone(cfg)
    consos = json.loads((sortie / "consommateurs.json").read_text(encoding="utf-8"))
    densite = perimetre.lire_densite()
    objets = lieux.telecharger(cfg, {k: c for k, c in toutes.items() if c.get("epci")})
    proposes = lieux.proposer(consos, objets)
    dossier = config.RACINE / cfg["chemins"]["app"]
    zone = unary_union([shape(c["contour"]) for c in communes])
    zone_en_km = transform(zone, lambda points: [_km(x, y, centre) for x, y in points])
    contenus = donnees(sortie, cfg["prix"], centre, {k: c["nom"] for k, c in toutes.items()}, proposes, zone_en_km, densite)
    noms.proposer(contenus["voisins"], noms.lire_probables(config.RACINE / "donnees" / "noms-probables.csv"), cfg["zone"]["epci"])
    contenus["reglages"] |= {"replie_mwh": cfg["affichage"]["replie_mwh"], "dependance": cfg["affichage"]["dependance"], "baisse": cfg["affichage"]["baisse"], "gain_cercle_min": cfg["affichage"]["gain_cercle_min"], "bp": cfg["bp"]["reglages"], "finance": cfg["finance"], "optimum": cfg["optimum"], "batterie": cfg["batterie"],
                             "tranches_mwh": cfg["classement"]["tranches_mwh"],
                             "regles": cfg["regles"] | {"puissance_min_kw": cfg["sources"]["registre"]["puissance_min_kw"], "perimetre": cfg["perimetre"]}}
    tarifs = plancher.charger()
    contenus["baremes"] = plancher.baremes(tarifs, cfg)
    for c in contenus["centrales"]:
        if kwc := plancher.crete(c["id"], tarifs):
            c["kwc"] = kwc
    contenus["terrains"] = terrains.exporter(cfg, communes, centre)
    contenus["fonds"] = fonds.exporter(cfg, zone, centre, dossier / "fonds")
    droits = proprietaires.lire(sorted(c["code"] for c in communes), cfg)
    for ident, exploitant in exploitants(cfg, contenus["centrales"], droits).items():
        next(c for c in contenus["centrales"] if c["id"] == ident)["exploitant"] = exploitant
    preuves = {r["id_centrale"]: r["raison"] for r in indices.lire_reperes(config.RACINE / "donnees" / "reperes.csv")}
    for c in contenus["centrales"]:
        if c["localisation"] == localisation.PROBABLE:
            c["preuve"] = preuves[c["id"]]
    contenus["indices"] = emplacements(cfg, communes, contenus["centrales"], centre, objets, terrains_loues(cfg, droits))
    contenus["autres"] = autres.exporter(cfg, sorted(toutes), zone, centre, zone_en_km)
    contenus["postes"] = postes.exporter(cfg, lambda lon, lat: _km(lon, lat, centre))
    contenus["reglages"]["sources"] = [*contenus["reglages"].get("sources", []), "Immeubles de dix logements ou plus et courbe des logements, Enedis Open Data, licence ouverte",
                                       "Bornes de recharge publiques, data.gouv.fr et ODRÉ, licence ouverte",
                                       "Postes et lignes basse tension, Enedis Open Data, licence ouverte, positions indicatives",
                                       f"Parcelles des personnes morales, DGFiP {cfg['sources']['proprietaires']['edition']}, licence ouverte", "Sites classés (ICPE), Géorisques, licence ouverte", contenus["indices"]["source"]]
    perdues = {c["commune"] for c in contenus["centrales"] if c["localisation"] in INCERTAINES}
    points = [(p["lon"], p["lat"]) for l in contenus["indices"]["propositions"].values() for p in l]
    contenus["detail"], manque = fonds.exporter_detail(cfg, [c for c in communes if c["nom"] in perdues], points, centre, dossier / "detail")
    contenus["cles"] = cles(contenus)
    ecrire(dossier, contenus | {"carte": carte(communes, traces, centre, densite) | {"casernes": lieux.casernes(objets, centre)}})
    ecrire(dossier.parent.parent, {"zones": sommaire(dossier.parent, cfg["zones"])})
    print(f"{len(contenus['voisins'])} voisins, dont {sum(bool(v['lieux']) for v in contenus['voisins'])} avec un nom proposé par l'IGN")
    sortes = Counter(o["type"] for o in contenus["terrains"]["objets"])
    print(f"Terrains : {dict(sortes)}, {len(contenus['fonds']['dalles'])} dalles de photo")
    poids = sum(f.stat().st_size for f in (dossier / "detail").glob("*.jpg")) / 1e6
    print(f"Photo {contenus['detail']['edition']} : {len(contenus['detail']['dalles'])} carrés, {poids:.0f} Mo, "
          f"{len(perdues)} communes" + (f", image manquante à {', '.join(manque)}" if manque else ""))
    avec = [c for c in contenus["centrales"] if c["localisation"] == "à localiser" and c["id"] in contenus["indices"]["propositions"]]
    print(f"Indices : {len(contenus['indices']['sites'])} sites, une piste pour {len(avec)} centrales à localiser sur "
          f"{sum(c['localisation'] == 'à localiser' for c in contenus['centrales'])}")
    print(f"App prête : {dossier}")
