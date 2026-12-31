"""Lieux nommés par l'IGN : des noms proposés, jamais confirmés."""
import math

from prospection import lieux
from prospection.localisation import l93

LAT, LON = 45.95, 5.34


def objet(nom, nature, est_m=0.0, cote_m=10):
    dlon, dlat = 1 / (111_320 * math.cos(math.radians(LAT))), 1 / 111_195
    x0, x1 = LON + est_m * dlon, LON + (est_m + cote_m) * dlon
    y0, y1 = LAT - cote_m / 2 * dlat, LAT + cote_m / 2 * dlat
    return {"properties": {"toponyme": nom, "nature": nature}, "geometry": {
        "type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}}


def conso(ident="m-1", mention="inconnue", nom="RUE DU GYMNASE"):
    return {"id": ident, "nom": nom, "mention_nom": mention, "lat": LAT, "lon": LON}


def test_lieu_propose_jamais_confirme():
    c = conso()
    r = lieux.proposer([c], [objet("Gymnase Cellier", "Complexe sportif couvert", 20)])
    assert [(p["nom"], p["nature"]) for p in r["m-1"]] == [("Gymnase Cellier", "Complexe sportif couvert")]
    assert 18 <= r["m-1"][0]["distance_m"] <= 22
    assert c == conso()


def test_le_plus_proche_d_abord_et_deux_au_plus():
    objets = [objet("C", "Collège", 35), objet("A", "Mairie", 5), objet("B", "Stade", 15), objet("Loin", "Hôpital", 60)]
    assert [p["nom"] for p in lieux.proposer([conso()], objets)["m-1"]] == ["A", "B"]


def test_espace_public_ecarte():
    objets = [objet("Place du Puits", "Espace public"), objet("Les Granges", "Quartier"),
              objet("Zone sud", "Zone industrielle"), objet(None, "Mairie")]
    assert lieux.proposer([conso()], objets) == {}


def test_seulement_les_consommateurs_sans_nom():
    assert lieux.proposer([conso(mention="identifiée"), conso("m-2", "probable")], [objet("A", "Mairie", 5)]) == {}


def test_les_casernes_viennent_de_l_ign():
    """Départementales ou communales : L. 722-1 du code de la sécurité intérieure compte aussi les services locaux."""
    a, b, c = objet("Centre de Première Intervention Communal de Blyes", "Caserne de pompiers"), objet(None, "Caserne de pompiers", 500), objet("Gymnase", "Stade")
    a["properties"] |= {"fictif": True, "nature_detaillee": "Centre de première intervention"}
    l = lieux.casernes([a, b, c, a], (LON, LAT))
    assert [(x["nom"], x["court"], x["approx"]) for x in l] == [("Centre de Première Intervention Communal de Blyes", "Blyes", True), ("Caserne de pompiers", "", False)]
    assert abs(l[0]["x"]) < .02 and abs(l[1]["x"] - .505) < .02 and round(l[0]["lat"], 2) == 45.95


def test_le_nom_court_d_une_caserne():
    noms = ["Centre de Secours de Meximieux Pérouges", "Centre de Première Intervention Communal d'Ambronay", "Centre de Première Intervention Intercommunal de la Côtière",
            "Caserne de Pompiers Pont-de-Chéruy", "Centre de Première Intervention de l'Albarine", "Centre de Secours d’Hauteville-Lompnès"]
    assert [lieux.court(n) for n in noms] == ["Meximieux Pérouges", "Ambronay", "La Côtière", "Pont-de-Chéruy", "L'Albarine", "Hauteville-Lompnès"]
