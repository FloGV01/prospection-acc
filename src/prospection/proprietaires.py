"""À qui est le terrain d'une centrale, et qui le loue (DGFiP, parcelles des personnes morales).

Une centrale au sol ou un grand toit est souvent posé sur un terrain loué par bail de longue durée : le locataire est alors
l'exploitant probable. Jamais sûr. Ni particulier, ni entreprise à diffusion restreinte ; les SIREN restent sur le Mac."""
import hashlib
import json
import re
import urllib.parse

import duckdb
from shapely.geometry import shape

from . import config, http
from .declarees import _AUTRES_ENERGIES, SOLAIRE
from .entreprises import normaliser

LOCATAIRES = ("E", "R")      # emphytéote, preneur d'un bail à construction


def nom_cache(src: dict, insees: list[str]) -> str:
    return f"zone_{src['date']}_{hashlib.sha1(','.join(sorted(insees)).encode()).hexdigest()[:8]}.json"


def lire(insees: list[str], cfg: dict) -> list[dict]:
    """Les parcelles des personnes morales dans ces communes, gardées sur le disque."""
    src, brut = cfg["sources"]["proprietaires"], config.RACINE / cfg["chemins"]["brut"]
    cache = brut / "proprietaires" / nom_cache(src, insees)
    if not cache.exists():
        base = duckdb.connect()
        base.execute(f"SET extension_directory='{brut / 'duckdb_ext'}'")
        base.execute("SET enable_progress_bar=false")
        try:
            base.execute("INSTALL httpfs")
            base.execute("LOAD httpfs")
            lignes = base.execute(
                "SELECT code_insee, section, numero_parcelle, numero_siren, denomination, code_droit, contenance_parcelle_centiare "
                f"FROM read_parquet(?) WHERE departement = ? AND code_insee IN ({','.join('?' * len(insees))})",
                [src["url"], cfg["zone"]["departement"], *insees]).fetchall()
        except duckdb.Error as erreur:
            raise http.SourceIndisponible(f"Propriétaires de parcelles illisibles : {src['url']} ({erreur})") from erreur
        http.ecrire(cache, json.dumps([{"insee": i, "section": s.strip().lstrip("0"), "numero": int(n), "siren": (r or "").strip(), "nom": d, "droit": c, "m2": int(m or 0)}
                                       for i, s, n, r, d, c, m in lignes if s and n], ensure_ascii=False).encode())
    return json.loads(cache.read_text(encoding="utf-8"))


def parcelle(lat: float, lon: float, cfg: dict) -> tuple[str, str, int] | None:
    """La parcelle sous un point : (commune, section, numéro)."""
    point = json.dumps({"type": "Point", "coordinates": [lon, lat]})
    r = http.get_json(cfg["sources"]["cadastre"]["url"] + "?" + urllib.parse.urlencode({"geom": point}), config.RACINE / cfg["chemins"]["brut"] / "proprietaires", 0.1)
    if not r.get("features"):
        return None
    p = r["features"][0]["properties"]
    return p["idu"][:5], p["section"].lstrip("0"), int(p["numero"])


def centre(insee: str, section: str, numero: int, cfg: dict) -> tuple[float, float] | None:
    """Le milieu d'une parcelle : (lat, lon)."""
    question = urllib.parse.urlencode({"code_insee": insee, "section": section.zfill(2), "numero": f"{numero:04d}"})
    r = http.get_json(cfg["sources"]["cadastre"]["url"] + "?" + question, config.RACINE / cfg["chemins"]["brut"] / "proprietaires", 0.1)
    if not r.get("features"):
        return None
    p = shape(r["features"][0]["geometry"]).representative_point()
    return p.y, p.x


def entite(resultats: list[dict], siren: str) -> dict | None:
    """Une entreprise diffusible, et la société qui la dirige. Le nom d'un dirigeant qui est une personne n'est jamais lu."""
    e = next((r for r in resultats if r.get("siren") == siren and r.get("statut_diffusion", "O") == "O" and "NON-DIFFUSIBLE" not in (r.get("nom_complet") or "")), None)
    if not e or not e.get("nom_complet"):
        return None
    meres = [d["denomination"] for d in e.get("dirigeants") or [] if d.get("type_dirigeant") == "personne morale" and d.get("denomination")
             and re.match(r"président|gérant|associé", d.get("qualite") or "", re.I)]      # ni auditeur, ni administrateur
    return {"nom": re.sub(r"\s*\([^()]*\)$", "", e["nom_complet"]), "naf": e.get("activite_principale") or "", "personne": e.get("nature_juridique") == "1000", "mere": meres[0] if len(set(meres)) == 1 else None}


def entites(sirens: set[str], cfg: dict) -> dict[str, dict]:
    r = {}
    for siren in sorted(s for s in sirens if re.fullmatch(r"\d{9}", s)):
        url = cfg["sources"]["sirene"]["base"] + "?" + urllib.parse.urlencode({"q": siren, "minimal": "true", "include": "dirigeants"})
        if e := entite(http.get_json(url, config.RACINE / cfg["chemins"]["brut"] / "sirene", 0.2)["results"], siren):
            r[siren] = e
    return r


def fiche(nom: str, loue: bool, mere: str | None, edition: str) -> dict:
    return {"nom": nom, "role": "locataire" if loue else "propriétaire", "mere": mere,
            "preuve": ("Loue le terrain par un bail de longue durée" if loue else "Propriétaire du terrain") + f". Propriétaires du cadastre, DGFiP {edition}"}


def exploitant(droits: list[dict], connues: dict[str, dict], edition: str) -> dict | None:
    """L'exploitant probable d'après la parcelle : le locataire, sinon le propriétaire. None au moindre doute sur le nom."""
    loues = [d for d in droits if d["droit"] in LOCATAIRES]
    sirens = {d["siren"] for d in loues or droits if loues or d["droit"] == "P"}
    e = connues.get(next(iter(sirens))) if len(sirens) == 1 else None
    if not e or e["personne"]:
        return None
    return fiche(e["nom"], bool(loues), e["mere"], edition)


def baux(droits: list[dict], connues: dict[str, dict]) -> list[dict]:
    """Les terrains loués par un producteur d'électricité : une centrale y est, ou y sera. Une ligne par société et commune, sa plus grande parcelle."""
    gardes = {}
    for d in sorted(droits, key=lambda d: -d["m2"]):
        e = connues.get(d["siren"])
        if d["droit"] in LOCATAIRES and e and not e["personne"] and e["naf"] == SOLAIRE and not any(m in normaliser(e["nom"]) for m in _AUTRES_ENERGIES):
            gardes.setdefault((d["insee"], d["siren"]), {k: d[k] for k in ("insee", "section", "numero", "m2")} | {"nom": e["nom"], "mere": e["mere"]})
    return [gardes[k] for k in sorted(gardes)]
