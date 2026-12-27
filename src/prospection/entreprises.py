"""Établissements SIRENE (API Recherche d'entreprises). Ceux en diffusion restreinte ne sont jamais gardés."""
import re
import unicodedata
import urllib.parse
from dataclasses import dataclass

from . import config, http

# Milieu de chaque tranche d'effectif INSEE.
EFFECTIFS = {"00": 0, "01": 1.5, "02": 4, "03": 7.5, "11": 14.5, "12": 34.5, "21": 74.5, "22": 149.5,
             "31": 224.5, "32": 374.5, "41": 749.5, "42": 1499.5, "51": 3499.5, "52": 7499.5, "53": 10000}
_AU_MOINS_3 = "02,03,11,12,21,22,31,32,41,42,51,52,53"
_FORMES = {"sas", "sasu", "sarl", "sa", "sci", "eurl", "ei", "earl", "gaec", "scea", "snc", "sc", "societe"}
_VOIES = {"av": "avenue", "ave": "avenue", "bd": "boulevard", "bld": "boulevard", "rte": "route", "che": "chemin",
          "chem": "chemin", "ch": "chemin", "all": "allee", "pl": "place", "imp": "impasse", "r": "rue",
          "fbg": "faubourg", "sq": "square", "crs": "cours", "lot": "lotissement"}
_TYPES = r"rue|avenue|boulevard|route|chemin|allee|place|impasse|cours|quai|faubourg|square|lotissement|montee|passage"


@dataclass
class Etablissement:
    siret: str
    nom: str
    enseigne: str | None
    naf: str
    naf2: str
    effectif: float | None
    adresse: str
    numero: str | None
    voie: str
    insee: str
    lat: float | None
    lon: float | None
    personne: bool = False      # entreprise individuelle : une personne, pas une société
    cree: str | None = None     # date de création de l'établissement


def _mots(texte: str) -> list[str]:
    sans_accents = unicodedata.normalize("NFKD", (texte or "").replace("’", "'")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", sans_accents.lower().replace(".", "")).split()


def normaliser(texte: str) -> str:
    """Nom comparable : sans accents, sans ponctuation, sans forme juridique."""
    return " ".join(m for m in _mots(texte) if m not in _FORMES)


def decouper_adresse(adresse: str) -> tuple[str | None, str]:
    """Adresse postale -> (numéro, voie normalisée)."""
    texte = " ".join(_VOIES.get(m, m) for m in _mots(re.sub(r"\s+\d{5}\s+.*$", "", adresse or "")))
    trouve = re.search(rf"(?:^| )(\d{{1,4}})(?: (?:bis|ter|quater|[a-d]))? (({_TYPES})\b.*)$", texte)
    if trouve:
        return trouve.group(1), trouve.group(2)
    trouve = re.search(rf"(?:^| )(({_TYPES})\b.*)$", texte)
    return None, trouve.group(1) if trouve else texte


def _nombre(valeur) -> float | None:
    try:
        return float(valeur)
    except (TypeError, ValueError):
        return None


def depuis_resultats(resultats: list[dict]) -> list[Etablissement]:
    etablissements = []
    for entreprise in resultats:
        if entreprise.get("statut_diffusion", "O") != "O":
            continue
        for e in entreprise.get("matching_etablissements") or []:
            adresse = e.get("adresse") or ""
            if (e.get("statut_diffusion_etablissement") != "O" or e.get("etat_administratif") != "A"
                    or "PROTÉGÉ" in adresse):
                continue
            numero, voie = decouper_adresse(adresse)
            naf = e.get("activite_principale") or ""
            enseignes = e.get("liste_enseignes") or []
            etablissements.append(Etablissement(
                siret=e["siret"], nom=entreprise.get("nom_complet") or "",
                enseigne=e.get("nom_commercial") or (enseignes[0] if enseignes else None),
                naf=naf, naf2=naf[:2], effectif=EFFECTIFS.get(e.get("tranche_effectif_salarie")),
                adresse=adresse, numero=numero, voie=voie, insee=e.get("commune") or "",
                lat=_nombre(e.get("latitude")), lon=_nombre(e.get("longitude")),
                personne=entreprise.get("nature_juridique") == "1000", cree=e.get("date_creation")))
    return etablissements


def _chercher(parametres: dict, cfg: dict, pages_max: int = 400) -> list[dict]:
    cache = config.RACINE / cfg["chemins"]["brut"] / "sirene"
    resultats, page, pages = [], 1, 1
    while page <= min(pages, pages_max):
        url = cfg["sources"]["sirene"]["base"] + "?" + urllib.parse.urlencode(parametres | {
            "page": page, "per_page": 25, "limite_matching_etablissements": 100,
            "minimal": "true", "include": "matching_etablissements"})
        reponse = http.get_json(url, cache, attente_s=0.2)  # 5 requêtes par seconde au plus
        resultats += reponse["results"]
        pages, page = reponse["total_pages"], page + 1
    return resultats


def etablissements(insee: str, cfg: dict) -> list[Etablissement]:
    """Établissements ouverts d'une commune : entreprises de 3 salariés et plus, et toute l'administration."""
    trouves = (_chercher({"code_commune": insee, "tranche_effectif_salarie": _AU_MOINS_3}, cfg)
               + _chercher({"code_commune": insee, "section_activite_principale": "O"}, cfg))
    uniques = {e.siret: e for e in depuis_resultats(trouves) if e.insee == insee}
    return list(uniques.values())


def chercher(nom: str, insee: str, cfg: dict) -> list[Etablissement]:
    """Établissements d'une commune répondant à un nom, quel que soit l'effectif (ferme, SCI…)."""
    requete = normaliser(re.sub(r"\s*-\s*\d{5}.*$", "", nom))
    if len(requete) < 3:
        return []
    return [e for e in depuis_resultats(_chercher({"q": requete, "code_commune": insee}, cfg, pages_max=1))
            if e.insee == insee]
