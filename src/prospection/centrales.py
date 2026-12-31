"""Centrales solaires du registre national (ODRÉ) : lecture, contrat probable, production annuelle, alertes.

Au registre, puismaxinstallee est la puissance de raccordement : la puissance crête des panneaux peut être
plus élevée.
"""
import urllib.parse
from dataclasses import dataclass, field
from datetime import date

from . import config, http

SURPLUS = "autoconsommation probable, surplus seulement"


@dataclass
class Contrat:
    libelle: str
    acc: str  # "oui" | "à vérifier"
    interet: int  # 1 à 3, selon le gain du producteur aux prix validés


@dataclass
class Centrale:
    id: str
    nom: str | None
    insee: str
    commune: str
    kw: float
    date_service: date | None
    kwh_injecte: float | None
    kwh_an: float | None = None
    origine_production: str | None = None  # "registre" | "estimé"
    contrat: Contrat | None = None
    alertes: list[str] = field(default_factory=list)
    lat: float | None = None
    lon: float | None = None
    localisation: str | None = None
    inclinaison: float = 30.0
    azimut: float = 180.0


def contrat_probable(service: date | None, kw: float, cfg: dict) -> Contrat:
    """Contrat de vente probable d'après la date et la puissance. Toujours à confirmer avec le producteur."""
    c = cfg["contrats"]
    if kw > c["s21_max_kw"]:
        return Contrat("Appel d'offres probable", "à vérifier", 2)
    if service is None:
        return Contrat("Date de mise en service inconnue", "à vérifier", 1)
    if service >= c["tarif_juin_2026_depuis"] and kw <= c["tarif_juin_2026_max_kw"]:
        return Contrat("S21 au tarif de juin 2026 possible", "oui", 3)
    if service >= c["s21_probable_depuis"]:
        return Contrat("S21 probable", "oui", 1)
    if service >= c["debut_s21"]:
        return Contrat("S21 ou S17", "à vérifier", 1)
    return Contrat("Contrat antérieur au S21", "à vérifier", 1)


def _plus_d_un_an(c: Centrale, registre: date) -> bool:
    return c.date_service is not None and (registre - c.date_service).days > 365


def production_annuelle(c: Centrale, kwh_par_kw: float, registre: date) -> tuple[float, str]:
    """Énergie disponible sur un an : celle injectée au registre si elle couvre un an, sinon le modèle."""
    modele = c.kw * kwh_par_kw
    injecte = c.kwh_injecte or 0
    if injecte > 0 and (_plus_d_un_an(c, registre) or injecte >= modele):
        return injecte, "registre"
    return modele, "estimé"


def alertes(c: Centrale, registre: date, cfg: dict) -> list[str]:
    regles, resultat = cfg["regles"], []
    if c.kw >= regles["puissance_max_kw"]:      # il faut strictement moins
        resultat.append(f"dépasse le plafond de {regles['puissance_max_kw'] / 1000:g} MW")
    if c.kwh_injecte and _plus_d_un_an(c, registre) and c.kwh_injecte / c.kw < regles["surplus_kwh_par_kw"]:
        resultat.append(SURPLUS)
    if (c.kwh_injecte or 0) / c.kw > regles["rendement_max_kwh_par_kw"]:
        resultat.append("puissance crête sans doute supérieure au raccordement")
    return resultat


def depuis_lignes(lignes: list[dict], registre: date, cfg: dict) -> list[Centrale]:
    resultat = []
    for ligne in lignes:
        nom = (ligne.get("nominstallation") or "").strip()
        jour = ligne.get("datemiseenservice_date")
        injecte = ligne.get("energieannuelleglissanteinjectee")
        c = Centrale(
            id=ligne["codeeicresourceobject"],
            nom=None if nom.lower() in ("", "confidentiel") else nom,
            insee=ligne["codeinseecommune"],
            commune=ligne["commune"],
            kw=float(ligne["puismaxinstallee"]),
            date_service=date.fromisoformat(jour) if jour else None,
            kwh_injecte=None if injecte is None else float(injecte),
        )
        c.contrat = contrat_probable(c.date_service, c.kw, cfg)
        c.alertes = alertes(c, registre, cfg)
        resultat.append(c)
    return resultat


def _cache(cfg: dict):
    return config.RACINE / cfg["chemins"]["brut"] / "registre"


def date_registre(cfg: dict) -> date:
    meta = http.get_json(cfg["sources"]["registre"]["base"], _cache(cfg))
    return date.fromisoformat(meta["metas"]["default"]["modified"][:10])


def lire_registre(cfg: dict) -> list[Centrale]:
    src = cfg["sources"]["registre"]
    filtre = (f'codeepci="{cfg["zone"]["epci"]}" and filiere="Solaire" and nbinstallations=1 '
              f'and puismaxinstallee>={src["puissance_min_kw"]}')
    lignes, total = [], 1
    while len(lignes) < total:
        url = f"{src['base']}/records?" + urllib.parse.urlencode(
            {"where": filtre, "limit": 100, "offset": len(lignes), "order_by": "codeeicresourceobject"})
        page = http.get_json(url, _cache(cfg))
        total = page["total_count"]
        if not page["results"]:
            break
        lignes += page["results"]
    return depuis_lignes(lignes, date_registre(cfg), cfg)
