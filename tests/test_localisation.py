from datetime import date

import pytest

from prospection import localisation
from prospection.centrales import Centrale
from prospection.entreprises import Etablissement

COMMUNES = {"01004": {"nom": "Ambérieu-en-Bugey", "lat": 45.96, "lon": 5.36}}


def centrale(ident="c1", nom=None, kw=100.0):
    return Centrale(id=ident, nom=nom, insee="01004", commune="Ambérieu-en-Bugey", kw=kw,
                    date_service=date(2024, 1, 1), kwh_injecte=None)


def etab(nom, lat=45.95, lon=5.34, effectif=None):
    return Etablissement(siret=nom, nom=nom, enseigne=None, naf="35.11Z", naf2="35", effectif=effectif,
                         adresse="", numero=None, voie="", insee="01004", lat=lat, lon=lon)


def toit(kwp, lat=45.97, lon=5.37, tilt=15.0, azimuth=170.0):
    return {"insee": "01004", "kwp": kwp, "lat": lat, "lon": lon, "tilt": tilt, "azimuth": azimuth}


def test_ordre_des_preuves():
    c = centrale(nom="DUPONT ENERGIE")
    localisation.localiser([c], {"c1": [etab("DUPONT ENERGIE")]}, [toit(100)], COMMUNES, {"c1": (45.9, 5.3)})
    assert (c.localisation, c.lat, c.lon) == ("placée à la main", 45.9, 5.3)


def test_nom_retrouve():
    c = centrale(nom="SAS DUPONT ENERGIE")
    localisation.localiser([c], {"c1": [etab("DUPONT ENERGIE"), etab("BOULANGERIE MARTIN")]}, [], COMMUNES, {})
    assert (c.localisation, c.lat, c.lon) == ("nom retrouvé", 45.95, 5.34)


def test_position_refusee(tmp_path):
    fichier = tmp_path / "corrections.csv"
    fichier.write_text("id_centrale,lat,lon,note\nc1,,,siège social sans panneaux\nc2,45.9,5.3,photo\n")
    corrections = localisation.lire_corrections(fichier)
    assert corrections == {"c1": None, "c2": (45.9, 5.3)}
    c = centrale(nom="DUPONT ENERGIE")
    localisation.localiser([c], {"c1": [etab("DUPONT ENERGIE")]}, [], COMMUNES, corrections)
    assert (c.localisation, c.lat, c.lon) == ("à localiser", 45.96, 5.36)


def test_producteur_sans_salarie():
    c = centrale(nom="SCI DES VIGNES - 01150")
    localisation.localiser([c], {"c1": [etab("SCI DES VIGNES", effectif=None)]}, [], COMMUNES, {})
    assert c.localisation == "nom retrouvé"


def test_nom_ambigu():
    c = centrale(nom="DUPONT")
    localisation.localiser([c], {"c1": [etab("DUPONT ENERGIE"), etab("DUPONT TRANSPORTS")]}, [], COMMUNES, {})
    assert c.localisation == "à localiser"


def test_mot_de_metier_ne_suffit_pas():
    c = centrale(nom="APPRIN PAYSAGE")
    localisation.localiser([c], {"c1": [etab("MS PAYSAGE")]}, [], COMMUNES, {})
    assert c.localisation == "à localiser"
    localisation.localiser([c], {"c1": [etab("MS PAYSAGE"), etab("APPRIN")]}, [], COMMUNES, {})
    assert c.localisation == "nom retrouvé"


def test_toit_unique():
    c = centrale()
    localisation.localiser([c], {}, [toit(110), toit(20), toit(500)], COMMUNES, {})
    assert (c.localisation, c.lat, c.inclinaison, c.azimut) == ("toit détecté", 45.97, 15.0, 170.0)


def test_toit_sans_orientation():
    c = centrale()
    localisation.localiser([c], {}, [toit(110, tilt=float("nan"), azimuth=float("nan"))], COMMUNES, {})
    assert (c.localisation, c.inclinaison, c.azimut) == ("toit détecté", 30.0, 180.0)


def test_deux_toits_possibles():
    c = centrale()
    localisation.localiser([c], {}, [toit(100), toit(120)], COMMUNES, {})
    assert (c.localisation, c.lat, c.lon) == ("à localiser", 45.96, 5.36)


def test_un_toit_une_centrale():
    a, b = centrale("a"), centrale("b", kw=110.0)
    localisation.localiser([a, b], {}, [toit(105)], COMMUNES, {})
    assert (a.localisation, b.localisation) == ("à localiser", "à localiser")


