"""Partage de la production entre consommateurs, quart d'heure par quart d'heure."""
from dataclasses import dataclass
from typing import Literal

import numpy as np

from .calendrier import Calendrier

ETE = [6, 7]  # juillet et août (mois comptés à partir de 0)


@dataclass
class Partage:
    total_kwh: float
    par_conso: np.ndarray
    autoconsommation: float  # part de la production consommée par le périmètre
    autoproduction: float | None  # part de la consommation couverte


def partager(p: np.ndarray, charges: np.ndarray) -> Partage:
    """p : production par quart d'heure ; charges : consommateurs × quarts. Clé par défaut d'Enedis : au prorata."""
    somme = charges.sum(axis=0)
    partage = np.minimum(p, somme)
    par_conso = charges @ np.divide(partage, somme, out=np.zeros(len(p)), where=somme > 0)
    total, production, consommation = float(partage.sum()), float(p.sum()), float(somme.sum())
    return Partage(total, par_conso, total / production if production else 0.0,
                   total / consommation if consommation else None)


def seul(p: np.ndarray, c: np.ndarray, cal: Calendrier) -> tuple[float, float]:
    """(solaire consommé dans l'année, régularité) d'un consommateur seul face à la centrale.

    Régularité : couverture de la production au pire moment (week-end et fériés, ou juillet et août), rapportée
    à la couverture de la semaine hors été.
    """
    absorbe = np.minimum(p, c)

    def couverture(moments):
        production = p[moments].sum()
        return absorbe[moments].sum() / production if production else 0.0

    ete = np.isin(cal.mois, ETE)
    semaine = couverture((cal.type_jour == 0) & ~ete)
    pire = min(couverture(cal.type_jour != 0), couverture(ete))
    return float(absorbe.sum()), float(min(1.0, pire / semaine)) if semaine else 0.0


def verdict(absorbe_kwh: float, regularite: float, cfg: dict) -> Literal["bon", "moyen", "faible"]:
    """Note d'un consommateur seul face à la centrale."""
    seuils = cfg["verdict"]
    if absorbe_kwh >= seuils["bon_mwh"] * 1000 and regularite >= seuils["bon_regularite"]:
        return "bon"
    return "moyen" if absorbe_kwh >= seuils["moyen_mwh"] * 1000 else "faible"
