"""La carte de France : toutes les centrales dès 36 kW, triées par un potentiel grossier. Une étude détaillée se fait par zone, à la demande.

Potentiel d'une centrale = le plus petit de sa production d'un an et de ce que consomment les entreprises de sa commune et des communes proches.
Aucun prix, aucun voisin nommé. Un nom qui peut être celui d'un particulier ne sort pas."""
import csv
import json
import math
import re
import statistics
import unicodedata
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from . import app, config, http, operations
from .centrales import Centrale, production_annuelle
from .localisation import _VERS_L93

DEPARTEMENTS = [f"{i:02}" for i in range(1, 96) if i != 20] + ["2A", "2B"]      # métropole seulement
_CHAMPS = ("codeeicresourceobject,nominstallation,codeinseecommune,commune,codeepci,codedepartement,puismaxinstallee,"
           "datemiseenservice_date,gestionnaire,energieannuelleglissanteinjectee")


# Les noms : au moindre doute, rien

_SOCIETE = set("sas sasu sarl eurl selarl sa sci scea earl gaec gfa snc scic sem seml spl cuma gie sccv sica scop scp cooperative "
               "commune mairie ville syndicat communaute agglomeration departement region sdis metropole".split())
_DEDIE = set("ecole college lycee gymnase stade ehpad piscine mediatheque creche universite".split())      # portent souvent le nom d'une personne célèbre
_LIEU = _DEDIE | set("crematorium dechetterie municipal municipaux municipale technique tennis boulodrome aeroport gare parking parkings ombriere ombrieres step "
                     "carrefour intermarche lidl ikea decathlon auchan".split())
_PROJET = set("centrale parc ferme solaire solaires photovoltaique photovoltaiques pv ombriere ombrieres".split())
# « Durand Énergie » est souvent un particulier et sa toiture : ces mots ne suffisent pas pour une petite centrale.
_VAGUE = set("energie energies energy enr solar invest investissement investissements developpement services service system systems systeme".split())
_METIER = set("""industrie industries
industriel groupe holding logistique logistic transports transport distribution negoce constructions construction menuiserie menuiseries charpente
charpentes couverture etancheite ventilation paysage paysages emballage emballages granulats carriere carrieres plastiques plastique metallerie mecanique usinage tubes
chimie chemical materiaux automobiles garage hotel camping restaurant supermarche hypermarche magasin entrepot entrepots imprimerie scierie laiterie
fromagerie boulangerie abattoir cave vignobles chateau pepinieres horticulture serres clinique residence lotissement scolaire
association club eglise caserne pompiers cinema theatre salle immobilier immobiliere promotion amenagement habitat""".split())
_PRENOMS = set("""adam adrien agnes alain albert alexandra alexandre alexis alfred alice aline amandine amelie anais andre andree anne annick annie anthony antoine
antoinette antonin antonio armand arnaud arthur audrey aurelie aurelien axel baptiste bastien benedicte benjamin benoit bernadette bernard bertrand
brigitte bruno camille carine carole caroline catherine cecile cedric celine chantal charles charlotte christelle christian christiane christine christophe
claire claude claudette claudine clement colette corinne cyril cyrille damien daniel daniele danielle david delphine denis denise didier dominique edith
edouard elisabeth elise elodie emile emilie emmanuel emmanuelle eric estelle etienne eugene evelyne fabien fabienne fabrice felix fernand florence
florent florian france francine francis franck francois francoise frederic frederique gabriel gaetan genevieve geoffrey georges gerald gerard germain
ghislaine gilbert gilles gisele gregory guillaume gustave guy gwenael helene henri herve hubert hugo hugues isabelle jacky jacqueline jacques jean jeanine
jeanne jeannine jeremy jerome joel joelle johan johann jonathan jose joseph josette josiane jules julie julien juliette justine karim karine kevin laetitia
laurence laurent lea leon liliane lionel loic louis louise luc lucas lucette lucie lucien lucienne ludovic lydie madeleine manon manuel marc marcel
marcelle margaux marguerite marie marielle marine marion marthe martine mathias mathieu mathilde matthieu maurice max maxime melanie michel michele
micheline mickael mireille monique morgane muriel myriam nadege nadia nadine nathalie nicolas nicole noel odette odile olivier pascal pascale patrice
patricia patrick paul paulette pauline philippe pierre pierrette quentin rachel raphael raymond raymonde regis remi remy rene renee robert roger roland
romain rose sabine sabrina samuel sandra sandrine sebastien serge severine simon simone solange sophie stephane stephanie suzanne sylvain sylvia sylviane
sylvie theo theodore therese thibaud thibault thibaut thierry thomas valentin valerie vanessa veronique victor vincent virginie viviane william xavier yann yannick yohan yolande
yves yvette yvon yvonne
aymeric charly dylan eliane elsa emma enzo ginette gwendal ivan jocelyn jocelyne jordan killian leo loick lucile lydia marius mathis mehdi morgan
norbert regine richard rodolphe romuald roselyne sarah stephan steven sylvette tanguy teddy tony wilfried yoan yoann yvan""".split())
_CIVILITE = {"m", "mr", "mme", "mlle", "monsieur", "madame", "ei", "eirl"}


