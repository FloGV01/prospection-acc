"""Noms confirmés par Florent, un par un, dans donnees/noms.csv. Seul endroit où un site mesuré sans nom en reçoit un sûr.
Noms trouvés par recherche, dans donnees/noms-probables.csv : montrés comme probables, avec leur preuve."""
import csv
import re
from datetime import date
from pathlib import Path

from .operations import FichierInvalide, exigees, zone_juste

COLONNES = {"id", "nom", "siret", "preuve", "vu", "zone"}
PROBABLES = {"cle", "nom", "preuve", "vu", "zone"}


def _juste(l: dict) -> bool:
    try:
        date.fromisoformat(l["vu"])
    except ValueError:
        return False
    return bool(re.fullmatch(r"m-[0-9a-f]{12}", l["id"]) and l["nom"] and re.fullmatch(r"\d{14}", l["siret"]) and l["preuve"] and zone_juste(l))


def lire(chemin: Path) -> list[dict]:
    if not Path(chemin).exists():
        return []
    with open(chemin, newline="", encoding="utf-8-sig") as f:
        lecteur = csv.DictReader(f)
        if set(lecteur.fieldnames or []) != COLONNES:
            raise FichierInvalide("noms.csv, colonnes attendues, séparées par des virgules : id, nom, siret, preuve, vu, zone")
        lignes = []
        for l in lecteur:
            l = {k: (l[k] or "").strip() for k in COLONNES}
            if not _juste(l) or l["id"] in {x["id"] for x in lignes}:
                raise FichierInvalide(f"noms.csv, ligne {lecteur.line_num} : incomplète, mal écrite ou en double")
            lignes.append(l)
    return lignes


def appliquer(mesures: list, lignes: list[dict], zone: str | None = None) -> set[str]:
    """Nomme les sites mesurés. Renvoie les SIRET déjà comptés dans une mesure : les estimer les compterait deux fois."""
    sites = {c.id: c for c in mesures}
    if disparus := sorted({l["id"] for l in exigees(lignes, zone)} - set(sites)):
        raise FichierInvalide(f"noms.csv, sites absents des données : {', '.join(disparus)}")
    lignes = [l for l in lignes if l["id"] in sites]
    for l in lignes:
        c = sites[l["id"]]
        c.nom, c.mention_nom, c.siret, c.candidats = l["nom"], "confirmée", l["siret"], []
    return {l["siret"] for l in lignes}


def lire_probables(chemin: Path) -> list[dict]:
    if not Path(chemin).exists():
        return []
    with open(chemin, newline="", encoding="utf-8-sig") as f:
        lecteur = csv.DictReader(f)
        if set(lecteur.fieldnames or []) != PROBABLES:
            raise FichierInvalide("noms-probables.csv, colonnes attendues, séparées par des virgules : cle, nom, preuve, vu, zone")
        lignes = []
        for l in lecteur:
            l = {k: (l[k] or "").strip() for k in PROBABLES}
            try:
                date.fromisoformat(l["vu"])
                juste = re.fullmatch(r"[0-9a-f]{12}", l["cle"]) and l["nom"] and l["preuve"] and zone_juste(l) and l["cle"] not in {x["cle"] for x in lignes}
            except ValueError:
                juste = False
            if not juste:
                raise FichierInvalide(f"noms-probables.csv, ligne {lecteur.line_num} : incomplète, mal écrite ou en double")
            lignes.append(l)
    return lignes


def proposer(voisins: list[dict], lignes: list[dict], zone: str | None = None) -> int:
    """Donne ces noms aux sites de l'app encore inconnus. Un nom déjà connu n'est jamais remplacé. Renvoie le nombre de noms donnés."""
    sites, donnes = {v["cle"]: v for v in voisins}, 0
    if disparus := sorted({l["cle"] for l in exigees(lignes, zone)} - set(sites)):
        raise FichierInvalide(f"noms-probables.csv, sites absents des données : {', '.join(disparus)}")
    for l in (l for l in lignes if l["cle"] in sites):
        if sites[l["cle"]]["mention_nom"] == "inconnue":
            sites[l["cle"]].update(nom=l["nom"], mention_nom="probable", preuve=l["preuve"])
            donnes += 1
    return donnes
