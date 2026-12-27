"""Les quarts d'heure d'une année, découpés à l'heure de Paris.

easter() et holidays() viennent de gabrielkasmi/acc-simulator (licence MIT, voir LICENSE-acc-simulator).
"""
import datetime as dt
from zoneinfo import ZoneInfo

import numpy as np

PARIS = ZoneInfo("Europe/Paris")
PAS_S = 900


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31
    da = (h + l - 7 * m + 114) % 31 + 1
    return dt.date(y, mo, da)


def holidays(y):
    """Jours fériés de métropole de l'année y."""
    p = easter(y)
    fixes = [(1, 1), (5, 1), (5, 8), (7, 14), (8, 15), (11, 1), (11, 11), (12, 25)]
    mobiles = [p + dt.timedelta(days=j) for j in (1, 39, 50)]
    return {dt.date(y, m, j) for m, j in fixes} | set(mobiles)


class Calendrier:
    """Pour chaque quart d'heure de l'année : mois, type de jour, rang dans la journée et case du jour type.

    type_jour : 0 semaine, 1 samedi, 2 dimanche ou férié. idx = mois*288 + type_jour*96 + quart.
    """

    def __init__(self, annee: int):
        self.annee = annee
        self.t0 = int(dt.datetime(annee, 1, 1, tzinfo=PARIS).timestamp())
        fin = int(dt.datetime(annee + 1, 1, 1, tzinfo=PARIS).timestamp())
        self.n = (fin - self.t0) // PAS_S
        # Les heures d'été commencent et finissent le dernier dimanche de mars et d'octobre à 01:00 UTC.
        def bascule(mois):
            jour = max(d for d in range(25, 32) if dt.date(annee, mois, d).weekday() == 6)
            return int(dt.datetime(annee, mois, jour, 1, tzinfo=dt.timezone.utc).timestamp())

        u = self.t0 + PAS_S * np.arange(self.n)
        local = (u + np.where((u >= bascule(3)) & (u < bascule(10)), 7200, 3600)).astype("datetime64[s]")
        jours = local.astype("datetime64[D]")
        self.mois = local.astype("datetime64[M]").astype(int) % 12
        self.quart = (local - jours).astype(int) // PAS_S
        feries = np.array(sorted(holidays(annee)), "datetime64[D]")
        semaine = (jours.astype(int) + 3) % 7  # 0 = lundi (le 1er janvier 1970 était un jeudi)
        self.type_jour = np.where(np.isin(jours, feries) | (semaine == 6), 2, (semaine == 5).astype(int))
        self.idx = self.mois * 288 + self.type_jour * 96 + self.quart
