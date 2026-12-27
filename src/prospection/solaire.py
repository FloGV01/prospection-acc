"""Production solaire au quart d'heure.

sun(), et le modèle de Meteo (transposition isotrope, température de Faiman, puissance PVWatts) viennent de
gabrielkasmi/acc-simulator (licence MIT, voir LICENSE-acc-simulator), adaptés du pas de 30 min à 15 min.
Météo : ERA5 2025 via Open-Meteo, livrée avec le simulateur (CC BY 4.0). Chaque valeur est la moyenne de l'heure
qui se termine à l'horodatage.
"""
import datetime as dt
import json
import math
from pathlib import Path

import numpy as np

from .calendrier import Calendrier

D2R = math.pi / 180


def maille(lat: float, lon: float) -> tuple[float, float]:
    """Maille météo de 0,5 degré d'un point (même règle que le simulateur)."""
    f = lambda v: round(math.floor(round(v, 3) / 0.5 + 0.5) * 0.5, 2)
    return f(lat), f(lon)


def sun(sec, lat, lon):
    """cos z, sin z, azimut solaire (rad, depuis le nord, sens horaire) aux secondes Unix `sec`."""
    T = (sec / 86400 + 2440587.5 - 2451545) / 36525
    L0 = (280.46646 + T * (36000.76983 + 0.0003032 * T)) % 360
    M = 357.52911 + T * (35999.05029 - 0.0001537 * T)
    Mr = M * D2R
    e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T)
    C = (np.sin(Mr) * (1.914602 - T * (0.004817 + 0.000014 * T)) + np.sin(2 * Mr) * (0.019993 - 0.000101 * T)
         + np.sin(3 * Mr) * 0.000289)
    om = (125.04 - 1934.136 * T) * D2R
    lam = (L0 + C - 0.00569 - 0.00478 * np.sin(om)) * D2R
    eps0 = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60
    eps = (eps0 + 0.00256 * np.cos(om)) * D2R
    decl = np.arcsin(np.sin(eps) * np.sin(lam))
    y = np.tan(eps / 2) ** 2
    L0r = L0 * D2R
    eot = 4 / D2R * (y * np.sin(2 * L0r) - 2 * e * np.sin(Mr) + 4 * e * y * np.sin(Mr) * np.cos(2 * L0r)
                     - 0.5 * y * y * np.sin(4 * L0r) - 1.25 * e * e * np.sin(2 * Mr))
    utc_min = np.mod(sec, 86400) / 60
    ha = ((utc_min + eot + 4 * lon) / 4 - 180) * D2R
    la = lat * D2R
    cz = np.sin(la) * np.sin(decl) + np.cos(la) * np.cos(decl) * np.cos(ha)
    az = np.arctan2(np.sin(ha), np.cos(ha) * np.sin(la) - np.tan(decl) * np.cos(la)) + np.pi
    return cz, np.sqrt(np.maximum(0, 1 - cz * cz)), az


def repartir(energie_h: np.ndarray, cosz: np.ndarray) -> np.ndarray:
    """Énergie de chaque heure -> 4 quarts d'heure, selon la hauteur du soleil (cosz : heures × sous-pas)."""
    heures = len(energie_h)
    haut = np.maximum(cosz, 0).reshape(heures, 4, -1).sum(axis=2)
    total = haut.sum(axis=1, keepdims=True)
    parts = np.divide(haut, total, out=np.zeros_like(haut), where=total > 0)
    return (energie_h[:, None] * parts).ravel()


class Meteo:
    """Une maille météo : une année d'heures ERA5 et la position du soleil au point de la maille."""

    def __init__(self, chemin: Path, lat: float, lon: float, params: dict):
        w = json.loads(Path(chemin).read_text())
        f = lambda cle, defaut=np.nan: np.array([defaut if v is None else v for v in w[cle]], float)
        t = np.array(w["t"], float)
        cal = Calendrier(dt.datetime.fromtimestamp(t[0], dt.timezone.utc).year)
        if len(t) * 4 != cal.n or t[0] != cal.t0 + 3600 or not np.all(np.diff(t) == 3600):
            raise ValueError(f"Météo incomplète ou décalée : {chemin} ({len(t)} heures)")
        ghi, direct = f("ghi"), f("dir")
        self.ta, self.ws = f("ta"), f("ws", 1.0)
        sous = params["substeps"]
        sec = t[:, None] - 3600 + (np.arange(sous) + 0.5) * 3600 / sous
        self.cz, self.sz, self.az = sun(sec, lat, lon)
        self.jour = self.cz > 0
        self.scz = np.where(self.jour, self.cz, 0).sum(axis=1)
        self.ok = self.jour.any(axis=1) & ~np.isnan(ghi) & ~np.isnan(direct) & (ghi > 0)
        self.g0, self.d0 = np.nan_to_num(ghi), np.nan_to_num(direct)
        self.diffus = np.maximum(0, self.g0 - np.maximum(0, self.d0))
        self.p = params

    def par_kwc(self, inclinaison: float, azimut: float) -> np.ndarray:
        """kWh par kWc et par quart d'heure d'un plan (azimut depuis le nord : 180 = sud), pertes comprises."""
        p = self.p
        cb, sb, ap = math.cos(inclinaison * D2R), math.sin(inclinaison * D2R), azimut * D2R
        incidence = np.maximum(0, self.cz * cb + self.sz * sb * np.cos(self.az - ap))
        sct = np.where(self.jour, incidence, 0).sum(axis=1)
        rb = np.where(self.scz > 0, np.minimum(p["rb_max"], sct / np.where(self.scz > 0, self.scz, 1)), 0)
        poa = np.maximum(0, self.d0) * rb + self.diffus * (1 + cb) / 2 + self.g0 * p["albedo"] * (1 - cb) / 2
        fk = poa / 1000
        if p["temperature_correction"]:
            tc = self.ta + poa / (p["faiman_u0"] + p["faiman_u1"] * np.maximum(0, self.ws))
            fk = np.where(np.isnan(self.ta), fk, fk * (1 + p["gamma"] * (tc - 25)))
        return repartir(np.where(self.ok, fk, 0), self.cz) * p["pr"]
