"""Prix plancher d'une centrale : ce que son contrat lui paie déjà, d'après les barèmes officiels de tarifs.toml.

Toujours une supposition : ni le contrat ni la date de la demande de raccordement ne sont publics.
"""
import calendar
import tomllib
from datetime import date, timedelta

from . import centrales, config

DEMANDER = "Tarif inconnu : à demander au producteur"


def charger() -> dict:
    with open(config.RACINE / "tarifs.toml", "rb") as f:
        return tomllib.load(f)


def reculer(jour: date, mois: int) -> date:
    n = jour.year * 12 + jour.month - 1 - mois
    an, m = n // 12, n % 12 + 1
    return date(an, m, min(jour.day, calendar.monthrange(an, m)[1]))


def valeur(table: list, jour: date) -> float | None:
    """Le dernier prix en vigueur à cette date ; rien avant le début du barème."""
    return next((p for debut, p in reversed(table) if debut <= jour.isoformat()), None)


def _resultat(prix, origine: str, source: str, kw: float) -> dict:
    """complement : au-dessus de 500 kW, un complément de rémunération s'ajoute au prix de marché."""
    return {"prix": prix and [round(p, 1) for p in prix], "origine": origine, "source": source, "complement": kw > 500}


def _tarif(kw: float, demande: date, t: dict) -> tuple[float, str] | None:
    jour, tarifs = demande.isoformat(), t["tarifs"]
    if kw <= 100:
        sorte = "S21" if jour >= tarifs["s21_100"][0][0] else "S17"
        prix = valeur(tarifs[sorte.lower() + "_100"], demande)
    else:
        sorte = "Appel d'offres simplifié" if jour >= tarifs["aos_500"][0][0] else "S21"
        prix = valeur(tarifs["aos_500" if sorte != "S21" else "s21_500"], demande)
    return prix and (prix, sorte)


def _appel(table: list, service: date, mois: list[int]) -> list[float] | None:
    """Prix des périodes d'appel d'offres possibles ; au milieu, la plus proche du délai habituel."""
    tot, retenu, tard = (reculer(service, m).isoformat() for m in mois)
    possibles = [(d, p) for d, p in table if tot <= d <= tard]
    if not possibles:
        return None
    proche = min(possibles, key=lambda x: abs(date.fromisoformat(x[0]) - date.fromisoformat(retenu)))
    return [min(p for _, p in possibles), proche[1], max(p for _, p in possibles)]


def estimer(ident: str, kw: float, service: date | None, t: dict) -> dict:
    h = t["hypotheses"]
    if l := t["laureats"].get(ident):
        nom = f"{'Lauréat' if l['sur'] == 'nom' else 'Lauréat probable'} : {l['projet']}, {l['appel']}"
        if "entre" in l:
            bas, haut = l["entre"]
            return _resultat([bas, (bas + haut) / 2, haut], "lauréat", nom + ". Prix non publié : entre les périodes voisines", kw)
        e = h["ecart_laureat"]
        return _resultat([l["prix"] * (1 - e), l["prix"], l["prix"] * (1 + e)], "lauréat", nom + ". Prix moyen de la période", kw)
    if service is None:
        return _resultat(None, "inconnu", DEMANDER, kw)
    if kw <= 500:
        tot, mois, tard = h["demande_mois"]
        if retenu := _tarif(kw, reculer(service, mois), t):
            prix = [x[0] for m in range(tard, tot + 1) if (x := _tarif(kw, reculer(service, m), t))]
            return _resultat([min(prix), retenu[0], max(prix)], "barème",
                             f"{retenu[1]}, demande de raccordement supposée un an avant la mise en service", kw)
        if kw <= 100:
            return _resultat(None, "inconnu", DEMANDER, kw)
    famille = "batiment_2" if kw > 500 else "cre4_batiment_1"
    if prix := _appel(t["appels"][famille], service, h["laureat_mois"]):
        return _resultat(prix, "appel d'offres", "Appel d'offres bâtiment supposé, lauréat non retrouvé. Prix moyens d'après la date", kw)
    return _resultat(None, "inconnu", DEMANDER, kw)


def crete(ident: str, t: dict) -> int | None:
    """La puissance des panneaux en kWc, publiée pour les lauréats seulement. Le registre ne donne que le raccordement."""
    l = t["laureats"].get(ident)
    return round(l["mwc"] * 1000) if l and l.get("mwc") else None


TRANCHES = {"100": 100, "500": 500, "plus": 501}      # un kW de chaque tranche : à l'intérieur, tout est identique


def baremes(t: dict, cfg: dict, debut: date = date(2010, 1, 1), fin: date = date(2036, 1, 1)) -> dict:
    """Prix et contrat supposés selon la puissance et la date, pour la page : une ligne à chaque jour où quelque chose change.
    Avant le début, aucun barème n'est connu : la première ligne vaut pour toutes les dates plus anciennes."""
    def cases(jour):
        l = []
        for kw in TRANCHES.values():
            c = centrales.contrat_probable(jour, kw, cfg)
            l.append({"plancher": estimer("", kw, jour, t), "contrat": c.libelle, "acc": c.acc, "interet": c.interet})
        return l

    lignes, jour = [], debut
    while jour < fin:
        if not lignes or cases(jour) != lignes[-1][1]:
            lignes.append([jour.isoformat(), cases(jour)])
        jour += timedelta(1)
    return {"tranches": list(TRANCHES), "depuis": lignes, "sans_date": cases(None)}
