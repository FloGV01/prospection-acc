"""Noms possibles d'un voisin sans nom : les entreprises de la même activité, dans la même commune (SIRENE), et les sites classés (ICPE).
Classées par adresse, distance et taille. Ce sont des propositions : rien n'est confirmé ici."""
import math
import re
from dataclasses import dataclass

from .entreprises import Etablissement, decouper_adresse, normaliser
from .estimation import Ratios, secteur_de
from .localisation import l93

ECHELLE_M = {"numéro": 150, "rue": 400}      # au-delà, la distance compte contre ; 1 500 m si la position est vague
ECHELLE_VAGUE_M = 1500
ECART_INCONNU = 1.5                          # effectif inconnu : ni bon ni mauvais, jamais une piste forte
PUBLIC = "84"                                # une commune a beaucoup de bâtiments, mais un seul établissement connu


@dataclass
class _Piste:
    etab: Etablissement
    rue: bool
    numero: bool      # même rue et même numéro
    classe: bool      # aussi au registre des sites classés
    activite: bool
    metres: float | None
    ecart: float      # logarithme du rapport entre la consommation mesurée et celle attendue pour son effectif
    score: float      # plus c'est petit, mieux c'est


def _rue(voie: str) -> str:
    """Une même rue, écrite « Charles de Gaulle » ou « du Général de Gaulle »."""
    return re.sub(r"\b(?:du )?(?:general|charles) de gaulle\b", "de gaulle", voie)


def _pister(c, numero: str | None, voie: str, e: Etablissement, classe: bool, position, ici, ratios: Ratios, cfg: dict) -> _Piste:
    rue = bool(voie) and _rue(e.voie) == voie
    pile = rue and bool(numero) and e.numero == numero
    activite = e.naf2 == c.naf2
    metres = math.dist(ici, position) if position else None
    attendu = ratios.kwh(c.naf2, secteur_de(c.naf2), e.effectif or 0)
    ecart = abs(math.log(c.kwh_an / attendu)) if attendu and e.effectif and c.kwh_an > 0 else ECART_INCONNU
    loin = 2 if metres is None else min(metres / ECHELLE_M.get(c.precision, ECHELLE_VAGUE_M), 1 if c.naf2 == PUBLIC or rue and c.precision == "rue" else 4)
    score = (0 if rue else 1.5) + loin + ecart / 2 + (0 if activite else cfg["autre_activite"]) - (cfg["numero"] if pile else 0) - (cfg["classe"] if classe else 0)
    return _Piste(e, rue, pile, classe, activite, metres, ecart, score)


def _indice(p: _Piste, precision: str) -> str:
    lieu = "même adresse" if p.numero else f"même rue, au {p.etab.numero}" if p.etab.numero else "même rue"
    if not p.activite:
        return f"{lieu}, site classé, autre activité"
    fin = ", site classé" if p.classe else ""
    if p.rue:
        return f"{lieu}, même activité{fin}"
    if p.metres is None or precision not in ECHELLE_M:
        return f"même activité, même commune{fin}"
    return f"même activité, à {p.metres / 1000:.1f} km".replace(".", ",") + fin


def _nom(c, e: Etablissement) -> str:
    return e.nom if c.naf2 == PUBLIC else e.enseigne or e.nom


def _hors_sirene(classes: list[dict], etabs: list[Etablissement], pris: set[str]) -> list[Etablissement]:
    """Les sites classés que SIRENE n'a pas donnés (effectif inconnu, autre SIRET). Même premier mot, même commune : déjà connu."""
    sirets = {e.siret for e in etabs} | pris
    mots = {(e.insee, normaliser(n).split(" ")[0]) for e in etabs for n in (e.nom, e.enseigne) if n}
    return [Etablissement(siret=s["siret"] or "icpe:" + s["nom"], nom=s["nom"], enseigne=None, naf="", naf2=s["naf2"] or "", effectif=None, adresse=s["adresse"],
                          numero=s["numero"], voie=s["voie"], insee=s["insee"], lat=s["lat"], lon=s["lon"])
            for s in classes if s["siret"] not in sirets and (s["insee"], normaliser(s["nom"]).split(" ")[0]) not in mots]


