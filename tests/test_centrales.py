import json
from datetime import date
from pathlib import Path

import pytest

from prospection import centrales, config

CFG = config.charger()
REGISTRE = date(2026, 10, 13)
LIGNES = json.loads((Path(__file__).parent / "fixtures" / "registre.json").read_text())


def centrale(kw=100.0, service=date(2024, 1, 1), injecte=None):
    return centrales.Centrale(id="x", nom=None, insee="01004", commune="Ambérieu", kw=kw,
                              date_service=service, kwh_injecte=injecte)


@pytest.mark.parametrize("jour,kw,libelle,acc,interet", [
    ("2027-06-05", 100, "S21 au tarif de juin 2026 possible", "oui", 3),
    ("2027-06-05", 101, "S21 probable", "oui", 1),
    ("2023-04-09", 500, "S21 probable", "oui", 1),
    ("2023-04-08", 500, "S21 ou S17", "à vérifier", 1),
    ("2021-10-08", 99, "Contrat antérieur au S21", "à vérifier", 1),
    ("2024-01-01", 500.1, "Appel d'offres probable", "à vérifier", 2)])
def test_contrat(jour, kw, libelle, acc, interet):
    c = centrales.contrat_probable(date.fromisoformat(jour), kw, CFG)
    assert (c.libelle, c.acc, c.interet) == (libelle, acc, interet)


def test_contrat_sans_date():
    c = centrales.contrat_probable(None, 100, CFG)
    assert (c.acc, c.interet) == ("à vérifier", 1)


def test_production_registre():
    c = centrale(injecte=250_000.0)
    assert centrales.production_annuelle(c, 1200, REGISTRE) == (250_000, "registre")


def test_production_recente():  # en service depuis 8 mois : année partielle au registre
    c = centrale(service=date(2026, 2, 13), injecte=60_000.0)
    assert centrales.production_annuelle(c, 1200, REGISTRE) == (120_000, "estimé")


def test_recente_qui_injecte_deja_plus_que_le_modele():
    c = centrale(service=date(2026, 2, 13), injecte=140_000.0)
    assert centrales.production_annuelle(c, 1200, REGISTRE) == (140_000, "registre")


@pytest.mark.parametrize("injecte", [0, None])
def test_production_nulle(injecte):
    c = centrale(kw=200, injecte=injecte)
    assert centrales.production_annuelle(c, 1200, REGISTRE) == (240_000, "estimé")


def test_alerte_plafond():      # la règle dit « moins de 5 MW » : 5 000 kW pile dépasse déjà
    assert "dépasse le plafond de 5 MW" in centrales.alertes(centrale(kw=5000), REGISTRE, CFG)
    assert "dépasse le plafond de 5 MW" not in centrales.alertes(centrale(kw=4999), REGISTRE, CFG)


def test_alerte_rendement_trop_eleve():
    message = "puissance crête sans doute supérieure au raccordement"
    assert message in centrales.alertes(centrale(injecte=190_000.0), REGISTRE, CFG)
    assert message not in centrales.alertes(centrale(injecte=130_000.0), REGISTRE, CFG)


def test_alerte_surplus():
    message = "autoconsommation probable, surplus seulement"
    assert message in centrales.alertes(centrale(injecte=69_000.0), REGISTRE, CFG)
    assert message not in centrales.alertes(centrale(injecte=70_000.0), REGISTRE, CFG)
    assert message not in centrales.alertes(centrale(service=date(2026, 2, 13), injecte=1000.0), REGISTRE, CFG)


def test_lecture_des_lignes_du_registre():
    lues = centrales.depuis_lignes(LIGNES, REGISTRE, CFG)
    assert len(lues) == 6 and len({c.id for c in lues}) == 6
    gefco = lues[0]
    assert (gefco.kw, gefco.date_service, gefco.insee) == (9000.0, date(2021, 12, 22), "01047")
    assert gefco.contrat.libelle == "Appel d'offres probable"
    assert "dépasse le plafond de 5 MW" in gefco.alertes
    assert lues[3].nom is None  # « Confidentiel » au registre
    assert lues[4].kwh_injecte is None and lues[4].kwh_an is None