def _mots(texte: str) -> list[str]:
    plat = unicodedata.normalize("NFKD", texte.lower()).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z]+", plat)


def nom_public(nom: str, kw: float, commune: str = "") -> str | None:
    """Le nom au registre s'il est celui d'une société ou d'un lieu public. Un prénom, une civilité ou un doute : None."""
    nom, mots = nom.strip(), _mots(nom)
    if _CIVILITE & set(mots) or re.search(r"(?:\d[ .]?){9}", nom):      # un long numéro : compteur ou SIREN
        return None
    for i, m in enumerate(mots):
        if m in _PRENOMS and not (i and mots[i - 1] in ("saint", "sainte", "st", "ste")) and not (_DEDIE & set(mots[:i]) and not _PROJET & set(mots)):
            return None      # sauf « École Jules Ferry » : le lieu vient avant le prénom
    if (_LIEU | _SOCIETE | _METIER) & set(mots) or kw > 500 and (_PROJET | _VAGUE) & set(mots):
        return nom
    reste = {m for m in mots if len(m) > 3} - _PROJET - _VAGUE
    return nom if reste and reste <= set(_mots(commune)) else None


# Lecture

def _dossier(cfg: dict, cle: str = "brut") -> Path:
    return config.RACINE / cfg["france"][cle]


def telecharger(cfg: dict) -> None:
    """Registre, communes, contours et consommations par commune : environ 21 Mo, une seule fois."""
    f, brut, q = cfg["france"], _dossier(cfg), urllib.parse.urlencode
    registre, enedis = cfg["sources"]["registre"], cfg["france"]["consommation"]
    solaire = f'filiere="Solaire" and puismaxinstallee>={registre["puissance_min_kw"]} and nbinstallations=1 and regime="En service"'
    fichiers = [
        (registre["base"], "infos.json"),
        (f"{registre['base']}/exports/csv?" + q({"where": solaire, "select": _CHAMPS, "order_by": "codeeicresourceobject"}), "registre.csv"),
        (f"{registre['base']}/exports/json?" + q({"where": solaire, "select": "codeepci,epci", "group_by": "codeepci,epci"}), "epcis.json"),
        (f["communes"], "communes.json"), (f["contours"], "departements.geojson")]
    fichiers += [(f"{enedis}?" + q({
        "size": 10000, "format": "csv", "select": "code_commune,code_grand_secteur,code_secteur_naf2,nb_sites,conso_totale_mwh,nombre_de_mailles_secretisees",
        "qs": f"annee:{cfg['zone']['annee']} AND code_categorie_consommation:ENT AND code_departement:{d}"}), f"enedis-{cfg['zone']['annee']}/{d}.csv") for d in DEPARTEMENTS]
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda x: http.telecharger(x[0], brut / x[1]), fichiers))


def lire_registre(cfg: dict) -> list[dict]:
    """Une ligne par centrale de métropole."""
    with open(_dossier(cfg) / "registre.csv", encoding="utf-8-sig", newline="") as f:
        lignes = list(csv.DictReader(f, delimiter=";"))
    if len(lignes) < cfg["france"]["minimum"]:
        raise http.SourceIndisponible(f"Registre incomplet : {len(lignes)} centrales. Supprimer registre.csv et recommencer.")
    return [l for l in lignes if l["codedepartement"] in set(DEPARTEMENTS)]


def consommation(cfg: dict) -> dict[str, float]:
    """MWh par an des entreprises, par commune. Une commune absente chez Enedis reste inconnue : jamais zéro."""
    total = {}
    for d in DEPARTEMENTS:
        with open(_dossier(cfg) / f"enedis-{cfg['zone']['annee']}" / f"{d}.csv", encoding="utf-8-sig", newline="") as f:
            for l in list(csv.reader(f))[1:]:
                if l[4]:
                    total[l[0]] = total.get(l[0], 0.0) + float(l[4])
    return total


