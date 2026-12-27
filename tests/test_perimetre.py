import itertools
import math

import numpy as np

from prospection import perimetre
from prospection.centrales import Centrale
from prospection.consommateurs import Consommateur
from prospection.localisation import l93

LAT, LON = 45.95, 5.34


def centrale(insee="01004"):
    return Centrale(id="c", nom=None, insee=insee, commune="", kw=250, date_service=None, kwh_injecte=None,
                    lat=LAT, lon=LON)


def conso(est_m=0.0, nord_m=0.0, kwh=1000.0, insee="01004", ident="x"):
    lon = LON + est_m / (111_320 * math.cos(math.radians(LAT)))
    return Consommateur(id=ident, nom=ident, mention_nom="inconnue", naf2="10", secteur="INDUSTRIE", insee=insee,
                        adresse="", lat=LAT + nord_m / 111_195, lon=lon, precision="numéro", kwh_an=kwh,
                        kwh_bas=kwh, kwh_haut=kwh, confiance="A", origine="", cle_courbe="NAF10")


def test_deux_a_deux_2km():
    hasard = np.random.default_rng(1)
    for _ in range(200):
        consos = [conso(*hasard.uniform(-3000, 3000, 2), kwh=hasard.uniform(1, 100), ident=str(i))
                  for i in range(15)]
        points = [l93(LAT, LON)] + [l93(c.lat, c.lon) for c in perimetre.cercle_2km(centrale(), consos)]
        assert all(math.dist(a, b) <= 2000 for a, b in itertools.combinations(points, 2))


def test_cercle_decale():
    assert [c.id for c in perimetre.cercle_2km(centrale(), [conso(1800, ident="gros")])] == ["gros"]


def test_choisit_le_cote_le_plus_consommateur():
    consos = [conso(1700, ident="est", kwh=10), conso(-1700, ident="ouest", kwh=500)]
    assert [c.id for c in perimetre.cercle_2km(centrale(), consos)] == ["ouest"]


def test_garde_d_abord_les_voisins_d_accord():
    consos = [conso(1700, ident="est", kwh=10), conso(-1700, ident="ouest", kwh=500), conso(1600, 100, ident="est2", kwh=5)]
    assert {c.id for c in perimetre.cercle_2km(centrale(), consos, {"est"})} == {"est", "est2"}
    assert [c.id for c in perimetre.cercle_2km(centrale(), consos, {"absent"})] == ["ouest"]


def test_deux_accords_incompatibles_garde_le_plus_gros():
    consos = [conso(1700, ident="est", kwh=10), conso(-1700, ident="ouest", kwh=20), conso(1700, ident="usine", kwh=900)]
    assert [c.id for c in perimetre.cercle_2km(centrale(), consos, {"est", "ouest"})] == ["ouest"]


def test_hors_epci():
    voisin = conso(900, insee="01999", ident="voisin")
    assert [c.id for c in perimetre.cercle_2km(centrale(), [voisin])] == ["voisin"]


def test_sans_consommateur():
    assert perimetre.cercle_2km(centrale(), []) == []


DENSITE = {"urbain": 2, "bourg": 3, "ceinture": 4, "rural": 6}


def test_derogation_centrale_urbaine():
    c = centrale("urbain")
    assert perimetre.cercle_derogation(c, [conso(insee="rural")], 10, DENSITE) is None
    assert perimetre.cercle_derogation(c, [conso(insee="rural")], 20, DENSITE) is None


def test_derogation_10():
    consos = [conso(4900, insee="bourg", ident="a"), conso(1000, insee="urbain", ident="b"),
              conso(5100, insee="rural", ident="c")]
    assert [c.id for c in perimetre.cercle_derogation(centrale("ceinture"), consos, 10, DENSITE)] == ["a"]


def test_derogation_20():
    consos = [conso(9900, insee="rural", ident="a"), conso(1000, insee="ceinture", ident="b")]
    assert perimetre.cercle_derogation(centrale("ceinture"), consos, 20, DENSITE) is None
    assert [c.id for c in perimetre.cercle_derogation(centrale("rural"), consos, 20, DENSITE)] == ["a"]
