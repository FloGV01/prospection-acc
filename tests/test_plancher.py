"""Le prix que le producteur touche déjà : en dessous, il perd de l'argent à passer en autoconsommation collective."""
import json
from datetime import date

import pytest

from prospection import config, plancher

T = plancher.charger()


def prix(kw, service, ident="inconnue"):
    return plancher.estimer(ident, kw, service and date.fromisoformat(service), T)


@pytest.mark.parametrize("kw, service, attendu", [
    # Demande de raccordement 12 mois avant ; 18 et 6 mois donnent la fourchette.
    (100, "2024-06-15", [118.7, 126.8, 126.8]),     # 12/2022 : 118,7 ; 06/2023 : 126,8 ; 12/2023 : 120,2
    (250, "2025-06-17", [105.2, 114.1, 120.8]),     # 12/2023 : 120,8 ; 06/2024 : 114,1 ; 12/2024 : 105,2
    (100, "2026-07-01", [79.2, 108.1, 113.2])])     # 01/2025 : 113,2 ; 07/2025 : 108,1 ; 01/2026 : 79,2
def test_bareme_selon_la_demande_de_raccordement(kw, service, attendu):
    p = prix(kw, service)
    assert p["prix"] == attendu and p["origine"] == "barème"


def test_fourchette_couvre_tous_les_trimestres_entre_les_deux_dates():
    # Demande entre 08/2022 et 08/2023 : le plus haut tarif, 131,2, était celui de mai 2023.
    assert prix(250, "2024-02-27")["prix"] == [110.7, 128.7, 131.2]


def test_reculer_d_un_mois_plus_court():
    assert plancher.reculer(date(2024, 8, 31), 6) == date(2024, 2, 29)
    assert plancher.reculer(date(2024, 1, 15), 12) == date(2023, 1, 15)


def test_bareme_s17_puis_s21():
    assert prix(80, "2019-05-01")["prix"][1] == 112.4 and "S17" in prix(80, "2019-05-01")["source"]
    assert prix(80, "2023-05-01")["prix"][1] == 96.9 and "S21" in prix(80, "2023-05-01")["source"]


def test_de_100_a_500_avant_le_s21_c_est_un_appel_d_offres():
    p = prix(200, "2021-09-10")
    assert p["origine"] == "appel d'offres" and p["prix"] == [91.2, 96.5, 99.0]


def test_apres_septembre_2025_appel_d_offres_simplifie():
    p = prix(250, "2026-11-01")
    assert p["prix"][1] == 88.7 and "simplifié" in p["source"]


@pytest.mark.parametrize("kw, service", [(80, None), (80, "2012-06-20"), (164, "2013-11-21"), (3000, "2015-01-01"), (80, "2017-12-01")])
def test_inconnu_avant_mai_2017_ou_sans_date(kw, service):
    p = prix(kw, service)
    assert p["prix"] is None and p["origine"] == "inconnu" and "demander" in p["source"]


def test_laureat_retrouve():
    p = prix(9000, "2021-12-22", "17W0000013519648")
    assert p["prix"] == [79.5, 88.3, 97.1] and p["origine"] == "lauréat" and p["complement"]
    assert "PV Gefco Blyes 1" in p["source"] and "période 6" in p["source"] and "probable" not in p["source"]
    assert "probable" in prix(4250, "2022-09-12", "17W000001434661G")["source"]


def test_laureat_dont_le_prix_n_est_pas_publie():
    p = prix(1125, "2019-12-19", "17W000000949570Z")
    assert p["prix"] == [87.8, 96.7, 105.6] and "non publié" in p["source"]


def test_plus_de_500_sans_laureat():
    p = prix(1950, "2026-02-19")
    assert p["origine"] == "appel d'offres" and p["complement"] and 90 < p["prix"][1] < 105


def test_complement_seulement_au_dessus_de_500():
    assert not prix(500, "2024-06-01")["complement"] and prix(500.1, "2024-06-01")["complement"]


def test_fourchettes_ordonnees_sur_toutes_les_dates():
    for kw in (50, 100, 250, 500, 2000):
        for an in range(2010, 2028):
            for mois in range(1, 13):
                p = prix(kw, f"{an}-{mois:02d}-28")["prix"]
                assert p is None or (0 < p[0] <= p[1] <= p[2] < 140), (kw, an, mois, p)


def test_bareme_range_par_dates():
    for table in [*T["tarifs"].values(), *T["appels"].values()]:
        assert [d for d, _ in table] == sorted(d for d, _ in table)


def test_laureats_encore_dans_les_donnees():
    f = config.RACINE / "app" / "donnees" / "zones" / "240100883" / "centrales.json"
    if not f.exists():
        pytest.skip("données non calculées")
    kw = {c["id"]: c["kw"] for c in json.loads(f.read_text())}
    assert set(T["laureats"]) <= set(kw) and all(kw[i] > 500 for i in T["laureats"])


# La table que lit la page, quand Florent corrige la puissance ou la date

KW = {"100": 80, "500": 250, "plus": 1200}


def test_bareme_identique_a_estimer():
    """Chaque jour et chaque tranche : la page lit la table, elle ne recopie aucune règle."""
    from datetime import timedelta
    from prospection import centrales
    cfg = config.charger()
    b = plancher.baremes(T, cfg)
    assert b["tranches"] == ["100", "500", "plus"] and [d for d, _ in b["depuis"]] == sorted({d for d, _ in b["depuis"]})
    i, jour = -1, date(2011, 1, 1)
    while jour < date(2032, 1, 1):
        while i + 1 < len(b["depuis"]) and b["depuis"][i + 1][0] <= jour.isoformat():
            i += 1
        for case, kw in zip(b["depuis"][i][1], KW.values()):
            assert case["plancher"] == plancher.estimer("inconnue", kw, jour, T), (jour, kw)
            c = centrales.contrat_probable(jour, kw, cfg)
            assert (case["contrat"], case["acc"], case["interet"]) == (c.libelle, c.acc, c.interet), (jour, kw)
        jour += timedelta(1)
    for case, kw in zip(b["sans_date"], KW.values()):
        assert case["plancher"] == plancher.estimer("inconnue", kw, None, T)


def test_bareme_leger():
    assert len(json.dumps(plancher.baremes(T, config.charger()))) < 120_000
