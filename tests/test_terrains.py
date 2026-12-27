"""Terrains où une centrale pourrait venir un jour : document-cadre de l'Ain, friches, grands parkings."""
import json

import pytest
import shapely

from prospection import config, terrains
from prospection.terrains import Parcelle

ANNEXE = """
        Commune                 section   numéro cadastrale              Commune           section   numéro cadastrale
AMBERIEU-EN-BUGEY      01004 B            474         7940    LAGNIEU              01202   G         529        19230


AMBERIEU-EN-BUGEY      01004 AC           95          1955    LES NEYROLLES        01274   AC        208        18545
LA TRANCLIERE              01425 ZB   118      610
"""
ZONE = {"01004": "Ambérieu-en-Bugey", "01202": "Lagnieu"}


def test_annexe_en_deux_colonnes():
    assert terrains.lire_document_cadre(ANNEXE) == [
        Parcelle("01004", "B", "474", 7940), Parcelle("01202", "G", "529", 19230), Parcelle("01004", "AC", "95", 1955),
        Parcelle("01274", "AC", "208", 18545), Parcelle("01425", "ZB", "118", 610)]


def test_document_cadre_garde_dans_le_projet():
    toutes = terrains.lire_csv(config.RACINE / "donnees" / "document-cadre-01.csv")
    assert len(toutes) == len(set(toutes)) == 1216
    assert round(sum(p.surface_m2 for p in toutes) / 1e4, 1) == 554.9


def carre(x, y, cote=100):
    return shapely.box(x, y, x + cote, y + cote)


def test_voisines_reunies():
    a, b, c = (Parcelle("01004", "A", str(n), 10_000) for n in (1, 2, 3))
    groupes = terrains.regrouper([(a, carre(0, 0)), (b, carre(115, 0)), (c, carre(1000, 0))], 20)
    assert sorted(sorted(p.numero for p, _ in g) for g in groupes) == [["1", "2"], ["3"]]


def test_deux_communes_ne_sont_pas_melangees():
    a, b = Parcelle("01004", "A", "1", 10_000), Parcelle("01202", "A", "1", 10_000)
    assert len(terrains.regrouper([(a, carre(0, 0)), (b, carre(100, 0))], 20)) == 2


def test_parcelle_introuvable_signalee():
    trouvee, absente = Parcelle("01004", "B", "474", 7940), Parcelle("01202", "G", "529", 19230)
    geo = shapely.geometry.mapping(shapely.box(5.35, 45.95, 5.351, 45.951))
    objets, introuvables = terrains.document_cadre([trouvee, absente], ZONE, (5.3, 45.9), lambda p: geo if p == trouvee else None)
    assert introuvables == [absente]
    assert [(o["type"], o["commune"], o["surface_m2"]) for o in objets] == [("cadre", "Ambérieu-en-Bugey", 7940)]
    assert objets[0]["d"].startswith("M") and objets[0]["x"] > 0 > objets[0]["y"]


def friche(**champs):
    return {"site_nom": "Ancien abattoir", "site_type": "friche industrielle", "site_statut": "friche sans projet",
            "comm_insee": "01004", "unite_fonciere_surface": "66000", "sol_pollution_existe": "pollution avérée",
            "proprio_nom": "COMMUNE DUPONT", "proprio_personne": "personne morale", "site_actu_date": "NA",
            "site_identif_date": "2026-01-01", "geompoint": "POINT (5.35 45.95)", "source_producteur": "DDT Ain"} | champs


def test_friche():
    (o,), sans_position = terrains.friches([friche()], ZONE, (5.3, 45.9))
    assert (o["nom"], o["surface_m2"], o["statut"], o["vu"]) == ("Ancien abattoir", 66000, "Sans projet connu", "2026-01-01")
    assert o["alertes"] == ["Pollution avérée du sol."] and sans_position == 0


@pytest.mark.parametrize("surface, alerte", [("3842000", True), ("280000", False), ("NA", False)])
def test_surface_de_friche_invraisemblable(surface, alerte):
    (o,), _ = terrains.friches([friche(unite_fonciere_surface=surface, sol_pollution_existe="inconnu")], ZONE, (5.3, 45.9))
    assert any("à vérifier" in a for a in o["alertes"]) == alerte
    assert o["surface_m2"] == (None if surface == "NA" else int(surface))


@pytest.mark.parametrize("champs", [
    {"site_nom": "Propriétaire privé"}, {"site_nom": "01202_13855"}, {"site_nom": "Région BFC-89086_46770"}, {"site_nom": "NA"},
    {"site_nom": "Appel à projet Recyclage Foncier 2021 (Dossier N° 3627973)"},
    {"site_nom": "SEMDUPONT"}, {"site_nom": "Commune de Lagny – DUPONT-Ancien abattoir"}, {"site_nom": "Usine Dupont"},
    {"site_nom": "SARL DUPONT Jean", "proprio_personne": "personne physique"}, {"site_nom": "Dupont", "proprio_personne": "NA"}])
def test_proprietaire_jamais_exporte(champs):
    objets, _ = terrains.friches([friche(**champs)], ZONE, (5.3, 45.9))
    assert objets[0]["nom"] == "Friche industrielle"
    assert "dupont" not in json.dumps(objets).lower()


def test_type_de_friche_inconnu():
    (o,), _ = terrains.friches([friche(site_nom="NA", site_type="inconnu")], ZONE, (5.3, 45.9))
    assert o["nom"] == "Friche"


def test_friches_reconverties_hors_zone_ou_sans_position():
    lignes = [friche(site_statut="friche reconvertie"), friche(comm_insee="75056"), friche(geompoint="NA")]
    assert terrains.friches(lignes, ZONE, (5.3, 45.9)) == ([], 1)


def test_parkings_au_dessus_du_seuil():
    def objet(cote, x=5.35):
        return {"geometry": shapely.geometry.mapping(shapely.box(x, 45.95, x + cote, 45.95 + cote)), "properties": {"toponyme": None}}
    communes = {"Ambérieu-en-Bugey": shapely.box(5.3, 45.9, 5.4, 46.0)}
    objets = terrains.parkings([objet(0.001), objet(0.0001), objet(0.001, 6.0)], communes, (5.3, 45.9), 1500)
    assert [(o["commune"], o["type"]) for o in objets] == [("Ambérieu-en-Bugey", "parking")]
    assert 8000 < objets[0]["surface_m2"] < 9500      # environ 77 m sur 111 m


def test_grand_parking_nomme_l_obligation_a_verifier():
    grand = {"geometry": shapely.geometry.mapping(shapely.box(5.35, 45.95, 5.352, 45.952)), "properties": {}}
    (o,) = terrains.parkings([grand], {"X": shapely.box(5, 45, 6, 47)}, (5.3, 45.9), 1500)
    assert "à vérifier" in " ".join(o["alertes"])


def test_numero_en_double_au_cadastre():
    """Villieu-Loyes-Mollon, ZC 70 : trois anciennes communes ont ce numéro, la surface de l'arrêté départage."""
    objets = [{"geometry": n, "properties": {"contenance": m2}} for n, m2 in (("a", 409), ("b", 6070), ("c", 6420))]
    assert terrains.choisir(objets, 6070) == "b"
    assert terrains.choisir(objets, 5000) is None          # aucune ne correspond : introuvable plutôt que fausse
    assert terrains.choisir(objets[:1], 5000) == "a" and terrains.choisir([], 5000) is None
