"""Les sites classés pour l'environnement (ICPE), registre public tenu par le BRGM : nom, adresse et activité des usines et entrepôts."""
import re

from . import config, http
from .localisation import cadre
from .entreprises import _TYPES, _VOIES, _mots, decouper_adresse


MAXIMUM = 20000      # le « count » de la demande : une réponse aussi longue est sans doute coupée
MARGE_DEGRES = 0.15      # d'un centre de commune à son bord, largement


def _adresse(texte: str) -> tuple[str | None, str]:
    """« 560 avenue X - Parc industriel Y » : la rue, sans le nom de la zone."""
    bouts = re.split(r"\s+-\s+", texte)
    rue = next((b for b in bouts if any(re.fullmatch(_TYPES, _VOIES.get(m, m)) for m in _mots(b))), texte)
    return decouper_adresse(rue)


def sites(objets: list[dict], insees: set[str]) -> list[dict]:
    """Les sites en activité de ces communes. Les élevages sont écartés : leur nom est souvent celui d'une personne."""
    r = []
    for o in objets:
        p = o["properties"]
        etat, naf2 = (p.get("etat_activite") or "").lower(), (p.get("code_naf") or "")[:2] or None
        if p.get("cd_insee") not in insees or not p.get("nom_ets") or "cess" in etat or "fin d" in etat or naf2 == "01" or any(p.get(k) for k in ("bovins", "porcs", "volailles")):
            continue
        numero, voie = _adresse(p.get("adresse") or "")
        lon, lat = o["geometry"]["coordinates"][:2]
        r.append({"nom": p["nom_ets"].strip(), "adresse": p.get("adresse") or "", "numero": numero, "voie": voie, "insee": p["cd_insee"], "naf2": naf2,
                  "siret": p.get("num_siret") or None, "lat": lat, "lon": lon})
    return r


def diffusibles(l: list[dict], connus: set[str], entites) -> list[dict]:
    """Un site absent de SIRENE n'est gardé que si son entreprise est diffusible et n'est pas une personne. Sans SIRET, on ne peut pas savoir : écarté."""
    trouvees = entites({s["siret"][:9] for s in l if s["siret"] and s["siret"] not in connus})
    return [s for s in l if s["siret"] and (s["siret"] in connus or not trouvees.get(s["siret"][:9], {"personne": True})["personne"])]


def lire(communes: dict[str, dict], cfg: dict) -> list[dict]:
    """communes : insee -> lat, lon, telles que localisation.communes_zone les donne."""
    ouest, sud, est, nord = cadre([(c["lon"], c["lat"]) for c in communes.values()], MARGE_DEGRES)
    url = cfg["sources"]["icpe"]["url"].format(cadre=f"{sud},{ouest},{nord},{est}")
    objets = http.get_json(url, config.RACINE / cfg["chemins"]["brut"] / "icpe")["features"]
    if len(objets) >= MAXIMUM:
        raise http.SourceIndisponible("Liste des sites classés coupée : la zone est trop grande pour une seule demande.")
    return sites(objets, set(communes))
