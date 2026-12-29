from prospection import classement
from prospection.centrales import Centrale
from prospection.consommateurs import Consommateur


def ordre(*cas):
    lignes = [classement.Ligne(id=str(i), partage_kwh=kwh, interet=interet, confiance=confiance)
              for i, (kwh, interet, confiance) in enumerate(cas)]
    return [cas[int(l.id)] for l in classement.trier(lignes)]


def test_tri():  # (kWh, intérêt, confiance)
    a, b, c, d = (160e3, 1, "A"), (390e3, 1, "A"), (155e3, 2, "C"), (410e3, 1, "D")
    assert ordre(a, b, c, d) == [d, c, b, a]


def test_tri_confiance_avant_kwh():
    assert ordre((100e3, 1, "C"), (60e3, 1, "A")) == [(60e3, 1, "A"), (100e3, 1, "C")]


def centrale(localisation="nom retrouvé"):
    return Centrale(id="c", nom=None, insee="01004", commune="", kw=100, date_service=None, kwh_injecte=None,
                    localisation=localisation)


def conso(confiance):
    return Consommateur(id=confiance, nom="", mention_nom="inconnue", naf2="10", secteur="INDUSTRIE",
                        insee="01004", adresse="", lat=45.9, lon=5.3, precision="numéro", kwh_an=1, kwh_bas=1,
                        kwh_haut=1, confiance=confiance, origine="", cle_courbe="NAF10")


def test_confiance():
    a, c, d = (conso("A"), 40.0), (conso("C"), 20.0), (conso("D"), 40.0)
    assert classement.confiance_centrale(centrale(), [a, c, d]) == "C"  # A seul couvre 40 %, A et C 60 %
    assert classement.confiance_centrale(centrale(), [(conso("A"), 50.0), d]) == "A"
    assert classement.confiance_centrale(centrale("à localiser"), [a]) == "D"
    assert classement.confiance_centrale(centrale(), []) == "D"


def test_position_approximative_plafonne_la_note():
    precis, flou = conso("A"), conso("A")
    flou.precision = "zone"
    assert classement.confiance_centrale(centrale(), [(precis, 40.0), (flou, 60.0)]) == "C"
    assert classement.confiance_centrale(centrale(), [(precis, 60.0), (flou, 40.0)]) == "A"
    assert classement.confiance_centrale(centrale("à localiser"), [(flou, 60.0)]) == "D"


def test_position_probable_plafonne_la_note():
    sur = [(conso("A"), 40.0)]
    assert classement.confiance_centrale(centrale("position probable"), sur) == "C"
    assert classement.confiance_centrale(centrale("toit détecté"), sur) == "A"


def test_alerte_position_approximative():
    precis, flou = conso("A"), conso("A")
    flou.precision = "zone"
    assert classement.alerte_position([(precis, 40.0), (flou, 60.0)]) is not None
    assert classement.alerte_position([(precis, 60.0), (flou, 40.0)]) is None
    assert classement.alerte_position([]) is None
