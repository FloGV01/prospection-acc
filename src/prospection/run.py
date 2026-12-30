"""Chaîne complète : telecharger, preparer, calculer, exporter, app.

Usage : uv run python -m prospection.run [--zone EPCI] ETAPE [ETAPE...]
Sans --zone : la première zone de config.toml.
"""
import csv
import json
import math
import pickle
import shutil
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Callable

import numpy as np

from . import (app, bilan, centrales, classement, config, consommateurs, courbes, entreprises, estimation, http, icpe,
               indices, localisation, noms, operations, perimetre, pistes, plancher, proprietaires, solaire)
from .calendrier import Calendrier
from .centrales import Centrale
from .classement import Ligne
from .consommateurs import Consommateur

SOURCES = [
    "Registre national des installations, ODRÉ, licence ouverte, données du {registre}",
    "Consommation par adresse, totaux par commune et courbes de charge, Enedis Open Data, licence ouverte, {annee}",
    "Entreprises : base SIRENE (INSEE) par l'API Recherche d'entreprises, licence ouverte",
    "Diagnostics de performance énergétique tertiaires, ADEME, licence ouverte",
    "Adresses, bâtiments (BD TOPO) et photos, IGN, licence ouverte",
    "Grille de densité à 7 niveaux 2024, INSEE, licence ouverte",
    "Panneaux détectés, OpenPVMapper, ODbL ; positions de centrales, OpenStreetMap, ODbL",
    "Météo ERA5 {annee} via Open-Meteo, CC BY 4.0 ; méthode et réglages d'acc-simulator, licence MIT",
    "Prix de vente : barèmes S17 et S21 et rapports d'appels d'offres, CRE ; listes de lauréats, ministère de l'Écologie ; prix moyens par période, photovoltaique.info",
    "Prix payés par les voisins : CRE, délibération 2026-147, annexe B, tarif réglementé du 01/08/2026 en autoconsommation collective",
    "Contrats signés en 2025 : Territoire d'énergie Ardèche, rapport IRVE 2025, prix 2026. Contrats publics fermes : Territoire d'énergie Somme, prix 2026",
    "Contrats signés fin 2026 : offres relevées chaque semaine jusqu'à 36 kVA, data.gouv.fr, comparateur du Médiateur national de l'énergie, 25/12/2026",
    "Très gros sites : écart de prix avec les gros, Eurostat, nrg_pc_205, premier semestre 2026",
    "Industries à taxe réduite : Eurostat, nrg_d_indq_n et sbs_ovw_act, 2024 ; Guide 2026 sur la fiscalité des énergies",
]


# Calcul

