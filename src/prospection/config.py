"""Lecture de config.toml : zone, sources, seuils, prix et contrats."""
import tomllib
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]


def charger(chemin: Path | None = None, epci: str | None = None) -> dict:
    """La configuration d'une zone étudiée : cfg["zone"], et ses propres dossiers de travail, de sortie et d'app. Sans epci, la première."""
    with open(chemin or RACINE / "config.toml", "rb") as f:
        cfg = tomllib.load(f)
    zone = next((z for z in cfg["zones"] if epci in (None, z["epci"])), None)
    if zone is None:
        raise ValueError(f"Zone inconnue : {epci}. L'ajouter dans config.toml, partie [[zones]].")
    cfg["zone"] |= zone
    cfg["chemins"] |= {k: f"{cfg['chemins'][k]}/{zone['epci']}" for k in ("travail", "sortie", "app")} | {"commun": cfg["chemins"]["travail"]}
    return cfg
