import math

import pytest

from prospection import estimation
from prospection.consommateurs import Consommateur
from prospection.entreprises import Etablissement


def paires_naf10():
    return [("10", "INDUSTRIE", 1.0, k * 1000) for k in (1, 2, 3, 4, 100)]


def etab(siret="s1", effectif=20, naf2="10", lat=45.95, numero="1"):
    return Etablissement(siret=siret, nom="DUPONT", enseigne=None, naf=naf2 + ".00Z", naf2=naf2, effectif=effectif,
                         adresse="1 RUE A", numero=numero, voie="rue a", insee="01004", lat=lat, lon=5.34)


def conso(kwh, ident="x", naf2="10", insee="01004"):
    return Consommateur(id=ident, nom=ident, mention_nom="identifiée", naf2=naf2, secteur="INDUSTRIE", insee=insee,
                        adresse="", lat=45.95, lon=5.34, precision="numéro", kwh_an=kwh, kwh_bas=kwh * 0.5,
                        kwh_haut=kwh * 2, confiance="C", origine="", cle_courbe="NAF10")


def test_ratio_median():
    assert estimation.ratios(paires_naf10()).kwh("10", "INDUSTRIE", 2) == 6000


def test_repli_secteur():
    r = estimation.ratios(paires_naf10() + [("25", "INDUSTRIE", 1.0, 50_000.0)])
    assert r.kwh("25", "INDUSTRIE", 1) == 3500  # médiane du secteur : 1, 2, 3, 4, 50, 100 MWh
    assert r.kwh("47", "TERTIAIRE", 1) is None


def test_deux_methodes_accord():
    central, bas, haut, conf = estimation.combiner(100.0, 400 / 3, 0.5, 2.0)
    assert central == pytest.approx(115.47, abs=0.01) and conf == "C"
    assert (bas, haut) == pytest.approx((57.74, 230.94), abs=0.01)


def test_desaccord():
    assert estimation.combiner(100.0, 301.0, 0.5, 2.0)[3] == "D"


def test_une_seule_methode():
    assert estimation.combiner(100.0, None, 0.5, 2.0) == (100.0, 50.0, 200.0, "D")


def test_aucune_methode():
    assert estimation.combiner(None, None, 0.5, 2.0) is None


def test_plafond():
    estimes = [conso(200.0, "a"), conso(400.0, "b")]
    estimation.plafonner(estimes, [conso(700.0, "m")], {("01004", "10"): 1000.0})
    assert [c.kwh_an for c in estimes] == [100.0, 200.0]
    assert [(c.kwh_bas, c.kwh_haut) for c in estimes] == [(50.0, 200.0), (100.0, 400.0)]


def test_plafond_secret():
    estimes = [conso(200.0)]
    estimation.plafonner(estimes, [], {})
    assert estimes[0].kwh_an == 200.0


def test_erreur_croisee():
    bilan = estimation.erreur_croisee([("10", "INDUSTRIE", 1.0, 1000.0)] * 6 + [("10", "INDUSTRIE", 1.0, 9000.0)])
    assert bilan["n"] == 7 and bilan["part_facteur_2"] == pytest.approx(6 / 7)
    assert bilan["q20"] == pytest.approx(1) and bilan["q80"] == pytest.approx(1)


def estimer(etabs, couverts=(), surfaces=None, releves=None, effectif=paires_naf10(), surface=()):
    return estimation.estimer_sites(etabs, set(couverts), estimation.ratios(list(effectif)),
                                    estimation.ratios(list(surface)), surfaces or {}, releves or {},
                                    {"q20": 0.5, "q80": 2.0})


def test_estime_par_effectif():
    consos, ecartes = estimer([etab()])
    assert (consos[0].kwh_an, consos[0].confiance, consos[0].nom) == (60_000, "D", "DUPONT")
    assert consos[0].origine == "estimée d'après l'effectif" and ecartes == {}


def test_effectif_et_surface_d_accord():
    consos, _ = estimer([etab()], surfaces={"s1": 500.0}, surface=[("10", "INDUSTRIE", 1.0, 100.0)] * 5)
    assert consos[0].confiance == "C" and consos[0].kwh_an == pytest.approx(math.sqrt(60_000 * 50_000))
    assert consos[0].origine == "estimée d'après l'effectif et la surface"


def test_releve_dpe():
    consos, _ = estimer([etab()], releves={"s1": 42_000.0})
    assert (consos[0].kwh_an, consos[0].confiance) == (42_000, "B")


def test_deja_mesure():
    assert estimer([etab()], couverts=["s1"]) == ([], {})


def test_trois_salaries_suffisent():
    consos, _ = estimer([etab("s4", effectif=4), etab("s7", effectif=7.5), etab("s1", effectif=1.5)])
    assert [c.siret for c in consos] == ["s4", "s7"]


def test_effectif_inconnu_et_interim_restent_ecartes():
    assert estimer([etab(effectif=1.5), etab("s2", effectif=None), etab("s3", naf2="78")])[0] == []


def test_sans_position_compte():
    assert estimer([etab(lat=None)]) == ([], {"position inconnue": 1})


def test_sans_methode_compte():
    assert estimer([etab(naf2="68")]) == ([], {"aucune méthode": 1})


def carre(lat, lon, cote_m, usage="Industriel", etages=1):
    """Bâtiment carré dont le coin sud-ouest est en (lat, lon)."""
    dlat, dlon = cote_m / 111_195, cote_m / (111_320 * math.cos(math.radians(lat)))
    coins = [(lon, lat), (lon + dlon, lat), (lon + dlon, lat + dlat), (lon, lat + dlat), (lon, lat)]
    return {"properties": {"usage_1": usage, "nombre_d_etages": etages},
            "geometry": {"type": "Polygon", "coordinates": [coins]}}


def test_surface_du_plus_grand_batiment_proche():
    points = {"a": (45.95, 5.34), "b": (45.95, 5.36)}  # b à 1,5 km
    batiments = [carre(45.95, 5.34, 20, etages=2), carre(45.95, 5.34, 10),
                 carre(45.95, 5.34, 50, usage="Résidentiel"), carre(45.9511, 5.34, 60)]  # le dernier à 120 m
    surfaces = estimation.rattacher(batiments, points, 30)
    assert surfaces == {"a": pytest.approx(800, rel=0.01)}