def _departager(listes: list[tuple], cfg: dict) -> set[int]:
    """Une entreprise n'est la meilleure piste que d'un site : celui qui lui ressemble le plus. Ailleurs, elle recule.
    Rend les pistes qu'un autre site réclame autant ou plus : elles ne sont jamais fortes."""
    demandes: dict[str, list] = {}
    for c, l in listes:
        if l and c.naf2 != PUBLIC:
            demandes.setdefault(l[0].etab.siret, []).append((l[0].score, id(c)))
    disputees = set()
    for c, l in listes:
        for p in l:
            autres = [score for score, qui in demandes.get(p.etab.siret, []) if qui != id(c)]
            if c.naf2 != PUBLIC and autres and min(autres) <= p.score:
                disputees.add(id(p))
                if min(autres) < p.score:
                    p.score += cfg["reclamee"]
        l.sort(key=lambda p: p.score)
    return disputees


def proposer(consos: list, etabs: list[Etablissement], ratios: Ratios, cfg: dict, classes: list[dict] = ()) -> None:
    """Remplit le champ pistes des voisins sans nom : [{nom, indice, forte}], la meilleure d'abord."""
    pris = {c.siret for c in consos if c.siret and c.naf2 != PUBLIC}
    libres = {e.siret: e for e in etabs if e.siret not in pris}
    classees = {s["siret"] for s in classes if s["siret"]}
    absents = _hors_sirene(classes, etabs, pris)
    par_activite: dict[tuple[str, str], list] = {}
    par_rue: dict[tuple[str, str], list] = {}
    for e, classe in [*((e, e.siret in classees) for e in libres.values()), *((e, True) for e in absents)]:
        fiche = (e, classe, None if e.lat is None or e.lon is None else l93(e.lat, e.lon))
        par_activite.setdefault((e.insee, e.naf2), []).append(fiche)
        if classe and e.voie:
            par_rue.setdefault((e.insee, _rue(e.voie)), []).append(fiche)
    listes = []
    for c in consos:
        if c.mention_nom != "inconnue":
            continue
        numero, voie = decouper_adresse(c.adresse)
        voie, ici = _rue(voie), l93(c.lat, c.lon)
        fiches = list(par_activite.get((c.insee, c.naf2), []))
        if c.kwh_an >= cfg["classe_min_mwh"] * 1000:      # l'activité d'Enedis et celle du registre diffèrent parfois : un entrepôt, un siège
            fiches += [f for f in par_rue.get((c.insee, voie), []) if f[0].naf2 != c.naf2]
        listes.append((c, sorted((_pister(c, numero, voie, e, classe, position, ici, ratios, cfg) for e, classe, position in fiches), key=lambda p: p.score)))
    disputees = _departager(listes, cfg)
    for c, toutes in listes:
        uniques: dict[str, _Piste] = {}
        for p in toutes:
            uniques.setdefault(_nom(c, p.etab), p)
        if not uniques:
            continue
        noms, classement = list(uniques), list(uniques.values())
        premier, seul = classement[0], len(classement) == 1
        nette = seul or classement[1].score - premier.score > cfg["marge"]
        forte = (nette and premier.activite and id(premier) not in disputees and premier.ecart < math.log(cfg["taille"])
                 and (seul or premier.score < cfg["surs"]))
        c.pistes = [{"nom": nom, "indice": _indice(p, c.precision), "forte": forte and p is premier}
                    for nom, p in list(zip(noms, classement))[:cfg["maximum"]]
                    if p.score <= cfg["score_max"] and p.score - premier.score <= cfg["ecart_max"]]
