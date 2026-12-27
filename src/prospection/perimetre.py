"""Quels consommateurs peuvent participer avec une centrale : cercle de 2 km, ou dérogation à 10 et 20 km."""
import csv
from collections.abc import Set
from typing import Literal

import numpy as np

from . import config
from .centrales import Centrale
from .consommateurs import Consommateur
from .localisation import l93

_REGLES = config.charger()["perimetre"]
RAYON_M = _REGLES["diametre_km"] * 500  # cercle de 2 km de diamètre : deux participants sont toujours à 2 km au plus
PAS_M = 100
NIVEAUX = {km: set(_REGLES[f"niveaux_{km}km"]) for km in (10, 20)}


def jusqua(niveau: int | None) -> int:
    """Le plus grand périmètre, en km, auquel une commune de ce niveau de densité a droit, dérogation comprise."""
    return next((km for km in (20, 10) if niveau in NIVEAUX[km]), 2)


def lire_densite() -> dict[str, int]:
    """Grille communale de densité de l'INSEE : code de la commune -> niveau, de 1 (dense) à 7 (très dispersé)."""
    with (config.RACINE / "donnees" / "densite_communes.csv").open(encoding="utf-8") as f:
        return {l["insee"]: int(l["niveau"]) for l in csv.DictReader(f)}


def _positions(consos: list[Consommateur]) -> np.ndarray:
    return np.array([l93(c.lat, c.lon) for c in consos])


def cercle_2km(centrale: Centrale, consos: list[Consommateur], accords: Set[str] = frozenset()) -> list[Consommateur]:
    """Le cercle de 2 km de diamètre qui contient la centrale : d'abord celui qui garde le plus de consommation déjà
    d'accord (accords : leurs identifiants), puis celui qui capte le plus de consommation."""
    if not consos:
        return []
    pas = np.arange(-RAYON_M, RAYON_M + 1, PAS_M)
    decalages = np.array([(x, y) for x in pas for y in pas if x * x + y * y <= RAYON_M ** 2])
    decalages = decalages[np.argsort((decalages ** 2).sum(axis=1), kind="stable")]  # à égalité, le plus proche
    centres = np.array(l93(centrale.lat, centrale.lon)) + decalages
    positions = _positions(consos)
    dedans = ((centres[:, None, :] - positions[None, :, :]) ** 2).sum(axis=2) <= RAYON_M ** 2
    kwh = np.array([c.kwh_an for c in consos])
    acquis = dedans @ (kwh * [c.id in accords for c in consos])
    meilleur = np.argmax(np.where(acquis >= acquis.max() - 1e-6, dedans @ kwh, -1))
    return [c for c, retenu in zip(consos, dedans[meilleur]) if retenu]


def cercle_derogation(centrale: Centrale, consos: list[Consommateur], km: Literal[10, 20],
                      densite: dict[str, int]) -> list[Consommateur] | None:
    """Cercle de 10 ou 20 km de diamètre autour de la centrale ; None si sa commune n'y a pas droit."""
    admis = NIVEAUX[km]
    if densite.get(centrale.insee) not in admis:
        return None
    candidats = [c for c in consos if densite.get(c.insee) in admis]
    if not candidats:
        return []
    ecarts = _positions(candidats) - np.array(l93(centrale.lat, centrale.lon))
    dedans = (ecarts ** 2).sum(axis=1) <= (km * 500) ** 2
    return [c for c, retenu in zip(candidats, dedans) if retenu]