def _ville(insee: str) -> str:
    """Un arrondissement de Paris, Lyon ou Marseille : sa ville, seule connue d'Enedis."""
    return "75056" if insee.startswith("751") else "69123" if insee.startswith("6938") else "13055" if insee.startswith("132") else insee


# Calcul

def autour(insee: str, conso: dict[str, float], voisines: dict[str, list[str]]) -> tuple[float | None, bool]:
    """Ce qui est publié autour, et s'il manque une commune : le total est alors un minimum."""
    ici = [insee, *voisines.get(insee, [])]
    connues = [conso[i] for i in ici if i in conso]
    return sum(connues) if connues else None, len(connues) < len(ici)


def potentiel(mwh_an: float, insee: str, conso: dict[str, float], voisines: dict[str, list[str]]) -> float | None:
    """Ce que les entreprises autour pourraient absorber, au mieux. None si la commune n'est pas publiée et que ses voisines ne suffisent pas."""
    total, _ = autour(insee, conso, voisines)
    return None if total is None or insee not in conso and total < mwh_an else min(mwh_an, total)


def etat(gestionnaire: str, potentiel_mwh: float | None) -> str:
    """« hors_enedis » : non étudiée, pas inéligible. Seul le réseau de transport (RTE) l'est."""
    if gestionnaire != "Enedis":
        return "rte" if gestionnaire == "RTE" else "hors_enedis"
    return "inconnu" if potentiel_mwh is None else "ok"


def _voisines(points: dict[str, tuple[float, float]], rayon_km: float) -> dict[str, list[str]]:
    codes = list(points)
    arbre = cKDTree(np.array([points[i] for i in codes]))
    return {i: [codes[j] for j in proches if codes[j] != i]
            for i, proches in zip(codes, arbre.query_ball_point(arbre.data, rayon_km * 1000))}


def _rendements(lignes: list[dict], registre: date, cfg: dict) -> dict[str, float]:
    """kWh par kW et par an, par département : la médiane des centrales qui injectent tout depuis plus d'un an.
    Le haut reste dedans, sauf l'impossible : l'écarter seul tirait la médiane vers le bas, 1 146 au lieu de 1 245 dans l'Ain."""
    par, bas, haut = {}, cfg["regles"]["surplus_kwh_par_kw"], cfg["france"]["kwh_par_kw_max"]
    for l in lignes:
        jour, kwh = l["datemiseenservice_date"], float(l["energieannuelleglissanteinjectee"] or 0)
        r = kwh / float(l["puismaxinstallee"])
        if jour and (registre - date.fromisoformat(jour)).days > 365 and bas <= r <= haut:
            par.setdefault(l["codedepartement"], []).append(r)
    france = statistics.median([x for v in par.values() for x in v]) if par else cfg["france"]["kwh_par_kw"]
    return {d: statistics.median(par[d]) if len(par.get(d, [])) >= 20 else france for d in DEPARTEMENTS}


def _trace(forme: dict) -> str:
    """Le contour d'un département, en km Lambert 93, y vers le bas."""
    anneaux = [p[0] for p in (forme["coordinates"] if forme["type"] == "MultiPolygon" else [forme["coordinates"]])]
    d = ""
    for a in anneaux:
        X, Y = _VERS_L93.transform([p[0] for p in a], [p[1] for p in a])
        points = [f"{x / 1000:.1f} {(7200000 - y) / 1000:.1f}" for x, y in zip(X, Y)]
        if len(points) > 3:
            d += "M" + "L".join(points) + "Z"
    return d


def _entier(x: float | None) -> float | None:
    """Au MWh ; au dixième sous 10 MWh."""
    return None if x is None else round(x) if x >= 10 else round(x, 1)


ORDRE = {"ok": 0, "sans_injection": 1, "inconnu": 2, "hors_enedis": 3, "rte": 4}


