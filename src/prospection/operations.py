"""Opérations d'autoconsommation collective déjà en service, notées à la main dans donnees/operations.csv.

Leurs centrales ne sont pas des prospects. Leurs participants non plus : un point de livraison ne peut être que dans une
opération à la fois (modèle de convention Enedis-FOR-CF_01E, version de juillet 2022, à revérifier).
"""
import csv
import re
from datetime import date
from pathlib import Path

COLONNES = {"operation", "type", "id", "nom", "note", "source", "vu"}
FORMES = {"centrale": r"\S+", "siret": r"\d{14}", "consommateur": r"m-[0-9a-f]{12}"}


class FichierInvalide(ValueError):
    """operations.csv ne peut pas être appliqué tel quel."""


def _defaut(l: dict) -> str | None:
    if not l["operation"]:
        return "opération absente"
    if l["type"] not in FORMES:
        return f"type « {l['type']} » inconnu"
    if not re.fullmatch(FORMES[l["type"]], l["id"]):
        return f"identifiant « {l['id']} » mal écrit pour le type {l['type']}"
    if not (l["source"].startswith("https://") or l["source"] == "article public"):
        return "source absente"
    try:
        date.fromisoformat(l["vu"])
    except ValueError:
        return "date attendue sous la forme AAAA-MM-JJ"
    return None


def lire(chemin: Path) -> list[dict]:
    if not Path(chemin).exists():
        return []
    with open(chemin, newline="", encoding="utf-8-sig") as f:
        lecteur = csv.DictReader(f)
        if set(lecteur.fieldnames or []) != COLONNES:
            raise FichierInvalide("operations.csv, colonnes attendues, séparées par des virgules : "
                                  "operation, type, id, nom, note, source, vu")
        lignes = []
        for l in lecteur:
            l = {k: (l[k] or "").strip() for k in COLONNES}
            if l["type"] == "siret":
                l["id"] = "".join(l["id"].split())
            defaut = _defaut(l)
            if defaut:
                raise FichierInvalide(f"operations.csv, ligne {lecteur.line_num} : {defaut}")
            lignes.append(l)
    return lignes


def retirer(centrales: list, consos: list, lignes: list[dict]) -> tuple[list, list, dict]:
    """Centrales et consommateurs restants, et bilan de ce qui est retiré.

    Un SIRET introuvable est normal (site trop petit pour nos données) : il est nommé dans le rapport. Une centrale ou
    une empreinte m-… introuvable arrête tout : on croirait retiré un site qui est encore compté.
    """
    ids = {t: {l["id"] for l in lignes if l["type"] == t} for t in FORMES}
    disparus = (ids["centrale"] - {c.id for c in centrales}) | (ids["consommateur"] - {c.id for c in consos})
    if disparus:
        raise FichierInvalide(f"operations.csv, identifiants absents des données : {', '.join(sorted(disparus))}")
    sort = lambda c: c.siret in ids["siret"] or c.id in ids["consommateur"]
    sortis = [c for c in consos if sort(c)]
    trouves = {c.siret for c in sortis}
    bilan = {"noms": sorted({l["operation"] for l in lignes}), "centrales": len(ids["centrale"]),
             "consommateurs": len(sortis), "kwh_an": sum(c.kwh_an for c in sortis),
             "introuvables": [l["nom"] or l["id"] for l in lignes if l["type"] == "siret" and l["id"] not in trouves]}
    return [c for c in centrales if c.id not in ids["centrale"]], [c for c in consos if not sort(c)], bilan


def note(bilan: dict) -> list[str]:
    if not bilan["noms"]:
        return []
    gwh = f"{bilan['kwh_an'] / 1e6:.1f}".replace(".", ",")
    notes = [f"Déjà en autoconsommation collective ({', '.join(bilan['noms'])}), retirés du calcul : "
             f"{bilan['centrales']} centrales et {bilan['consommateurs']} points de consommation ({gwh} GWh). "
             "Rapprochements probables, d'après des sources publiques : détail dans donnees/operations.csv",
             "Les participants de ces opérations ne sont pas tous publiés : certains restent comptés"]
    if bilan["introuvables"]:
        notes.append("Participants cités mais non reconnus dans nos données, peut-être comptés à une adresse sans nom : "
                     + ", ".join(bilan["introuvables"]))
    return notes
