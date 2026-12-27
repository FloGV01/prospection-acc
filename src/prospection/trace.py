"""La carte de la page : des kilomètres vers l'est et vers le bas de l'écran, depuis le centre de la zone."""
import math

KM_PAR_DEGRE = 111.32


def km(lon: float, lat: float, origine: tuple[float, float]) -> list[float]:
    lon0, lat0 = origine
    return [round((lon - lon0) * KM_PAR_DEGRE * math.cos(math.radians(lat0)), 3) + 0.0,
            round((lat0 - lat) * KM_PAR_DEGRE, 3) + 0.0]


def degres(x: float, y: float, origine: tuple[float, float]) -> tuple[float, float]:
    """L'inverse de km : longitude et latitude."""
    lon0, lat0 = origine
    return lon0 + x / (KM_PAR_DEGRE * math.cos(math.radians(lat0))), lat0 - y / KM_PAR_DEGRE


def trace(points, origine, ferme: bool) -> str:
    return "M" + "L".join("{} {}".format(*km(p[0], p[1], origine)) for p in points) + ("Z" if ferme else "")