def calculer(liste: list[Centrale], consos: list[Consommateur], production: Callable[[Centrale], np.ndarray],
             formes: dict, cal: Calendrier, densite: dict[str, int], registre: date, cfg: dict) -> list[Ligne]:
    """Croise chaque centrale, seule, avec les consommateurs autour d'elle. production : kWh par kW et par quart."""
    tarifs = plancher.charger()
    unites = {cle: courbes.charge(cle, 1.0, cal, formes) for cle in {c.cle_courbe for c in consos}}

    def partager(p, retenus):
        """Regroupe les consommateurs de même courbe : même résultat, calcul bien plus court."""
        kwh: dict[str, float] = {}
        for c in retenus:
            kwh[c.cle_courbe] = kwh.get(c.cle_courbe, 0) + c.kwh_an
        cles = [k for k in kwh if kwh[k] > 0]
        charges = np.array([unites[k] * kwh[k] for k in cles]).reshape(len(cles), cal.n)
        r = bilan.partager(p, charges)
        part = {k: v / kwh[k] for k, v in zip(cles, r.par_conso)}
        return r, [(c, float(c.kwh_an * part.get(c.cle_courbe, 0))) for c in retenus]

    lignes = []
    for c in liste:
        forme = production(c)
        c.kwh_an, c.origine_production = centrales.production_annuelle(c, float(forme.sum()), registre)
        p = forme * (c.kwh_an / forme.sum())
        r, retenus = partager(p, perimetre.cercle_2km(c, consos))
        derogations = {}
        for km in (10, 20):
            cercle = perimetre.cercle_derogation(c, consos, km, densite)
            derogations[km] = None if cercle is None else {
                "partage_kwh": partager(p, cercle)[0].total_kwh, "consommateurs": len(cercle)}
        ici = localisation.l93(c.lat, c.lon)
        fiches = []
        for conso, kwh in retenus:
            absorbe, regularite = bilan.seul(p, unites[conso.cle_courbe] * conso.kwh_an, cal)
            fiches.append({
                "id": conso.id, "nom": conso.nom, "mention_nom": conso.mention_nom, "confiance": conso.confiance,
                "precision": conso.precision, "kwh_an": conso.kwh_an, "partage_kwh": kwh, "absorbe_kwh": absorbe,
                "regularite": regularite, "verdict": bilan.verdict(absorbe, regularite, cfg),
                "cle_courbe": conso.cle_courbe,
                "distance_m": round(math.dist(ici, localisation.l93(conso.lat, conso.lon)))})
        meilleurs = sorted(fiches, key=lambda f: -f["absorbe_kwh"])[:5]
        flou = classement.alerte_position(retenus)
        lignes.append(Ligne(
            id=c.id, partage_kwh=r.total_kwh, interet=c.contrat.interet,
            confiance=classement.confiance_centrale(c, retenus), centrale=c, autoconsommation=r.autoconsommation,
            autoproduction=r.autoproduction, retenus=retenus, meilleurs=meilleurs,
            bons=sum(f["verdict"] == "bon" for f in fiches), derogations=derogations,
            plancher=plancher.estimer(c.id, c.kw, c.date_service, tarifs),
            alertes=centrales.alertes(c, registre, cfg) + ([flou] if flou else [])))
    return classement.trier(lignes)


# Sorties

def publier(dest: Path, ecrire: Callable[[Path], None]) -> None:
    """Écrit dans un dossier à part, puis échange : un échec laisse les anciennes sorties intactes."""
    nouveau, precedent = dest.with_name(dest.name + ".nouveau"), dest.with_name(dest.name + ".precedent")
    shutil.rmtree(nouveau, ignore_errors=True)
    nouveau.mkdir(parents=True)
    ecrire(nouveau)
    if dest.exists():
        shutil.rmtree(precedent, ignore_errors=True)
        dest.rename(precedent)
    nouveau.rename(dest)


def _json(chemin: Path, contenu) -> None:
    chemin.write_text(json.dumps(contenu, ensure_ascii=False, allow_nan=False), encoding="utf-8")


def _fiche(rang: int, l: Ligne, production: int | None) -> dict:
    c = l.centrale
    return {
        "rang": rang, "id": l.id, "nom": c.nom, "commune": c.commune, "insee": c.insee, "kw": c.kw,
        "date_service": c.date_service.isoformat() if c.date_service else None, "contrat": c.contrat.libelle,
        "acc": c.contrat.acc, "interet": l.interet, "kwh_an": round(c.kwh_an),
        "origine_production": c.origine_production, "lat": c.lat, "lon": c.lon, "localisation": c.localisation,
        "confiance": l.confiance, "partage_kwh": round(l.partage_kwh),
        "autoconsommation": round(l.autoconsommation, 4),
        "autoproduction": None if l.autoproduction is None else round(l.autoproduction, 4),
        "nb_consommateurs": len(l.retenus), "bons_consommateurs": l.bons, "plancher": l.plancher,
        "derogations": {str(km): d and {**d, "partage_kwh": round(d["partage_kwh"])}
                        for km, d in l.derogations.items()},
        "meilleurs": [m | {k: round(m[k]) for k in ("kwh_an", "partage_kwh", "absorbe_kwh")}
                      | {"regularite": round(m["regularite"], 3)} for m in l.meilleurs],
        "retenus": [{"id": conso.id, "partage_kwh": round(kwh)} for conso, kwh in l.retenus],
        "alertes": l.alertes, "production": production}


