"""Consommateurs mesurés : consommation annuelle des entreprises par adresse (Enedis), placée par le géocodeur IGN."""
import csv
import difflib
import hashlib
import io
import re
import urllib.parse
from collections import Counter
from dataclasses import dataclass, field

from . import config, courbes, entreprises, http
from .entreprises import decouper_adresse, normaliser

PRECISION = {"housenumber": "numéro", "street": "rue", "locality": "lieu-dit", "zone": "zone"}
_NOM_DE_ZONE = re.compile(
    r"\b(PARC INDUSTRIEL( (DE LA )?PLAINE DE L'? ?AIN)?|ZONE (INDUSTRIELLE|ARTISANALE|D'ACTIVITES?)|"
    r"(DE LA )?PLAINE DE L'? ?AIN|Z\.?I\.?|Z\.?A\.?|PIPA)(?=\W|$)")
_MOTS_DE_VOIE = {"rue", "route", "chemin", "allee", "avenue", "zone", "parc", "lieu", "za", "zi", "impasse",
                 "place", "montee", "boulevard", "quai", "grande"}
# Mots trop courants pour prouver que deux rues sont la même.
_MOTS_COURANTS = _MOTS_DE_VOIE | {"cours", "faubourg", "square", "ruelle", "passage", "lotissement", "des", "les",
                                  "sur", "saint", "sainte", "industriel", "industrielle", "artisanale", "activites"}


@dataclass
class Consommateur:
    id: str
    nom: str
    mention_nom: str  # "confirmée" | "identifiée" | "probable" | "inconnue"
    naf2: str
    secteur: str
    insee: str
    adresse: str
    lat: float
    lon: float
    precision: str
    kwh_an: float
    kwh_bas: float
    kwh_haut: float
    confiance: str  # "A" mesurée, "B" relevé DPE, "C" et "D" estimées
    origine: str
    cle_courbe: str
    candidats: list[str] = field(default_factory=list)
    siret: str | None = None
    pistes: list[dict] = field(default_factory=list)          # noms possibles d'un voisin sans nom, à confirmer
    annees: dict[int, int] = field(default_factory=dict)      # kWh mesurés à la même adresse, année par année
    compteurs: int | None = None      # compteurs réunis à cette adresse (Enedis) ; inconnu pour une estimation


def _base(ligne: dict) -> tuple:
    return tuple(ligne.get(k) for k in ("code_commune", "adresse", "code_secteur_naf2", "code_categorie_consommation"))


def _passe(avant: dict[int, list[dict]]) -> dict[tuple, dict[int, dict]]:
    """Les lignes d'avant, par site. Deux lignes pour un même site la même année : on ne sait pas laquelle suivre, aucune n'est gardée."""
    sites: dict[tuple, dict[int, dict]] = {}
    for annee, lignes in avant.items():
        nombre = Counter(map(_base, lignes))
        for ligne in lignes:
            if nombre[_base(ligne)] == 1:
                sites.setdefault(_base(ligne), {})[annee] = ligne
    return sites


