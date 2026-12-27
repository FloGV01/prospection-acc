import csv
import json
import math
from datetime import date

import numpy as np
import pytest

from prospection import config, http, run
from prospection.calendrier import Calendrier
from prospection.centrales import Centrale, contrat_probable
from prospection.consommateurs import Consommateur

CFG = config.charger()
CAL = Calendrier(2025)
LAT, LON = 45.95, 5.34


def test_sorties_intactes_si_echec(tmp_path, capsys):
    dest = tmp_path / "sortie"
    dest.mkdir()
    (dest / "classement.csv").write_text("ancien")

    def etape(cfg):
        def ecrire(dossier):
            (dossier / "classement.csv").write_text("nouveau")
            raise http.SourceIndisponible("Source indisponible : https://exemple.fr")
        run.publier(dest, ecrire)

    assert run.main(["exporter"], etapes={"exporter": etape}) == 1
    assert (dest / "classement.csv").read_text() == "ancien"
    assert "https://exemple.fr" in capsys.readouterr().err


def test_un_echec_nomme_son_etape(capsys):
    def echouer(cfg):
        raise http.SourceIndisponible("IGN en panne")

    assert run.main(["exporter", "app"], etapes={"exporter": lambda cfg: None, "app": echouer}) == 1
    message = capsys.readouterr().err
    assert "étape « app »" in message and "sorties précédentes" not in message


def test_publier_remplace_tout_et_garde_la_version_precedente(tmp_path):
    dest = tmp_path / "sortie"
    for contenu in ("un", "deux", "trois"):
        run.publier(dest, lambda dossier: (dossier / f"{contenu}.txt").write_text(contenu))
    assert [f.name for f in dest.iterdir()] == ["trois.txt"]
    assert [f.name for f in (tmp_path / "sortie.precedent").iterdir()] == ["deux.txt"]


def centrale(ident, kw=250.0, est_m=0.0, insee="01004", localisation="nom retrouvé"):
    c = Centrale(id=ident, nom=f"Centrale {ident}", insee=insee, commune="Ambérieu-en-Bugey", kw=kw,
                 date_service=date(2024, 5, 2), kwh_injecte=1100.0 * kw, lat=LAT,
                 lon=LON + est_m / (111_320 * math.cos(math.radians(LAT))), localisation=localisation)
    c.contrat = contrat_probable(c.date_service, c.kw, CFG)
    return c


def conso(ident, kwh, est_m=0.0, confiance="A", insee="01004"):
    return Consommateur(id=ident, nom=f"Entreprise {ident}", mention_nom="probable", naf2="10", secteur="INDUSTRIE",
                        insee=insee, adresse="", lat=LAT, lon=LON + est_m / (111_320 * math.cos(math.radians(LAT))),
                        precision="rue", kwh_an=kwh, kwh_bas=kwh, kwh_haut=kwh, confiance=confiance, origine="mesurée",
                        cle_courbe="NAF10")


def soleil(c):
    """Production en cloche de 8 h à 18 h, 1100 kWh par kW et par an."""
    forme = np.clip(np.sin((CAL.quart - 32) / 40 * math.pi), 0, None) * ((CAL.quart >= 32) & (CAL.quart < 72))
    return forme / forme.sum() * 1100


def test_run_mini(tmp_path):
    formes = {"NAF10": np.ones((12, 3, 96))}
    centrales = [centrale("petite", 100), centrale("grande", 6000, est_m=5000, localisation="à localiser")]
    consos = [conso("a", 100_000, 300), conso("b", 25_000, -500, "C"), conso("c", 900_000, 4900),
              conso("loin", 5e6, 60_000)]
    lignes = run.calculer(centrales, consos, soleil, formes, CAL, {"01004": 6},
                          date(2026, 10, 13), CFG)
    assert [l.id for l in lignes] == ["grande", "petite"]
    grande, petite = lignes
    assert {c.id for c, _ in petite.retenus} == {"a", "b"} and {c.id for c, _ in grande.retenus} == {"c"}
    assert 0 < petite.partage_kwh < 110_000 and grande.confiance == "D"
    assert any("5 MW" in a for a in grande.alertes)
    assert petite.derogations[10]["partage_kwh"] > petite.partage_kwh  # le cercle de 10 km atteint aussi "c"
    assert petite.meilleurs[0]["id"] == "a" and petite.meilleurs[0]["absorbe_kwh"] > 0

    assert sum(kwh for _, kwh in petite.retenus) == pytest.approx(petite.partage_kwh)

    grande.centrale.origine_production = "estimé"
    dest = tmp_path / "sortie"
    run.publier(dest, lambda d: run.ecrire_sorties(d, lignes, consos, {"part_facteur_2": 0.5, "n": 10}, ["test"], CFG))
    with (dest / "classement.csv").open(encoding="utf-8") as f:
        table = list(csv.DictReader(f))
    assert [l["id"] for l in table] == ["grande", "petite"]
    assert [l["origine_production"] for l in table] == ["estimé", "registre"]
    assert float(table[1]["production_mwh"]) == 110
    assert [m["verdict"] for m in petite.meilleurs] == ["moyen", "moyen"]
    assert [l["bons_consommateurs"] for l in table] == ["1", "0"]
    sans_nan = lambda x: (_ for _ in ()).throw(ValueError(x))
    for fichier in ("centrales.json", "consommateurs.json"):
        json.loads((dest / fichier).read_text(), parse_constant=sans_nan)
    assert {c["cle_courbe"] for c in json.loads((dest / "consommateurs.json").read_text())} == {"NAF10"}
    rapport = (dest / "rapport.md").read_text()
    assert "Prix de vente : barèmes officiels" in rapport
    assert "50 %" in rapport.split("##")[0]  # sous le repère : écrit en tête
    premiere = next(l for l in rapport.splitlines() if l.startswith("| 1 |"))
    assert "estimée" in premiere and "1 estimée" in rapport.split("## Les 20")[0]
    assert "à localiser" in rapport and "—" not in rapport