def _nombre(x: float, decimales: int = 0) -> str:
    return f"{x:,.{decimales}f}".replace(",", " ").replace(".", ",")


def _rapport(lignes: list[Ligne], erreur: dict, notes: list[str], cfg: dict) -> str:
    part, repere = erreur["part_facteur_2"], cfg["classement"]["repere_facteur_2"]
    t = ["# Rapport de qualité", ""]
    if part is None:
        t += ["**Estimations non contrôlées** : aucun site mesuré ne permet de les comparer.", ""]
    else:
        t += [f"**{part:.0%} des estimations tombent à un facteur 2 près**".replace("%", " %")
              + f" (contrôle sur {erreur['n']} sites mesurés, d'après l'effectif seul). "
              + ("Repère atteint." if part >= repere else
                 "C'est sous le repère de 2 sur 3 : les notes C et D sont à prendre avec prudence."), ""]
    puissance = sum(l.centrale.kw for l in lignes) / 1000
    t += [f"## Les {len(lignes)} centrales ({_nombre(puissance, 1)} MW)", "",
          "| Position | Centrales | MW |", "|---|---|---|"]
    for lieu, n in Counter(l.centrale.localisation for l in lignes).most_common():
        t.append(f"| {lieu} | {n} | {_nombre(sum(l.centrale.kw for l in lignes if l.centrale.localisation == lieu) / 1000, 1)} |")
    estimees = sum(l.centrale.origine_production == "estimé" for l in lignes)
    notes_lettres = Counter(l.confiance for l in lignes)
    t += ["", "Confiance : " + ", ".join(f"{k} {notes_lettres[k]}" for k in "ABCD") + ".", "",
          f"Production annuelle : {len(lignes) - estimees} d'après le registre, {estimees} "
          f"estimée{'s' if estimees > 1 else ''} par le modèle solaire.", "",
          "## Les 20 premières", "",
          "| Rang | Centrale | Commune | kW | Production, MWh/an | Partage 2 km, MWh/an | Contrat | Confiance | Prix de vente supposé, €/MWh |",
          "|---|---|---|---|---|---|---|---|---|"]
    for i, l in enumerate(lignes[:20], 1):
        c, prix = l.centrale, l.plancher["prix"]
        nom = (c.nom or "sans nom").replace("|", "/")
        t.append(f"| {i} | {nom} | {c.commune} | {_nombre(c.kw)} | "
                 f"{_nombre(c.kwh_an / 1000)}{' (estimée)' if c.origine_production == 'estimé' else ''} | "
                 f"{_nombre(l.partage_kwh / 1000)} | "
                 f"{c.contrat.libelle} | {l.confiance} | {f"{_nombre(prix[1])} ({_nombre(prix[0])} à {_nombre(prix[2])})" if prix else "à demander"} |")
    t += ["", "Prix de vente : barèmes officiels de tarifs.toml, à confirmer avec chaque producteur. Les gains se calculent dans l'app.", "", "## Alertes", ""]
    alertes = [f"- {l.centrale.nom or l.id} ({l.centrale.commune}) : {', '.join(l.alertes)}" for l in lignes if l.alertes]
    t += alertes or ["Aucune."]
    t += ["", "## Données écartées et limites", ""] + [f"- {n}" for n in notes]
    t += ["- Chaque centrale est évaluée seule : deux centrales voisines comptent les mêmes consommateurs.",
          "- La puissance du registre est celle du raccordement : la puissance crête peut être plus élevée.",
          "- Pour une centrale en surplus, la forme du surplus est inconnue : le partage est sans doute surestimé.",
          "- Une centrale « à localiser » est placée au centre de sa commune et notée D.",
          "- Une « position probable » vient d'indices (bail, nom, panneaux vus). Sa note ne dépasse pas C tant que Florent ne l'a pas confirmée.",
          "- Un site estimé peut déjà figurer dans une mesure restée sans nom : quelques doubles comptes sont possibles.",
          "- Hors de l'intercommunalité, seuls les consommateurs mesurés comptent, sans estimation."]
    return "\n".join(t) + "\n"


