"""Où une centrale peut être, d'après son nom : entreprises (SIRENE) et lieux nommés (IGN).

Une centrale solaire est souvent une société déclarée à l'adresse des panneaux (activité 35.11Z). Ce sont des pistes :
une adresse peut être celle du siège. Le nom d'un particulier ne sort jamais : seule son adresse aide, si la centrale porte son nom."""
import math
import re
from datetime import date

from shapely.geometry import Point, shape

from .centrales import Centrale
from .entreprises import Etablissement, depuis_resultats, _chercher, normaliser
from .localisation import _METIERS, l93, mots_utiles

SOLAIRE = "35.11Z"
_AUTRES_ENERGIES = ("hydro", "biogaz", "methan", "eolien", "barrage", "cogeneration")      # même code d'activité, pas du solaire
# Mots trop vagues pour une entreprise, mais qui désignent une sorte de lieu.
NATURES = {"scolaire": "Enseignement primaire", "ecole": "Enseignement primaire", "tennis": "Autre équipement sportif", "mairie": "Mairie"}


def solaires(insee: str, cfg: dict) -> list[Etablissement]:
    """Les producteurs d'électricité déclarés dans une commune."""
    return [e for e in depuis_resultats(_chercher({"code_commune": insee, "activite_principale": SOLAIRE}, cfg))
            if e.insee == insee and e.naf == SOLAIRE]


def lire_lieux(objets: list[dict], contours: dict[str, object]) -> list[dict]:
    """Lieux nommés de l'IGN, avec leur commune (code INSEE -> contour)."""
    lieux = []
    for o in objets:
        nom = o["properties"].get("toponyme")
        if not nom:
            continue
        centre = shape(o["geometry"]).centroid
        insee = next((i for i, forme in contours.items() if forme.contains(Point(centre.x, centre.y))), None)
        if insee:
            lieux.append({"nom": nom, "nature": o["properties"].get("nature"), "insee": insee, "lat": centre.y, "lon": centre.x})
    return lieux


def _voie(adresse: str) -> str:
    """« 12 RUE DU PORT 01150 BLYES » -> « 12 Rue du Port »."""
    mots = re.sub(r"\s*\d{5}\s+\D*$", "", adresse or "").lower().split()
    petits = ("de", "du", "des", "la", "le", "les", "et", "a", "sur")
    grand = lambda m: re.sub(r"^([dl]')?(.)", lambda t: (t[1] or "") + t[2].upper(), m)
    return " ".join(m if i and m in petits else grand(m) for i, m in enumerate(mots))


def _presenter(e: Etablissement) -> str:
    nom = re.sub(r"\s*\([^()]*\)$", "", e.nom)      # le sigle répété par SIRENE
    enseigne = f" ({e.enseigne})" if e.enseigne and normaliser(e.enseigne) not in normaliser(e.nom) else ""
    return ", ".join(t for t in (nom + enseigne, _voie(e.adresse)) if t)


def _ecart_ans(centrale: Centrale, e: Etablissement) -> float | None:
    """Années entre la création de la société et la mise en service. None : une des deux dates manque."""
    return (centrale.date_service - date.fromisoformat(e.cree)).days / 365.25 if centrale.date_service and e.cree else None


def pistes(centrale: Centrale, noms: list[Etablissement], solaires_ici: list[Etablissement], lieux: list[dict],
           regles: dict, refus: tuple[float, float] | None = None) -> list[dict]:
    """[{lat, lon, texte, nom}], les plus parlantes d'abord. nom : la piste partage un mot avec le nom de la centrale."""
    voulu = set(mots_utiles(centrale.nom, centrale.commune)) - _METIERS
    brut = set(normaliser(centrale.nom or "").split())
    trouvees = []
    for e in {(e.siret, e.lat): e for e in [*noms, *solaires_ici]}.values():
        if e.lat is None or e.lon is None:
            continue
        lie = bool(voulu & set(normaliser(f"{e.nom} {e.enseigne or ''} {_voie(e.adresse)}").split()))
        solaire = e.naf == SOLAIRE
        if lie and e.personne:
            trouvees.append((1, e.lat, e.lon, " : ".join(t for t in ("SIRENE, entreprise individuelle, nom non montré", _voie(e.adresse)) if t), True))
        elif lie:
            trouvees.append((0 if solaire else 1, e.lat, e.lon, "SIRENE, même nom : " + _presenter(e), True))
        elif solaire and not e.personne and not any(m in normaliser(f"{e.nom} {e.enseigne or ''}") for m in _AUTRES_ENERGIES):
            ans = _ecart_ans(centrale, e)
            if ans is not None and not -regles["creee_apres_ans"] <= ans <= regles["creee_avant_ans"]:
                continue
            trouvees.append((3 + (1 if ans is None else abs(ans) / 100), e.lat, e.lon, "Société solaire déclarée ici : " + _presenter(e), False))
    natures = {NATURES[m] for m in brut & set(NATURES)}
    for l in lieux:
        if l["insee"] == centrale.insee and (voulu & set(normaliser(l["nom"]).split()) or l["nature"] in natures):
            trouvees.append((2, l["lat"], l["lon"], f"IGN : {l['nom']}", True))
    gardees, points, dits = [], [(l93(*refus), regles["refus_m"])] if refus else [], set()
    for _, lat, lon, texte, nom in sorted(trouvees, key=lambda t: t[0]):
        ici = l93(lat, lon)
        if texte not in dits and all(math.dist(ici, p) > rayon for p, rayon in points):
            dits.add(texte)
            points.append((ici, regles["adresses_m"]))
            gardees.append({"lat": round(lat, 6), "lon": round(lon, 6), "texte": texte, "nom": nom})
    return gardees
