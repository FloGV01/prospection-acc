"""Le poste électrique probable d'un point : en suivant les lignes basse tension publiées par Enedis.

Enedis publie la position des postes et des lignes, pas quel client dépend de quel poste. Une ligne qui mène à un seul
poste donne donc un indice, à faire confirmer par Enedis. Une ligne qui mène à deux postes, ou à aucun, ne dit rien."""
import json
import urllib.parse
from collections import defaultdict
from collections.abc import Callable

import numpy as np
from shapely import LineString, Point, STRtree

from . import config, courbes
from .localisation import degres, l93

Points = list[tuple[float, float]]
INCONNU = -1


def reseau(lignes: list[Points], postes: Points, regles: dict) -> list[tuple[int, Points]]:
    """Pour chaque poste, des points le long de ses lignes, en mètres. INCONNU : les lignes sans poste sûr."""
    traces = [LineString(l) for l in lignes]
    arbre, parent = STRtree(traces), list(range(len(traces)))

    def racine(i: int) -> int:
        while parent[i] != i:
            parent[i] = i = parent[parent[i]]
        return i

    bouts = [Point(t.coords[k]) for t in traces for k in (0, -1)]      # le bout i appartient à la ligne i // 2
    for i, j in zip(*arbre.query(bouts, predicate="dwithin", distance=regles["jonction_m"])):
        parent[racine(int(i) // 2)] = racine(int(j))
    menent = defaultdict(set)
    for p, j in zip(*arbre.query([Point(p) for p in postes], predicate="dwithin", distance=regles["poste_m"])):
        menent[racine(int(j))].add(int(p))
    resultat = defaultdict(list)
    for i, t in enumerate(traces):
        trouves = menent[racine(i)]
        n = max(1, round(t.length / regles["pas_m"]))
        resultat[next(iter(trouves)) if len(trouves) == 1 else INCONNU] += [
            (p.x, p.y) for p in (t.interpolate(d) for d in np.linspace(0, t.length, n + 1))]
    return sorted(resultat.items())


def fichier(points: list[tuple[int, Points]], en_km: Callable[[float, float], tuple[float, float]], regles: dict, vu: str) -> dict:
    """De quoi retrouver un poste dans la page : [poste, x, y, dx, dy…] au pas de 10 m, chaque point en écart au précédent."""
    postes = []
    for poste, pts in points:
        grille = sorted({tuple(round(v * 100) for v in en_km(*p)) for p in pts})
        ecarts = [(x - a, y - b) for (x, y), (a, b) in zip(grille, [(0, 0), *grille])]
        postes.append([poste, *(v for e in ecarts for v in e)])
    return {k: regles[k] for k in ("distance_m", "marge_m", "centrale_max_kw")} | {"date": vu, "postes": sorted(postes)}


def exporter(cfg: dict, en_km: Callable[[float, float], tuple[float, float]]) -> dict:
    """en_km : longitude et latitude vers le repère de la carte."""
    src, cache = cfg["sources"]["postes"], config.RACINE / cfg["chemins"]["brut"] / "postes"

    def formes(jeu: str) -> list[list]:
        question = urllib.parse.urlencode({"size": 5000, "qs": f"code_epci:{cfg['zone']['epci']}", "select": "geometry"})
        lues = [json.loads(l["geometry"]) for l in courbes.lignes(f"{src['base']}/{jeu}/lines?{question}", cache)]
        return [c for g in lues for c in (g["coordinates"] if g["type"].startswith("Multi") else [g["coordinates"]])]

    metres = lambda c: l93(c[1], c[0])
    lignes = [[metres(c) for c in l] for jeu in src["lignes"] for l in formes(jeu) if len(l) > 1]
    points = reseau(lignes, [metres(c) for c in formes(src["postes"])], cfg["postes"])
    return fichier(points, lambda x, y: en_km(*degres(x, y)), cfg["postes"], src["date"])