def depuis_lignes(lignes: list[dict], geocodes: dict, communes: set[str], annee: int = 0,
                  avant: dict[int, list[dict]] | None = None) -> tuple[list[Consommateur], dict[str, tuple[int, float]]]:
    """Lignes Enedis -> consommateurs de la zone, et lignes écartées : raison -> (nombre, MWh)."""
    consommateurs, ecartes = [], {}
    vus: dict[str, int] = {}
    passe, nombre = _passe(avant or {}), Counter(map(_base, lignes))

    def annees(ligne, kwh):
        """Un autre nombre de compteurs, ce n'est plus le même site : cette année-là ne se compare pas."""
        d = {a: round(l["consommation_annuelle_totale_de_ladresse_mwh"] * 1000) for a, l in passe.get(_base(ligne), {}).items()
             if l.get("consommation_annuelle_totale_de_ladresse_mwh") and l.get("nombre_de_sites") == ligne.get("nombre_de_sites")}
        return dict(sorted(d.items())) | {annee: round(kwh)} if d and nombre[_base(ligne)] == 1 else {}

    def ecarter(raison, mwh=0.0):
        nombre, total = ecartes.get(raison, (0, 0))
        ecartes[raison] = (nombre + 1, total + float(mwh))

    for ligne in lignes:
        insee, adresse = ligne.get("code_commune"), ligne.get("adresse")
        if insee not in communes:
            continue
        mwh = ligne.get("consommation_annuelle_totale_de_ladresse_mwh")
        if mwh is None:
            ecarter("consommation absente")
            continue
        if not adresse:
            ecarter("adresse absente", mwh)
            continue
        g = geocodes.get((insee, adresse)) or {}
        if g.get("result_type") not in PRECISION or not g.get("latitude"):
            ecarter("adresse introuvable", mwh)
            continue
        if float(g.get("result_score") or 0) < config.charger()["sources"]["geocodage"]["score_min"]:
            ecarter("adresse introuvable", mwh)
            continue
        naf2, secteur = ligne.get("code_secteur_naf2") or "", ligne.get("code_grand_secteur") or ""
        base = f"{insee}|{adresse}|{naf2}|{ligne.get('code_categorie_consommation')}"
        vus[base] = vus.get(base, 0) + 1
        kwh = float(mwh) * 1000
        consommateurs.append(Consommateur(
            id="m-" + hashlib.sha1(f"{base}|{vus[base]}".encode()).hexdigest()[:12],
            nom=adresse, mention_nom="inconnue", naf2=naf2, secteur=secteur, insee=insee, adresse=adresse,
            lat=float(g["latitude"]), lon=float(g["longitude"]), precision=PRECISION[g["result_type"]],
            kwh_an=kwh, kwh_bas=kwh, kwh_haut=kwh, confiance="A",
            origine="mesurée par Enedis à l'adresse, 2025"
                    + (", position approximative (zone)" if g["result_type"] == "zone" else ""),
            cle_courbe=courbes.cle(naf2, secteur, float(mwh), ligne.get("nombre_de_sites") or 1, plus_36=True),
            annees=annees(ligne, kwh), compteurs=ligne.get("nombre_de_sites")))
    return consommateurs, ecartes


def lire_enedis(communes: set[str], cfg: dict) -> tuple[list[Consommateur], dict[str, tuple[int, float]]]:
    cache = config.RACINE / cfg["chemins"]["brut"] / "consommation"
    liste, cette_annee = sorted(communes), cfg["zone"]["annee"]

    def lire(annee):
        return [l for debut in range(0, len(liste), 50) for l in courbes.lignes(
            cfg["sources"]["consommation"]["url"] + "?" + urllib.parse.urlencode({
                "annee_eq": annee, "code_commune_in": ",".join(liste[debut:debut + 50]), "size": 10000}), cache)]

    lignes = lire(cette_annee)
    adresses = sorted({(l["code_commune"], l["adresse"]) for l in lignes if l.get("adresse")})
    return depuis_lignes(lignes, geocoder(adresses, cfg), communes, cette_annee,
                         {a: lire(a) for a in cfg["sources"]["consommation"]["annees_avant"]})


def nettoyer_voie(adresse: str) -> str:
    """« ALLEE DES CEDRES PARC INDUSTRIEL » -> « ALLEE DES CEDRES » : le géocodeur trouve alors la rue."""
    return " ".join(_NOM_DE_ZONE.sub(" ", adresse).split())


def meme_rue(adresse: str, trouvee: str) -> bool:
    """Le géocodeur propose parfois une autre rue avec un bon score : un mot distinctif doit se ressembler."""
    def distinctifs(texte):
        return {m for m in normaliser(texte).split() if len(m) > 2 and m not in _MOTS_COURANTS and not m.isdigit()}

    voulus, obtenus = distinctifs(adresse), distinctifs(trouvee)
    if not voulus:  # « GRANDE RUE » : tous les mots doivent y être
        mots = {m for m in normaliser(adresse).split() if not m.isdigit()}
        return bool(mots) and mots <= set(normaliser(trouvee).split())
    return any(difflib.SequenceMatcher(None, a, b).ratio() > 0.8 for a in voulus for b in obtenus)


def lieu_accepte(ligne: dict) -> bool:
    """Une zone d'activités ou un lieu-dit assez ressemblant sert de position approximative."""
    categorie = ligne.get("result_category") or ""
    return bool(ligne.get("latitude")) and categorie.startswith(("zone", "lieu-dit", "vallée")) \
        and float(ligne.get("result_score") or 0) >= 0.5