def exporter(cfg: dict) -> None:
    brut, f = _dossier(cfg), cfg["france"]
    lire = lambda nom: json.loads((brut / nom).read_text(encoding="utf-8"))
    registre = date.fromisoformat(lire("infos.json")["metas"]["default"]["modified"][:10])
    lignes, conso, epcis = lire_registre(cfg), consommation(cfg), {e["codeepci"]: e["epci"] for e in lire("epcis.json") if e["codeepci"]}
    communes = {c["code"]: c for c in lire("communes.json") if c.get("centre")}
    codes = list(communes)
    X, Y = _VERS_L93.transform([communes[i]["centre"]["coordinates"][0] for i in codes], [communes[i]["centre"]["coordinates"][1] for i in codes])
    points = {i: (x, y) for i, x, y in zip(codes, X, Y) if math.isfinite(x)}
    voisines, rendement = _voisines(points, f["rayon_km"]), _rendements(lignes, registre, cfg)

    contenus = {d: {"communes": {}, "epcis": {}, "lignes": []} for d in DEPARTEMENTS}
    prises = {o["id"] for o in operations.lire(config.RACINE / "donnees" / "operations.csv") if o["type"] == "centrale"}      # déjà dans une opération : rien à y proposer
    for l in lignes:
        if l["codeeicresourceobject"] in prises:
            continue
        d, insee, kw = contenus[l["codedepartement"]], l["codeinseecommune"], float(l["puismaxinstallee"])
        ici = f["anciennes"].get(insee) or _ville(insee)
        nom_commune = re.sub(r" \(commune .*\)$", "", l["commune"])
        if insee not in d["communes"]:
            epci, point = communes.get(ici, {}).get("codeEpci") or l["codeepci"] or None, points.get(ici)
            consomme, partiel = autour(ici, conso, voisines)
            d["communes"][insee] = [nom_commune or communes.get(ici, {}).get("nom") or "Commune inconnue", epci,
                                    *((round(point[0] / 1000, 1), round((7200000 - point[1]) / 1000, 1)) if point else (None, None)), _entier(consomme), partiel]
            if epci:
                d["epcis"][epci] = epcis.get(epci) or "Intercommunalité"
        jour, kwh = l["datemiseenservice_date"], l["energieannuelleglissanteinjectee"]
        c = Centrale(id=l["codeeicresourceobject"], nom=None, insee=insee, commune=l["commune"], kw=kw,
                     date_service=date.fromisoformat(jour) if jour else None,
                     kwh_injecte=float(kwh) if kwh and float(kwh) <= kw * f["kwh_par_kw_max"] else None)
        kwh_an, origine = production_annuelle(c, rendement[l["codedepartement"]], registre)
        plafond = cfg["regles"]["puissance_max_kw"]
        p = potentiel(kwh_an / 1000 * (1 if kw < plafond else (plafond - 1) / kw), ici, conso, voisines)      # au-dessus, une part seulement
        e = etat(l["gestionnaire"], p)
        if l["gestionnaire"] == "Enedis" and not float(kwh or 0) and jour and (registre - date.fromisoformat(jour)).days > 365:
            e = "sans_injection"      # peut-être tout consommé sur place : aucun potentiel affiché
        d["lignes"].append([c.id, nom_public(l["nominstallation"], kw, nom_commune), insee, _entier(kw), int(jour[:4]) if jour else None, _entier(kwh_an / 1000), origine,
                            _entier(p) if e == "ok" else None, e])

    contours = {x["properties"]["code"]: x for x in lire("departements.geojson")["features"]}
    contenus = {k: v for k, v in contenus.items() if k in contours and (v["lignes"] or f["minimum"] > 1)}
    for v in contenus.values():
        v["lignes"].sort(key=lambda x: (ORDRE[x[8]], -(x[7] or 0), -x[3], x[0]))
    index = {"registre": registre.isoformat(), "annee": cfg["zone"]["annee"], "rayon_km": f["rayon_km"], "plafond_kw": cfg["regles"]["puissance_max_kw"], "surplus_kwh_par_kw": cfg["regles"]["surplus_kwh_par_kw"], "departements": [
        {"code": k, "nom": contours[k]["properties"]["nom"], "centrales": len(v["lignes"]), "etudiables": sum(x[8] in ("ok", "sans_injection", "inconnu") for x in v["lignes"]),
         "d": _trace(contours[k]["geometry"])} for k, v in contenus.items()]}
    app.ecrire(_dossier(cfg, "app"), {"index": index} | contenus)
    print(f"France : {sum(len(v['lignes']) for v in contenus.values())} centrales, {len(contenus)} départements")


def etape(cfg: dict) -> None:
    telecharger(cfg)
    exporter(cfg)
