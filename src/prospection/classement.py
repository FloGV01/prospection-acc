"""Classement des centrales : énergie partageable par tranches, puis contrat, puis confiance, puis kWh."""
from dataclasses import dataclass, field

from . import config
from .centrales import Centrale
from .consommateurs import Consommateur
from .localisation import PROBABLE


@dataclass
class Ligne:
    id: str
    partage_kwh: float
    interet: int
    confiance: str
    centrale: Centrale | None = None
    autoconsommation: float = 0.0
    autoproduction: float | None = None
    retenus: list[tuple[Consommateur, float]] = field(default_factory=list)  # avec leur part, en kWh par an
    meilleurs: list[dict] = field(default_factory=list)
    bons: int = 0  # consommateurs au verdict « bon »
    derogations: dict[int, dict | None] = field(default_factory=dict)  # 10 et 20 km ; None : commune non admise
    plancher: dict = field(default_factory=dict)
    alertes: list[str] = field(default_factory=list)


def confiance_centrale(centrale: Centrale, retenus: list[tuple[Consommateur, float]]) -> str:
    """Note qui couvre au moins la moitié de l'énergie partagée, en partant de A. Mal localisée : D.
    Position seulement probable, ou principaux consommateurs placés au centre d'une zone : la note est plafonnée, l'énergie dépend de leur place."""
    total = sum(kwh for _, kwh in retenus)
    if centrale.localisation == "à localiser" or total <= 0:
        return "D"
    cumul = 0.0
    for note in "ABC":
        cumul += sum(kwh for c, kwh in retenus if c.confiance == note)
        if cumul >= total / 2:
            plafond = config.charger()["classement"]["note_max_position_approximative"]
            return max(note, plafond) if alerte_position(retenus) or centrale.localisation == PROBABLE else note
    return "D"


def alerte_position(retenus: list[tuple[Consommateur, float]]) -> str | None:
    """Prévient quand l'essentiel de l'énergie va à des consommateurs placés au centre d'une zone."""
    flou = sum(kwh for c, kwh in retenus if c.precision == "zone")
    if flou and flou > sum(kwh for _, kwh in retenus) / 2:
        return "position approximative des principaux consommateurs"
    return None


def trier(lignes: list[Ligne]) -> list[Ligne]:
    tranches = config.charger()["classement"]["tranches_mwh"]

    def cle(l: Ligne):
        tranche = sum(l.partage_kwh >= borne * 1000 for borne in tranches)
        return -tranche, -l.interet, l.confiance, -l.partage_kwh

    return sorted(lignes, key=cle)