def ecrire_sorties(dossier: Path, lignes: list[Ligne], consos: list[Consommateur], erreur: dict, notes: list[str],
                   cfg: dict, production_de: dict[str, int] | None = None) -> None:
    """production_de : numéro de la courbe de production de chaque centrale dans moteur.json."""
    fiches = [_fiche(i, l, (production_de or {}).get(l.id)) for i, l in enumerate(lignes, 1)]
    colonnes = ["rang", "id", "nom", "commune", "kw", "date_service", "contrat", "acc", "interet", "confiance",
                "localisation", "production_mwh", "origine_production", "partage_mwh", "autoconsommation", "nb_consommateurs", "bons_consommateurs", "partage_10km_mwh",
                "partage_20km_mwh", "plancher_bas", "plancher_central", "plancher_haut", "plancher_source", "alertes"]
    with (dossier / "classement.csv").open("w", newline="", encoding="utf-8") as f:
        ecrire = csv.DictWriter(f, colonnes, extrasaction="ignore")
        ecrire.writeheader()
        for fiche in fiches:
            montants = dict(zip(("plancher_bas", "plancher_central", "plancher_haut"), fiche["plancher"]["prix"] or ["", "", ""]))
            montants["plancher_source"] = fiche["plancher"]["source"]
            loin = {f"partage_{km}km_mwh": round(d["partage_kwh"] / 1000, 1) if d else ""
                    for km, d in fiche["derogations"].items()}
            ecrire.writerow(fiche | montants | loin | {"production_mwh": round(fiche["kwh_an"] / 1000, 1),
                                                       "partage_mwh": round(fiche["partage_kwh"] / 1000, 1),
                                                       "alertes": " ; ".join(fiche["alertes"])})
    _json(dossier / "centrales.json", fiches)
    _json(dossier / "consommateurs.json", [
        vars(c) | {"courbe": courbes.LIBELLES.get(c.cle_courbe, c.cle_courbe)} for c in consos])
    (dossier / "rapport.md").write_text(_rapport(lignes, erreur, notes, cfg), encoding="utf-8")


# Étapes

def _travail(cfg: dict, nom: str) -> Path:
    return config.RACINE / cfg["chemins"]["travail"] / nom


def _garder(cfg: dict, nom: str, contenu) -> None:
    fichier = _travail(cfg, nom)
    fichier.parent.mkdir(parents=True, exist_ok=True)
    partiel = fichier.with_suffix(".part")
    partiel.write_bytes(pickle.dumps(contenu))
    partiel.replace(fichier)


def _reprendre(cfg: dict, nom: str, etape: str):
    fichier = _travail(cfg, nom)
    if not fichier.exists():
        raise FileNotFoundError(f"Lancer d'abord l'étape « {etape} ».")
    return pickle.loads(fichier.read_bytes())  # fichier écrit par ce programme, jamais téléchargé


def _avec_operations(d: dict) -> dict:
    if "operations" not in d:  # préparé avant cette règle : rien n'a été retiré
        raise FileNotFoundError("Relancer depuis l'étape « preparer » : les opérations existantes n'ont pas été retirées.")
    return d


def _sources(cfg: dict) -> dict:
    """Lit toutes les sources, sur le disque si elles y sont déjà."""
    communes = localisation.communes_zone(cfg)
    liste = centrales.lire_registre(cfg)
    with ThreadPoolExecutor(2) as pool:
        etabs = [e for groupe in pool.map(lambda i: entreprises.etablissements(i, cfg), sorted(communes))
                 for e in groupe]
    return {"communes": communes, "centrales": liste, "registre": centrales.date_registre(cfg),
            "toits": localisation.lire_toits(cfg), "candidats": localisation.candidats_par_nom(liste, cfg),
            "consos": consommateurs.lire_enedis(set(communes), cfg), "etabs": etabs, "classes": icpe.diffusibles(icpe.lire(communes, cfg), {e.siret for e in etabs}, lambda sirens: proprietaires.entites(sirens, cfg))}