def test_le_toit_pris_libere_un_choix():
    a, b = centrale("a", kw=100.0), centrale("b", kw=200.0)  # a : 2 toits possibles après b : 1
    localisation.localiser([a, b], {}, [toit(100, lat=45.971), toit(145, lat=45.972)], COMMUNES, {})
    assert (b.localisation, b.lat) == ("toit détecté", 45.972)
    assert (a.localisation, a.lat) == ("toit détecté", 45.971)


def test_corrections(tmp_path):
    f = tmp_path / "corrections.csv"
    f.write_text("id_centrale,lat,lon,note\nc1,45.9,5.3,vu sur place\n")
    assert localisation.lire_corrections(f) == {"c1": (45.9, 5.3)}


def test_communes_voisines():
    zone = {"01004": {"lat": 45.96, "lon": 5.36}}
    autres = {"a": {"lat": 46.02, "lon": 5.36}, "b": {"lat": 46.20, "lon": 5.36}}  # 6,7 km et 27 km
    assert set(localisation.voisines(zone, autres, km=12)) == {"a"}


def test_distance_en_metres():
    (x1, y1), (x2, y2) = localisation.l93(45.96, 5.36), localisation.l93(45.97, 5.36)
    assert 1100 < ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 < 1120


def detection(kwp, x_m=0.0, tilt=10.0, azimuth=180.0, first_seen=2024, insee="01004"):
    """Un champ de panneaux détecté, décalé de x_m mètres vers l'est."""
    return {"insee": insee, "kwp": kwp, "lat": 45.95, "lon": 5.34 + x_m / 77_400, "tilt": tilt,
            "azimuth": azimuth, "first_seen": first_seen}


def test_regroupe_les_panneaux_proches():
    [a, b] = localisation.regrouper([detection(10, 0), detection(30, 40, first_seen=2021), detection(20, 500)], 60)
    assert (a["kwp"], a["first_seen"], b["kwp"]) == (40, 2021, 20)
    assert 5.34 < a["lon"] < 5.34 + 40 / 77_400  # centre pondéré par la puissance


def test_regroupe_de_proche_en_proche():
    [site] = localisation.regrouper([detection(10, 0), detection(10, 50), detection(10, 100)], 60)
    assert site["kwp"] == 30


def test_orientation_moyenne_d_un_site():
    [site] = localisation.regrouper([detection(10, 0, azimuth=350.0), detection(10, 20, azimuth=10.0),
                                     detection(10, 40, tilt=float("nan"), azimuth=float("nan"))], 60)
    assert min(site["azimuth"], 360 - site["azimuth"]) < 1e-6 and site["tilt"] == 10.0


def test_toit_vu_bien_avant_la_mise_en_service():
    c = centrale()  # mise en service en 2024
    localisation.localiser([c], {}, [toit(100) | {"first_seen": 2021}], COMMUNES, {})
    assert c.localisation == "à localiser"
    localisation.localiser([c], {}, [toit(100) | {"first_seen": 2023}], COMMUNES, {})
    assert c.localisation == "toit détecté"


@pytest.mark.parametrize("nom,mots", [
    ("INTERMARCHE AMBERIEU", ["intermarche"]), ("PARKING STVA AMBERIEU", ["stva"]),
    ("GEFCO Blyes Parking 1 - 5107500", ["blyes", "gefco"]), ("AMBERIEU-EN-BUGEY", []),
    ("SAS DUPONT ENERGIE - 01150", ["dupont", "energie"]), ("Projet PG PROCESS", ["process"])])
def test_mots_utiles_du_nom(nom, mots):
    commune = "Ambérieu-en-Bugey"
    assert sorted(localisation.mots_utiles(nom, commune)) == mots


def test_nom_avec_la_commune():
    c = centrale(nom="INTERMARCHE AMBERIEU")
    localisation.localiser([c], {"c1": [etab("INTERMARCHE"), etab("BOULANGERIE MARTIN", lat=45.9)]}, [],
                           COMMUNES, {})
    assert c.localisation == "nom retrouvé"


def test_position_probable_avant_le_nom_et_le_toit():
    a, b = centrale("a", nom="DUPONT ENERGIE"), centrale("b", kw=110.0)
    localisation.localiser([a, b], {"a": [etab("DUPONT ENERGIE")]}, [toit(105)], COMMUNES, {"a": None}, {"a": (45.97, 5.3701)})
    assert (a.localisation, a.lat, a.lon) == ("position probable", 45.97, 5.3701)
    assert b.localisation == "à localiser"      # le toit où « a » est posée n'est plus libre


def test_une_position_confirmee_passe_avant_la_probable():
    c = centrale()
    localisation.localiser([c], {}, [], COMMUNES, {"c1": (45.9, 5.3)}, {"c1": (45.97, 5.37)})
    assert (c.localisation, c.lat) == ("placée à la main", 45.9)