def position_par_nom(adresse: str, etabs: list) -> tuple[float, float] | None:
    """Quand l'adresse est un nom d'entreprise (« ST GOBAIN ») : la position des établissements qui le portent."""
    mots = set(normaliser(adresse).split())
    if not mots or mots & _MOTS_DE_VOIE or any(m.isdigit() for m in mots):
        return None
    positions = {(e.lat, e.lon) for e in etabs if e.lat is not None and mots <= set(normaliser(e.nom).split())}
    return positions.pop() if len(positions) == 1 else None


def _geocoder_lot(paires: list[tuple[str, str, str]], index: str, cfg: dict) -> dict[tuple[str, str], dict]:
    """[(insee, adresse d'origine, texte à chercher)] -> réponse du géocodeur IGN, rangée par adresse d'origine."""
    if not paires:
        return {}
    tampon = io.StringIO()
    ecrire = csv.writer(tampon)
    ecrire.writerow(["adresse", "citycode"])
    ecrire.writerows((texte, insee) for insee, _, texte in paires)
    texte = http.envoyer_fichier(
        cfg["sources"]["geocodage"]["url"], {"columns": "adresse", "citycode": "citycode", "indexes": index},
        tampon.getvalue().encode(), config.RACINE / cfg["chemins"]["brut"] / "geocodage")
    reponses = {(l["citycode"], l["adresse"]): l for l in csv.DictReader(io.StringIO(texte))}
    return {(insee, origine): reponses.get((insee, cherche), {}) for insee, origine, cherche in paires}


def geocoder(adresses: list[tuple[str, str]], cfg: dict) -> dict[tuple[str, str], dict]:
    """[(insee, adresse)] -> résultat pour celles qui sont trouvées : adresse exacte, sinon rue sans le nom de zone,
    sinon zone ou lieu-dit, sinon entreprise du même nom (position approximative dans les deux derniers cas)."""
    seuil = cfg["sources"]["geocodage"]["score_min"]

    def place(adresse, g):
        return g.get("result_type") in PRECISION and float(g.get("result_score") or 0) >= seuil \
            and meme_rue(nettoyer_voie(adresse) or adresse, g.get("result_name") or "")

    resultat = {c: g for c, g in _geocoder_lot([(i, a, a) for i, a in adresses], "address", cfg).items()
                if place(c[1], g)}
    rates = [c for c in adresses if c not in resultat]

    nettoyees = [(i, a, nettoyer_voie(a)) for i, a in rates]
    for cle, g in _geocoder_lot([p for p in nettoyees if p[2] and p[2] != p[1]], "address", cfg).items():
        if place(cle[1], g) and g["result_type"] != "locality":
            resultat[cle] = g
    rates = [c for c in rates if c not in resultat]

    for cle, g in _geocoder_lot([(i, a, a) for i, a in rates], "poi", cfg).items():
        if lieu_accepte(g):
            resultat[cle] = g | {"result_type": "zone"}
    rates = [c for c in rates if c not in resultat]

    for insee, adresse in rates:
        if set(normaliser(adresse).split()) & _MOTS_DE_VOIE:
            continue
        position = position_par_nom(adresse, entreprises.chercher(adresse, insee, cfg))
        if position:
            resultat[insee, adresse] = {"result_type": "zone", "result_score": "1",
                                        "latitude": str(position[0]), "longitude": str(position[1])}
    return resultat


def rapprocher(consos: list[Consommateur], etabs: list) -> set[str]:
    """Donne un nom aux consommateurs mesurés. Renvoie les SIRET dont la consommation est déjà comptée."""
    couverts: set[str] = set()
    par_voie: dict[tuple, list] = {}
    for e in etabs:
        par_voie.setdefault((e.insee, e.voie, e.naf2), []).append(e)
    for c in consos:
        numero, voie = decouper_adresse(c.adresse)
        trouves = par_voie.get((c.insee, voie, c.naf2), [])
        if numero:
            trouves = [e for e in trouves if e.numero == numero]
        if not trouves:
            continue
        couverts |= {e.siret for e in trouves}
        noms = [e.enseigne or e.nom for e in trouves]
        if len(trouves) == 1:
            c.nom, c.mention_nom = noms[0], "identifiée" if numero else "probable"
            c.siret = trouves[0].siret
        else:
            c.candidats = noms
    return couverts