def telecharger(cfg: dict) -> None:
    if not courbes._fichier_formes(cfg).exists():      # une fois par région et par année
        courbes.construire(cfg)
    s = _sources(cfg)
    print(f"{len(s['centrales'])} centrales, {len(s['consos'][0])} consommations, {len(s['etabs'])} établissements")


def _note_petits(estimes: list[Consommateur], etabs: list) -> str:
    """Les entreprises de 3 à 9 salariés, comptées à part : tout y est estimé."""
    effectif = {e.siret: e.effectif for e in etabs}
    petits = [c for c in estimes if (effectif.get(c.siret) or 0) < 10]
    lettres = Counter(c.confiance for c in petits)
    return (f"Entreprises de 3 à 9 salariés estimées : {len(petits)} ({_nombre(sum(c.kwh_an for c in petits) / 1e6, 1)} GWh), "
            "confiance " + ", ".join(f"{k} {lettres[k]}" for k in "BCD"))


def preparer(cfg: dict) -> None:
    s = _sources(cfg)
    corrections = localisation.lire_corrections(config.RACINE / "donnees" / "corrections.csv")
    localisation.localiser(s["centrales"], s["candidats"], s["toits"], s["communes"], corrections, {r["id_centrale"]: (r["lat"], r["lon"]) for r in indices.lire_reperes(config.RACINE / "donnees" / "reperes.csv")})
    mesures, ecartes = s["consos"]
    couverts = consommateurs.rapprocher(mesures, s["etabs"])
    couverts |= noms.appliquer(mesures, noms.lire(config.RACINE / "donnees" / "noms.csv"), cfg["zone"]["epci"])
    pistes.proposer(mesures, s["etabs"], estimation.ratios_effectif(s["etabs"], mesures), cfg["pistes"], s["classes"])
    epci = {insee for insee, c in s["communes"].items() if c["epci"]}
    estimes, non_estimes, erreur = estimation.estimer(s["etabs"], couverts, mesures, epci, cfg)
    notes = [f"Consommations Enedis écartées, {raison} : {n} ({_nombre(mwh / 1000)} GWh)"
             for raison, (n, mwh) in ecartes.items()]
    notes.append(f"Consommations Enedis gardées : {len(mesures)} ({_nombre(sum(c.kwh_an for c in mesures) / 1e6)} GWh)")
    notes += [f"Établissements non estimés, {raison} : {n}" for raison, n in non_estimes.items()]
    notes.append(_note_petits(estimes, s["etabs"]))
    notes += [f"Courbe secrète chez Enedis, remplacée par la courbe tertiaire : {courbes.LIBELLES[k]}"
              for k in courbes.remplacees(cfg)]
    liste, consos, deja = operations.retirer(s["centrales"], mesures + estimes,
                                             operations.lire(config.RACINE / "donnees" / "operations.csv"), cfg["zone"]["epci"])
    _garder(cfg, "prepare.pkl", {"centrales": liste, "consos": consos, "erreur": erreur, "operations": deja,
                                 "notes": notes + operations.note(deja), "registre": s["registre"]})
    print(f"{len(mesures)} consommateurs mesurés, {len(estimes)} estimés, "
          f"{deja['consommateurs']} retirés car déjà dans une opération")


