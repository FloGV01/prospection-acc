"""Lecture de config.toml : zone, sources, seuils, prix et contrats."""
import tomllib
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]


def charger(chemin: Path | None = None) -> dict:
    with open(chemin or RACINE / "config.toml", "rb") as f:
        return tomllib.load(f)