def calculer_tout(cfg: dict) -> None:
    d = _avec_operations(_reprendre(cfg, "prepare.pkl", "preparer"))
    dossier, mailles, series, production_de = config.RACINE / cfg["chemins"]["brut"] / "simulateur", {}, {}, {}

    def production(c: Centrale) -> np.ndarray:
        maille = solaire.maille(c.lat, c.lon)
        if maille not in mailles:
            mailles[maille] = solaire.Meteo(dossier / f"{maille[0]}_{maille[1]}.json", *maille, cfg["pv"])
        cle = (maille, c.inclinaison, c.azimut)
        if cle not in series:
            series[cle] = mailles[maille].par_kwc(c.inclinaison, c.azimut)
        production_de[c.id] = list(series).index(cle)
        return series[cle]

    densite = perimetre.lire_densite()
    lignes = calculer(d["centrales"], d["consos"], production, courbes.charger_formes(cfg),
                      Calendrier(cfg["zone"]["annee"]), densite, d["registre"], cfg)
    _garder(cfg, "resultats.pkl", d | {"lignes": lignes, "productions": list(series.values()), "production_de": production_de})
    print(f"{len(lignes)} centrales classées")


def rendements(lignes: list, productions: list[np.ndarray], production_de: dict[str, int]) -> list[dict]:
    """Ce que chaque courbe de production vaut par kW, dans l'ordre de `productions` : de quoi estimer une centrale ajoutée."""
    r = [None] * len(productions)
    for l in lignes:
        c, i = l.centrale, production_de[l.id]
        lat, lon = solaire.maille(c.lat, c.lon)
        r[i] = {"lat": lat, "lon": lon, "inclinaison": c.inclinaison, "azimut": c.azimut, "kwh_par_kw": round(float(productions[i].sum()), 2)}
    return r


def exporter(cfg: dict) -> None:
    d = _avec_operations(_reprendre(cfg, "resultats.pkl", "calculer"))
    credits = [s.format(registre=d["registre"].strftime("%d/%m/%Y"), annee=cfg["zone"]["annee"]) for s in SOURCES]

    def ecrire(dossier: Path) -> None:
        ecrire_sorties(dossier, d["lignes"], d["consos"], d["erreur"], d["notes"], cfg, d["production_de"])
        _json(dossier / "moteur.json", app.moteur(Calendrier(cfg["zone"]["annee"]), courbes.charger_formes(cfg), d["productions"]))
        with (dossier / "rapport.md").open("a", encoding="utf-8") as f:
            f.write("\n## Sources\n\n" + "\n".join(f"- {s}" for s in credits) + "\n")

        _json(dossier / "infos.json", {
            "calcule_le": date.fromtimestamp(_travail(cfg, "resultats.pkl").stat().st_mtime).isoformat(),
            "part_facteur_2": d["erreur"]["part_facteur_2"], "sources": credits,
            "rendements": rendements(d["lignes"], d["productions"], d["production_de"]),
            "operations": {k: d["operations"][k] for k in ("noms", "centrales", "consommateurs")}})

    dest = config.RACINE / cfg["chemins"]["sortie"]
    publier(dest, ecrire)
    print(f"Sorties écrites dans {dest}")


ETAPES = {"telecharger": telecharger, "preparer": preparer, "calculer": calculer_tout, "exporter": exporter,
          "app": app.exporter}


def main(argv: list[str], etapes: dict[str, Callable[[dict], None]] = ETAPES) -> int:
    epci = None
    if argv[:1] == ["--zone"]:
        epci, argv = (argv[1] if len(argv) > 1 else ""), argv[2:]
    try:
        config.charger(epci=epci)
    except ValueError as erreur:
        print(erreur, file=sys.stderr)
        return 2
    if not argv or any(a not in etapes for a in argv):
        print(f"Usage : python -m prospection.run [--zone EPCI] ETAPE, parmi : {', '.join(etapes)}", file=sys.stderr)
        return 2
    for nom in argv:
        try:
            etapes[nom](config.charger(epci=epci))
        except (http.SourceIndisponible, FileNotFoundError, operations.FichierInvalide) as erreur:
            print(f"Arrêt à l'étape « {nom} » : {erreur}\nElle n'a rien remplacé. Les étapes d'avant sont faites.",
                  file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
